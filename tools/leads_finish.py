"""Last touches on Kabir's packed files: python tools/leads_finish.py [folder, default public/people]

Opens his eyes a little without changing how they close, takes the wet shine off his lips, gives his hair
fuller locks, and stands him at ease. leads.py runs this after packing; run it by hand only on files packed
before it existed. The skeleton's metadata records that it has run, so a second run changes nothing.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

REPO = Path(__file__).resolve().parents[1]
LIDS = .26     # share of the upper lid's blink travel that now stays open
FULLER = 1.9   # how much wider each hair card is
ARMS = 3.4     # degrees each upper arm comes in towards his side when he stands


def views(mesh, blob):
    take = lambda span, kind, wide: np.frombuffer(blob, kind, span[1], span[0]).reshape(-1, wide)
    return (take(mesh["positions"], "<f4", 3), take(mesh["normals"], "<f4", 3), take(mesh["uvs"], "<f4", 2),
            take(mesh["indices"], "<u4", 3).astype(int), {k: take(s, "<i2", 3) for k, s in mesh["morphs"].items()})


def normals_of(points, tris, place):
    face = np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]])
    total = np.zeros((place.max() + 1, 3))
    for k in range(3):
        np.add.at(total, place[tris[:, k]], face)
    total = total[place]
    return total / np.maximum(np.linalg.norm(total, axis=1), 1e-12)[:, None]


def open_eyes(mesh, blob):
    """The resting upper lid, and whatever rides on it, sits part of the way back towards wide open."""
    positions, normals, _, tris, morphs = views(mesh, blob)
    if "blink" not in morphs:
        return
    blink = morphs["blink"].astype(float)
    upper = blink[:, 1] < 0
    base = positions.astype(float)
    opened = base - np.where(upper[:, None], LIDS * blink / 1e5, 0)
    # Copies of a point along a texture seam keep one normal between them.
    _, place = np.unique(np.round(base, 6), axis=0, return_inverse=True)
    place = place.ravel()
    changed = normals_of(opened, tris, place) - normals_of(base, tris, place)
    # His normals were stored pointing out; follow whichever way round the triangles go.
    sign = np.sign((normals_of(base, tris, place) * normals).sum()) or 1
    turned = normals + changed * sign
    turned /= np.maximum(np.linalg.norm(turned, axis=1), 1e-12)[:, None]
    write(blob, mesh["positions"], opened, "<f4")
    write(blob, mesh["normals"], turned, "<f4")
    # Shut is where it was.
    shut = np.where(upper[:, None], blink * (1 + LIDS), blink)
    write(blob, mesh["morphs"]["blink"], np.round(shut), "<i2")


def write(blob, span, values, kind):
    data = np.asarray(values, kind).ravel()
    assert len(data) == span[1]
    blob[span[0]:span[0] + data.nbytes] = data.tobytes()


def fuller_hair(mesh, blob):
    """Widen each card on his head sideways, along the direction its texture runs across."""
    positions, _, uvs, tris, _ = views(mesh, blob)
    p, uv = positions.astype(float), uvs.astype(float)
    head = (uv[tris, 1] > .25).all(1)  # brows, lashes and moustache are the bottom quarter of the sheet
    t = tris[head]
    e1, e2 = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]
    d1, d2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    good = np.abs(det) > 1e-9
    t, e1, e2, d1, d2, det = t[good], e1[good], e2[good], d1[good], d2[good], det[good]
    across = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det[:, None]  # metres per unit of u
    middle = (np.floor(uv[t, 0].mean(1) * 8) + .5) / 8
    move, weight = np.zeros_like(p), np.zeros(len(p))
    for k in range(3):
        push = across * ((uv[t[:, k], 0] - middle) * (FULLER - 1))[:, None]
        length = np.linalg.norm(push, axis=1)
        push *= np.minimum(1, .006 / np.maximum(length, 1e-9))[:, None]
        np.add.at(move, t[:, k], push)
        np.add.at(weight, t[:, k], 1)
    move /= np.maximum(weight, 1)[:, None]
    write(blob, mesh["positions"], p + move, "<f4")


def column(values):
    return np.array(values, float).reshape(4, 4).T


def at_ease(skeleton):
    """Standing still used the library's fighting stance. He has a stance of his own: use it, arms a little closer."""
    bones = skeleton["bones"]
    ranges = {r["name"]: r for r in skeleton["ranges"]}
    idle = ranges["idle"]
    named = {b["name"]: i for i, b in enumerate(bones)}
    rest = []
    for bone in bones:  # parents come first
        local = column(bone["matrix"])
        up = bone["parentBoneIndex"]
        rest.append(rest[up] @ local if up >= 0 else local)
    for side in "lr":
        arm = bones[named["upperarm_" + side]]
        parent = arm["parentBoneIndex"]
        # The parent hardly turns while he stands, so its first frame serves for all of them.
        chain, i = [], parent
        while i >= 0:
            chain.append(column(bones[i]["animation"]["keys"][0]["values"]))
            i = bones[i]["parentBoneIndex"]
        world = np.linalg.multi_dot(chain[::-1]) if len(chain) > 1 else chain[0]
        turn = world[:3, :3] / np.linalg.norm(world[:3, :3], axis=0)
        inward = -np.sign(rest[named["hand_" + side]][0, 3])
        a = np.radians(ARMS) * inward
        # A hanging arm swings towards the middle about the axis he looks along.
        roll = np.array(((np.cos(a), -np.sin(a), 0), (np.sin(a), np.cos(a), 0), (0, 0, 1)))
        if (roll @ np.array((0, -1, 0)))[0] * inward < 0:
            roll = roll.T
        local = turn.T @ roll @ turn
        for key in arm["animation"]["keys"]:
            if idle["from"] <= key["frame"] <= idle["to"]:
                m = column(key["values"])
                m[:3, :3] = local @ m[:3, :3]
                key["values"] = [round(float(v), 5) for v in m.T.ravel()]
    if "stand" in ranges:
        ranges["stand"].update({"from": idle["from"], "to": idle["to"]})
        # The old stance's keys are no longer reached by any range.
        spare = [(r["from"], r["to"]) for r in skeleton["ranges"]]
        for bone in bones:
            bone["animation"]["keys"] = [k for k in bone["animation"]["keys"] if any(a <= k["frame"] <= b for a, b in spare)]


