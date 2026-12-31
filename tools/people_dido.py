"""Build the staged Kabir using Dido geometry and the game's packed Babylon layout."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from player_moves import MOVES, Source, UAL, between, clean, retarget

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "qa/kabir-dido"
LIBRARY = Path("C:/dev/karm-assets/people")
EMBEDDED = LIBRARY / "amber/embedded"
SURFACES = LIBRARY / "amber/textures/Amber/Amber/CC_Base_Body"
ATLAS = 4096
# Pillow coordinates, from the top left.
TILES = {
    "legacy": (0, 0, 2048),
    "Std_Skin_Head": (2048, 0, 2048),
    "Std_Skin_Arm": (0, 2048, 1024),
    "Std_Skin_Body": (1024, 2048, 1024),
    "Std_Eye_L": (2048, 2048, 512),
    "Std_Eye_R": (2560, 2048, 512),
    "Std_Eyelash": (3072, 2048, 512),
    "Std_Nails": (3584, 2048, 512),
    "Std_Upper_Teeth": (2048, 2560, 512),
    "Std_Lower_Teeth": (2560, 2560, 512),
    "Std_Tongue": (3072, 2560, 512),
    "Std_Skin_Leg": (0, 3072, 1024),
    "dido-hair": (1024, 3072, 1024),
    "dido-scalp": (2048, 3072, 1024),
    "dido-brow": (3072, 3072, 512),
    "dido-moustache": (3584, 3072, 512),
    "glass": (3584, 3584, 512),
}
CARD_PARTS = {"Hair_0_": "dido-hair", "Female_Angled": "dido-brow",
              "Mustache_Horseshoe": "dido-moustache", "Sideburns_Narrow": "dido-hair"}
PADDING = 8
AXES = np.eye(4)[[0, 2, 1, 3]]


def read_map(folder, name, size, mode, default):
    path = next(iter(sorted(folder.glob(name + ".*"))), None)
    if path is None:
        return Image.new(mode, (size, size), default)
    with Image.open(path) as im:
        return im.convert(mode).resize((size, size), Image.Resampling.LANCZOS)


def smooth(a, b, value):
    t = np.clip((value - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def head_grade(image):
    size = image.width
    rgb = np.asarray(image, dtype=np.float32) / 255
    y, x = np.ogrid[:size, :size]
    u, v = x / size, y / size

    def oval(cx, cy, rx, ry):
        return np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)

    eye = np.minimum(oval(.414, .363, .064, .045), oval(.586, .363, .064, .045))
    brow = np.minimum(oval(.414, .322, .064, .036), oval(.586, .322, .064, .036))
    cheeks = np.minimum(oval(.376, .434, .091, .086), oval(.624, .434, .091, .086))
    lip = oval(.500, .513, .074, .039)
    nose = oval(.500, .413, .082, .086)
    cleaned = np.asarray([.645, .491, .375])
    cleaned = cleaned - oval(.500, .381, .42, .47)[..., None] * [.023, .02, .013]
    painted = np.minimum(np.minimum.reduce((eye, brow, cheeks, lip, nose)), 1)
    mask = (1 - smooth(.50, 1, painted))[..., None]
    blurred = np.asarray(image.filter(ImageFilter.GaussianBlur(size * .008)), dtype=np.float32) / 255
    # Let the geometry and classroom light define the nose and cheeks.
    detail = np.clip(rgb - blurred, -.026, .026) * .45
    rgb = (1 - mask) * rgb + mask * (cleaned + detail)
    graded = np.clip(rgb * [.83, .76, .71] + [-.012, .005, .012], 0, 1)
    graded += (1 - smooth(.38, .89, lip))[..., None] * [.012, -.012, -.010]
    crease = np.exp(-((v - .514 - .011 * (1 - ((u - .5) / .061) ** 2)) / .004) ** 2)
    graded -= crease[..., None] * (1 - smooth(.045, .063, np.abs(u - .5)))[..., None] * .022
    rng = np.random.default_rng(252)
    grain = rng.normal(0, .010, (size, size)).astype(np.float32)
    variation = Image.fromarray(rng.integers(80, 177, (64, 64), dtype=np.uint8))
    variation = np.asarray(variation.resize(image.size, Image.Resampling.BICUBIC), dtype=np.float32)
    graded += (grain + (variation - 128) * .00026)[..., None]
    jaw = np.exp(-((v - .568 + .065 * ((u - .5) / .23) ** 2) / .031) ** 2)
    jaw *= 1 - smooth(.15, .24, np.abs(u - .5))
    moustache = (1 - smooth(.24, 1, oval(.5, .477, .071, .024)))
    shadow = (.034 * jaw + .023 * moustache)[..., None]
    ink = Image.new("L", image.size)
    pen = ImageDraw.Draw(ink)
    for count, density in ((7100, jaw), (2250, moustache)):
        for px, py in rng.integers([int(size * .26), int(size * .446)],
                                   [int(size * .74), int(size * .618)], (count, 2)):
            if density[py, px] > rng.random() and lip[py, px] > .84:
                pen.line((px, py, px + rng.uniform(-1.6, 1.6), py + rng.uniform(.6, 2.8)),
                         fill=int(rng.uniform(42, 129)), width=int(rng.integers(1, 3)))
    opacity = np.asarray(ink.filter(ImageFilter.GaussianBlur(.55)), dtype=np.float32)[..., None] / 255
    graded = (1 - opacity) * (graded - shadow) + opacity * [.105, .079, .065]
    roughness = Image.fromarray(np.uint8(np.clip(jaw * 21 + moustache * 15 + opacity[..., 0] * 65, 0, 255)))
    return Image.fromarray(np.uint8(np.clip(graded * 255, 0, 255))), roughness


def atlas_uv(uv, tile):
    x, y, width = TILES[tile]
    padding = 0 if tile == "legacy" else PADDING
    u, v = uv
    return ((x + padding + u * (width - 2 * padding)) / ATLAS,
            1 - (y + padding + (1 - v) * (width - 2 * padding)) / ATLAS)


def padded_paste(atlas, pixels, tile):
    x, y, width = TILES[tile]
    if tile != "legacy":
        arr = np.array(pixels)
        pads = [(PADDING, PADDING), (PADDING, PADDING)] + [(0, 0)] * (arr.ndim - 2)
        pixels = Image.fromarray(np.pad(arr, pads, mode="edge"))
    assert pixels.size == (width, width)
    atlas.paste(pixels, (x, y))


def groom_map(name, size, scalp_part):
    rng = np.random.default_rng(403)
    if name == "dido-scalp":
        base = Image.new("L", (size, size))
        pen = ImageDraw.Draw(base)
        uv = np.asarray(scalp_part["uv"])
        for corners in scalp_faces(scalp_part):
            pen.polygon([((size - 1) * u, (size - 1) * (1 - v)) for u, v in uv[corners]], fill=255)
        alpha = base.filter(ImageFilter.MinFilter(13)).filter(ImageFilter.GaussianBlur(5))
        y, x = np.mgrid[:size, :size]
        shine = (np.sin(x * .57 + y * .19 + 2 * np.sin(y * .021)) +
                 np.sin(.22 * x - .079 * y)) * 1.4 + rng.normal(0, 1, (size, size))
        color = [23, 17, 14]
    else:
        # X follows the strand from root to tip; Y spans the width of each original card.
        working_size = 2 * size
        opacity = Image.new("L", (working_size, working_size))
        gloss = Image.new("L", opacity.size, 31)
        draw = ImageDraw.Draw(opacity)
        highlights = ImageDraw.Draw(gloss)
        count, length, spread, color = {
            "dido-hair": (148, (.59, 1.04), (.10, .90), [29, 21, 16]),
            "dido-brow": (103, (.72, 1.12), (.10, .90), [29, 22, 17]),
            "dido-moustache": (42, (.23, .62), (.15, .85), [38, 29, 22]),
        }[name]
        for _ in range(count):
            start = rng.uniform(-.10, .075)
            tip = rng.uniform(*length)
            centre = rng.uniform(*spread)
            arc = rng.uniform(-.073, .073)
            width = rng.uniform(.003, .012) * working_size
            darkness = rng.integers(161, 256)
            shade = int(rng.integers(10, 59))
            t = np.linspace(0, 1, 13)
            bend = (1 - (1 - t) ** 2) * arc
            points = np.column_stack((start + t * (tip - start), .5 + (centre - .5) * (1 - .24 * t) + bend))
            for j, (a, b) in enumerate(zip(points, points[1:])):
                segment = tuple((np.r_[a, b] * working_size).astype(int))
                thickness = max(1, round(width * (1 - .89 * t[j] ** 1.7)))
                draw.line(segment, fill=int(darkness * (1 - .52 * t[j] ** 5)), width=thickness)
                highlights.line(segment, fill=shade, width=thickness)
        alpha = opacity.resize((size, size), Image.Resampling.LANCZOS)
        shine = (np.asarray(gloss.resize(alpha.size, Image.Resampling.LANCZOS), dtype=np.float32) - 31) * .45
    rgb = Image.fromarray(np.uint8(np.clip(np.asarray(color) + shine[..., None], 0, 255))).convert("RGBA")
    rgb.putalpha(alpha)
    return rgb


def build_atlas(before, out, raw):
    colour = Image.new("RGBA", (ATLAS, ATLAS), (0, 0, 0, 0))
    normal = Image.new("RGB", (ATLAS, ATLAS), (128, 128, 255))
    surface = Image.new("RGB", (ATLAS, ATLAS), (255, 148, 0))
    for suffix, dst in (("colour", colour), ("normal", normal), ("surface", surface)):
        with Image.open(before / f"kabir-{suffix}.webp") as image:
            padded_paste(dst, image.convert(dst.mode).resize((2048, 2048)), "legacy")
    for name, (_, _, width) in TILES.items():
        if name == "legacy":
            continue
        size = width - 2 * PADDING
        if name == "glass":
            padded_paste(colour, Image.new("RGBA", (size, size), (94, 101, 107, 255)), name)
            padded_paste(surface, Image.new("RGB", (size, size), (255, 32, 0)), name)
            continue
        if name.startswith("dido-"):
            padded_paste(colour, groom_map(name, size, raw["parts"]["Hair_0_"]), name)
            rough = {"dido-hair": 218, "dido-scalp": 246, "dido-brow": 217, "dido-moustache": 213}[name]
            padded_paste(surface, Image.new("RGB", (size, size), (244, rough, 0)), name)
            continue
        default = (73, 35, 33) if name == "Std_Tongue" else (145, 118, 97)
        rgb = read_map(EMBEDDED, name + "_Diffuse", size, "RGB", default)
        rgb = rgb.convert("RGBA")
        if name.startswith("Std_Skin") or name == "Std_Nails":
            if name == "Std_Skin_Head":
                graded, stubble = head_grade(rgb.convert("RGB"))
            else:
                graded = Image.fromarray(np.uint8(np.clip(np.asarray(rgb)[:, :, :3] *
                                                          [.84, .74, .67] + [-3, 1, 3], 0, 255)))
            if name == "Std_Nails":
                # Keep nail edges, while reducing the pale baked-in polish.
                nail = np.asarray(graded, dtype=np.float32)
                graded = Image.fromarray(np.uint8(nail * [.84, .81, .80] + [4, 6, 7]))
            rgb = graded.convert("RGBA")
        if name.startswith("Std_Eye_") and name != "Std_Eyelash":
            # Grade the iris to dark brown and retain subdued scleral detail.
            e = np.asarray(rgb).copy()
            yy, xx = np.ogrid[:size, :size]
            iris = 1 - smooth(.105, .133, np.hypot(xx / size - .5, yy / size - .5))
            e[:, :, :3] = np.uint8(e[:, :, :3] *
                                    (np.array([.70, .71, .72]) - iris[..., None] * [.07, .13, .15]))
            rgb = Image.fromarray(e)
        if name == "Std_Eyelash":
            rgb = Image.new("RGBA", (size, size), (25, 17, 13))
            alpha = read_map(EMBEDDED, name + "_Opacity", size, "L", 0)
            rgb.putalpha(alpha)
        nrm = read_map(EMBEDDED, name + "_Normal", size, "RGB", (128, 128, 255))
        if name.startswith("Std_Skin"):
            # CC complexion maps carry stronger sculpted makeup than this character needs.
            flat = Image.new("RGB", nrm.size, (128, 128, 255))
            nrm = Image.blend(flat, nrm, .44 if name.endswith("Head") else .69)
            micro = read_map(SURFACES / name, name + "_MicroNMask", size, "L", 100)
            amount = np.asarray(micro, dtype=np.float32) / 255
            noise = np.random.default_rng(269).normal(0, .82, (size, size))
            dv, du = np.gradient(noise)
            channels = np.array(nrm, dtype=np.float32)
            grain = 10.0 if name == "Std_Skin_Head" else 3.5
            channels[:, :, 0] += du * amount * grain
            channels[:, :, 1] += dv * amount * grain
            nrm = Image.fromarray(np.uint8(np.clip(channels, 0, 255)))
        rough = read_map(SURFACES / name, name + "_roughness", size, "L", 120)
        ao = read_map(SURFACES / name, name + "_ao", size, "L", 255)
        sss = read_map(SURFACES / name, name + "_SSSMap", size, "L", 143)
        skin = name.startswith("Std_Skin")
        mask = sss.point(lambda value: 85 + value * .63) if skin else Image.new("L", rgb.size)
        if name.startswith("Std_Eye_") and name != "Std_Eyelash":
            rough = Image.new("L", rgb.size, 37)
        elif name == "Std_Skin_Head":
            rough = Image.fromarray(np.uint8(np.clip(np.asarray(rough, dtype=np.int16) * .52 +
                                                     92 + np.asarray(stubble), 0, 255)))
        elif name in ("Std_Skin_Arm", "Std_Nails"):
            rough = rough.point(lambda value: max(157, value))
        padded_paste(colour, rgb, name)
        padded_paste(normal, nrm, name)
        padded_paste(surface, Image.merge("RGB", (ao.point(lambda value: 100 + value * .61), rough, mask)), name)
    for suffix, image, quality in (("colour", colour, 91), ("normal", normal, 85), ("surface", surface, 88)):
        image.save(out / f"kabir-{suffix}.webp", quality=quality, method=6, exact=True)
def local_name(name):
    """Keep auxiliary CC joints and expose the names the game animation library uses."""
    stem = name.removeprefix("CC_Base_")
    central = {
        "BoneRoot": "Root", "Hip": "pelvis", "Waist": "spine_01", "Spine01": "spine_02",
        "Spine02": "spine_03", "NeckTwist01": "neck_01", "Head": "head",
        "L_Eye": "eye_l", "R_Eye": "eye_r",
    }
    if stem in central:
        return central[stem]
    if stem[:2] not in ("L_", "R_"):
        return stem
    side, part = stem.lower().split("_", 1)
    limb = {
        "clavicle": "clavicle", "upperarm": "upperarm", "forearm": "lowerarm",
        "hand": "hand", "thigh": "thigh", "calf": "calf", "foot": "foot", "toebase": "ball",
        "thightwist01": "thigh_twist_01", "thightwist02": "thigh_twist_02",
        "calftwist01": "calf_twist_01", "calftwist02": "calf_twist_02",
        "upperarmtwist01": "upperarm_twist_01", "upperarmtwist02": "upperarm_twist_02",
        "forearmtwist01": "lowerarm_twist_01", "forearmtwist02": "lowerarm_twist_02",
    }
    if part.startswith("mid") and not part.startswith("middle"):
        part = "middle" + part[3:]
    for finger in ("thumb", "index", "middle", "ring", "pinky"):
        if part[len(finger):] in ("1", "2", "3") and part.startswith(finger):
            return f"{finger}_0{part[-1]}_{side}"
    return f"{limb.get(part, part)}_{side}"


def matrix(values):
    return np.asarray(values).reshape(4, 4).T


def values(m):
    return np.round(m.T.ravel(), 6).tolist()


def bind_index(bones):
    return {b["name"]: i for i, b in enumerate(bones)}


def pose_world(bones, locals_):
    world = {}
    for bone, local in zip(bones, locals_):
        name, parent = bone["name"], bone["parentBoneIndex"]
        world[name] = world[bones[parent]["name"]] @ local if parent >= 0 else local.copy()
    return world


def skeleton(source, offset, scale):
    bones, world, indices = [], {}, {}
    for entry in source:
        raw = entry["name"]
        name = local_name(raw)
        assert name not in world, name
        m = AXES @ np.asarray(entry["rest"]) @ AXES
        m[:3, :3] = clean(m)
        m[:3, 3] = m[:3, 3] * scale + offset
        parent = local_name(entry["parent"]) if entry["parent"] else None
        local = np.linalg.solve(world[parent], m) if parent else m
        bones.append(dict(name=name, index=len(bones), parentBoneIndex=indices.get(parent, -1),
                          matrix=values(local)))
        indices[name], world[name] = len(bones) - 1, m
    return bones, world


def track_frame(track, frame):
    at = np.searchsorted([key["frame"] for key in track], frame)
    if at == 0 or track[at]["frame"] == frame:
        return matrix(track[at]["values"])
    a, b = track[at - 1:at + 1]
    t = (frame - a["frame"]) / (b["frame"] - a["frame"])
    local = matrix(a["values"]) * (1 - t) + matrix(b["values"]) * t
    local[:3, :3] = clean(local)
    return local


def old_pose_tracks(bones, old_skeleton, bind, old_bind):
    old_bones = old_skeleton["bones"]
    old_locals = {b["name"]: matrix(b["matrix"]) for b in old_bones}
    new_locals = {b["name"]: matrix(b["matrix"]) for b in bones}
    parent = {b["name"]: bones[b["parentBoneIndex"]]["name"] if b["parentBoneIndex"] >= 0 else None for b in bones}
    clips = {r["name"]: r for r in old_skeleton["ranges"]}
    sets = {}
    # Preserve the original story habit with its turns and head movements.
    for clip in ("habit",):
        r = clips[clip]
        frames = []
        for f in range(r["from"], r["to"] + 1):
            local = {b["name"]: track_frame(b["animation"]["keys"], f) for b in old_bones}
            old_pose = pose_world(old_bones, local.values())
            frame, world = {}, {}
            for n, local_rest in new_locals.items():
                p = parent[n]
                m = world[p] @ local_rest if p else local_rest.copy()
                if n in old_locals and n != "Root" and not n.startswith(("index_", "middle_", "ring_", "pinky_", "thumb_")):
                    m[:3, :3] = old_pose[n][:3, :3] @ old_bind[n][:3, :3].T @ bind[n][:3, :3]
                    # The old model's bind arms differ; keep the Dido idle relaxation for habit.
                    if n.startswith(("clavicle", "upperarm", "lowerarm", "hand")):
                        m = world[p] @ local_rest
                    if n == "pelvis":
                        m[:3, 3] += old_pose[n][:3, 3] - old_bind[n][:3, 3]
                world[n] = m
                frame[n] = np.linalg.solve(world[p], m) if p else m
            frames.append(frame)
        sets[clip] = frames
    return sets


def build_clips(bones, legacy_skeleton, bind, old_bind):
    for b in bones:
        b["animation"] = dict(name=b["name"], property="_matrix", framePerSecond=30,
                              dataType=3, loopBehavior=1, keys=[dict(frame=0, values=b["matrix"])])
    aliases = {name: MOVES[name] for name in ("stand", "stroll")}
    moves = {name: (speed, frames) for name, speed, frames in retarget(bones, Source(UAL), aliases)}
    ranges = []
    current = 0

    def append(name, frames):
        nonlocal current
        end = current + len(frames) - 1
        ranges.append(dict(name=name, **{"from": current, "to": end}))
        for bone in bones:
            keys = [values(f[bone["name"]]) for f in frames]
            bone["animation"]["keys"].extend(
                dict(frame=current + i, values=k) for i, k in enumerate(keys)
                if i == 0 or i + 1 == len(keys) or k != keys[i - 1] or k != keys[i + 1]
            )
        current = end + 2

    for bone in bones:
        bone["animation"]["keys"].clear()
    append("idle", moves["stand"][1])
    append("walk", moves["stroll"][1])
    habit = old_pose_tracks(bones, legacy_skeleton, bind, old_bind)["habit"]
    upper = ("clavicle", "upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")
    for i, pose in enumerate(habit):
        idle = moves["stand"][1][i % (len(moves["stand"][1]) - 1)]
        for name in pose:
            if name.startswith(upper):
                pose[name] = idle[name]
    append("habit", habit)
    for bone in bones:
        bone["animation"]["to"] = ranges[-1]["to"]
    return ranges, {"walkSpeed": round(moves["stroll"][0], 4),
                    "moves": {name: round(speed, 4) for name, (speed, frames) in moves.items() if speed}}


def normalise_rows(array):
    return array / np.maximum(1e-10, np.linalg.norm(array, axis=-1, keepdims=True))


def load_legacy(before):
    doc = json.loads((before / "kabir.babylon").read_text(encoding="utf-8"))
    binary = (before / "kabir.bin").read_bytes()
    meshes = {}
    fields = {
        "positions": ("<f4", 3), "normals": ("<f4", 3), "uvs": ("<f4", 2),
        "indices": ("<u4", 3), "matricesIndices": ("u1", 4), "matricesWeights": ("<f4", 4),
    }
    for entry in doc["meshes"]:
        name = entry["name"]
        meshes[name] = {k: np.frombuffer(binary, dtype, entry[k][1], entry[k][0]).reshape(-1, count).copy()
                        for k, (dtype, count) in fields.items()}
        meshes[name]["metadata"] = entry.get("metadata")
    return meshes, doc["skeletons"][0]


def pack_mesh(binary, name, mesh):
    fields = {
        "positions": "<f4", "normals": "<f4", "uvs": "<f4", "indices": "<u4",
        "matricesIndices": "u1", "matricesWeights": "<f4",
    }
    entry = dict(name=name, id=name, position=[0, 0, 0], rotation=[0, 0, 0], scaling=[1, 1, 1],
                 isVisible=True, isEnabled=True, skeletonId=0, numBoneInfluencers=4,
                 matricesIndicesExpanded=True, morphs={})

    def pack(data, dtype):
        binary.extend(bytes(-len(binary) % 4))
        at = len(binary)
        array = np.asarray(data, dtype=dtype)
        binary.extend(array.tobytes())
        return [at, array.size]

    for k, dtype in fields.items():
        entry[k] = pack(mesh[k], dtype)
    for key, delta in mesh.get("morphs", {}).items():
        if np.abs(delta).max() > .00001:
            entry["morphs"][key] = pack(np.rint(delta * 100000), "<i2")
    if mesh.get("metadata"):
        entry["metadata"] = mesh["metadata"]
    return entry


def join(meshes):
    offset, fields, indices = 0, {}, []
    for mesh in meshes:
        for k in ("positions", "normals", "uvs", "matricesIndices", "matricesWeights"):
            fields.setdefault(k, []).append(mesh[k])
        indices.append(mesh["indices"] + offset)
        offset += len(mesh["positions"])
    return {**{k: np.concatenate(items) for k, items in fields.items()}, "indices": np.concatenate(indices)}
def subset(mesh, triangles):
    indices, remap = np.unique(triangles, return_inverse=True)
    return {**{k: mesh[k][indices] for k in ("positions", "normals", "uvs", "matricesIndices", "matricesWeights")},
            "indices": remap.reshape(-1, 3), "metadata": mesh.get("metadata")}


def old_outfit(mesh):
    # These components are identified by the skin and eyeball components in the backed-up mesh.
    # The exporter duplicates vertex positions at atlas seams, so weld for component traversal only.
    _, vertices = np.unique(mesh["positions"], return_inverse=True, axis=0)
    parent = list(range(len(mesh["positions"])))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    for face in vertices[mesh["indices"]]:
        a, b, c = map(root, face)
        smallest = min(a, b, c)
        parent[a] = parent[b] = parent[c] = smallest
    faces = mesh["indices"]
    parts = {}
    for i, anchor in enumerate(vertices[faces[:, 0]]):
        parts.setdefault(root(anchor), []).append(i)
    skin = root(vertices[faces[0, 0]])
    keep = []
    for component, items in parts.items():
        bounds = mesh["positions"][faces[items]]
        # Keep the neckline and tiny seams in addition to the four principal garments.
        if component != skin and bounds[:, :, 1].min() < 1.65:
            keep.extend(items)
    faces = faces[sorted(keep)]
    a, b, c = mesh["positions"][faces].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    return subset(mesh, faces[area > 1e-10])


def fit_outfit(mesh, old_bones, bones, old_bind, bind):
    ids = bind_index(bones)
    pairs = {
        "clavicle": "upperarm", "upperarm": "lowerarm", "lowerarm": "hand",
        "thigh": "calf", "calf": "foot", "foot": "ball",
    }
    named = [b["name"] for b in old_bones]
    transforms, turns = [], []
    points, normals = mesh["positions"], mesh["normals"]
    for name in named:
        stem, side = name.rsplit("_", 1) if name.endswith(("_l", "_r")) else (name, "")
        turn, stretch = np.eye(3), np.eye(3)
        if stem in pairs:
            child = pairs[stem] + "_" + side
            a = old_bind[child][:3, 3] - old_bind[name][:3, 3]
            b = bind[child][:3, 3] - bind[name][:3, 3]
            turn = between(a, b)
            unit = a / np.linalg.norm(a)
            stretch += (np.clip(np.linalg.norm(b) / np.linalg.norm(a), .78, 1.24) - 1) * np.outer(unit, unit)
        linear = turn @ stretch
        shift = bind[name][:3, 3] - linear @ old_bind[name][:3, 3]
        transforms.append(np.column_stack((linear, shift)))
        turns.append(turn)
    j, w = mesh["matricesIndices"], mesh["matricesWeights"]
    fitted = np.einsum("nj,njxy,ny->nx", w, np.asarray(transforms)[j],
                       np.column_stack((points, np.ones(len(points)))))
    collar = smooth(1.43, 1.55, points[:, 1]) * (1 - smooth(.085, .175, np.abs(points[:, 0])))
    neck = bind["neck_01"][:3, 3] + (points - old_bind["neck_01"][:3, 3]) * [.84, .92, .82]
    mesh["positions"] = fitted + collar[:, None] * (neck - fitted)
    mesh["normals"] = normalise_rows(np.einsum("nj,njxy,ny->nx", w, np.asarray(turns)[j], normals))
    mesh["matricesIndices"] = np.array([ids[n] for n in named])[j]
    mesh["uvs"] = np.asarray([atlas_uv(uv, "legacy") for uv in mesh["uvs"]])
    return mesh


def fit_earphones(mesh, ids, old_bind, bind, center, scale_xyz):
    old_center = np.array([0., 1.738, -.142])
    positions = mesh["positions"].copy()
    fade = smooth(1.20, 1.66, positions[:, 1])[:, None]
    torso = positions + bind["spine_03"][:3, 3] - old_bind["spine_03"][:3, 3]
    mesh["positions"] = (1 - fade) * torso + fade * ((positions - old_center) * scale_xyz + center)
    mesh["matricesIndices"] = np.vectorize(ids.__getitem__)(mesh["matricesIndices"])
    mesh["normals"] = normalise_rows(mesh["normals"] / scale_xyz)
    mesh["uvs"] = np.asarray([atlas_uv(uv, "legacy") for uv in mesh["uvs"]])
    return mesh


def surface_depth(triangles, p, axes=(0, 1, 2)):
    """Intersect the triangulated bind surface at a point in the chosen plane."""
    a, b, c = triangles[..., axes].transpose(1, 0, 2)
    ba, ca = b - a, c - a
    x, y = (np.asarray(p) - a[:, :2]).T
    det = ba[:, 0] * ca[:, 1] - ca[:, 0] * ba[:, 1]
    valid = np.abs(det) > 1e-12
    safe = np.where(valid, det, 1.)
    u = (x * ca[:, 1] - y * ca[:, 0]) / safe
    v = (ba[:, 0] * y - ba[:, 1] * x) / safe
    hit = valid & (u >= -1e-5) & (v >= -1e-5) & (u + v <= 1.00001)
    return a[hit, 2] + u[hit] * ba[hit, 2] + v[hit] * ca[hit, 2]


def rim_openings(mesh):
    points, inverse = np.unique(mesh["positions"], return_inverse=True, axis=0)
    faces = inverse[mesh["indices"]]
    front = np.isclose(points[:, 2], points[:, 2].min())
    edges = {}
    for face in faces[front[faces].all(axis=1)]:
        for a, b in zip(face, np.roll(face, 1)):
            key = tuple(sorted((a, b)))
            edges[key] = edges.get(key, 0) + 1
    neighbours = {}
    for (a, b), count in edges.items():
        if count == 1:
            neighbours.setdefault(a, set()).add(b)
            neighbours.setdefault(b, set()).add(a)
    holes = []
    while neighbours:
        pending = [next(iter(neighbours))]
        edge = []
        while pending:
            vertex = pending.pop()
            if vertex in neighbours:
                edge.append(vertex)
                pending.extend(neighbours.pop(vertex))
        ring = points[edge]
        if np.sign(ring[:, 0].min()) == np.sign(ring[:, 0].max()):
            middle = ring[:, :2].mean(axis=0)
            angle = np.arctan2(ring[:, 1] - middle[1], ring[:, 0] - middle[0])
            holes.append(ring[np.argsort(angle)])
    assert len(holes) == 2
    return sorted(holes, key=lambda ring: ring[:, 0].mean())


def fit_glasses(mesh, face, eyes, head):
    triangles = face["positions"][face["indices"]]
    eye_y = (eyes[:, 1].min() + eyes[:, 1].max()) / 2
    eye_z = [eyes[eyes[:, 0] * side > 0, 2].min() for side in (-1, 1)]
    temple = surface_depth(triangles, [eye_y, -.034], (1, 2, 0))
    temples = [temple.min(), temple.max()]
    mid_x = np.mean(temples)
    width = np.ptp(temples)
    old_width = 2 * .07125
    old_eye_y = 1.73105
    old_hinge_y = 1.74316
    lens_z = np.mean(eye_z) - .014
    bind_ear_z = .025
    bind_ear_y = eye_y - .013
    ear = surface_depth(triangles, [bind_ear_y, bind_ear_z], (1, 2, 0))
    ear_x = [ear.min(), ear.max()]

    def front_fit(points):
        x, y, z = points.T
        outer = smooth(.036, .07125, np.abs(x))
        x_fit = mid_x + x * width / old_width
        y_fit = eye_y + (y - old_eye_y) * .94 - .94 * (old_hinge_y - old_eye_y) * outer
        z_fit = lens_z + z + .1696 + .0016 * outer
        bridge = 1 - smooth(.003, .014, np.abs(x))
        # A shallow bow puts the inner back surface against the nasal bridge.
        z_fit = z_fit + bridge * bridge_shift
        return np.column_stack((x_fit, y_fit, z_fit))

    original = mesh["positions"].astype(float)
    bridge_y = eye_y + (1.7401 - old_eye_y) * .94
    nose = surface_depth(triangles, [mid_x, bridge_y]).min()
    bridge_shift = nose - (lens_z + .1696 - .16668)
    positions = front_fit(original)
    arm = original[:, 2] > -.16299
    arm_source = original[arm]
    t = (arm_source[:, 2] + .16298) / (.16298 - .02125)
    z_arm = (lens_z + .00822) + t * (bind_ear_z - (lens_z + .00822))
    y_arm = eye_y + (arm_source[:, 1] - (old_hinge_y - .0168 * smooth(.65, 1, t))) * .48
    y_arm -= (eye_y - bind_ear_y) * smooth(.62, 1, t)
    for side, ear_edge in zip((-1, 1), ear_x):
        selected = arm_source[:, 0] * side > 0
        x_arm = np.empty(selected.sum())
        temple_x = mid_x + side * width / 2
        for i, (y, depth, amount) in enumerate(zip(y_arm[selected], z_arm[selected], t[selected])):
            x = temple_x
            if amount > .02:
                skin = surface_depth(triangles, [y, depth], (1, 2, 0))
                if skin.size:
                    contact = np.max(side * skin) * side
                    x = side * max(side * x, side * contact + .0022 * (1 - amount))
                x += smooth(.82, 1, amount) * (ear_edge - x)
            x_arm[i] = x
        x_arm += (arm_source[selected, 0] - side * .07125) * width / old_width
        target = np.flatnonzero(arm)[selected]
        positions[target] = np.column_stack((x_arm, y_arm[selected], z_arm[selected]))

    panes = []
    clearance = []
    for eye_depth, ring in zip(eye_z, rim_openings(mesh)):
        center = ring.mean(axis=0)
        ring = center + 1.028 * (ring - center)
        points = front_fit(np.vstack((ring, center)))
        points[:, 2] += .0008
        n = len(ring)
        clearance.append(eye_depth - points[-1, 2])
        xy = (ring[:, :2] - ring[:, :2].min(axis=0)) / np.ptp(ring[:, :2], axis=0)
        panes.append(dict(
            positions=points, normals=np.tile([0., 0., -1.], (n + 1, 1)),
            uvs=np.asarray([atlas_uv(uv, "glass") for uv in np.vstack((xy, [.5, .5]))]),
            indices=np.asarray([(n, i, (i + 1) % n) for i in range(n)]),
            matricesIndices=np.full((n + 1, 4), head),
            matricesWeights=np.tile([1., 0., 0., 0.], (n + 1, 1)),
        ))
    # Recompute hard-edged normals after the sweep and reshape.
    a, b, c = positions[mesh["indices"]].transpose(1, 0, 2)
    normals = np.zeros_like(positions)
    turns = np.cross(b - a, c - a)
    flip = np.einsum("ij,ij->i", turns, mesh["normals"][mesh["indices"]].mean(axis=1)) < 0
    turns[flip] *= -1
    for corner in mesh["indices"].T:
        np.add.at(normals, corner, turns)
    normals = np.where(np.linalg.norm(normals, axis=1)[:, None] > 1e-12, normals, mesh["normals"])
    mesh["positions"] = positions
    mesh["normals"] = normalise_rows(normals)
    mesh["matricesIndices"].fill(head)
    mesh["matricesWeights"][:] = [1., 0., 0., 0.]
    mesh["uvs"] = np.asarray([atlas_uv(uv, "legacy") for uv in mesh["uvs"]])
    return mesh, join(panes), dict(eye_y=eye_y, temples=temples, lens_clearance=clearance,
                                  bridge_y=bridge_y, bridge_z=nose, ear_y=bind_ear_y,
                                  ear_z=bind_ear_z)


def source_tile(material):
    for name in TILES:
        if material.startswith(name):
            return name
    if material.startswith("Std_Cornea_"):
        return "Std_Eye_" + material[len("Std_Cornea_")]
    return None


def scalp_faces(part):
    corners = np.asarray(part["triangles"])[:, 1:]
    return corners[(np.asarray(part["uv"])[corners, 0] > .67).all(axis=1)]


def card_tiles(part, name, points):
    triangles = np.asarray(part["triangles"])
    corners = triangles[:, 1:]
    vertices = np.asarray(part["loops"])[corners]
    uv = np.asarray(part["uv"])
    parent = list(range(len(points)))

    def root(vertex):
        while vertex != parent[vertex]:
            parent[vertex] = parent[parent[vertex]]
            vertex = parent[vertex]
        return vertex

    for a, b, c in vertices:
        a, b, c = root(a), root(b), root(c)
        parent[b] = parent[c] = a
    components = {}
    for i, (slot, *_) in enumerate(triangles):
        if not part["materials"][slot].endswith("_Base"):
            components.setdefault(root(vertices[i, 0]), []).append(i)
    result = {}
    for members in components.values():
        indices = np.asarray(members)
        xyz = points[np.unique(vertices[indices])]
        center = xyz.mean(axis=0)
        if name == "Mustache_Horseshoe" and (center[1] < 1.627 or abs(center[0]) > .024):
            continue
        if name == "Sideburns_Narrow" and (center[1] < 1.673 or abs(center[0]) < .055):
            continue
        mapping = uv[corners[indices]]
        low = mapping.min(axis=(0, 1))
        high = mapping.max(axis=(0, 1))
        if name == "Hair_0_" and low[0] > .67:
            result.update(zip(indices, (("dido-scalp", coords) for coords in mapping)))
            continue
        span = high - low
        long = np.argmax(span)
        mapping = (mapping - low) / np.maximum(span, .00001)
        # The long vertical cards in the CC atlas attach at high V. The swept strips
        # and the brow cards attach at low U.
        if long == 1:
            mapping = np.stack((1 - mapping[..., 1], mapping[..., 0]), axis=-1)
        result.update(zip(indices, ((CARD_PARTS[name], coords) for coords in mapping)))
    return result


def source_mesh(parts, ids, scale, offset, outfit):
    # Use the mesh region's remapped CC texture and keep its original, separate corner normals.
    groups = {}
    limits = outfit["positions"]
    arm_cut = min(.39, np.quantile(np.abs(limits[limits[:, 1] > 1.37, 0]), .995) - .015)
    for name, part in parts.items():
        materials = part["materials"]
        cards = name in CARD_PARTS
        if not cards and not any(source_tile(m) for m in materials):
            continue
        loops = np.asarray(part["loops"])
        uv = np.asarray(part["uv"])
        normal = np.asarray(part["normals"]) @ AXES[:3, :3]
        points = np.asarray(part["points"]) @ AXES[:3, :3] * scale + offset
        shapes = {k: np.asarray(v) @ AXES[:3, :3] * scale for k, v in part["shapes"].items()}
        card_uv = card_tiles(part, name, points) if cards else {}
        joints, weights = [], []
        for pulls in part["pulls"]:
            kept = sorted(((w, ids[local_name(n)]) for n, w in pulls if local_name(n) in ids and w > 0),
                          reverse=True)[:4] or [(1, ids["head"])]
            total = sum(w for w, _ in kept)
            joints.append([j for _, j in kept] + [0] * (4 - len(kept)))
            weights.append([w / total for w, _ in kept] + [0.] * (4 - len(kept)))
        local = {}
        for i, (slot, *corner) in enumerate(part["triangles"]):
            material = materials[slot]
            tile, coords = card_uv.get(i, (None, None)) if cards else (source_tile(material), uv[corner])
            if tile is None or tile == "Std_Skin_Leg" or material.startswith("Std_Cornea"):
                continue
            vi = loops[corner]
            center = points[vi].mean(axis=0)
            if tile == "Std_Skin_Body" and (center[1] < 1.435 or abs(center[0]) > .135):
                continue
            if tile == "Std_Skin_Arm" and abs(center[0]) < arm_cut:
                continue
            title = ("face" if tile == "Std_Skin_Head" else
                     "eyes" if tile in ("Std_Eye_L", "Std_Eye_R") else
                     "strands" if cards or tile == "Std_Eyelash" else "body")
            entry = local.setdefault(title, dict(index={}, uv=[], normals=[], vertices=[], indices=[]))
            index = entry["index"]
            face = []
            for j, coord in zip(corner, coords):
                v = loops[j]
                tx = atlas_uv(np.clip(coord, 0, 1), tile)
                n = tuple(np.round(normal[j], 5))
                key = (v, *tx, *n)
                if key not in index:
                    index[key] = len(entry["vertices"])
                    entry["vertices"].append(v)
                    entry["uv"].append(tx)
                    entry["normals"].append(n)
                face.append(index[key])
            entry["indices"].append(face)
        for title, e in local.items():
            v = e["vertices"]
            mesh = dict(positions=points[v], normals=np.asarray(e["normals"]), uvs=np.asarray(e["uv"]),
                        matricesWeights=np.asarray(weights)[v], matricesIndices=np.asarray(joints)[v],
                        indices=np.asarray(e["indices"]), morphs={k: d[v] for k, d in shapes.items()})
            groups.setdefault(title, []).append(mesh)
    result = {}
    for title, group in groups.items():
        output = join(group)
        shapes = set().union(*(m["morphs"] for m in group))
        output["morphs"] = {k: np.concatenate([m["morphs"].get(k, np.zeros_like(m["positions"]))
                                               for m in group]) for k in shapes}
        result[title] = output
    return result
FACE_SHAPES = {
    "blink": ("Eye_Blink_L", "Eye_Blink_R"),
    "lids-down": ("Eye_Blink_L", "Eye_Blink_R"),
    "half-smile": ("Mouth_Smile_L",),
    "worried": ("Brow_Raise_Inner_L", "Brow_Raise_Inner_R", "Mouth_Frown_L", "Mouth_Frown_R"),
    "suspicious": ("Brow_Drop_L", "Brow_Raise_Outer_R"),
    "jaw-open": ("Jaw_Open",),
    "viseme-aa": ("V_Open",),
    "viseme-ee": ("V_Wide",),
    "viseme-oo": ("V_Tight",),
    "viseme-m": ("V_Explosive",),
}


def remap_shapes(mesh):
    original = mesh["morphs"]
    for target, names in FACE_SHAPES.items():
        variants = [original[n] for n in names if n in original]
        if variants:
            gain = .23 if target == "lids-down" else .48 if target == "half-smile" else 1.
            original[target] = sum(variants) * gain
    mesh["morphs"] = {k: v for k, v in original.items()
                      if k in FACE_SHAPES or k.startswith(("V_", "Mouth_", "Jaw_"))}


def fit_groom(strands, face):
    points = strands["positions"]
    atlas = strands["uvs"] * [ATLAS, -ATLAS] + [0, ATLAS]

    def uses_tile(name):
        x, y, width = TILES[name]
        return np.flatnonzero(((atlas > [x, y]) & (atlas < [x + width, y + width])).all(axis=1))

    # Keep short sideburns and the source nape. Lift the lower front-temple tips.
    ids = uses_tile("dido-hair")
    x, y, z = points[ids].T
    temple = smooth(.047, .063, np.abs(x)) * (1 - smooth(-.003, .020, z))
    points[ids, 1] += .017 * temple * smooth(1.698, 1.650, y)
    triangles = face["positions"][face["indices"]]
    for tile, lift, trim in (("dido-brow", .0047, .77), ("dido-moustache", 0., .38)):
        for i in uses_tile(tile):
            x, y, z = points[i]
            base = surface_depth(triangles, [x, y])
            new_y = y + lift * (1 - .48 * smooth(.035, .056, abs(x)))
            surface = surface_depth(triangles, [x, new_y]) if lift else base
            if len(base) and len(surface):
                gap = (base.min() - z) * trim
                points[i] = [x, new_y, surface.min() - np.clip(gap, -.001, .002)]


def stage_geometry(raw, before, out):
    legacy, old_skeleton = load_legacy(before)
    old_bones = old_skeleton["bones"]
    old_bind = pose_world(old_bones, (matrix(b["matrix"]) for b in old_bones))
    rest = {local_name(b["name"]): np.asarray(b["rest"]) for b in raw["bones"]}
    required = set(old_bind)
    assert required <= rest.keys(), sorted(required - rest.keys())
    # Convert original Dido units to standing metres, with its foot pivots above the floor.
    pelvis = rest["pelvis"][:3, 3] @ AXES[:3, :3]
    ankle = (rest["foot_l"][:3, 3] + rest["foot_r"][:3, 3]) @ AXES[:3, :3] / 2
    scale = .913 / (pelvis[1] - ankle[1])
    offset = np.array([-pelvis[0] * scale, .078 - ankle[1] * scale, -ankle[2] * scale])
    bones, bind = skeleton(raw["bones"], offset, scale)
    ids = bind_index(bones)
    outfit = fit_outfit(old_outfit(legacy["solid"]), old_bones, bones, old_bind, bind)
    parts = source_mesh(raw["parts"], ids, scale, offset, outfit)
    face = parts["face"]
    fit_groom(parts["strands"], face)
    eyes = parts["eyes"]["positions"]
    eye_center = np.array([eyes[:, 0].mean(), eyes[:, 1].mean(), np.quantile(eyes[:, 2], .10)])
    eye_span = np.quantile(eyes[:, 0], .965) - np.quantile(eyes[:, 0], .035)
    head_scale = np.array([np.clip(eye_span / .085, .88, 1.16), 1., 1.])
    eyes[:, 2] -= .0015
    renumber = {b["index"]: ids[b["name"]] for b in old_bones}
    parts["frames"], parts["glass"], fit = fit_glasses(legacy["frames"], face, eyes, ids["head"])
    parts["earphones"] = fit_earphones(legacy["earphones"], renumber, old_bind, bind, eye_center, head_scale)
    parts["solid"] = join([outfit, parts.pop("body")])
    for name, mesh in parts.items():
        if "morphs" in mesh:
            remap_shapes(mesh)
    ranges, metadata = build_clips(bones, old_skeleton, bind, old_bind)
    binary = bytearray()
    order = ("solid", "face", "eyes", "strands", "frames", "earphones", "glass")
    entries = [pack_mesh(binary, name, parts[name]) for name in order if name in parts]
    scene = dict(meshes=entries, skeletons=[dict(name="kabir", id=0, bones=bones, ranges=ranges, metadata=metadata)])
    (out / "kabir.bin").write_bytes(binary)
    (out / "kabir.babylon").write_text(json.dumps(scene, separators=(",", ":")), encoding="utf-8")
    for name, mesh in parts.items():
        print(f"{name}: {len(mesh['indices']):,} triangles, {len(mesh.get('morphs', {}))} morphs")
    print(f"Total: {sum(len(m['indices']) for m in parts.values()):,} triangles; {len(bones)} bones; {len(ranges)} clips")
    print("Bind vertical extent:", face["positions"][:, 1].max(), outfit["positions"][:, 1].min())
    print("Glasses bind landmarks:", json.dumps(fit))


def credit_entries(before, out, target):
    def sha(path):
        with path.open("rb") as file:
            return hashlib.file_digest(file, "sha256").hexdigest()

    amber = LIBRARY / "amber/Amber.Fbx"
    amber_archive = LIBRARY / "Amber_Blender.rar"
    dido = LIBRARY / "dido/Dido+V1.blend"
    sources = [
        dict(name="Dido Human Male Character", author="JamalYousef",
             source="https://www.cgtrader.com/free-3d-models/character/man/dido-human-male-character",
             license="Royalty Free License (no AI); use approved in the Kabir brief on 29 December 2026",
             path=dido.as_posix(), sha256=sha(dido),
             modifications=["Retained neutral CC face and joints, short swept hair, brow cards and selected upper-lip and sideburn cards",
                            "Drew tapered strand and soft scalp opacity maps, trimmed the sideburns, and seated the brows and upper-lip cards",
                            "Removed unused beard and covered body faces, converted to packed Babylon geometry and remapped expressions"]),
        dict(name="Amber", author="Martinthedark-",
             source="Direct maker permission for the game as recorded in qa/ira-amber/assets-fragment.json",
             license="Maker permission for this game, as stated by user; public listing is Editorial (no AI)",
             path=amber.as_posix(), sha256=sha(amber),
             archive=dict(path=amber_archive.as_posix(), sha256=sha(amber_archive)),
             modifications=["Neutralized baked cheek, eye, lip and nose pigmentation and removed original brows",
                            "Added pores, slight tonal variation and jaw and upper-lip stubble in colour and roughness",
                            "Packed edited skin, nails, eyes, lashes, teeth, AO, roughness and SSS into the shared atlas"]),
        dict(name="Current Kabir wardrobe and accessories", author="Project Margin and the existing credited asset makers",
             source="docs/assets.json, characterModels.kabir and kabir texture entries",
             license="Existing project asset credits apply",
             files=[dict(path=f"public/people/{f.name}", sha256=sha(f)) for f in sorted(before.glob("kabir*"))],
             modifications=["Refit navy tee, jeans, sneakers, backpack, glasses and earphones",
                            "Reshaped the glasses, fit temples and bridge, and added lenses inside the original rims"]),
        dict(name="Universal Animation Library Standard", author="Quaternius",
             source="https://quaternius.com/packs/universalanimationlibrary.html", license="CC0",
             path=UAL.as_posix(), sha256=sha(UAL), modifications=["Retargeted locomotion to Dido's CC skeleton"]),
    ]
    exports = [dict(path=f"public/people/{f.name}", sha256=sha(f), bytes=f.stat().st_size)
               for f in sorted(out.glob("kabir*"))]
    target.write_text(json.dumps(dict(assets=sources, exports=exports), indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, default=QA / "geometry.json")
    parser.add_argument("--before", type=Path, default=QA / "before")
    parser.add_argument("--out", type=Path, default=QA / "final")
    parser.add_argument("--only", choices=("atlas", "geometry", "credits"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.only != "credits":
        raw = json.loads(args.geometry.read_text(encoding="utf-8"))
    if args.only in (None, "atlas"):
        build_atlas(args.before, args.out, raw)
    if args.only in (None, "geometry"):
        stage_geometry(raw, args.before, args.out)
    if args.only in (None, "credits"):
        credit_entries(args.before, args.out, QA / "assets-fragment.json")


if __name__ == "__main__":
    main()
