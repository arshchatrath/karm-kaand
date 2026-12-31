"""Shape one original adult face and its expressions from the ICT-FaceKit statistical model (MIT).

    python tools/leads_face.py pack <FaceXModel folder> <model.npz>    once, reads the OBJ files
    python tools/leads_face.py shape <model.npz> <name> <face.npz>

The identities below are blends of statistical modes, never a fit to a photograph of anybody.
Units stay in the model's centimetres, Y up, looking along +Z.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import numpy as np

MODES = 40
# Each lead: random modes from a seed, a second seed to blend with, then deliberate changes on top.
LEADS = {
    "ira": dict(seeds=((20, 14, .62), (20, 3, .38)), modes={0: 2.3, 2: -1., 3: -.8, 4: -.4}, uneven=.36, rest=dict(eyeBlink=.23, eyeSquint=.14, mouthSmile=(.12, .06), mouthPress=.10, mouthRollLower=.05)),
    "kabir": dict(sheet="men", seeds=((31, 14, .60), (32, 5, .45)), modes={}, uneven=.42,
                  brow=1.22, lids=.15,
                  rest=dict(eyeBlink=.20, eyeSquint=.12, browInnerUp=.12, browDown=.22, mouthSmile=(.05, .10), mouthPress=.16, mouthRollLower=.08)),
}
EXPRESSIONS = {
    "blink": dict(eyeBlink=1., cheekSquint=.10),
    "lids-down": dict(eyeBlink=.40, eyeLookDown=.55),
    "half-smile": dict(mouthSmile=(.62, .34), mouthDimple=(.22, .08), cheekSquint=(.42, .24), eyeSquint=(.26, .16),
                       browOuterUp=(.18, 0)),
    "worried": dict(browInnerUp=1.25, browDown=.20, mouthFrown=.62, mouthStretch=.12, eyeWide=.16, mouthPress=.18),
    "suspicious": dict(browDown=(1.15, .45), browOuterUp=(0, .85), eyeSquint=(1.0, .70), eyeBlink=(.12, .04), mouthPress=.35,
                       mouthDimple=(0, .30), mouthLeft=.14, noseSneer=(.12, 0)),
    "jaw-open": dict(jawOpen=.62),
    "viseme-aa": dict(jawOpen=.40, mouthLowerDown=.22, mouthUpperUp=.14),
    "viseme-ee": dict(jawOpen=.10, mouthStretch=.42, mouthSmile=.24, mouthLowerDown=.42, mouthUpperUp=.22),
    "viseme-m": dict(mouthRollLower=.36, mouthRollUpper=.32, mouthPress=.34),
    "viseme-oo": dict(jawOpen=.10, mouthPucker=.72, mouthFunnel=.38),
}

# Where each part of the head sits on the face atlas: left, bottom, width, height.
ATLAS = {"M_Face": (0, 0, .80, .80), "M_BackHead": (.805, 0, .19, .80),
         "M_GumsTongue": (.005, .81, .30, .185), "M_Teeth": (.315, .81, .40, .185)}
# Hairline: angle round the head from the nose (degrees) against height in cm.
HAIRLINE = np.array([(0, 8.75), (14, 8.95), (28, 8.75), (42, 7.7), (54, 6.0), (62, 4.6), (68, 2.4), (74, 1.4), (80, 4.4), (88, 5.6),
                     (100, 5.2), (112, 3.4), (124, 1.0), (140, -1.8), (160, -3.3), (180, -3.2)])


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def around(p):
    """Angle from the nose round the head, 0 to 180 degrees on both sides."""
    return np.degrees(np.abs(np.arctan2(p[..., 0], p[..., 2] - 2.2)))


def scalp(p, soft=.55):
    """1 where hair grows, 0 on bare skin, with an uneven edge."""
    a = around(p)
    edge = np.interp(a, HAIRLINE[:, 0], HAIRLINE[:, 1])
    wobble = .13 * np.sin(p[..., 0] * 1.9 + 1) + .05 * np.sin(p[..., 0] * 4.3) + .10 * np.sin(p[..., 2] * 7.3)
    return smooth(-soft, soft, p[..., 1] - edge + wobble)


def atlas_uv(vt, corners, mats):
    """Texture coordinates of every face corner after the parts are laid out on one sheet."""
    uv = vt[corners] % 1
    for part, (x, y, w, h) in ATLAS.items():
        uv[mats == part] = uv[mats == part] * (w, h) + (x, y)
    return uv


def brow_hairs(corners_xy, seed, count=520, full=1.):
    """Root and tip of each eyebrow hair in front view, for one brow given its five landmarks; full is its thickness."""
    rng = np.random.default_rng(seed)
    order = corners_xy[np.argsort(np.abs(corners_xy[:, 0]))]
    t = rng.beta(1.05, 1.15, count)
    at = lambda s: np.stack([np.interp(s, np.linspace(0, 1, 5), order[:, i]) for i in (0, 1)], -1)
    centre, ahead = at(t), at(np.minimum(t + .06, 1)) - at(np.maximum(t - .06, 0))
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    up = np.stack([-ahead[:, 1], ahead[:, 0]], -1)
    up *= np.sign(up[:, 1:2])
    thick = np.interp(t, (0, .12, .5, .8, 1), (.22, .34, .31, .18, .05)) * full
    across = rng.uniform(-1, 1, count)
    root = centre + up * (across * thick)[:, None] - np.array([0, .10])
    # Inner hairs stand up, outer ones lie along the brow, the top edge combs down into it.
    lean = np.interp(t, (0, .18, .5, 1), (1.25, .75, .42, .12)) - .55 * np.clip(across, 0, 1) * (t > .2)
    way = ahead * np.cos(lean)[:, None] + up * np.sin(lean)[:, None]
    way += rng.normal(0, .10, way.shape)
    length = np.interp(t, (0, .3, 1), (.55, .75, .50)) * rng.uniform(.7, 1.15, count)
    return root, root + way * length[:, None], rng.normal(0, .10, count)


def vertices(path):
    return np.array([line.split()[1:4] for line in open(path, encoding="utf-8") if line.startswith("v ")], dtype=np.float32)


def pack(folder, out):
    folder = Path(folder)
    base, vt, quads, corners, mats, mat = vertices(folder / "generic_neutral_mesh.obj"), [], [], [], [], ""
    for line in open(folder / "generic_neutral_mesh.obj", encoding="utf-8"):
        if line.startswith("vt "):
            vt.append(line.split()[1:3])
        elif line.startswith("usemtl"):
            mat = line.split()[1]
        elif line.startswith("f "):
            face = [part.split("/") for part in line.split()[1:]]
            pad = [-1] * (4 - len(face))
            quads.append([int(p[0]) - 1 for p in face] + pad)
            corners.append([int(p[1]) - 1 for p in face] + pad)
            mats.append(mat)
    modes = sorted(folder.glob("identity*.obj"))
    shapes = sorted(p for p in folder.glob("*.obj") if not p.name.startswith(("identity", "generic")))
    with ProcessPoolExecutor(6) as pool:
        read = np.stack(list(pool.map(vertices, modes + shapes))) - base
    np.savez(out, base=base, vt=np.array(vt, dtype=np.float32), quads=np.array(quads), uvi=np.array(corners),
             mats=np.array(mats), identity=read[:len(modes)], expr=read[len(modes):], names=np.array([p.stem for p in shapes]))


# The ranges the leading modes are drawn from: mode, low, high. The first one runs from heavy male to slight female.
SHEETS = {"women": (.75, ((0, 1.5, 2.1), (1, -1.3, .1), (2, -1.1, .3), (4, -.4, .9))),
          "men": (.80, ((0, -.4, .7), (1, -1.8, -.4), (2, -.9, .5), (3, -1.4, .1), (4, -.4, .9)))}


def candidates(seed, sheet="women"):
    """The numbered contact sheet the leads were picked from."""
    rng = np.random.default_rng(seed)
    spread, ranges = SHEETS[sheet]
    modes = rng.normal(size=(18, MODES)) * spread
    for mode, low, high in ranges:
        modes[:, mode] = rng.uniform(low, high, 18)
    return modes


def mirror(base):
    """For every vertex, the one on the other side of the face; itself where the model is not even."""
    from scipy.spatial import cKDTree
    gap, pairs = cKDTree(base).query(base * [-1, 1, 1])
    return np.where(gap < .02, pairs, np.arange(len(base))), gap < .02


def shape(model, name, out):
    spec, data = LEADS[name], np.load(model)
    base, identity = data["base"], data["identity"]
    weights = sum(candidates(seed, spec.get("sheet", "women"))[pick] * share for seed, pick, share in spec["seeds"])
    for mode, value in spec["modes"].items():
        weights[mode] = value
    moved = np.tensordot(weights, identity[:MODES], 1)
    pairs, matched = mirror(base)
    even = np.where(matched[:, None], (moved + moved[pairs] * [-1, 1, 1]) / 2, moved)
    neutral = base + even + (moved - even) * spec["uneven"]
    index = {n: i for i, n in enumerate(data["names"])}

    def mix(recipe):
        delta = np.zeros_like(base)
        for part, amount in recipe.items():
            if part in index:
                delta += data["expr"][index[part]] * amount
                continue
            left, right = amount if isinstance(amount, tuple) else (amount, amount)
            delta += data["expr"][index[part + "_L"]] * left + data["expr"][index[part + "_R"]] * right
        return delta
    # The model's own neutral stares; a resting face has softer lids and closed lips.
    rest = spec["rest"]
    neutral = neutral + mix(rest)
    morphs = {key: mix(recipe) for key, recipe in EXPRESSIONS.items()}
    morphs["blink"] = mix(EXPRESSIONS["blink"] | dict(eyeBlink=1.16 - rest["eyeBlink"], eyeSquint=-rest["eyeSquint"]))
    # Tired lids already hang; looking down must not shut them.
    morphs["lids-down"] = mix(EXPRESSIONS["lids-down"] | dict(eyeBlink=spec.get("lids", EXPRESSIONS["lids-down"]["eyeBlink"])))
    np.savez(out, neutral=neutral, quads=data["quads"], uvi=data["uvi"], vt=data["vt"], mats=data["mats"], pairs=pairs,
             keys=np.array(list(morphs)), morphs=np.stack(list(morphs.values())).astype(np.float32))
    print(f"{name}: face shaped, asymmetry {np.linalg.norm(neutral - neutral[pairs] * [-1, 1, 1], axis=1)[matched].max():.2f} cm at most, "
          f"{(~matched).sum()} vertices without a twin")


if __name__ == "__main__":
    {"pack": pack, "shape": shape}[sys.argv[1]](*sys.argv[2:])
