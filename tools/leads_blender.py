"""Assemble one lead in Blender: body, head, eyes, hair, sewn clothes, motion and export.

Run by leads.py, one stage per call. Each stage saves <build>/<stage>.blend for the next one.
Blender axes: the character faces -Y, left hand on +X. Face data arrives in centimetres, Y up.
"""
import math
from pathlib import Path
import sys
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

import people_blender as base
from people_blender import HumanService, TargetService, activate, smooth, triangles

BUILD = base.LABELS
SKIN_PARTS = ("M_Face", "M_BackHead", "M_GumsTongue", "M_Teeth")
BODIES = {
    "ira": dict(macro=dict(gender=0., age=.5, weight=.27, muscle=.38, height=.53, proportions=.6, cupsize=.40, firmness=.6),
                race=dict(caucasian=.6, asian=.2, african=.2)),
}
IRIS_RADIUS, IRIS_SHARE, VIEW_ANGLE = .0059, .20, None


def world_points(obj):
    n = len(obj.data.vertices)
    flat = np.empty(n * 3)
    obj.data.vertices.foreach_get("co", flat)
    m = np.array(obj.matrix_world)
    return flat.reshape(n, 3) @ m[:3, :3].T + m[:3, 3]


def make(name, places, faces, uvs=None, smooth_shade=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(p) for p in places], [], [tuple(int(i) for i in f if i >= 0) for f in faces])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if uvs is not None:
        layer = mesh.uv_layers.new(name="atlas")
        layer.data.foreach_set("uv", np.asarray(uvs, dtype=np.float32).ravel())
    mesh.polygons.foreach_set("use_smooth", [smooth_shade] * len(mesh.polygons))
    return obj


def add_shapes(obj, keys, deltas):
    obj.shape_key_add(name="Basis")
    rest = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", rest)
    for key, delta in zip(keys, deltas):
        if np.abs(delta).max() < 1e-5:
            continue
        shape = obj.shape_key_add(name=str(key), from_mix=False)
        shape.value = 0
        shape.data.foreach_set("co", rest + delta.ravel().astype(np.float32))


def copy_weights(source, target):
    """Skin the target like the nearest point of the source surface."""
    activate(target)
    for group in source.vertex_groups:
        if group.name in base_bones(source) and group.name not in target.vertex_groups:
            target.vertex_groups.new(name=group.name)
    mod = target.modifiers.new("weights", "DATA_TRANSFER")
    mod.object = source
    mod.use_vert_data = True
    mod.data_types_verts = {"VGROUP_WEIGHTS"}
    mod.vert_mapping = "POLYINTERP_NEAREST"
    bpy.ops.object.datalayout_transfer(modifier=mod.name)
    bpy.ops.object.modifier_apply(modifier=mod.name)


def base_bones(obj):
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    return set(rig.data.bones.keys())


def rigid(obj, bone):
    obj.vertex_groups.new(name=bone).add(range(len(obj.data.vertices)), 1, "REPLACE")


def ball(places):
    """Centre and radius of the sphere through the given points."""
    a = np.c_[2 * places, np.ones(len(places))]
    x, *_ = np.linalg.lstsq(a, (places ** 2).sum(1), rcond=None)
    return x[:3], math.sqrt(x[3] + x[:3] @ x[:3])


def eye_centre(data):
    """Midpoint between the eyes, in the face model's own centimetres."""
    shells = [np.unique(data["quads"][data["mats"] == m]) for m in ("M_ScleraLeft", "M_ScleraRight")]
    return np.mean([ball(data["neutral"][ids[ids >= 0]])[0] for ids in shells], axis=0)


def eyeball(side, places, faces):
    """One eye as a single shell: the clear dome is pressed in to the iris, but keeps the dome's shine."""
    used, index = np.unique(faces[faces >= 0], return_inverse=True)
    spots = places[used]
    front = spots[:, 1].min()
    centre, radius = ball(spots[spots[:, 1] > front + .0045])
    rel = spots - centre
    angle = np.arccos(np.clip(-rel[:, 1] / np.linalg.norm(rel, axis=1), -1, 1))
    limit = math.asin(IRIS_RADIUS / radius)
    spread = np.minimum(angle / limit * IRIS_SHARE, .495)
    way = np.stack([rel[:, 0], rel[:, 2]], 1)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    uv = .5 + way * spread[:, None]
    uv = uv * .5 + (0 if side == "r" else .5, .5)
    grid = np.full(faces.shape, -1)
    grid[faces >= 0] = index
    obj = make("eye_" + side, spots, grid)
    normals = np.array([tuple(v.normal) for v in obj.data.vertices])
    if (normals * rel).sum() < 0:
        raise ValueError("eye faces point inwards")
    rim = -radius * math.cos(limit)
    inside = angle < limit * .985
    share = np.clip(1 - angle / limit, 0, 1)
    pressed = spots.copy()
    pressed[inside, 1] = centre[1] + rim + .00042 * smooth(0, .16, share[inside]) - .00012 * share[inside]
    obj.data.vertices.foreach_set("co", pressed.astype(np.float32).ravel())
    layer = obj.data.uv_layers.new(name="atlas")
    corners = np.empty(len(obj.data.loops), dtype=int)
    obj.data.loops.foreach_get("vertex_index", corners)
    layer.data.foreach_set("uv", uv[corners].astype(np.float32).ravel())
    # A gentle dome over the iris keeps the catch light where a cornea would put it.
    dome = rel / np.linalg.norm(rel, axis=1, keepdims=True)
    obj.data.normals_split_custom_set_from_vertices([tuple(n) for n in dome])
    rigid(obj, "eye_" + side)
    return obj, Vector(centre)


