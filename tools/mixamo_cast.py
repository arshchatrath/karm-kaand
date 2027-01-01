"""Turn the downloaded Mixamo characters into the game's own people: wardrobe, skin, hair, clips, files.

1. tools/mixamo_read.py (in Blender) reads the FBXs into C:/dev/karm-assets/people/mixamo-cast.
2. python tools/mixamo_cast.py [name ...]   writes public/people/<name>.babylon, .bin and three .webp maps.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
RAW = Path("C:/dev/karm-assets/people/mixamo-cast")
OUT = ROOT / "public/people"
FPS = 30
Image.MAX_IMAGE_PIXELS = None

BONES = {"Hips": "pelvis", "Spine": "spine_01", "Spine1": "spine_02", "Spine2": "spine_03", "Neck": "neck_01", "Head": "head"}
for side, s in (("Left", "l"), ("Right", "r")):
    BONES |= {f"{side}Shoulder": f"clavicle_{s}", f"{side}Arm": f"upperarm_{s}", f"{side}ForeArm": f"lowerarm_{s}", f"{side}Hand": f"hand_{s}",
              f"{side}UpLeg": f"thigh_{s}", f"{side}Leg": f"calf_{s}", f"{side}Foot": f"foot_{s}", f"{side}ToeBase": f"ball_{s}"}
    BONES |= {f"{side}Hand{f}{n}": f"{f.lower()}_0{n}_{s}" for f in ("Index", "Middle", "Pinky", "Ring", "Thumb") for n in (1, 2, 3)}

IDLE, WALK, TALK = "guard-breathing-idle", "guard-patrol-walk", "guard-standing-talk"
# guard-look-around.fbx holds the same motion as the talking clip, so looking around is made here, on the breathing idle.
LOOK, NOD = "look", "nod"

# tiles   source images in the atlas: (colour, normal, gloss, size). Later tiles stack in a column on the right.
# drop    parts left out; borrow: garments from other models, (model, parts, how far a waist is raised, how far it is tucked in)
# skin    mean skin colour; dye: part -> (colour, how much of the cloth's own light and dark stays)
# prints  (text, font, size in metres, centre x, centre z, colour, back?, parts)
PEOPLE = {
    "corrupt-guard": dict(
        model="guard", tiles=[("Ch18_1001", 2048)], skin=(138, 92, 64),
        dye={"top": ((50, 62, 84), .55), "bottom": ((38, 42, 54), .55), "cap": ((34, 40, 58), .5)},
        prints=[("SECURITY", "Hind-SemiBold", .05, 0, 1.36, (226, 214, 176), True, ["top"]), ("सुरक्षा", "Hind-SemiBold", .026, .095, 1.385, (226, 214, 176), False, ["top"])],
        habit=TALK, mirror=True, posture={"spine_01": (-2, 0), "neck_01": (2, -4)}),
    "office-guard": dict(
        model="guard 2", tiles=[("Soldier_Body", 1024), ("Soldier_head", 1024)], skin=(150, 102, 74),
        blue=(74, 72, 54), swat=True, habit=LOOK, tempo=1.05),
    "goon-boss": dict(
        model="goon boss", tiles=[("Boss", 1024)], drop=["cigar"], skin=(142, 96, 70), calm=.45,
        dye={"jacket": ((58, 74, 62), 1), "pants": ((156, 146, 124), 1), "hat": ((92, 70, 48), 1)},
        habit=TALK, mirror=True, tempo=1.1, posture={"upperarm_l": (0, -9), "upperarm_r": (0, 9)}),
    "goon-hoodie": dict(
        model="goon 2", tiles=[("Ch28_1001", 4096)], skin=(128, 84, 58),
        dye={"hoody": ((82, 38, 34), .6), "pants": ((52, 54, 58), .6)},
        habit=LOOK, mirror=True, posture={"spine_02": (5, 0), "neck_01": (4, 0)}),
    "goon-yard": dict(
        model="goon", tiles=[("Ch17_1001", 4096), ("Ch17_1002", 2048), ("Ch33_1002", 2048)], drop=["helmet"], borrow=[("guy 2", ["hair"], 0, 0)], bald=True, skin=(134, 90, 64), hair=(26, 22, 20),
        dye={"vest": ((176, 84, 36), 1.15), "shirt": ((84, 92, 100), 1)}, grime=["vest"],
        habit=LOOK, tempo=1.08, posture={"spine_01": (2, 2)}),
    "student-evening": dict(
        model="random girl", tiles=[("Ch02_1001", 4096), ("Ch02_1002", 2048), ("Ch33_1001", 2048)], drop=["legs", "socks", "shorts"], borrow=[("guy 2", ["pants"], .45, 0)],
        skin=(170, 120, 90), hair=(34, 25, 22), plain=["cloth"],
        dye={"cloth": ((126, 52, 70), 1), "pants": ((70, 84, 108), 1), "sneakers": ((206, 200, 190), 1)},
        habit=TALK, mirror=True, tempo=1.06),
    "student-morning": dict(
        model="random guy", tiles=[("Ch12_1001", 4096)], skin=(140, 95, 68),
        dye={"top": ((206, 214, 222), 1), "bottom": ((46, 50, 60), 1)}, stripes=("top", (74, 104, 150)),
        habit=TALK, tempo=1.02, posture={"neck_01": (3, 0)}),
    "student-headphones": dict(
        model="cool guy with headphones", tiles=[("Ch06_1001", 4096), ("Ch06_1002", 2048)], skin=(136, 90, 62),
        dye={"top": ((52, 74, 70), .6), "bottom": ((50, 50, 54), .6), "cap": ((40, 58, 56), .6)}, red=(214, 148, 40),
        habit=NOD, tempo=.9, posture={"neck_01": (5, 0)}),
    "anchor": dict(
        model="guy 2", tiles=[("Ch33_1001", 4096), ("Ch33_1002", 2048)], skin=(176, 126, 96), hair=(28, 23, 21),
        dye={"suit": ((44, 50, 68), 1), "pants": ((40, 45, 60), .45), "loops": ((40, 45, 60), .45), "tie": ((128, 32, 38), 1)},
        habit=TALK),
    # Everyday people of the places, on the same downloaded bodies.
    "chaiwala": dict(
        model="guy 1", tiles=[("Ch42_1001", 4096), ("Ch42_1002", 2048), ("Ch33_1001", 2048)], drop=["shorts", "legs"], borrow=[("guy 2", ["pants"], 0, .016)],
        skin=(132, 88, 62), hair=(64, 60, 57), plain=["shirt"], tattoos=True,
        dye={"shirt": ((206, 196, 172), .9), "pants": ((84, 72, 58), 1), "sneakers": ((96, 66, 44), 1)},
        habit=TALK, tempo=.9, posture={"spine_01": (4, 0)}),
    "uncle": dict(
        model="random guy", tiles=[("Ch12_1001", 4096)], skin=(126, 84, 58),
        dye={"top": ((124, 152, 140), 1), "bottom": ((92, 82, 68), 1)}, stripes=("top", (64, 84, 80)),
        habit=LOOK, tempo=.92, posture={"spine_01": (3, 0)}),
    "invigilator": dict(
        model="guy 2", tiles=[("Ch33_1001", 4096), ("Ch33_1002", 2048)], skin=(140, 96, 70), hair=(70, 67, 65),
        dye={"suit": ((104, 92, 74), 1), "pants": ((66, 60, 54), .45), "loops": ((66, 60, 54), .45), "tie": ((36, 58, 84), 1)},
        habit=LOOK, tempo=.95, posture={"neck_01": (4, 0)}),
    "constable": dict(
        model="guard", tiles=[("Ch18_1001", 2048)], skin=(128, 86, 60),
        dye={"top": ((158, 130, 84), .55), "bottom": ((146, 118, 74), .55), "cap": ((112, 88, 56), .5)},
        prints=[("पुलिस", "Hind-SemiBold", .06, 0, 1.36, (52, 36, 24), True, ["top"]), ("पुलिस", "Hind-SemiBold", .026, .095, 1.385, (52, 36, 24), False, ["top"])],
        habit=LOOK, posture={"spine_01": (-2, 0)}),
    "gate-guard": dict(
        model="guard", tiles=[("Ch18_1001", 2048)], skin=(146, 100, 72),
        dye={"top": ((128, 148, 164), .55), "bottom": ((52, 56, 66), .55), "cap": ((52, 56, 66), .5)},
        prints=[("SECURITY", "Hind-SemiBold", .05, 0, 1.36, (32, 40, 58), True, ["top"]), ("सुरक्षा", "Hind-SemiBold", .026, .095, 1.385, (32, 40, 58), False, ["top"])],
        habit=LOOK, posture={"spine_01": (-1, 0)}),
}
# A borrowed garment keeps its own texture, so it needs a tile too.


def unit(matrices):
    result = matrices.copy()
    result[..., :3, :3] /= np.linalg.norm(result[..., :3, :3], axis=-2, keepdims=True)
    return result


def kind(slot, n, lo, hi):
    """Names one loose part of a model from its mesh name, or from where it sits when the model is a single mesh."""
    mesh, material = slot.split("|")
    boss = mesh.endswith("_Geo")
    mesh = (mesh[:-4] if boss else mesh.split("_", 1)[-1].strip("_1")).lower()
    if "hair" in mesh or "lash" in mesh or "hair" in material.lower() or "lash" in material:
        return "hair"
    if boss:
        return {"head": "skin", "arms": "skin", "l_eye": "eye", "r_eye": "eye", "teeth_up": "mouth", "teeth_down": "mouth"}.get(mesh, mesh)
    if "Soldier" in slot:
        return "head" if "head6" in material else "kit"
    single = slot.split("|")[0] in ("Ch06", "Ch12", "Ch18")
    if mesh != "body" and not single:
        if mesh == "cloth":
            return "cloth" if hi[2] > 1.2 else "shorts"
        return "loops" if mesh == "pants" and n < 100 else mesh
    if n > 4300 and lo[2] > 1.4 or n > 1500 and lo[0] * hi[0] > 0 and min(abs(lo[0]), abs(hi[0])) > .25:
        return "skin"
    if hi[2] < 1 and not single:
        return "legs"
    if 300 < n < 600 and hi[2] - lo[2] < .06 and lo[2] > 1.55 and hi[1] < -.02:
        return "eye"
    if hi[2] < .25:
        return "shoes"
    if hi[2] < 1.1:
        return "bottom" if lo[2] < .3 else "hem"
    if lo[2] < 1.2:
        return "top"
    if "Ch06" in slot:
        return "cap" if "body1" in material else "phones"
    return "cap" if lo[2] > 1.6 and n > 500 and abs(lo[0] + hi[0]) < .02 else "top" if hi[2] < 1.5 else "other"


def read(model):
    d = dict(np.load(RAW / f"{model}.npz"))
    d["rest"] = unit(d["rest"])
    first = d["slot"]
    label = np.empty(len(d["F"]), dtype=object)
    for slot in np.unique(first):
        faces = np.flatnonzero(first == slot)
        parts = d["part"][d["F"][faces, 0]]
        for p in np.unique(parts):
            own = faces[parts == p]
            points = d["P"][np.unique(d["F"][own])]
            label[own] = kind(str(slot), len(points), points.min(0), points.max(0))
    d["label"] = label
    d["image"] = np.array([source_image(str(s)) for s in first], dtype=object)
    names = [str(b) for b in d["bones"]]
    keep = [b for b in names if b in BONES]
    up = dict(zip(names, map(str, d["parents"])))
    def kept(b):
        while b not in BONES:
            b = up[b]
        return keep.index(b)
    d["J"] = np.array([kept(b) if b in BONES or up[b] else 0 for b in names])[d["J"]]
    d["rest"] = d["rest"][[names.index(b) for b in keep]]
    d["parents"] = np.array([kept(up[b]) if up[b] else -1 for b in keep])
    d["bones"] = keep
    return d


def source_image(slot):
    mesh, material = slot.split("|")
    if material.startswith("Soldier"):
        return "Soldier_head" if "head6" in material else "Soldier_Body"
    if "MAT" in material.upper() and "_" in material and not material.startswith("Ch"):
        return "Boss"
    stem = material.split("_")[0]
    second = material.endswith("body1") or material.lower().endswith("hair") and stem not in ("Ch28", "Ch12")
    return f"{stem}_100{2 if second else 1}"


def picture(stem, key, size):
    names = {"colour": ("_Diffuse", "_diffuse"), "normal": ("_Normal", "_normal"), "gloss": ("_Glossiness",)}[key]
    for path in RAW.glob("*/*.png"):
        if any(path.stem == stem + n for n in names):
            image = Image.open(path)
            image = image.convert("RGBA" if key == "colour" else "RGB")
            if image.size[0] == size:
                return np.asarray(image, np.float32) / 255
            # Resize colour and cut-out separately, or hair edges pick up what lies under the transparency.
            bands = [b.resize((size, size), Image.LANCZOS) for b in image.split()]
            return np.asarray(Image.merge(image.mode, bands), np.float32) / 255
    return None


def raster(uv, faces, values, size):
    """Which face, and which interpolated values, every texel of a tile belongs to."""
    owner = np.full((size, size), -1, np.int32)
    field = np.zeros((size, size, values.shape[1]), np.float32)
    xy = np.stack([uv[:, 0] * size - .5, (1 - uv[:, 1]) * size - .5], 1)
    for i, f in enumerate(faces):
        a, b, c = xy[f]
        area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9:
            continue
        x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int), size - 1)
        if x1 < x0 or y1 < y0:
            continue
        x, y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area
        w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
        slack = .7 / max(abs(area) ** .5, 1)
        inside = (v >= -slack) & (w >= -slack) & (v + w <= 1 + slack)
        if inside.any():
            v, w = v[inside][:, None], w[inside][:, None]
            owner[y[inside], x[inside]] = i
            field[y[inside], x[inside]] = values[f[0]] * (1 - v - w) + values[f[1]] * v + values[f[2]] * w
    return owner, field


def blur(array, radius):
    """Box-blurred three times: close to a Gaussian and fast at any radius."""
    out = array.astype(np.float32)
    for _ in range(3):
        for axis in (0, 1):
            pad = [(0, 0)] * out.ndim
            pad[axis] = (radius + 1, radius)
            total = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis, dtype=np.float64)
            hi = np.take(total, range(2 * radius + 1, total.shape[axis]), axis)
            lo = np.take(total, range(0, total.shape[axis] - 2 * radius - 1), axis)
            out = ((hi - lo) / (2 * radius + 1)).astype(np.float32)
    return out


def grow(mask, pixels):
    return np.asarray(Image.fromarray(mask).filter(ImageFilter.MaxFilter(2 * pixels + 1)))


def light(rgb):
    return rgb @ np.array([.2126, .7152, .0722], np.float32)


def dye(rgb, mask, target, keep):
    """Cloth in a new colour with its own folds, seams and dirt."""
    level = light(rgb[mask]) + .012
    ratio = np.clip((level / np.median(level)) ** keep, .3, 1.75)
    rgb[mask] = np.array(target, np.float32) / 255 * ratio[:, None]


def shift(rgb, mask, target, sample):
    """Moves the mean of a skin to a new colour in linear light, so pores, lips and shadows stay."""
    linear = rgb[mask] ** 2.2
    rgb[mask] = np.clip(linear * ((np.array(target, np.float32) / 255) ** 2.2 / (rgb[sample] ** 2.2).mean(0)), 0, 1) ** (1 / 2.2)


def heal(rgb, mask, bad, k=1):
    """Fills marked texels from the unmarked ones around them, with a little of the surface's own grain."""
    good = (mask & ~bad).astype(np.float32)
    fill = np.zeros_like(rgb)
    done = np.zeros(mask.shape, bool)
    for radius in (6 * k, 20 * k, 60 * k, 180 * k):
        share = blur(good, radius)
        ready = (share > .04) & ~done
        fill[ready] = (blur(rgb * good[..., None], radius) / np.maximum(share, 1e-6)[..., None])[ready]
        done |= ready
    grain = np.random.default_rng(3).normal(0, .012, mask.shape)[..., None]
    soft = np.clip(blur(bad.astype(np.float32), 2 * k), 0, 1)[..., None]
    rgb[:] = np.where(mask[..., None], rgb * (1 - soft) + np.clip(fill + grain, 0, 1) * soft, rgb)


