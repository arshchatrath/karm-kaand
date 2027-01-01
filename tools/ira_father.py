"""Ira's father from a downloaded model: his own face, hair and clothes, on the game's rig and clips.

python tools/ira_father.py   reads C:/dev/karm-assets/people/ira-dad, writes public/people/ira-father.*
The clips come from tools/mixamo_cast.py. Nothing about his looks is changed: skin hidden by clothes is left out and his pictures are laid side by side.
"""
import hashlib
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

import mixamo_cast as mc

NAME, SOURCE = "ira-father", Path("C:/dev/karm-assets/people/ira-dad")
SCALE = .01 * 1.74 / 1.846  # his file is in centimetres, and a little tall for the house
mc.BONES |= {"Look": "look", "LeftEye": "eye_l", "RightEye": "eye_r"}
EXTRA = {"Look": "Head", "LeftEye": "Look", "RightEye": "Look"}
BLINK, OPEN, STERN = [16], [67], [12, 13]  # which of his unnamed face shapes do what

# Where each of his joints goes. Joints not named here follow their parent.
JOINTS = {"Hip": "Hips", "Pelvis": "Hips", "Waist": "Spine", "Spine01": "Spine1", "Spine02": "Spine2", "NeckTwist01": "Neck", "Head": "Look"}
PLACES = {"Hips": "Pelvis", "Spine": "Waist", "Spine1": "Spine01", "Spine2": "Spine02", "Neck": "NeckTwist01", "Head": "Head", "Look": "Head"}
for side, s in (("Left", "L"), ("Right", "R")):
    JOINTS |= {f"{s}_Eye": f"{side}Eye", f"{s}_Clavicle": f"{side}Shoulder", f"{s}_Upperarm": f"{side}Arm", f"{s}_Forearm": f"{side}ForeArm",
               f"{s}_Hand": f"{side}Hand", f"{s}_Thigh": f"{side}UpLeg", f"{s}_Calf": f"{side}Leg", f"{s}_Foot": f"{side}Foot", f"{s}_ToeBase": f"{side}ToeBase"}
    JOINTS |= {f"{s}_{own}{n}": f"{side}Hand{f}{n}" for own, f in (("Index", "Index"), ("Mid", "Middle"), ("Ring", "Ring"), ("Pinky", "Pinky"), ("Thumb", "Thumb")) for n in (1, 2, 3)}
    # A limb's first twist joint stands where the limb starts; the limb joints themselves carry no skin and no bind pose.
    PLACES |= {f"{side}Arm": f"{s}_UpperarmTwist01", f"{side}ForeArm": f"{s}_ForearmTwist01", f"{side}UpLeg": f"{s}_ThighTwist01", f"{side}Leg": f"{s}_CalfTwist01"}
    PLACES |= {v: k for k, v in JOINTS.items() if v.startswith(side) and v not in PLACES and "ToeBase" not in v}

data = (SOURCE / "ira-dad.glb").read_bytes()
size = struct.unpack("<I", data[12:16])[0]
doc, blob = json.loads(data[20:20 + size]), data[28 + size:]