def body(name):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    spec = BODIES[name]
    detail = TargetService.get_default_macro_info_dict()
    detail.update(spec["macro"], race=spec["race"])
    figure = HumanService.create_human(macro_detail_dict=detail)
    rig = HumanService.add_builtin_rig(figure, "game_engine")
    figure.name, rig.name = "body", "rig"
    activate(figure)
    bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    bpy.context.view_layer.update()
    for obj in (figure, rig):
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = world
        activate(obj)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    groups = {g.name: g.index for g in figure.vertex_groups}
    member = lambda n: [v.index for v in figure.data.vertices if any(g.group == groups[n] and g.weight > .5 for g in v.groups)]
    spots = world_points(figure)
    eye = np.mean([spots[member(f"helper-{s}-eye")].mean(0) for s in "lr"], axis=0)
    helpers = set(range(len(spots))) - set(member("body"))
    import bmesh
    grid = bmesh.new()
    grid.from_mesh(figure.data)
    grid.verts.ensure_lookup_table()
    bmesh.ops.delete(grid, geom=[grid.verts[i] for i in helpers], context="VERTS")
    grid.to_mesh(figure.data)
    grid.free()
    for modifier in list(figure.modifiers):
        figure.modifiers.remove(modifier)

    data = np.load(BUILD / "face.npz")
    flat, quads, mats = data["neutral"], data["quads"], data["mats"]
    centre = eye_centre(data)
    turn = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * .01
    place = turn(flat - centre) + (0, eye[1], eye[2])
    # Below the throat the bust settles onto the body, so clothes and joints fit one surface.
    skin = BVHTree.FromPolygons([tuple(p) for p in world_points(figure)], [tuple(p.vertices) for p in figure.data.polygons])
    neck = base.bone_head(rig, "neck_01")
    for i in np.unique(quads[np.isin(mats, SKIN_PARTS[:2])]):
        share = 1 - float(smooth(neck.z - .030, neck.z + .035, place[i, 2]))
        if share > 0:
            near, normal, _, _ = skin.find_nearest(Vector(place[i]))
            place[i] = Vector(place[i]).lerp(near + normal * .0006, share)

    from leads_face import atlas_uv
    uv = atlas_uv(data["vt"], data["uvi"], mats)
    morphs = turn(data["morphs"])

    def part(title, choose):
        faces = quads[choose]
        used, index = np.unique(faces[faces >= 0], return_inverse=True)
        grid = np.full(faces.shape, -1)
        grid[faces >= 0] = index
        print(title, len(used), flush=True)
        obj = make(title, place[used], grid, uv[choose][faces >= 0])
        add_shapes(obj, data["keys"], morphs[:, used])
        return obj

    head = part("face", np.isin(mats, SKIN_PARTS))
    copy_weights(figure, head)
    teeth = np.unique(quads[np.isin(mats, SKIN_PARTS[2:])])
    order = np.unique(quads[np.isin(mats, SKIN_PARTS)])
    inner = [int(i) for i in np.searchsorted(order, teeth)]
    for group in list(head.vertex_groups):
        group.add(inner, float(group.name == "head"), "REPLACE")
    lashes = part("lashes", mats == "M_EyeLashes")
    rigid(lashes, "head")
    tears = part("tears", mats == "M_LacrimalFluid")
    for loop in tears.data.uv_layers["atlas"].data:
        loop.uv = (loop.uv.x % 1 * .4 + .05, loop.uv.y % 1 * .4 + .05)
    rigid(tears, "head")
    left, at_left = eyeball("l", place, quads[mats == "M_ScleraLeft"])
    right, at_right = eyeball("r", place, quads[mats == "M_ScleraRight"])
    base.face_bones(rig, at_left, at_right)
    for obj in (left, right, tears):
        for key in ("eye_l", "eye_r", "look"):
            if key not in obj.vertex_groups:
                obj.vertex_groups.new(name=key)
    activate(tears, left, right)
    bpy.ops.object.join()
    tears.name = "eyes"
    print(f"{name}: face {triangles(head)}, eyes {triangles(tears)}, lashes {triangles(lashes)}, "
          f"top {world_points(head)[:, 2].max():.3f} m, floor {world_points(figure)[:, 2].min():.4f}", flush=True)