def matte_lips(face, blob, where):
    """His lips shone as if wet. Only the roughness under them changes."""
    positions, _, uvs, tris, morphs = views(face, blob)
    p = positions.astype(float)
    press = morphs["viseme-m"][:, 1] / 1e5  # the lips come together: the upper one falls, the lower one rises
    front = (np.abs(p[:, 0]) < .006) & (p[:, 2] < p[:, 2].min() + .03)
    upper, lower = front & (press < -.0008), front & (press > .0015)
    line = (np.percentile(p[upper, 1], 10) + np.percentile(p[lower, 1], 90)) / 2
    deep = np.percentile(p[upper | lower, 2], 5)
    far = (p[:, 0] / .031) ** 2 + ((p[:, 1] - line) / .016) ** 2 + ((p[:, 2] - deep - .004) / .022) ** 2
    share = np.clip(1.6 - far, 0, 1)
    share[uvs[:, 0] > .80] = 0  # teeth and gums keep their wet finish
    path = where / "kabir-face-surface.webp"
    image = np.array(Image.open(path).convert("RGB"), np.float32)
    size = image.shape[0]
    mask = np.zeros((size, size), np.float32)
    for tri in tris[share[tris].max(1) > 0]:
        xy = uvs[tri] * (size, -size) + (0, size)
        low, high = np.floor(xy.min(0)).astype(int).clip(0, size - 1), np.ceil(xy.max(0)).astype(int).clip(0, size - 1)
        x, y = np.meshgrid(np.arange(low[0], high[0] + 1) + .5, np.arange(low[1], high[1] + 1) + .5)
        d = np.array((xy[1] - xy[0], xy[2] - xy[0])).T
        if abs(np.linalg.det(d)) < 1e-9:
            continue
        b, c = np.linalg.solve(d, np.stack([x.ravel() - xy[0, 0], y.ravel() - xy[0, 1]]))
        a = 1 - b - c
        inside = (a > -.02) & (b > -.02) & (c > -.02)
        value = a * share[tri[0]] + b * share[tri[1]] + c * share[tri[2]]
        rows, cols = (y.ravel()[inside]).astype(int).clip(0, size - 1), (x.ravel()[inside]).astype(int).clip(0, size - 1)
        np.maximum.at(mask, (rows, cols), value[inside].astype(np.float32))
    mask = ndimage.gaussian_filter(mask, size / 512)
    wanted = np.maximum(image[:, :, 1], 172)  # .67 rough, as the skin beside them is about .55
    image[:, :, 1] += (wanted - image[:, :, 1]) * mask
    Image.fromarray((image + .5).clip(0, 255).astype(np.uint8)).save(path, quality=80, method=4)