def lettering(text, font, colour, points, normals, height, cx, cz, back):
    face = ImageFont.truetype(str(ROOT / f"public/fonts/{font}.ttf"), 220)
    box = face.getbbox(text)
    w, h = box[2] - box[0] + 40, box[3] - box[1] + 40
    image = Image.new("L", (w, h))
    ImageDraw.Draw(image).text((20 - box[0], 20 - box[1]), text, 255, face)
    ink = np.asarray(image, np.float32) / 255
    scale = h / height
    x = (points[..., 0] - cx) * (-1 if back else 1) * scale + w / 2
    y = (cz - points[..., 2]) * scale + h / 2
    facing = (normals[..., 1] > .2) if back else (normals[..., 1] < -.2)
    ok = facing & (x > 0) & (x < w - 1) & (y > 0) & (y < h - 1)
    return np.where(ok, ink[np.clip(y, 0, h - 1).astype(int), np.clip(x, 0, w - 1).astype(int)], 0)


def patient(image, path, **how):
    """Save beside the file, then swap it in; a page or OneDrive may be holding the old one for a moment."""
    fresh = path.with_suffix(".new.webp")
    image.save(fresh, **how)
    for wait in range(40):
        try:
            return fresh.replace(path)
        except OSError:
            time.sleep(.5)
    raise OSError(f"{path} stays locked")