class Cards:
    """Collects textured ribbons: places, normals, texture spots, bone weights and face-shape offsets."""

    def __init__(self):
        self.places, self.normals, self.uvs, self.faces, self.weights, self.follow = [], [], [], [], [], []

    def ribbon(self, spine, up, widths, tile, weights, reach=1., flip=False, round_to=None, follow=False):
        """tile is (left, bottom, width, height) on the strand sheet; up holds the outward direction per point."""
        spine, up = np.asarray(spine), np.asarray(up)
        ahead = np.gradient(spine, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True) + 1e-12
        side = np.cross(ahead, up)
        side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-12
        facing = np.cross(side, ahead)
        lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(spine, axis=0), axis=1))]
        first, n = len(self.places), len(spine)
        for i in range(n):
            t = lengths[i] / lengths[-1]
            for edge in (-1, 1):
                p = spine[i] + side[i] * edge * widths[i] / 2
                self.places.append(p)
                normal = facing[i] + side[i] * edge * .35
                if round_to is not None:
                    away = p - round_to
                    normal = normal * .55 + away / np.linalg.norm(away) * .45
                self.normals.append(normal / np.linalg.norm(normal))
                u = .5 + edge * (.5 if not flip else -.5)
                self.uvs.append((tile[0] + tile[2] * u, tile[1] + tile[3] * (.004 + .992 * t * reach)))
                self.weights.append(weights(p) if callable(weights) else weights)
                self.follow.append(follow)
        for i in range(n - 1):
            a = first + 2 * i
            self.faces.append((a, a + 1, a + 3, a + 2))

    def build(self, name):
        obj = make(name, self.places, self.faces)
        layer = obj.data.uv_layers.new(name="atlas")
        for loop, uv in zip(obj.data.loops, layer.data):
            uv.uv = self.uvs[loop.vertex_index]
        for polygon in obj.data.polygons:
            if polygon.normal.dot(Vector(self.normals[polygon.vertices[0]])) < 0:
                polygon.flip()
        obj.data.update()
        obj.data.normals_split_custom_set_from_vertices([tuple(n) for n in self.normals])
        for i, pulls in enumerate(self.weights):
            for bone, share in pulls.items():
                if share > .004:
                    (obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)).add([i], share, "REPLACE")
        return obj


CLUMPS = [(i / 8, .25, 1 / 8, .75) for i in range(8)]
LASH, TUFT, BABY, TIE = (0, 0, .25, .25), (.25, 0, .25, .25), (.5, 0, .25, .25), (.78, .03, .19, .19)
STYLES = {
    # part: where the hair divides (m, her left is +); knot: height below the eyes and gap behind the skull.
    "ira": dict(part=.010, knot=(-.028, .010), tail=.29, layers=((290, (.014, .020), (0, 3), (.0006, .0022), 9),
                                                                  (280, (.009, .015), (1, 5), (.0020, .0045), 9),
                                                                  (110, (.006, .010), (5, 8), (.0040, .0075), 8)), seed=4),
}


def lashes_on_sheet(lashes):
    """Keep two upper layers and one lower, and lay lash clusters along each strip."""
    import bmesh
    grid = bmesh.new()
    grid.from_mesh(lashes.data)
    uv = grid.loops.layers.uv["atlas"]
    drop = [f for f in grid.faces if not any(low < np.mean([l[uv].uv.y % 1 for l in f.loops]) < low + .15 for low in (.84, .67, .33))]
    bmesh.ops.delete(grid, geom=drop, context="FACES")
    for face in grid.faces:
        spots = [l[uv].uv.copy() for l in face.loops]
        row = np.mean([s.y % 1 for s in spots])
        low = next(q for q in (.848, .682, .346) if q <= row)
        along = [((s.x % 1) % .5 - .011) / .478 * 9 for s in spots]
        cell = math.floor(np.mean(along))
        odd = (cell * 7 + int(low * 100)) % 2
        for loop, s, a in zip(face.loops, spots, along):
            u = min(max(a - cell, 0), 1)
            out = min(max((s.y % 1 - low) / .14, 0), 1)
            # The lower strip is stored tip first, and its lashes are shorter.
            out = min((1 - out) * 1.35, 1) if low < .4 else out
            loop[uv].uv = (LASH[0] + LASH[2] * (1 - u if odd else u), LASH[1] + LASH[3] * out)
    grid.to_mesh(lashes.data)
    grid.free()


