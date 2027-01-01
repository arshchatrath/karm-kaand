"""Fit Kabir's backpack to his packed body: blender -b --factory-startup -P tools/leads_backpack.py

Takes the library's black backpack (jungle_jim, CC-BY-4.0, $KARM_ASSETS/backpack-black) and writes
public/people/kabir-backpack.json with two shapes of the same bag, plus its colour map:
  worn  pressed onto his back, with shoulder straps laid over the shirt and skinned like the shirt
  hung  as modelled, for the hook in his room
Run it again whenever his body is repacked. It reads kabir.babylon and kabir.bin.
"""
import hashlib
import json
import os
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = Path(__file__).resolve().parents[1]
ASSETS = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
PEOPLE = REPO / "public" / "people"
SOURCE = ASSETS / "backpack-black" / "backpack-black.glb"

TALL = .46        # bottom of the bag to the top of its handle, in metres
THIN = .70        # the model is a stuffed bag; a student's is flatter
TOP = 1.485       # where the handle ends up on his back
STRAP = .046      # strap width
LIFT = .007       # strap's outer face above the shirt
TORSO = ("pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "neck_01")
PATCH = (.734, .770, .746, .805)  # a plain piece of the weave in the texture (u0, u1, v0, v1 from the bottom)


def library(triangles):
    """The bag as (points, uvs, triangles) in its own axes: x to the viewer's right of the pockets, y up, z away from the back."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    bpy.context.view_layer.objects.active = obj
    count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    thin = obj.modifiers.new("thin", "DECIMATE")
    thin.ratio = triangles / count
    bpy.ops.object.modifier_apply(modifier=thin.name)
    mesh = obj.data
    mesh.calc_loop_triangles()
    world = np.array(obj.matrix_world)
    points = np.array([v.co for v in mesh.vertices]) @ world[:3, :3].T + world[:3, 3]
    # The handle runs across the bag, so its long axis is the bag's width.
    top = points[points[:, 2] > points[:, 2].max() - .06][:, :2]
    axis = np.linalg.svd(top - top.mean(0))[2][0]
    right = axis if axis[1] > 0 else -axis           # the pockets face +X in the source
    out = np.array((right[1], -right[0]))            # from the back panel to the pockets
    local = np.c_[points[:, :2] @ right, points[:, 2], points[:, :2] @ out]
    loops = mesh.uv_layers.active.data
    seen, verts, uvs, tris = {}, [], [], []
    for tri in mesh.loop_triangles:
        corner = []
        for vertex, loop in zip(tri.vertices, tri.loops):
            uv = tuple(np.round(loops[loop].uv, 5))
            key = vertex, uv
            if key not in seen:
                seen[key] = len(verts)
                verts.append(local[vertex])
                uvs.append(uv)
            corner.append(seen[key])
        tris.append(corner)
    image = next(i for i in bpy.data.images if i.size[0] > 8)
    return np.array(verts), np.array(uvs), np.array(tris), image


def colour(image, where):
    """The source map is strongly green; a black bag should read as black beside his navy shirt."""
    w, h = image.size
    pixels = np.array(image.pixels[:], np.float32).reshape(h, w, 4)
    grey = pixels[:, :, :3] @ np.array((.3, .55, .15), np.float32)
    pixels[:, :, :3] = grey[:, :, None] + (pixels[:, :, :3] - grey[:, :, None]) * .3
    pixels[:, :, :3] = pixels[:, :, :3] * .92
    out = bpy.data.images.new("bag", w, h, alpha=True)
    out.pixels = pixels.ravel()
    out.filepath_raw, out.file_format = str(where), "WEBP"
    out.save(quality=86)


def kabir():
    """His shirt mesh in the bind pose: points, triangles, and a weight for every bone."""
    data = json.loads((PEOPLE / "kabir.babylon").read_text(encoding="utf-8"))
    blob = (PEOPLE / "kabir.bin").read_bytes()
    mesh = next(m for m in data["meshes"] if m["name"] == "solid")
    take = lambda key, kind, wide: np.frombuffer(blob, kind, mesh[key][1], mesh[key][0]).reshape(-1, wide)
    points = take("positions", "<f4", 3).astype(float) + mesh["position"]
    normals = take("normals", "<f4", 3).astype(float)
    tris = take("indices", "<u4", 3).astype(int)
    names = [b["name"] for b in data["skeletons"][0]["bones"]]
    weights = np.zeros((len(points), len(names)))
    np.add.at(weights, (np.arange(len(points))[:, None], take("matricesIndices", "u1", 4)), take("matricesWeights", "<f4", 4))
    # Which way round his triangles go, so the bag's match.
    face = np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]])
    turn = np.sign((face * normals[tris].sum(1)).sum(1).mean())
    return mesh, points, tris, weights, names, turn


def wind(points, tris, turn, outward):
    """Point every triangle the way the rest of him does."""
    face = np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]])
    wrong = np.sign((face * outward).sum(1).sum()) != turn
    return tris[:, ::-1] if wrong else tris


def normals_of(points, tris, turn):
    face = np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]]) * turn
    # Copies of a point along a texture seam share one normal.
    _, place = np.unique(np.round(points, 5), axis=0, return_inverse=True)
    place = place.ravel()
    total = np.zeros((place.max() + 1, 3))
    for k in range(3):
        np.add.at(total, place[tris[:, k]], face)
    total = total[place]
    return total / np.maximum(np.linalg.norm(total, axis=1), 1e-12)[:, None]


class Torso:
    def __init__(self, points, tris, weights, names):
        core = weights[:, [names.index(n) for n in TORSO]].sum(1)
        self.tris = tris[(core[tris] > .55).all(1) & (points[tris][:, :, 1] > .9).all(1)]
        self.points, self.weights = points, weights
        self.tree = BVHTree.FromPolygons([Vector(p) for p in points], self.tris.tolist())
        self.used = np.unique(self.tris)

    def skin(self, origin, way):
        """The outermost point of the torso along a ray from inside him."""
        origin, way = Vector(origin), Vector(way).normalized()
        found, start = None, origin
        for _ in range(12):
            at = self.tree.ray_cast(start, way)[0]
            if at is None or (at - origin).length > .45:
                break
            found, start = at, at + way * .002
        return None if found is None else np.array(found)

    def weigh(self, point):
        """Bone weights of the shirt right under a point, softened over the nearest few vertices."""
        gap = np.linalg.norm(self.points[self.used] - point, axis=1)
        near = np.argsort(gap)[:6]
        share = 1 / (gap[near] + .004) ** 2
        return share @ self.weights[self.used[near]] / share.sum()


def back_line(torso):
    """How far back his shirt reaches at each height, as a smooth line the bag can rest on."""
    p = torso.points[torso.used]
    heights = np.linspace(.95, 1.55, 61)
    reach = []
    for y in heights:
        band = p[(np.abs(p[:, 1] - y) < .025) & (np.abs(p[:, 0]) < .09)]
        reach.append(band[:, 2].max() if len(band) else -1)
    reach = np.array(reach)
    # A stiff bag bridges the hollow of the back rather than following it in.
    wide = np.array([reach[max(0, i - 2):i + 3].max() for i in range(len(reach))])
    smooth = np.convolve(np.pad(wide, 4, mode="edge"), np.ones(9) / 9, "valid")
    return lambda y: np.interp(y, heights, smooth)


def resample(points, step):
    gaps = np.linalg.norm(np.diff(points, axis=0), axis=1)
    at = np.r_[0, np.cumsum(gaps)]
    want = np.linspace(0, at[-1], max(2, int(at[-1] / step) + 1))
    return np.c_[tuple(np.interp(want, at, points[:, k]) for k in range(3))]


def strap_path(torso, side, panel):
    """From the top of the bag, over one shoulder, down the chest, under the arm and back to the bag."""
    route = [np.array((side * .062, TOP - .085, panel(TOP - .085) + .012))]
    # Over the shoulder, sweeping from behind, across the top, to the front.
    for i, angle in enumerate(np.linspace(62, -84, 14)):
        share = min(1, i / 6)
        x = side * (.072 + .030 * share)
        a = np.radians(angle)
        hit = torso.skin((x, 1.34, .012), (0, np.cos(a), np.sin(a)))
        if hit is not None:
            route.append(hit)
    # Down the front of the chest. He faces -z.
    for y, x in ((1.31, .105), (1.27, .110), (1.23, .117)):
        hit = torso.skin((side * x, y, .02), (0, 0, -1))
        if hit is not None:
            route.append(hit)
    # Round the ribs under the arm to the bottom corner of the bag.
    for angle, y in ((48, 1.19), (66, 1.165), (84, 1.14), (102, 1.125), (120, 1.11), (138, 1.10), (150, 1.095)):
        a = np.radians(angle)
        hit = torso.skin((0, y, .01), (side * np.sin(a), 0, -np.cos(a)))
        if hit is not None:
            route.append(hit)
    route.append(np.array((side * .095, 1.10, panel(1.10) + .02)))
    line = resample(np.array(route), .018)
    for _ in range(6):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    return line


def ribbon(torso, line):
    """A padded band along the path: outer face and two edges, lying on the shirt."""
    normals = []
    for point in line:
        at, normal, _, _ = torso.tree.find_nearest(Vector(point))
        out = np.array(normal)
        # Face away from the middle of his body, whatever the triangle says.
        from_core = point - np.array((0, min(point[1], 1.33), .01))
        if out @ from_core < 0:
            out = -out
        normals.append(out)
    normals = np.array(normals)
    for _ in range(8):
        normals[1:-1] = (normals[:-2] + 2 * normals[1:-1] + normals[2:]) / 4
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    # Keep the middle of the band clear of the shirt after smoothing.
    for i, point in enumerate(line):
        hit = torso.skin(point - normals[i] * .09, normals[i])
        if hit is not None and 0 < i < len(line) - 1 and (hit - point) @ normals[i] > -.002:
            line[i] = hit + normals[i] * .002
    along = np.gradient(line, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    across = np.cross(along, normals)
    across /= np.linalg.norm(across, axis=1)[:, None]
    for i in range(1, len(across)):
        if across[i] @ across[i - 1] < 0:
            across[i] = -across[i]
    rails = []
    for offset, lift in ((-.5, .0), (-.38, LIFT), (.0, LIFT * 1.25), (.38, LIFT), (.5, .0)):
        rail = line + across * offset * STRAP + normals * lift
        # Each edge finds the shirt for itself, so a wide band does not cut into a curve.
        for i in range(1, len(rail) - 1):
            hit = torso.skin(rail[i] - normals[i] * .09, normals[i])
            if hit is not None:
                depth = (rail[i] - hit) @ normals[i]
                need = lift + .0025
                if -.03 < depth < need:
                    rail[i] += normals[i] * (need - depth)
        rails.append(rail)
    points = np.concatenate(rails)
    n, wide = len(line), len(rails)
    u0, u1, v0, v1 = PATCH
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    fold = 1 - np.abs((run / .055) % 2 - 1)  # back and forth along the patch, so nothing stretches
    uvs = np.array([(u0 + (u1 - u0) * k / (wide - 1), v0 + (v1 - v0) * fold[i]) for k in range(wide) for i in range(n)])
    tris = []
    for k in range(wide - 1):
        for i in range(n - 1):
            a, b, c, d = k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i
            tris += [(a, b, c), (a, c, d)]
    tris = np.array(tris)
    outward = np.tile(normals, (wide, 1))[tris].sum(1)
    return points, uvs, tris, outward


def pack():
    mesh, body, body_tris, body_weights, names, turn = kabir()
    torso = Torso(body, body_tris, body_weights, names)
    local, uvs, tris, image = library(4200)
    low, high = local[:, 1].min(), local[:, 1].max()
    size = TALL / (high - low)

    # On the hook: the whole bag, straps and all, standing on y = 0 like the prop it replaces.
    hung = (local - (0, low, 0)) * size
    hung[:, 2] -= hung[:, 2].mean()
    hung[:, 0] -= (hung[:, 0].min() + hung[:, 0].max()) / 2
    hung = hung * (-1, 1, 1)

    # On his back: its own straps are pressed flat into the back panel, where he hides them.
    y = (local[:, 1] - high) * size + TOP
    x = -(local[:, 0] - np.median(local[:, 0])) * size
    # Where the back panel lies at each height, read down the middle, which no strap crosses.
    middle = local[np.abs(local[:, 0] - np.median(local[:, 0])) < .05]
    levels = np.linspace(-.38, .29, 24)
    behind = np.array([middle[np.abs(middle[:, 1] - level) < .025][:, 2].min() for level in levels])
    rear = local[:, 2] - np.interp(local[:, 1], levels, behind)
    # Anything behind the panel is the model's own strap: tuck it inside the bag.
    depth = np.where(rear < -.008, .02, np.maximum(rear, 0)) * size * THIN
    y = np.maximum(y, TOP - TALL + .012)  # and the strap tails that hang below it
    panel = back_line(torso)
    worn = np.c_[x, y, panel(y) + .001 + depth]

    points, coords, faces, weights = [worn], [uvs], [], []
    outward = worn[tris].mean(1) - np.array((0, TOP - .23, panel(TOP - .23) + .075))
    faces.append(wind(worn, tris, turn, outward))
    # The bag rides with his upper back; its lower end gives a little with the spine.
    rigid = np.zeros((len(worn), len(names)))
    share = np.clip((y - 1.10) / .22, 0, 1) * .6 + .4
    rigid[:, names.index("spine_03")] = share
    rigid[:, names.index("spine_02")] = 1 - share
    weights.append(rigid)
    at = len(worn)
    for side in (-1, 1):
        line = strap_path(torso, side, panel)
        p, uv, t, out = ribbon(torso, line)
        points.append(p)
        coords.append(uv)
        faces.append(wind(p, t, turn, out) + at)
        own = np.array([torso.weigh(q) for q in p])
        # Where a strap meets the bag it moves with the bag, so no gap opens.
        ends = line[[0, -1]]
        gap = np.minimum(*(np.linalg.norm(p - e, axis=1) for e in ends))
        hold = np.clip(1 - gap / .07, 0, 1)[:, None]
        bag = np.zeros_like(own)
        s = np.clip((p[:, 1] - 1.10) / .22, 0, 1) * .6 + .4
        bag[:, names.index("spine_03")] = s
        bag[:, names.index("spine_02")] = 1 - s
        weights.append(own * (1 - hold) + bag * hold)
        at += len(p)

    points, coords, faces, weights = map(np.concatenate, (points, coords, faces, weights))
    bones = np.argsort(-weights, axis=1)[:, :4]
    top = np.take_along_axis(weights, bones, 1)
    top /= top.sum(1)[:, None]

    def shape(p, uv, t, sign):
        return dict(positions=np.round(p - (mesh["position"] if sign == "worn" else 0), 5).ravel().tolist(),
                    normals=np.round(normals_of(p, t, turn), 3).ravel().tolist(),
                    uvs=np.round(uv, 5).ravel().tolist(), indices=t.ravel().tolist())

    hang = wind(hung, tris, turn, hung[tris].mean(1) - (0, TALL / 2, 0))
    out = dict(worn=shape(points, coords, faces, "worn") | dict(
        matricesIndices=bones.ravel().tolist(), matricesWeights=np.round(top, 4).ravel().tolist()),
        hung=shape(hung, uvs, hang, "hung"))
    (PEOPLE / "kabir-backpack.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    colour(image, PEOPLE / "kabir-backpack-colour.webp")
    print(f"backpack: {len(faces)} triangles worn, {len(hang)} hung, {len(points)} vertices")
    record()


def record():
    """This bag's rows in the register and the credits."""
    manifest, book = REPO / "docs" / "assets.json", REPO / "public" / "CREDITS.txt"
    url = "https://sketchfab.com/3d-models/3f584ae6b16e45c8ae69081f4609d75a"
    rows = []
    for name, channel in (("kabir-backpack.json", "fitted mesh"), ("kabir-backpack-colour.webp", "Diffuse")):
        data = (PEOPLE / name).read_bytes()
        rows.append(dict(
            name="Small Black Backpack", channel=channel, authors={"jungle_jim": "Model"}, source=url, url=url,
            buildScript="tools/leads_backpack.py", license="CC-BY-4.0", attribution=True, redistribution=True,
            originalBytes=SOURCE.stat().st_size, sourceSha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            shippedBytes=len(data), resolution="1K" if name.endswith("webp") else "", chapter="01",
            path=f"public/people/{name}", sha256=hashlib.sha256(data).hexdigest(),
            modifications="simplified; straps refitted as new bands over the character's shoulders and skinned; colour desaturated"))
    document = json.loads(manifest.read_text(encoding="utf-8"))
    ours = {r["path"] for r in rows}
    document["assets"] = [a for a in document["assets"] if a["path"] not in ours] + rows
    manifest.write_text(json.dumps(document, indent=2), encoding="utf-8", newline="\n")
    text = book.read_text(encoding="utf-8")
    entry = f'"Small Black Backpack" by jungle_jim, {url}'
    heading = "Kabir's fitted backpack, prepared by tools/leads_backpack.py"
    if heading not in text:
        book.write_text(text.rstrip("\n") + f"\n\n{heading}\n\n{entry}\nLicence: CC BY 4.0, http://creativecommons.org/licenses/by/4.0/\n"
                        "Changes: simplified, straps refitted to the character, recoloured.\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    pack()