def full_locks(where):
    """Thin single hairs with gaps between them read as wire. Close them into soft locks."""
    path = where / "kabir-strands-colour.webp"
    image = np.array(Image.open(path).convert("RGBA"), np.float32)
    size = image.shape[0]
    top = slice(0, size * 3 // 4)  # the hair; lashes, brows and moustache are below
    alpha = image[top, :, 3]
    wide = ndimage.maximum_filter(alpha, size=(1, size // 340))
    wide = ndimage.gaussian_filter(wide, (.5, size / 1500))
    image[top, :, 3] = np.clip(np.maximum(alpha * .6 + wide * .65, wide), 0, 255)
    for channel in range(3):
        image[top, :, channel] = ndimage.gaussian_filter(image[top, :, channel], (1, size / 700))
    Image.fromarray((image + .5).clip(0, 255).astype(np.uint8), "RGBA").save(path, quality=86, method=4)
    path = where / "kabir-strands-surface.webp"
    surface = np.array(Image.open(path).convert("RGB"), np.float32)
    surface[:, :, 1] = np.maximum(surface[:, :, 1], 158)  # rougher, so single hairs do not flash white
    Image.fromarray(surface.astype(np.uint8)).save(path, quality=80, method=4)


def finish(where):
    model, pack = where / "kabir.babylon", where / "kabir.bin"
    data = json.loads(model.read_text(encoding="utf-8"))
    [skeleton] = data["skeletons"]
    if skeleton["metadata"].get("finished"):
        print("already finished:", where)
        return []
    blob = bytearray(pack.read_bytes())
    meshes = {m["name"]: m for m in data["meshes"]}
    matte_lips(meshes["face"], blob, where)  # measured on the face before its lids move
    for name in ("face", "eyes", "strands"):
        open_eyes(meshes[name], blob)
    fuller_hair(meshes["strands"], blob)
    full_locks(where)
    at_ease(skeleton)
    skeleton["metadata"]["finished"] = 1
    model.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    pack.write_bytes(blob)
    changed = [model, pack, *(where / f"kabir-{n}.webp" for n in ("face-surface", "strands-colour", "strands-surface"))]
    print("finished:", ", ".join(f.name for f in changed))
    return changed


def record(files):
    """Bring the register's sizes and hashes up to date for the files that changed, and nothing else."""
    manifest = REPO / "docs" / "assets.json"
    text = manifest.read_text(encoding="utf-8")
    document = json.loads(text)
    now = {f"public/people/{f.name}": f.read_bytes() for f in files}

    def walk(node):
        if isinstance(node, dict):
            data = now.get(node.get("path"))
            if data is not None and "sha256" in node:
                if node.get("originalBytes") == node.get("shippedBytes"):
                    node["originalBytes"] = len(data)
                node["shippedBytes"], node["sha256"] = len(data), hashlib.sha256(data).hexdigest()
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(document)
    manifest.write_text(json.dumps(document, indent=2), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "public" / "people"
    changed = finish(folder)
    if changed and folder.resolve() == (REPO / "public" / "people").resolve():
        record(changed)