def skull(head, eye):
    """The head without ears as one smooth closed surface, so hair passes over the ears."""
    import bmesh
    spots = world_points(head)
    group = head.vertex_groups["look"].index if "look" in head.vertex_groups else head.vertex_groups["head"].index
    owned = np.array([any(g.group == group and g.weight > .6 for g in v.groups) for v in head.data.vertices])
    limit = np.interp(spots[:, 2] - eye[2], (-.10, -.02, .03, .12), (.066, .0715, .0745, .080))
    keep = owned & (np.abs(spots[:, 0]) < limit) & (spots[:, 2] > eye[2] - .045)
    grid = bmesh.new()
    for p in spots[keep]:
        grid.verts.new(p)
    bmesh.ops.convex_hull(grid, input=grid.verts)
    bmesh.ops.delete(grid, geom=[v for v in grid.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(grid, faces=grid.faces)
    mesh = bpy.data.meshes.new("skull")
    grid.to_mesh(mesh)
    grid.free()
    return BVHTree.FromPolygons([tuple(v.co) for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons])


def hair(name):
    from leads_face import brow_hairs, scalp
    style = STYLES[name]
    rng = np.random.default_rng(style["seed"])
    head, lashes = bpy.data.objects["face"], bpy.data.objects["lashes"]
    rig = bpy.data.objects["rig"]
    eye = np.mean([base.bone_head(rig, f"eye_{s}") for s in "lr"], axis=0)
    data = np.load(BUILD / "face.npz")
    flat = data["neutral"]
    centre = eye_centre(data)
    to_face = lambda p: np.stack([p[..., 0], p[..., 2] - eye[2], -(p[..., 1] - eye[1])], -1) * 100 + centre
    spots = world_points(head)
    faces = [tuple(p.vertices) for p in head.data.polygons]
    surface = BVHTree.FromPolygons([tuple(p) for p in spots], faces)
    shell = skull(head, eye)
    cards = Cards()

    # Roots: random points over the scalp, thinning at the hairline.
    corner = np.array([f[:3] for f in faces] + [(f[0], f[2], f[3]) for f in faces if len(f) == 4])
    grown = scalp(to_face(spots), .25)
    area = np.linalg.norm(np.cross(spots[corner[:, 1]] - spots[corner[:, 0]], spots[corner[:, 2]] - spots[corner[:, 0]]), axis=1)

    def roots(count, power):
        picks = rng.choice(len(corner), count, p=power / power.sum())
        a, b = np.sort(rng.random((2, count)), axis=0)
        w = np.stack([a, b - a, 1 - b], 1)
        return (spots[corner[picks]] * w[..., None]).sum(1)

    # The ears: what sticks out past the smooth skull at eye height.
    auricle = np.array([p for p in spots if abs(p[0]) > .062 and abs(p[2] - eye[2]) < .045
                        and (Vector(p) - shell.find_nearest(Vector(p))[0]).length > .005 and p[1] > eye[1] + .03])
    ear_low, ear_high = auricle.min(0), auricle.max(0)
    print("ears", np.round(ear_low - eye, 3), np.round(ear_high - eye, 3), flush=True)

    knot_z = eye[2] + style["knot"][0]
    hit = shell.ray_cast(Vector((0, .5, knot_z)), Vector((0, -1, 0)))[0]
    knot = np.array([0, hit.y + style["knot"][1], knot_z])
    middle = np.array([0, eye[1] + .085, eye[2] + .03])
    on_head = {"look": 1.}

    def flow(root, lift, steps, spray, stop=.0, split=.45):
        """Walk from the root over the skull to the knot; split is how strongly it leaves the parting sideways."""
        way, up, here = [], [], root.copy()
        near, normal, _, _ = shell.find_nearest(Vector(root))
        total = np.linalg.norm(knot - root)
        side = 1 if root[0] > style["part"] else -1
        fine = 40
        for i in range(fine + 1):
            t = i / fine
            near, normal, _, _ = shell.find_nearest(Vector(here))
            skin = np.array(near)
            n = np.array(normal)
            if n @ (skin - middle) < 0:
                n = -n
            # Hair gathered at the back still stands a little off the crown.
            volume = .0085 * float(smooth(eye[1] + .025, eye[1] + .095, here[1])) * max(0, n[2]) ** 1.2 * math.sin(math.pi * min(1, t * 1.05 + .28))
            rise = (lift + volume) * min(1, t * 5) * (1 - .45 * t) + .0006
            hold = min(1, t * 6)
            if here[2] > eye[2] + .040:
                # The simple skull can lie under the real scalp up here; hair starts from whichever is higher.
                real, out, _, _ = surface.find_nearest(Vector(skin))
                sunk = (real - Vector(skin)).dot(out)
                if sunk > 0:
                    skin = np.array(real)
            on = (skin + n * rise) * hold + (root + n * .0004) * (1 - hold)
            way.append(on)
            up.append(n)
            gap = knot - here
            if np.linalg.norm(gap) < .012:
                break
            # In front of the ears hair runs back, not down; it only sinks to the knot behind them.
            behind = float(smooth(eye[1] + .055, eye[1] + .125, here[1]))
            pull = gap * [1, 1, behind] + [side * split * .035 * (1 - behind), .05 * (1 - behind), -.012 * (1 - behind)]
            pull = pull / np.linalg.norm(pull)
            # Off the parting first, then round the side of the head.
            top = max(0, n[2]) ** 1.5 * max(0, 1 - t * 1.7)
            pull = pull + np.array([side * 1.35 * top * split, .15 * top, -.15 * top]) + spray * (1 - t) * .5
            pull -= n * (pull @ n)
            here = here + pull / (np.linalg.norm(pull) + 1e-9) * total * 1.28 / fine
        way.append(knot + rng.normal(0, .0022, 3))
        up.append(up[-1])
        way, up = np.array(way), np.array(up)
        # Tied-back hair passes over the top of the ear, never through it.
        window = smooth(ear_low[1] - .034, ear_low[1] - .006, way[:, 1]) * (1 - smooth(ear_high[1] - .010, ear_high[1] + .014, way[:, 1]))
        raised = np.maximum(ear_high[2] + rng.uniform(-.006, .016) - way[:, 2], 0) * window * (np.abs(way[:, 0]) > .045)
        for i in np.nonzero(raised > 1e-4)[0]:
            near, normal, _, _ = shell.find_nearest(Vector(way[i] + [0, 0, raised[i]]))
            way[i] = np.array(near + normal * (lift * .6 + .0012))
        along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
        ask = np.linspace(0, along[-1] * (1 - stop), steps)
        return (np.stack([np.interp(ask, along, way[:, k]) for k in range(3)], 1),
                np.stack([np.interp(ask, along, up[:, k]) for k in range(3)], 1))

    def bare(spine):
        """True when a card would lie across the forehead or temple instead of growing back from it."""
        ahead = spine[2:][spine[2:, 1] < eye[1] + .055]
        return len(ahead) > 0 and scalp(to_face(ahead), .3).min() < .30

    middle_of = spots[corner].mean(1)
    crest = 1 + 4.6 * smooth(eye[1] + .075, eye[1] + .015, middle_of[:, 1]) + 1.6 * np.exp(-((middle_of[:, 0] - style["part"]) / .014) ** 2)
    power = area * grown[corner].min(1) * crest
    for count, width, tiles, lift, steps in style["layers"]:
        for root in roots(count, power):
            # Nothing grows on or right behind the ear.
            if abs(root[0]) > .055 and (Vector(root) - shell.find_nearest(Vector(root))[0]).length > .006:
                continue
            if abs(root[0]) > .060 and root[2] < eye[2] + .014 + rng.normal(0, .006) and eye[1] + .055 < root[1] < eye[1] + .125:
                continue
            spine, up = flow(root, rng.uniform(*lift), steps, rng.normal(0, .35, 3))
            if bare(spine):
                continue
            t = np.linspace(0, 1, steps)
            # Fine cards at the hairline, broad ones behind.
            narrow = .42 + .58 * float(smooth(.45, 1.0, scalp(to_face(root), .8)))
            wide = narrow * rng.uniform(*width) * np.interp(t, (0, .12, .6, 1), (.75, 1, .95, .42))
            tile = CLUMPS[rng.integers(tiles[0], tiles[1])]
            cards.ribbon(spine, up, wide, tile, on_head, .93, rng.random() < .5, middle)
    edge = scalp(to_face(spots), .5)
    # The front is combed straight back, so its cards run the whole way over the crown.
    front = area * grown[corner].min(1) * (np.abs(middle_of[:, 0] - style["part"]) < .042) * (middle_of[:, 2] > eye[2] + .055) * (middle_of[:, 1] < eye[1] + .060)
    front *= 1 + 5 * np.exp(-((edge[corner].min(1) - .6) / .35) ** 2)  # mostly along the hairline itself
    for root in roots(style.get("front", 150), front):
        root = np.array(surface.find_nearest(Vector(root + [0, rng.uniform(-.004, .009), 0]))[0])
        spine, up = flow(root, rng.uniform(.0012, .0050), 9, rng.normal(0, .16, 3) + [(root[0] - style["part"]) * 6, 0, 0], split=0)
        if not bare(spine):
            cards.ribbon(spine, up, rng.uniform(.006, .012) * np.interp(np.linspace(0, 1, 9), (0, .12, .6, 1), (.55, 1, .95, .42)),
                         CLUMPS[rng.integers(1, 6)], on_head, .93, rng.random() < .5, middle)
    # Baby hair: short wisps along the hairline that never reach the knot.
    rim = area * (np.exp(-((edge - .42) / .22) ** 2) * (edge > .12))[corner].min(1)
    rim *= (spots[corner[:, 0], 2] > eye[2] - .03) & (np.abs(spots[corner[:, 0], 0]) < .072)
    for root in roots(330, rim):
        spine, up = flow(root, rng.uniform(.0008, .003), 5, rng.normal(0, .35, 3) * [1, .3, .6], rng.uniform(.70, .88), .12)
        if bare(spine):
            continue
        cards.ribbon(spine, up, np.full(5, rng.uniform(.006, .012)), BABY if rng.random() < .6 else CLUMPS[7], on_head, .95,
                     rng.random() < .5, middle)
    count = len(cards.faces)

    # Loose locks round the face: out of the front hairline, over the cheekbone, in towards the jaw.
    for side, forward, length, sway, tiles in ((1, .020, .150, .010, (5, 6)), (1, .034, .115, -.006, (6, 7)), (1, .012, .185, .012, (6, 7)),
                                               (-1, .024, .135, .009, (5, 6)), (-1, .038, .165, -.008, (6, 7)), (-1, .014, .100, .010, (6, 7)),
                                               (1, .052, .090, .012, (7, 8)), (-1, .055, .120, .014, (7, 8))):
        goal = Vector((side * (.050 + forward * .35), eye[1] + forward, eye[2] + .052 - forward * .25))
        root = np.array(surface.find_nearest(goal)[0])
        for copy in range(5):
            n = 11
            t = np.linspace(0, 1, n)
            off = rng.normal(0, .0013, 3)
            loose = rng.uniform(.4, 1.6)
            line = np.stack([root[0] + side * (.014 * np.sin(np.minimum(t * 1.5, 1) * np.pi * .5) - .012 * t ** 2) + sway * np.sin(t * 5 + copy * .12) * t * loose,
                             root[1] + .012 * t - .010 * np.sin(t * np.pi) + .004 * np.sin(t * 7 + copy),
                             root[2] - length * (1 - .07 * copy) * t ** 1.12 + .004 * np.sin(np.minimum(t * 5, np.pi))], 1) + off
            for i in range(n):  # Never through the skin.
                near, normal, _, _ = surface.find_nearest(Vector(line[i]))
                gap = (Vector(line[i]) - near).dot(normal)
                if gap < .0035:
                    line[i] = np.array(near + normal * .0035)
            up = np.array([[side * .8, -.6, .05]] * n) + rng.normal(0, .25, 3)
            cards.ribbon(line, up, np.interp(t, (0, .2, .7, 1), (.004, .007, .008, .007)) * rng.uniform(.5, 1.1),
                         CLUMPS[rng.integers(*tiles)], on_head, 1, rng.random() < .5, None)

    # The tie and the tail behind it.
    shoulder = base.bone_head(rig, "neck_01")[2]
    back = BVHTree.FromPolygons([tuple(p) for p in world_points(bpy.data.objects["body"])],
                                [tuple(p.vertices) for p in bpy.data.objects["body"].data.polygons])

    def tail_weights(p):
        low = float(smooth(knot[2] - .03, shoulder - .02, p[2]))
        return {"look": 1 - low, "neck_01": low * (1 - low) * 1.2, "spine_03": low * low + low * (1 - low) * -.2}

    turns = np.linspace(0, 2 * np.pi, 13)
    for ring in range(3):
        across = np.stack([.0135 * np.cos(turns), .004 + .003 * ring + 0 * turns, .0125 * np.sin(turns)], 1)
        circle = knot + across + [0, .002, 0]
        cards.ribbon(circle, np.stack([np.cos(turns), 0 * turns, np.sin(turns)], 1), np.full(13, .0048), TIE, on_head, 1)
    for i in range(130):
        n, t = 13, np.linspace(0, 1, 13)
        angle, r = rng.uniform(0, 2 * np.pi), math.sqrt(rng.random())
        length = style["tail"] * rng.uniform(.62, 1.0) * (1 - .15 * r)
        fan = np.interp(t, (0, .12, .5, 1), (.009, .017, .024, .013)) * r
        wave = .006 * np.sin(t * 7 + 1.1 * math.cos(angle)) * t
        line = np.stack([knot[0] + np.cos(angle) * fan * 1.15 + wave + rng.normal(0, .004) * t,
                         knot[1] + .006 + .040 * np.sin(np.minimum(t * 3.2, 1) * np.pi * .5) - .012 * t + np.sin(angle) * fan * .75,
                         knot[2] + .012 * np.sin(np.minimum(t * 6, np.pi)) - length * np.maximum(t - .05, 0) ** 1.08], 1)
        for k in range(n):
            near, normal, _, _ = back.find_nearest(Vector(line[k]))
            gap = (Vector(line[k]) - near).dot(normal)
            want = .014 + .012 * (1 + math.sin(angle)) * r
            if k > 3 and gap < want:
                line[k] = np.array(near + normal * want)
        up = np.stack([np.full(n, math.cos(angle) * .8), np.full(n, .5 + .5 * math.sin(angle)), np.full(n, .15)], 1) + rng.normal(0, .2, 3)
        wispy = rng.random() < .18
        cards.ribbon(line, up, rng.uniform(.010, .017) * np.interp(t, (0, .15, .7, 1), (.55, 1, 1, .6)),
                     CLUMPS[rng.integers(5, 8) if wispy else rng.integers(0, 5)], tail_weights, 1, rng.random() < .5,
                     knot + np.array([0, .0, -.1]))

    # Brows.
    ids = __import__("json").loads((BUILD / "vertex_indices.json").read_text(encoding="utf-8"))["idx_to_landmark_verts"]
    for chosen in (ids[17:22], ids[22:27]):
        root, tip, _ = brow_hairs(flat[chosen][:, :2], int(chosen[0]), 150)
        for a, b in zip(root, tip):
            line = []
            for t in np.linspace(0, 1, 4):
                x, y = a + (b - a) * 1.12 * t
                start = Vector(((x - centre[0]) * .01, eye[1] - .2, eye[2] + (y - centre[1]) * .01))
                spot, normal, _, _ = surface.ray_cast(start, Vector((0, 1, 0)))
                if spot is None:
                    break
                line.append((np.array(spot + normal * (.0002 + .0011 * math.sin(t * 2.4))), np.array(normal)))
            if len(line) == 4:
                cards.ribbon([p for p, _ in line], [n for _, n in line], np.array([.0011, .0014, .0012, .0007]), TUFT, on_head, 1,
                             rng.random() < .5, None, True)
    obj = cards.build("strands")

    # Brow hairs ride on the skin when the face moves.
    from mathutils.kdtree import KDTree
    cloud = KDTree(len(spots))
    for i, p in enumerate(spots):
        cloud.insert(Vector(p), i)
    cloud.balance()
    blocks = head.data.shape_keys.key_blocks
    rest = np.empty(len(spots) * 3, dtype=np.float32)
    blocks[0].data.foreach_get("co", rest)
    riding = np.array(cards.follow)
    near = [cloud.find(Vector(p))[1] for p in np.array(cards.places)[riding]]
    keys, deltas = [], []
    for block in blocks[1:]:
        now = np.empty_like(rest)
        block.data.foreach_get("co", now)
        delta = np.zeros((len(cards.places), 3), dtype=np.float32)
        delta[riding] = (now - rest).reshape(-1, 3)[near]
        keys.append(block.name)
        deltas.append(delta)
    add_shapes(obj, keys, deltas)
    lashes_on_sheet(lashes)
    if "look" not in lashes.vertex_groups:
        lashes.vertex_groups["head"].name = "look"
    activate(obj, lashes)
    bpy.ops.object.join()
    print(f"{name}: strands {triangles(obj)} triangles, {count} quads on the head", flush=True)


KURTAS = {
    "ira": dict(
        formal=dict(ease=1.07, sleeve_ease=1.17, sleeve=1.42, slit=.80, hem=.47, flare=-.034, neck=(.067, .034), front_drop=.100, back_drop=.022),
        casual=dict(ease=1.18, sleeve_ease=1.26, sleeve=1.12, slit=.78, hem=.52, flare=.004, neck=(.071, .034), front_drop=.088, back_drop=.022)),
}


TROUSERS = {
    "ira": dict(formal=dict(waist=.97, hem=.095, ease=((.08, .30, .48, .80), (1.40, 1.11, 1.06, 1.02))),
                casual=dict(waist=.97, hem=.075, ease=((.08, .30, .48, .80), (1.36, 1.10, 1.06, 1.02)))),
}
SCARVES = {"ira": dict(formal=dict(wide=.44, long=1.66, x=.094, front=.68, held=.118, open=.165, pleats=5, deep=.013))}


def under_layer(figure):
    """The body as cloth feels it: small shapes evened out."""
    obj = figure.copy()
    obj.data = figure.data.copy()
    obj.name = "under"
    bpy.context.scene.collection.objects.link(obj)
    group = obj.vertex_groups.new(name="even")
    spots = world_points(obj)
    chest = base.bone_head(bpy.data.objects["rig"], "spine_03")[2]
    group.add([i for i, p in enumerate(spots) if chest - .10 < p[2] < chest + .17 and abs(p[0]) < .17 and p[1] < 0], 1, "REPLACE")
    mod = obj.modifiers.new("even", "SMOOTH")
    mod.factor, mod.iterations, mod.vertex_group = .5, 170, "even"
    activate(obj)
    bpy.ops.object.modifier_apply(modifier="even")
    return obj


def cloth(name, outfit):
    import time

    import leads_cloth as tailor
    figure, rig = bpy.data.objects["body"], bpy.data.objects["rig"]
    under = under_layer(figure)
    measures = tailor.Measures(under, rig)
    bpy.context.scene.render.fps = 25
    tailor.collider(under)
    begun = time.time()

    def tell(what):
        print(f"{outfit}: {what}, {time.time() - begun:.0f}s", flush=True)

    def garment(title, panels, stiff, bend, settle, mass=.18, layers=()):
        obj, seams = tailor.sew(title, *panels, [under, *layers], dict(gap=.008))
        pin = "pin" if "pin" in obj.vertex_groups else None
        tailor.solver(obj, 12, .3, sewing=30, gravity=0, quality=6, pin=None)
        tailor.run(obj, 30)
        gap = max((obj.data.vertices[a].co - obj.data.vertices[b].co).length for a, b in seams)
        tailor.weld(obj, seams)
        tailor.round_seams(obj, under, .005)
        tailor.solver(obj, stiff, bend, self_hit=True, quality=7, mass=mass, pin=pin)
        tailor.run(obj, settle)
        moved = tailor.push_out(obj, under, .002)
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        tell(f"{title} {len(obj.data.vertices)} points, seams {gap * 1000:.0f} mm, {moved} pushed out")
        return obj

    outline = tailor.trouser_outline(measures, TROUSERS[name][outfit])
    pants = garment("pants-" + outfit, [tailor.closed_panel(outline, .0095)] * 2, 16, .5, 26)
    tailor.collider(pants, .0015)
    spec = KURTAS[name][outfit]
    outline = tailor.kurta_outline(measures, spec)
    neck_x, neck_z = outline[0][0]
    curve = lambda drop: [(neck_x * math.sin(a), neck_z - drop * max(math.cos(a), 0) ** .8) for a in np.linspace(0, math.pi / 2, 9)]
    kurta = garment("kurta-" + outfit, [tailor.panel(outline, curve(spec[key]), .0085) for key in ("front_drop", "back_drop")], 14, .25, 45, layers=[pants])
    wrap = SCARVES[name].get(outfit)
    if wrap:
        tailor.collider(kurta, .002, 12)
        tree = BVHTree.FromPolygons([tuple(v.co) for v in kurta.data.vertices], [tuple(p.vertices) for p in kurta.data.polygons])
        shawl = tailor.scarf("dupatta-" + outfit, tree, wrap)
        tailor.solver(shawl, 9, .12, self_hit=True, quality=7, mass=.12, gravity=.35)
        tailor.run(shawl, 12)
        # Now it lies on the shoulder: pin it there and let both ends hang.
        n, top = shawl["columns"], shawl["top"]
        top = max(range(top - 12, top + 13), key=lambda i: sum(shawl.data.vertices[i * n + j].co.z for j in range(n)))
        shawl.vertex_groups.new(name="pin").add(range((top - 3) * n, (top + 4) * n), .95, "REPLACE")
        tailor.solver(shawl, 9, .12, self_hit=True, pin="pin", quality=7, mass=.14)
        tailor.run(shawl, 60)
        shawl.data.polygons.foreach_set("use_smooth", [True] * len(shawl.data.polygons))
        tell(f"dupatta {len(shawl.data.vertices)} points")


CASTS = {
    "ira": dict(gait=(.70, 32, 1.), swing=.62, arm_room=.243, seat=.105, knees=.085, lap=.113, slouch=0),
}


def key_pose(rig, now, frame):
    """Write one frame of world matrices as local keys."""
    for bone in rig.pose.bones:
        up = bone.parent.name if bone.parent else None
        rest = rig.matrix_world @ rig.data.bones[bone.name].matrix_local
        local = (rig.matrix_world @ rig.data.bones[up].matrix_local).inverted() @ rest if up else rest
        change = ((now[up] @ local) if up else local).inverted() @ now[bone.name]
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = change.to_quaternion()
        bone.location = change.translation
        bone.keyframe_insert("rotation_quaternion", frame=frame)
        bone.keyframe_insert("location", frame=frame)


def seat(name, outfit):
    """Let the finished clothes follow her down onto a chair, and keep how they fell."""
    import time

    import leads_cloth as tailor
    import leads_motion
    begun = time.time()
    rig, under = bpy.data.objects["rig"], bpy.data.objects["under"]
    pants, kurta = bpy.data.objects["pants-" + outfit], bpy.data.objects["kurta-" + outfit]
    wrap = bpy.data.objects.get("dupatta-" + outfit)
    # Her hands wait above the lap, so the cloth lies on the thighs and the hands later lie on the cloth.
    clips, *_ = leads_motion.poses(name, rig, CASTS[name] | {"lap": .24})
    pose = clips["sit"][0]
    # Then they come down onto it and press the dupatta flat under the arm.
    laid = leads_motion.poses(name, rig, CASTS[name] | {"lap": CASTS[name]["lap"] + .006})[0]["sit"][0]
    down, still, total = 34, 64, 94
    key_pose(rig, {b.name: rig.matrix_world @ b.matrix_local for b in rig.data.bones}, 1)
    key_pose(rig, pose, down)
    key_pose(rig, pose, still)
    key_pose(rig, laid, total - 8)
    follow = lambda obj: setattr(obj.modifiers.new("rig", "ARMATURE"), "object", rig)
    for obj in filter(None, (pants, kurta, wrap)):
        copy_weights(under, obj)
    for obj in (under, pants):
        follow(obj)
        activate(obj)
        bpy.ops.object.modifier_move_to_index(modifier="rig", index=0)
    # The chair comes up under the thighs once she is down.
    hips = pose["pelvis"].translation
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, hips.y - .04, -.3))
    chair = bpy.context.view_layer.objects.active
    chair.name = "chair"
    chair.scale = (.44, .50, .06)
    for frame, z in ((down, .10), (down + 24, leads_motion.SEAT - .034)):
        chair.location.z = z
        chair.keyframe_insert("location", frame=frame)
    tailor.collider(chair, .002)
    falling = [obj for obj in (kurta, wrap) if obj]
    for obj in falling:
        stay = bpy.data.objects.new("stay", obj.data.copy())
        bpy.context.scene.collection.objects.link(stay)
        title, obj.name = obj.name, obj.name.replace(outfit, "seated")
        stay.name = title
    before = [np.array([tuple(v.co) for v in obj.data.vertices]) for obj in falling]
    for mod in list(kurta.modifiers):
        kurta.modifiers.remove(mod)
    tailor.solver(kurta, 14, .25, self_hit=True, quality=8, mass=.18)
    if wrap:
        tailor.collider(kurta, .002, 12)
        follow(wrap)
        tailor.solver(wrap, 8, .08, self_hit=True, pin="pin", quality=8, mass=.12)
    for obj, a, b in zip(falling, before, tailor.run(falling, total)):
        print(f"{obj.name}: moved up to {np.linalg.norm(b - a, axis=1).max():.2f} m, {time.time() - begun:.0f}s", flush=True)
    bpy.context.scene["seated_frame"] = total