def paint(name, spec, d):
    tiles = [(stem, size) for stem, size in spec["tiles"]]
    size0 = tiles[0][1]
    width = size0 + (max(s for _, s in tiles[1:]) if len(tiles) > 1 else 0)
    height = size0
    colour, normal, surface = (np.zeros((height, width, c), np.float32) for c in (4, 3, 3))
    normal[:] = (.5, .5, 1)
    surface[:] = (1, .8, 0)
    uv = d["UV"].copy()
    top = 0
    head = d["rest"][d["bones"].index("Head")][2, 3]
    for index, (stem, size) in enumerate(tiles):
        x0, y0 = (0, 0) if index == 0 else (size0, top)
        top += size if index else 0
        k = 2 if stem.startswith("Ch") and stem != "Ch18_1001" else 1  # margins below were set on half-size pictures
        faces = np.flatnonzero(d["image"] == stem)
        rgba = picture(stem, "colour", size)
        rgb, alpha = rgba[..., :3].copy(), rgba[..., 3].copy()
        # A few straps run past the edge of their image: bring each face back inside.
        own = d["F"][faces]
        uv[own] -= np.floor(uv[own].mean(1, keepdims=True)) if stem.startswith("Soldier") else 0
        owner, field = raster(uv, own, np.concatenate([d["P"], d["N"]], 1), size)
        points, normals = field[..., :3], field[..., 3:]
        labels = np.append(d["label"][faces], "none")[owner]
        edge = lambda part: grow(np.isin(labels, part), 3 * k) & (np.isin(labels, part) | (owner < 0))
        gloss = picture(stem, "gloss", size)
        rough = 1 - gloss[..., 0] if gloss is not None else np.full((size, size), .82, np.float32)

        skin = edge(["skin", "head"])
        if skin.any():
            level = light(rgb)
            on = np.isin(labels, ["skin", "head"])
            face = on & (points[..., 1] < -.05) & (points[..., 2] > head + .03) & (points[..., 2] < head + .1) & (np.abs(points[..., 0]) < .05)
            if spec.get("tattoos"):
                arms = skin & (np.abs(points[..., 0]) > .2) & (points[..., 2] > 1.2)
                clean = level > np.percentile(level[arms], 55)
                heal(rgb, arms, grow(arms & ~clean & (np.abs(points[..., 0]) < .72), 2 * k), k)
                level = light(rgb)
            sample = face & (level > np.percentile(level[face], 35)) if face.any() else on & (level > np.median(level[on]))
            if "calm" in spec:  # less red in a painted face
                flat = level[..., None] * rgb[sample].mean(0) / level[sample].mean()
                rgb[skin] = (flat + (rgb - flat) * spec["calm"])[skin]
            shift(rgb, skin, spec["skin"], sample)
            scalp = on & (light(rgb) < .2) & (points[..., 2] > head + .08)
            if spec.get("bald"):  # this head was only ever seen under a helmet
                roots = np.clip((points[..., 2] + .5 * points[..., 1] - head - .125) / .012, 0, 1) * on
                rgb = rgb * (1 - roots[..., None]) + np.array(spec["hair"], np.float32) / 255 * roots[..., None]
            if "hair" in spec:
                rgb[scalp] = rgb[scalp] * .35 + np.array(spec["hair"], np.float32) / 255 * .5
            rough = np.where(skin, np.clip(rough, .42, .9), rough)
            if gloss is None:
                rough = np.where(skin, .56, rough)
        mask = labels == "hair"
        if mask.any():
            if "hair" in spec:
                cards = grow(mask, 4 * k)
                target = np.array(spec["hair"], np.float32) / 255
                seen = mask & (alpha > .5)
                level = light(rgb)
                rgb[cards] = np.clip(target * (level[cards] / level[seen].mean())[:, None] ** .8, 0, .4)
            rough = np.where(mask, .62, rough)
        for part in spec.get("plain", []):  # a printed picture goes; the bare cloth closes over it
            cloth = edge([part])
            if cloth.any():
                middle = np.median(rgb[labels == part], 0)
                heal(rgb, cloth, grow(cloth & (np.abs(rgb - middle).max(-1) > .16) & (points[..., 1] < -.02) & (points[..., 2] > 1.02), 7 * k), k)
        for part, (target, keep) in spec.get("dye", {}).items():
            cloth = edge([part])
            if cloth.any():
                dye(rgb, cloth, target, keep)
                rough = np.where(cloth, np.clip(rough, .62, .95), rough)
        if "stripes" in spec:
            part, target = spec["stripes"]
            cloth = labels == part
            wave = np.clip((np.cos(points[..., 0] * 2 * np.pi / .021) - .55) * 5, 0, 1) * (np.abs(normals[..., 0]) < .95)
            rgb[cloth] = (rgb * (1 - .62 * wave[..., None]) + np.array(target, np.float32) / 255 * .62 * wave[..., None])[cloth]
        if "red" in spec:  # the red trim of shoes and headphones
            trim = np.isin(labels, ["shoes", "phones"]) & (rgb[..., 0] > .22) & (rgb[..., 0] > rgb[..., 1] * 2) & (rgb[..., 0] > rgb[..., 2] * 2)
            level = rgb[..., 0:1] / .68
            rgb[trim] = np.clip(np.array(spec["red"], np.float32) / 255 * level, 0, 1)[trim]
        if "blue" in spec and stem == "Soldier_Body":
            cloth = (rgb[..., 2] > rgb[..., 0] * 1.18) & (rgb[..., 2] > .12)
            dye(rgb, cloth, spec["blue"], 1)
        if spec.get("swat") and stem == "Soldier_Body":
            back = (normals[..., 1] > .3) & (np.abs(points[..., 0]) < .13) & (points[..., 2] > 1.2) & (points[..., 2] < 1.5)
            heal(rgb, owner >= 0, grow(back & (light(rgb) > .32), 4))
            ink = lettering("SECURITY", "Hind-SemiBold", None, points, normals, .05, 0, 1.375, True) * back
            rgb = rgb * (1 - .85 * ink[..., None]) + np.array((214, 206, 180), np.float32) / 255 * .85 * ink[..., None]
        for part in spec.get("grime", []):
            cloth = labels == part
            cloud = blur(np.random.default_rng(9).normal(0, 1, (size, size)), 14 * k)
            cloud = np.clip(.5 + cloud / cloud.std() * .3, 0, 1) * np.clip((1.45 - points[..., 2]) / .5, .25, 1)
            rgb[cloth] = (rgb * (1 - .5 * cloud[..., None]) + np.array((.2, .16, .12)) * .5 * cloud[..., None])[cloth]
        for text, font, tall, cx, cz, ink_colour, back, parts in spec.get("prints", []):
            ink = lettering(text, font, None, points, normals, tall, cx, cz, back) * np.isin(labels, parts)
            ink *= .8 + .2 * blur(np.random.default_rng(5).normal(0, 1, (size, size)), 2 * k).clip(-1, 1)
            rgb = rgb * (1 - .9 * ink[..., None]) + np.array(ink_colour, np.float32) / 255 * .9 * ink[..., None]
            rough = np.where(ink > .4, .6, rough)

        hairy = grow(labels == "hair", 2 * k)
        alpha = np.where(hairy, alpha, 1)
        living = np.isin(labels, ["skin", "head"]) & (light(rgb) > .13)
        box = np.s_[y0:y0 + size, x0:x0 + size]
        colour[box] = np.concatenate([rgb, alpha[..., None]], 2)
        bumps = picture(stem, "normal", size)
        if bumps is not None:
            normal[box] = bumps
        surface[box] = np.stack([np.ones_like(rough), rough, blur(living.astype(np.float32), 2 * k)], 2)
        verts = np.unique(own)
        uv[verts] = np.stack([(x0 + uv[verts, 0] * size) / width, 1 - (y0 + (1 - uv[verts, 1]) * size) / height], 1)
    images = [Image.fromarray((np.clip(m, 0, 1) * 255 + .5).astype(np.uint8)) for m in (colour, normal, surface)]
    patient(images[0], OUT / f"{name}-colour.webp", quality=92, method=4)
    patient(images[1], OUT / f"{name}-normal.webp", quality=92, method=4)
    patient(images[2].resize((width // 2, height // 2), Image.BOX), OUT / f"{name}-surface.webp", quality=85, method=4)
    return uv


def borrow(d, model, parts, rise, tuck):
    """Refits a garment made for one body to another through the bones both share."""
    other = read(model)
    faces = np.flatnonzero(np.isin(other["label"], parts))
    verts, back = np.unique(other["F"][faces], return_inverse=True)
    where = [d["bones"].index(b) for b in other["bones"]]
    fit = d["rest"][where] @ np.linalg.inv(other["rest"])
    joints, weights = other["J"][verts], other["W"][verts]
    skin = np.einsum("vk,vkij->vij", weights, fit[joints])
    points = np.einsum("vij,vj->vi", skin[:, :3, :3], other["P"][verts]) + skin[:, :3, 3]
    normals = np.einsum("vij,vj->vi", skin[:, :3, :3], other["N"][verts])
    points -= normals * tuck * np.clip((points[:, 2:] - .84) / .06, 0, 1)
    points[:, 2] += np.maximum(points[:, 2] - .88, 0) * rise
    base = len(d["P"])
    d["F"] = np.concatenate([d["F"], back.reshape(-1, 3) + base])
    for key, value in dict(P=points, N=normals, UV=other["UV"][verts], J=np.array(where)[joints], W=weights).items():
        d[key] = np.concatenate([d[key], value])
    for key in ("label", "image"):
        d[key] = np.concatenate([d[key], other[key][faces]])


def turn(axis, degrees):
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def orthonormal(m):
    u, _, v = np.linalg.svd(m)
    return u @ v


def motion(d, clip, spec):
    """World turns of every bone away from its rest pose, and the travel of the hips."""
    source = np.load(RAW / f"clip-{clip}.npz")
    names = [str(b) for b in source["bones"]]
    pick = [names.index(b) for b in d["bones"]]
    frames, rest = unit(source["frames"])[:, pick], unit(source["rest"])[pick]
    turns = frames[..., :3, :3] @ np.swapaxes(rest[..., :3, :3], -1, -2)
    hips = d["bones"].index("Hips")
    travel = (frames[:, hips, :3, 3] - rest[hips, :3, 3]) * (d["rest"][hips][2, 3] / rest[hips][2, 3])
    if spec.get("mirror"):
        flip = np.diag([-1., 1, 1])
        other = [d["bones"].index(b.replace("Left", "~").replace("Right", "Left").replace("~", "Right")) for b in d["bones"]]
        turns, travel = flip @ turns[:, other] @ flip, travel * [-1, 1, 1]
    return turns, travel


def cut(turns, travel, wanted, tempo):
    """A shorter loop: ends where the pose is nearest to its first frame, then eases the rest of the way back."""
    if len(turns) > wanted + 40:
        gap = [np.abs(turns[i] - turns[0]).sum() + 20 * np.abs(travel[i] - travel[0]).sum() for i in range(wanted - 40, wanted + 40)]
        end = wanted - 40 + int(np.argmin(gap))
        turns, travel = turns[:end + 1].copy(), travel[:end + 1].copy()
        for k in range(24):
            share = (1 - np.cos(np.pi * (k + 1) / 24)) / 2
            i = end - 23 + k
            turns[i] = orthonormal(turns[i] * (1 - share) + turns[0] * share)
            travel[i] = travel[i] * (1 - share) + travel[0] * share
    count = round((len(turns) - 1) * tempo)
    at = np.linspace(0, len(turns) - 1, count + 1)
    a = np.minimum(at.astype(int), len(turns) - 2)
    share = (at - a)[:, None]
    return orthonormal(turns[a] * (1 - share[..., None, None]) + turns[a + 1] * share[..., None, None]), travel[a] * (1 - share) + travel[a + 1] * share


GLANCE = {"head": 24, "neck_01": 14, "spine_03": 9, "spine_02": 5}  # degrees each bone adds at the end of a look


def glance(count, mirror):
    """Slowly to one side, hold, across to the other, hold, back. -1 to 1 over the clip."""
    at, to = [0, .08, .22, .42, .58, .8, .94, 1], [0, 0, 1, .92, -1, -.9, 0, 0]
    t = np.linspace(0, 1, count)
    i = np.clip(np.searchsorted(at, t, side="right") - 1, 0, len(at) - 2)
    a, b = np.array(at)[i], np.array(at)[i + 1]
    share = (1 - np.cos(np.pi * (t - a) / (b - a))) / 2
    return (np.array(to)[i] * (1 - share) + np.array(to)[i + 1] * share) * (-1 if mirror else 1)


def perform(d, turns, travel, spec, act=None):
    count = len(turns)
    names = d["bones"]
    rest = d["rest"]
    extra = np.tile(np.eye(3), (len(names), 1, 1))
    for bone, (pitch, side) in spec.get("posture", {}).items():
        axis = "y" if bone.startswith("upperarm") else "z"
        extra[[BONES[b] for b in names].index(bone)] = turn("x", pitch) @ turn(axis, side)
    world = np.zeros((count, len(names), 4, 4))
    world[..., 3, 3] = 1
    carried = np.zeros((count, len(names), 3, 3))
    for b, up in enumerate(d["parents"]):
        own = np.tile(extra[b], (count, 1, 1))
        if act == LOOK and BONES[names[b]] in GLANCE:
            own = np.array([turn("z", GLANCE[BONES[names[b]]] * a) for a in glance(count, spec.get("mirror"))]) @ own
        if act == NOD and BONES[names[b]] in ("neck_01", "head", "spine_03"):
            beats = max(1, round(count / FPS * 1.6))
            swing = np.sin(np.linspace(0, 2 * np.pi * beats, count)) * (1.2 if BONES[names[b]] == "spine_03" else 4.5)
            own = np.array([turn("x", s) for s in swing]) @ own
        carried[:, b] = own if up < 0 else carried[:, up] @ own
        world[:, b, :3, :3] = carried[:, b] @ turns[:, b] @ rest[b, :3, :3]
        if up < 0:
            world[:, b, :3, 3] = rest[b, :3, 3] + travel
        else:
            offset = np.linalg.inv(rest[up]) @ rest[b][:, 3]
            world[:, b, :3, 3] = np.einsum("fij,j->fi", world[:, up], offset)[:, :3]
    return world


def soles(d, world):
    names = d["bones"]
    feet = [names.index(s + b) for s in ("Left", "Right") for b in ("Foot", "ToeBase")]
    used = np.unique(d["F"])
    low = used[(d["P"][used, 2] < .06) & np.isin(d["J"][used, 0], feet)]
    skin = world @ np.linalg.inv(d["rest"])
    points = np.concatenate([d["P"][low], np.ones((len(low), 1))], 1)
    moved = sum(d["W"][low, k][None, :, None] * np.einsum("fvij,vj->fvi", skin[:, d["J"][low, k]], points)[..., :3] for k in range(4))
    return moved, np.isin(d["J"][low, 0], feet[:2])


def animate(d, spec):
    clips = {}
    habit = spec["habit"]
    plan = {"idle": (IDLE, 150), "walk": (WALK, 10 ** 6), "habit": (IDLE if habit in (LOOK, NOD) else habit, 200)}
    speed = 0
    for name, (clip, wanted) in plan.items():
        turns, travel = motion(d, clip, spec)
        if name != "walk":
            turns, travel = cut(turns, travel, wanted, spec.get("tempo", 1))
        world = perform(d, turns, travel, spec, act=habit if name == "habit" else None)
        points, left = soles(d, world)
        world[:, :, 2, 3] -= np.median(points[..., 2].min(1))
        if name == "walk":
            steps = []
            for foot in (left, ~left):
                for i in range(len(points) - 1):
                    if points[i, foot, 2].min() - points[..., 2].min() < .02:
                        down = np.flatnonzero(foot)[points[i, foot, 2] < points[i, foot, 2].min() + .01]
                        steps.append((points[i + 1, down, 1] - points[i, down, 1]).mean() * FPS)
            speed = float(np.median(steps))
        world[-1] = world[0]
        clips[name] = world
    return clips, speed


AXES = np.array([[1., 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])


def values(matrices):
    return np.round(np.swapaxes(AXES @ matrices @ AXES, -1, -2).reshape(*matrices.shape[:-2], 16), 4)


def export(name, d, uv, clips, speed, titles=("solid", "strands")):
    """Part titles are labels, except that "solid" takes whatever no other title names. d["morphs"]: title -> expression -> move of every vertex."""
    parents = d["parents"]
    local = lambda m: np.stack([m[..., b, :, :] if up < 0 else np.linalg.inv(m[..., up, :, :]) @ m[..., b, :, :] for b, up in enumerate(parents)], -3)
    rest = np.round(np.swapaxes(AXES @ local(d["rest"]) @ AXES, -1, -2).reshape(-1, 16), 6)
    bones = [dict(name=BONES[b], index=i, parentBoneIndex=int(parents[i]), matrix=rest[i].tolist()) for i, b in enumerate(d["bones"])]
    ranges, keys, base = [], [[] for _ in bones], 0
    for clip, world in clips.items():
        all_values = values(local(world))
        for b in range(len(bones)):
            v = all_values[:, b]
            same = (v[1:] == v[:-1]).all(1)
            for i in range(len(v)):
                if i in (0, len(v) - 1) or not (same[i - 1] and same[i]):
                    keys[b].append(dict(frame=base + i, values=v[i].tolist()))
        ranges.append({"name": clip, "from": base, "to": base + len(world) - 1})
        base += len(world) + 1
    for bone, own in zip(bones, keys):
        bone["animation"] = dict(name=bone["name"], property="_matrix", framePerSecond=FPS, dataType=3, loopBehavior=1, keys=own)
    binary, meshes = bytearray(), []
    def pack(array, dtype):
        binary.extend(b"\0" * (-len(binary) % 4))
        offset = len(binary)
        binary.extend(np.asarray(array, dtype=dtype).tobytes())
        return [offset, int(np.size(array))]
    named = ["hair" if t == "strands" else t for t in titles if t != "solid"]
    for title in titles:
        faces = d["F"][~np.isin(d["label"], named) if title == "solid" else d["label"] == ("hair" if title == "strands" else title)]
        if not len(faces):
            continue
        verts, back = np.unique(faces, return_inverse=True)
        meshes.append(dict(
            name=title, id=title, position=[0, 0, 0], rotation=[0, 0, 0], scaling=[1, 1, 1], isVisible=True, isEnabled=True,
            positions=pack(d["P"][verts][:, [0, 2, 1]], "<f4"), normals=pack(d["N"][verts][:, [0, 2, 1]], "<f4"), uvs=pack(uv[verts], "<f4"),
            indices=pack(back, "<u4"), skeletonId=0, numBoneInfluencers=4, matricesIndices=pack(d["J"][verts], "u1"),
            matricesIndicesExpanded=True, matricesWeights=pack(d["W"][verts], "<f4"),
            morphs={key: pack(np.round(move[verts][:, [0, 2, 1]] * 1e5), "<i2") for key, move in d.get("morphs", {}).get(title, {}).items()}))
    (OUT / f"{name}.bin").write_bytes(binary)
    (OUT / f"{name}.babylon").write_text(json.dumps(dict(meshes=meshes, skeletons=[dict(
        name=name, id=0, bones=bones, ranges=ranges, metadata=dict(walkSpeed=round(speed, 4)))]), separators=(",", ":")), encoding="utf-8")


def build(name):
    spec = PEOPLE[name]
    d = read(spec["model"])
    for garment in spec.get("borrow", []):
        borrow(d, *garment)
    keep = ~np.isin(d["label"], spec.get("drop", []))
    for key in ("F", "label", "image"):
        d[key] = d[key][keep]
    uv = paint(name, spec, d)
    clips, speed = animate(d, spec)
    export(name, d, uv, clips, speed)
    counts = {l: int((d["label"] == l).sum()) for l in sorted(set(d["label"]))}
    size = sum((OUT / f"{name}{e}").stat().st_size for e in (".bin", ".babylon", "-colour.webp", "-normal.webp", "-surface.webp"))
    print(f"{name}: {len(d['F'])} triangles, walk {speed:.2f} m/s, frames {[len(c) for c in clips.values()]}, {size / 1e6:.1f} MB, {counts}", flush=True)


if __name__ == "__main__":
    for person in sys.argv[1:] or PEOPLE:
        build(person)