def accessor(i):
    a = doc["accessors"][i]
    v = doc["bufferViews"][a["bufferView"]]
    kind = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    width = np.dtype(kind).itemsize
    return np.ndarray((a["count"], n), kind, blob, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride", n * width), width)).copy()


def picture(material, normal=False):
    m = next(m for m in doc["materials"] if m["name"] == material)
    at = m.get("normalTexture") if normal else m["pbrMetallicRoughness"]["baseColorTexture"]
    if at is None:
        return None
    v = doc["bufferViews"][doc["images"][doc["textures"][at["index"]]["source"]]["bufferView"]]
    start = v.get("byteOffset", 0)
    return Image.open(io.BytesIO(blob[start:start + v["byteLength"]])).convert("RGB" if normal else "RGBA")


def upright(p):
    return p[:, [0, 2, 1]] * [1, -1, 1]


def read():
    skin = doc["skins"][0]
    names = [doc["nodes"][n]["name"].replace("CC_Base_", "").rsplit("_", 1)[0] for n in skin["joints"]]
    nodes = {n: i for i, n in enumerate(skin["joints"])}
    up = {c: i for i, n in enumerate(doc["nodes"]) for c in n.get("children", [])}
    inverse = accessor(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    place = {n: upright(np.linalg.inv(m)[None, :3, 3])[0] * SCALE for n, m in zip(names, inverse) if abs(np.linalg.det(m)) > 1e-9}
    clip = np.load(mc.RAW / f"clip-{mc.IDLE}.npz")
    clip_bones = [str(b) for b in clip["bones"]]
    bones = [b for b in clip_bones if b in mc.BONES]
    bones[bones.index("Head") + 1:bones.index("Head") + 1] = list(EXTRA)
    own_up = {b: str(p) for b, p in zip(clip_bones, clip["parents"])} | EXTRA

    def goes_to(node):
        while node is not None:
            n = names[nodes[node]] if node in nodes else ""
            if n in JOINTS:
                return bones.index(JOINTS[n])
            node = up.get(node)
        return 0
    joint = np.array([goes_to(n) for n in skin["joints"]])

    parts = {k: [] for k in ("P", "N", "UV", "J", "W", "F", "slot")}
    shapes, base = {"blink": [], "open": [], "stern": []}, 0
    for mesh in doc["meshes"]:
        for p in mesh["primitives"]:
            a, title = p["attributes"], doc["materials"][p["material"]]["name"]
            points = accessor(a["POSITION"])
            weights = np.zeros((len(points), len(bones)))
            for k in range(2):
                if f"JOINTS_{k}" in a:
                    j, w = accessor(a[f"JOINTS_{k}"]), accessor(a[f"WEIGHTS_{k}"])
                    for c in range(4):
                        np.add.at(weights, (np.arange(len(points)), joint[j[:, c]]), w[:, c])
            best = np.argsort(-weights, 1, kind="stable")[:, :4]
            strong = np.take_along_axis(weights, best, 1)
            faces = accessor(p["indices"]).reshape(-1, 3)
            uv = accessor(a["TEXCOORD_0"]).astype(float)
            uv[:, 0] -= np.floor(uv[:, 0].mean())
            for key, value in dict(P=upright(points) * SCALE, N=upright(accessor(a["NORMAL"])), UV=uv, J=best, W=strong / strong.sum(1, keepdims=True),
                                   F=faces + base, slot=np.array([title] * len(faces), dtype=object)).items():
                parts[key].append(value)
            for key, wanted in dict(blink=BLINK, open=OPEN, stern=STERN).items():
                targets = p.get("targets", [])
                move = sum(accessor(targets[t]["POSITION"]) for t in wanted) if len(targets) == 121 else np.zeros_like(points)
                shapes[key].append(upright(move) * SCALE)
            base += len(points)
    d = {k: np.concatenate(v) for k, v in parts.items()}
    d["shapes"] = {k: np.concatenate(v) for k, v in shapes.items()}
    d["bones"], d["parents"] = bones, np.array([bones.index(own_up[b]) if own_up[b] in bones else -1 for b in bones])
    shoes = np.unique(d["F"][d["slot"] == "Canvas_shoes"])
    for side, sign in (("Left", 1), ("Right", -1)):  # his toe joint has no bind pose: the ball of the foot, a third of the shoe back from its tip
        foot = d["P"][shoes][d["P"][shoes, 0] * sign > 0]
        place[f"{side}ToeBase"] = np.array([np.median(foot[:, 0]), foot[:, 1].min() + .33 * np.ptp(foot[:, 1]), .02])
    here = np.array([place[PLACES.get(b, b)] for b in bones])
    rest = mc.unit(clip["rest"])[[clip_bones.index(b if b in clip_bones else "Head") for b in bones]]
    return pose_like_clip(d, here, rest)


def between(a, b):
    """The smallest turn that lays direction a along direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def pose_like_clip(d, here, rest):
    """The clips start from arms straight out, his file from arms lowered: lay every limb along the clip's own."""
    bones = d["bones"]
    at = bones.index
    turns, moved = np.tile(np.eye(3), (len(bones), 1, 1)), here.copy()
    for i, b in enumerate(bones):
        up = d["parents"][i]
        if up >= 0:
            moved[i] = moved[up] + turns[up] @ (here[i] - here[up])
            turns[i] = turns[up]
        side = "Left" if b.startswith("Left") else "Right"
        name = b[len(side):]
        if name == "Hand":
            def frame(p):
                along, across = p[at(b + "Middle1")] - p[i], p[at(b + "Index1")] - p[at(b + "Pinky1")]
                x = along / np.linalg.norm(along)
                z = np.cross(x, across)
                z /= np.linalg.norm(z)
                return np.stack([x, np.cross(z, x), z], 1)
            turns[i] = frame(rest[:, :3, 3]) @ frame(here).T
            continue
        child = {"Arm": "ForeArm", "ForeArm": "Hand", "UpLeg": "Leg", "Leg": "Foot"}.get(name)
        if name.startswith("Hand") and name[-1] in "12" and "Thumb" not in name:
            child = name[:-1] + str(int(name[-1]) + 1)
        if child and b.startswith(side):
            c = at(side + child)
            turns[i] = between(turns[up] @ (here[c] - here[i]), rest[c, :3, 3] - rest[i, :3, 3]) @ turns[up]
        elif name == "Foot":
            turns[i] = np.eye(3)  # soles stay flat
    skin = turns[d["J"]]
    offset = d["P"][:, None] - here[d["J"]]
    d["P"] = (d["W"][..., None] * (np.einsum("vkij,vkj->vki", skin, offset) + moved[d["J"]])).sum(1)
    d["N"] = (d["W"][..., None] * np.einsum("vkij,vj->vki", skin, d["N"])).sum(1)
    d["N"] /= np.maximum(np.linalg.norm(d["N"], axis=1, keepdims=True), 1e-9)
    d["rest"] = rest.copy()
    d["rest"][:, :3, 3] = moved
    low = d["P"][np.unique(d["F"][d["slot"] == "Canvas_shoes"]), 2].min()
    d["P"][:, 2] -= low
    d["rest"][:, 2, 3] -= low
    return d


# The model's own pictures, side by side: part -> (size, material -> place and size of its tile).
TILES = {
    "face": ((1024, 1024), {"Std_Skin_Head": (0, 0, 1024)}),
    "eyes": ((512, 512), {"Std_Cornea_L": (0, 0, 512), "Std_Cornea_R": (0, 0, 512)}),
    "solid": ((3072, 2048), {"Fit_shirts": (0, 0, 1024), "Slim_fit_pants": (1024, 0, 1024), "Canvas_shoes": (0, 1024, 1024), "Std_Skin_Arm": (1024, 1024, 1024),
                             "Std_Skin_Body": (2048, 0, 1024), "Std_Skin_Leg": (2048, 1024, 512), "Std_Nails": (2560, 1024, 512),
                             "Std_Upper_Teeth": (2048, 1536, 512), "Std_Lower_Teeth": (2560, 1536, 512)}),
    "strands": ((3072, 1024), {"Bald_Transparency": (1024, 0, 1024), "Std_Eyelash": (2048, 0, 1024)} | dict.fromkeys(
        ("SideBurns_Transparency", "backthin_Transparency", "back_Transparency", "Sides_Transparency", "SidesThin_Transparency"), (0, 0, 1024))),
}


def lay_out(d, part):
    (width, height), tiles = TILES[part]
    colour, normal, rough = Image.new("RGBA", (width, height)), Image.new("RGB", (width, height), (128, 128, 255)), Image.new("RGB", (width, height), (255, 217, 0))
    for slot, (x, y, size) in tiles.items():
        colour.paste(picture(slot).resize((size, size), Image.LANCZOS), (x, y))
        bumps = picture(slot, True)
        if bumps:
            normal.paste(bumps.resize((size, size), Image.LANCZOS), (x, y))
        skin = "Skin" in slot or slot == "Std_Nails"
        rough.paste((255, 64 if part == "eyes" else 135 if skin else 160 if part == "strands" else 217, 255 if skin else 0), (x, y, x + size, y + size))
        verts = np.unique(d["F"][d["slot"] == slot])
        uv = np.clip(d["UV"][verts], .002, .998)
        d["UV"][verts] = np.stack([(x + uv[:, 0] * size) / width, 1 - (y + uv[:, 1] * size) / height], 1)
    for key, image in (("colour", colour if part == "strands" else colour.convert("RGB")), ("normal", normal), ("surface", rough.resize((width // 2, height // 2), Image.BOX))):
        mc.patient(image, mc.OUT / f"{NAME}-{part}-{key}.webp", quality=94, method=4)


def main():
    d = read()
    hidden = np.isin(d["slot"], ["Std_Tongue", "Std_Eye_L", "Std_Eye_R", "Std_Eye_Occlusion_L", "Std_Eye_Occlusion_R", "Std_Tearline_L", "Std_Tearline_R"])
    middle = d["P"][d["F"]].mean(1)
    collar = d["rest"][d["bones"].index("Neck")][2, 3]
    wrist = d["rest"][d["bones"].index("LeftHand")][0, 3]
    hidden |= (d["slot"] == "Std_Skin_Body") & ((middle[:, 2] < collar - .26) | (np.abs(middle[:, 0]) > .1) | (middle[:, 1] > .03))
    hidden |= (d["slot"] == "Std_Skin_Arm") & (np.abs(middle[:, 0]) < wrist - .08)
    hidden |= np.isin(d["slot"], ["Std_Skin_Leg", "Std_Nails"]) & ((middle[:, 2] < .07) | (middle[:, 2] > .24)) & (np.abs(middle[:, 0]) < wrist)
    for key in ("F", "slot"):
        d[key] = d[key][~hidden]
    label = {slot: "hair" if part == "strands" else part for part, (_, tiles) in TILES.items() for slot in tiles}
    d["label"] = np.array([label[s] for s in d["slot"]], dtype=object)
    for part in TILES:
        lay_out(d, part)
    shapes = d["shapes"] | {"lids-down": d["shapes"]["blink"] * .45}
    d["morphs"] = {"face": shapes, "strands": shapes}

    follow = [d["bones"].index(b if b not in EXTRA else "Head") for b in d["bones"]]
    plain = [b for b in d["bones"] if b not in EXTRA]
    take = [plain.index(d["bones"][i]) for i in follow]
    motion = mc.motion

    def with_face(whole, clip, spec):  # the clips know no eyes: those ride with the head
        keep = [whole["bones"].index(b) for b in plain]
        turns, travel = motion(dict(bones=plain, rest=whole["rest"][keep]), clip, spec)
        return turns[:, take], travel
    mc.motion = with_face
    clips, _ = mc.animate(d, dict(habit=mc.LOOK, tempo=.95, posture={"spine_01": (-1, 0)}))
    # His feet swing low, so the planted foot is told by its direction: it is the one going back.
    points, left = mc.soles(d, clips["walk"])
    speed = float(np.median(np.max([np.diff(points[:, foot, 1].mean(1)) for foot in (left, ~left)], 0))) * mc.FPS
    mc.export(NAME, d, d["UV"], clips, speed, tuple(TILES))
    print({l: int((d["label"] == l).sum()) for l in set(d["label"])}, "walk", round(speed, 2), "box", d["P"].min(0).round(2), d["P"].max(0).round(2))


def record():
    info = json.loads((SOURCE / "source.json").read_text(encoding="utf-8"))
    assert info["license"] == "CC Attribution"
    sources = [dict(title=info["name"], author=info["author"], license="CC-BY-4.0", url=info["url"]),
               dict(title="Idle and walk", author="Adobe Mixamo", license="Mixamo royalty-free", url="https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html")]
    edits = "Looks unchanged. Skin hidden by clothes removed, pictures laid side by side, arms raised to the clips' starting pose, fitted to the game's skeleton and movements."
    stamp = lambda path: dict(path=path.relative_to(mc.ROOT).as_posix(), shippedBytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    manifest, book = mc.ROOT / "docs/assets.json", mc.ROOT / "public/CREDITS.txt"
    document = json.loads(manifest.read_text(encoding="utf-8"))
    rows = [dict(name=path.stem, channel="character map", person=NAME, authors={info["author"]: "Model and pictures"}, source=info["url"], url=info["url"],
                 buildScript="tools/ira_father.py", license="CC-BY-4.0", attribution=True, redistribution=True, originalBytes=len(data),
                 sourceSha256=hashlib.sha256(data).hexdigest(), modifications=edits, **stamp(path)) for path in sorted(mc.OUT.glob(f"{NAME}-*.webp"))]
    at = next(i for i, a in enumerate(document["assets"]) if a.get("person") == NAME)
    others = [a for a in document["assets"] if a.get("person") != NAME]
    document["assets"] = others[:at] + rows + others[at:]
    document["characterModels"][NAME] = dict(source="tools/ira_father.py", author=info["author"], license="CC-BY-4.0", modifications=edits, underlyingSources=sources,
                                             files=[stamp(mc.OUT / (NAME + end)) for end in (".babylon", ".bin")])
    manifest.write_text(json.dumps(document, indent=2), encoding="utf-8", newline="\n")
    text = book.read_text(encoding="utf-8")
    if info["url"] not in text:
        book.write_text(text.rstrip("\n") + f'\n\nIra\u2019s father (character model) by {info["author"]}, {info["url"]}\n'
                        "Licence: CC BY 4.0, http://creativecommons.org/licenses/by/4.0/\n"
                        "Changes: fitted to the game\u2019s skeleton and movements.\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
    record()