SHOES = {"ira": dict(formal="elvs_flatshoe_pointy1", casual="elvs_flatshoe_pointy1")}


def dress(name, outfit):
    import leads_dress
    leads_dress.dress(name, outfit, dict(kurta=KURTAS[name][outfit], trousers=TROUSERS[name][outfit], scarf=SCARVES[name].get(outfit),
                                         shoes=SHOES[name][outfit], cast=CASTS[name], **BODIES[name]))


def export(name, outfit, whole):
    """Raw files for leads.py to thin out and pack: the clothes of one outfit, or the head, eyes, hair and every clip."""
    import leads_motion
    rig = bpy.data.objects["rig"]
    if whole == "main":
        clips, speed, slide = leads_motion.poses(name, rig, CASTS[name])
        # The game stands a person's marker at the feet and expects seated hips on the chair behind it.
        for now in {id(now): now for key in ("sit", "sittalk") for now in clips[key]}.values():
            for bone, matrix in now.items():
                if bone != "Root":
                    matrix.translation.y += leads_motion.CHAIR_BACK
        parts = {key: bpy.data.objects[key] for key in ("face", "eyes", "strands")}
        base.export_babylon(f"{name}-main", rig, None, clips, speed, parts)
        return
    rest = {b.name: rig.matrix_world @ b.matrix_local for b in rig.data.bones}
    base.export_babylon(f"{name}-{outfit}-raw", rig, None, {"idle": [rest]}, 1, {"solid": bpy.data.objects["solid"]})
    (BUILD / f"{name}-{outfit}-raw.drop").write_text(str(bpy.context.scene["drop"]))


PER_OUTFIT = ("cloth", "seat", "dress")
AFTER = {"body": None, "hair": "body", "cloth": "body", "seat": "cloth", "dress": "seat", "export": "dress"}
STAGES = {"body": body, "hair": hair, "cloth": cloth, "seat": seat, "dress": dress, "export": export}
if __name__ == "__main__":
    stage, *rest = base.names
    try:
        if AFTER[stage]:
            source = "hair" if rest[2:] == ["main"] else AFTER[stage]
            before = "-".join([source, *(rest[1:2] if source in PER_OUTFIT else ())])
            bpy.ops.wm.open_mainfile(filepath=str(BUILD / f"{before}.blend"))
        STAGES[stage](*rest)
        if stage != "export":
            bpy.ops.wm.save_as_mainfile(filepath=str(BUILD / f"{'-'.join([stage, *rest[1:]])}.blend"), compress=False)
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
