"""Assemble one lead in Blender: body, head, eyes, hair, sewn clothes, motion and export.

Run by leads.py, one stage per call. Each stage saves <build>/<stage>.blend for the next one.
Blender axes: the character faces -Y, left hand on +X. Face data arrives in centimetres, Y up.
"""
import math
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace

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
    "kabir": dict(macro=dict(gender=1., age=.42, weight=.36, muscle=.46, height=.58, proportions=.62, cupsize=.5, firmness=.5),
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
    # Curls: how many, how long over the crown and at the sides (m), how wide the coil is and how far apart its turns are.
    "kabir": dict(fringe=.0335, curls=((250, .55, (.0015, .006)), (425, 1., (.004, .014)), (105, 1.15, (.009, .021))),
                  crown=.100, sides=.036, coil=(.0050, .0100), pitch=(.034, .054), brow=1.22, fine=(260, .62), moustache=430, seed=8),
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


def tied(pieces):
    """Hair combed back into a low knot with a tail and loose locks round the face."""
    from leads_face import scalp
    style, rng, rig, eye, to_face, spots, surface, shell, cards, corner, grown, area, roots, ear_low, ear_high = (
        pieces.style, pieces.rng, pieces.rig, pieces.eye, pieces.to_face,
        pieces.spots, pieces.surface, pieces.shell, pieces.cards, pieces.corner,
        pieces.grown, pieces.area, pieces.roots, pieces.ear_low, pieces.ear_high)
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
    return count


def curly(pieces):
    """Short messy curls: every lock leaves the scalp, coils, and falls the way its part of the head sends it."""
    style, rng, eye, spots, surface, cards = pieces.style, pieces.rng, pieces.eye, pieces.spots, pieces.surface, pieces.cards
    corner, area, ear_low, ear_high = pieces.corner, pieces.area, pieces.ear_low, pieces.ear_high
    middle = np.array([0, eye[1] + .085, eye[2] + .03])
    on_head = {"look": 1.}
    whorl = np.array([.012, eye[1] + .150, eye[2] + .115])  # where the hair turns, just off the middle at the back
    power = area * pieces.grown[corner].min(1)
    # Thicker along the temples and sideburns, where only paint would show between the locks.
    spot = spots[corner].mean(1)
    power = power * (1 + 2.6 * smooth(eye[1] + .062, eye[1] + .035, spot[:, 1]) * smooth(.045, .060, np.abs(spot[:, 0])))
    first = len(cards.faces)
    for count, share, lift in style["curls"]:
        for root in pieces.roots(count, power):
            if abs(root[0]) > .055 and (Vector(root) - pieces.shell.find_nearest(Vector(root))[0]).length > .006:
                continue
            near, normal, _, _ = surface.find_nearest(Vector(root))
            n = np.array(normal)
            up_here = float(smooth(eye[2] + .035, eye[2] + .100, root[2]))
            length = (style["sides"] + (style["crown"] - style["sides"]) * up_here) * share * rng.uniform(.72, 1.18)
            # Out of the whorl, forward over the forehead, down at the sides and nape.
            out = (root - whorl) * [1.1, 1, .25]
            out = out / (np.linalg.norm(out) + 1e-9) * up_here + np.array([0, .15, -1.]) * (1 - up_here) + rng.normal(0, .42, 3)
            out -= n * (out @ n)
            out /= np.linalg.norm(out) + 1e-9
            steps = 8 if share < .8 else round((21 if up_here > .4 else 13) * (1.25 if share > 1.1 else 1))
            rise, fine = rng.uniform(*lift), steps - 1
            here, way = root + n * .0003, out * .8 + n * (.9 if share > .8 else .45)
            spine, ups = [], []
            for i in range(steps):
                spine.append(here.copy())
                ups.append(n)
                way = way / np.linalg.norm(way)
                here = here + way * length / fine
                near, normal, _, _ = surface.find_nearest(Vector(here))
                n, gap = np.array(normal), (here - np.array(near)) @ np.array(normal)
                want = rise * (.7 + .3 * math.sin(i))
                way = way + n * np.clip((want - gap) / .012, -.55, .9) + np.array([0, 0, -2.2 / fine]) + rng.normal(0, .36 / math.sqrt(fine), 3)
                if gap < .0015:
                    here = np.array(near) + n * .0015
            spine, ups = np.array(spine), np.array(ups)
            # The coil itself, opening out from the root.
            t = np.linspace(0, 1, steps)
            ahead = np.gradient(spine, axis=0)
            ahead /= np.linalg.norm(ahead, axis=1, keepdims=True) + 1e-9
            side = np.cross(ahead, ups)
            side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
            rim = np.cross(side, ahead)
            coil = rng.uniform(*style["coil"]) * smooth(0, .30, t) * (.75 if share < .8 else 1)
            turn = rng.uniform(0, 6.28) + rng.choice([-1, 1]) * 2 * np.pi * length * t / rng.uniform(*style["pitch"])
            line = spine + side * (np.cos(turn) * coil)[:, None] + rim * ((np.sin(turn) * .8 + .8) * coil)[:, None]
            for i in range(1, steps):
                near, normal, _, _ = surface.find_nearest(Vector(line[i]))
                gap = (Vector(line[i]) - near).dot(normal)
                # Locks over the forehead hang in front of the glasses' rim, not through it.
                if gap < .0014:
                    line[i] = np.array(near + normal * .0014)
            line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
            over_ear = (line[:, 1] > ear_low[1] - .004) & (line[:, 1] < ear_high[1]) & (line[:, 2] < ear_high[2] - .006) & (np.abs(line[:, 0]) > .060)
            if over_ear.any():
                continue
            if line[:, 2].min() < eye[2] + .028 and line[line[:, 2].argmin(), 1] < eye[1] + .02:
                continue
            facing = rim * (.5 + .5 * np.sin(turn))[:, None] + ups * .8 + side * (np.cos(turn) * .55)[:, None]
            # A lock on the bare forehead is seen flat: narrow, or its bends fold over themselves.
            brow_ = line[-1, 1] < eye[1] + .035 and line[:, 2].min() < eye[2] + .085
            wide = rng.uniform(.0072, .0128) * (.55 if brow_ else 1) * np.interp(t, (0, .15, .65, 1), (.65, 1, .95, .45))
            clump, flip = CLUMPS[4 if brow_ else rng.integers(3, 7) if share > .8 else rng.integers(0, 5)], rng.random() < .5
            low = line[line[:, 2].argmin()]
            if brow_ and abs(low[0]) < .03 and low[2] < eye[2] + style.get("fringe", 0):
                continue  # one long lock alone on the forehead reads as a scratch
            cards.ribbon(line, facing, wide, clump, on_head, 1, flip, middle)
    return len(cards.faces) - first


def moustache(style, rng, ids, flat, centre, eye, surface, cards):
    """Thin and young: single hairs that part under the nose and lie towards the corners of the mouth."""
    lip = flat[ids[48:55]][:, :2]
    lip = lip[np.argsort(lip[:, 0])]
    nose = flat[ids[33]][1]
    for _ in range(style["moustache"]):
        side = rng.choice([-1, 1])
        x = side * rng.beta(1.15, 1.35) * 2.45 + rng.normal(0, .04)
        edge = np.interp(x, lip[:, 0], lip[:, 1])
        tall = np.interp(abs(x), (0, .3, 1.2, 2.5), (.45, .62, .58, .30)) * min(1, (nose - edge) / 1.0)
        a = np.array([x, edge + .24 + rng.random() ** .8 * tall])
        slope = np.interp(abs(x), (0, .5, 2.4), (1.25, .80, .62)) + rng.normal(0, .20)
        b = a + np.array([side * math.cos(slope), -math.sin(slope)]) * rng.uniform(.24, .52)
        line = []
        for t in np.linspace(0, 1, 4):
            px, py = a + (b - a) * t
            spot, normal, _, _ = surface.ray_cast(Vector(((px - centre[0]) * .01, eye[1] - .2, eye[2] + (py - centre[1]) * .01)), Vector((0, 1, 0)))
            if spot is None:
                break
            line.append((np.array(spot + normal * (.0002 + .0010 * math.sin(t * 2.6))), np.array(normal)))
        if len(line) == 4:
            cards.ribbon([p for p, _ in line], [n for _, n in line], np.array([.0007, .0009, .0008, .0004]), TUFT, {"look": 1.}, 1,
                         rng.random() < .5, None, True)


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

    pieces = SimpleNamespace(style=style, rng=rng, rig=rig, eye=eye, to_face=to_face, spots=spots, surface=surface, shell=shell, cards=cards,
                             corner=corner, grown=grown, area=area, roots=roots, ear_low=ear_low, ear_high=ear_high)
    count = (curly if "curls" in style else tied)(pieces)

    # Brows.
    hairs, slim = style.get("fine", (150, 1.))
    ids = __import__("json").loads((BUILD / "vertex_indices.json").read_text(encoding="utf-8"))["idx_to_landmark_verts"]
    for chosen in (ids[17:22], ids[22:27]):
        root, tip, _ = brow_hairs(flat[chosen][:, :2], int(chosen[0]), hairs, style.get("brow", 1.))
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
                cards.ribbon([p for p, _ in line], [n for _, n in line], np.array([.0011, .0014, .0012, .0007]) * slim, TUFT, {"look": 1.}, 1,
                             rng.random() < .5, None, True)
    if "moustache" in style:
        moustache(style, rng, ids, flat, centre, eye, surface, cards)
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
    # A T-shirt is a short kurta without side slits.
    "kabir": dict(plain=dict(ease=1.16, straight=(.226, .248), sleeve_ease=1.15, sleeve=.80, armpit=.68, slit=.845, hem=.845, neck=(.079, .026), front_drop=.082, back_drop=.018, lining=.13, follows=(.22, .38))),
}


TROUSERS = {
    "ira": dict(formal=dict(waist=.97, hem=.095, ease=((.08, .30, .48, .80), (1.40, 1.11, 1.06, 1.02))),
                casual=dict(waist=.97, hem=.075, ease=((.08, .30, .48, .80), (1.36, 1.10, 1.06, 1.02)))),
    "kabir": dict(plain=dict(waist=1.02, hem=.088, lowest=.12, tubes=True, open=.55, ease=((.08, .30, .48, .80), (1.75, 1.36, 1.22, 1.08)))),
}
SCARVES = {"ira": dict(formal=dict(wide=.44, long=1.66, x=.094, front=.68, held=.118, open=.165, pleats=5, deep=.013)), "kabir": {}}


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

    def garment(title, panels, stiff, bend, settle, mass=.18, layers=(), tubes=None):
        obj, seams = tailor.sew(title, *panels, [under, *layers], dict(gap=.008, tubes=tubes))
        pin = "pin" if "pin" in obj.vertex_groups else None
        tailor.solver(obj, 12, .3, sewing=30, gravity=0, quality=6, pin=None)
        tailor.run(obj, 30)
        gap = max((obj.data.vertices[a].co - obj.data.vertices[b].co).length for a, b in seams)
        tailor.weld(obj, seams)
        tailor.round_seams(obj, under, .005, *((2, 4) if tubes else ()))
        tailor.solver(obj, stiff, bend, self_hit=True, quality=7, mass=mass, pin=pin)
        tailor.run(obj, settle)
        moved = tailor.push_out(obj, under, .002)
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        tell(f"{title} {len(obj.data.vertices)} points, seams {gap * 1000:.0f} mm, {moved} pushed out")
        return obj

    round_ = TROUSERS[name][outfit].get("tubes", False)
    outline = tailor.trouser_outline(measures, TROUSERS[name][outfit])
    pants = garment("pants-" + outfit, [tailor.closed_panel(outline, .0095)] * 2, 16, .5, 40 if round_ else 26,
                    tubes=round_ and tailor.Tubes(measures, outline, True))
    tailor.collider(pants, .0015)
    spec = KURTAS[name][outfit]
    outline = tailor.kurta_outline(measures, spec)
    neck_x, neck_z = outline[0][0]
    curve = lambda drop: [(neck_x * math.sin(a), neck_z - drop * max(math.cos(a), 0) ** .8) for a in np.linspace(0, math.pi / 2, 9)]
    kurta = garment("kurta-" + outfit, [tailor.panel(outline, curve(spec[key]), .0085) for key in ("front_drop", "back_drop")], 14, .25, 45, layers=[pants],
                    tubes=round_ and tailor.Tubes(measures, outline, False))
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
    "kabir": dict(gait=(.74, 32, 1.), swing=.72, arm_room=.262, seat=.110, knees=.125, lap=.095, slouch=6, sink=-.004),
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


# flat: how far a curled toe is pressed down.
FLATS = dict(stem="elvs_flatshoe_pointy1", triangles=2200, flat=.42)
SHOES = {"ira": dict(formal=FLATS, casual=FLATS), "kabir": dict(plain=dict(stem="punkduck_tennis_shoes", triangles=5200, flat=0, sock=.150, cut=.093))}


# lens: half width and half height; apart: how far the lens middle sits outside the pupil.
GLASSES = {"kabir": dict(lens=(.0265, .0178), apart=.0022, bridge=.004, drop=-.0030)}
WIRED = {"kabir"}


def dress(name, outfit):
    import leads_dress
    leads_dress.dress(name, outfit, dict(kurta=KURTAS[name][outfit], trousers=TROUSERS[name][outfit], scarf=SCARVES[name].get(outfit),
                                         shoes=SHOES[name][outfit], cast=CASTS[name], **BODIES[name]))


def tube(line, radius, sides=6, wide=None, across=None):
    """A closed rod along a line; wide and across make it a flat bar instead of a round one."""
    line = np.asarray(line, dtype=float)
    ahead = np.gradient(line, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    guide = np.asarray(across if across is not None else (.13, .21, .97), dtype=float)
    side = np.cross(ahead, guide)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    over = np.cross(side, ahead)
    radius, wide = np.broadcast_to(radius, len(line)), np.broadcast_to(radius if wide is None else wide, len(line))
    turn = np.arange(sides) / sides * 2 * np.pi + np.pi / sides
    round_ = lambda f: np.sign(f) * np.abs(f) ** .6 if sides > 6 else f
    rings = [p + s * (round_(np.cos(turn)) * r)[:, None] + o * (round_(np.sin(turn)) * w)[:, None]
             for p, s, o, r, w in zip(line, side, over, radius, wide)]
    places = np.vstack([*rings, line[:1], line[-1:]])
    n, last = sides, len(line) - 1
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(last) for k in range(n)]
    faces += [((k + 1) % n, k, len(places) - 2) for k in range(n)] + [(last * n + k, last * n + (k + 1) % n, len(places) - 1) for k in range(n)]
    return places, faces


def joined(name, parts, weights):
    """Several rods as one mesh; weights gives the bone shares of a point."""
    places, faces = [], []
    for p, f in parts:
        faces += [tuple(i + len(places) for i in face) for face in f]
        places += [tuple(x) for x in p]
    import bmesh
    obj = make(name, places, faces, None)
    grid = bmesh.new()
    grid.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(grid, faces=grid.faces)
    grid.to_mesh(obj.data)
    grid.free()
    # The game paints these in one flat colour, so nothing needs to be cut apart for a texture.
    obj.data.uv_layers.new(name="atlas", do_init=False)
    for i, p in enumerate(places):
        for bone, share in weights(np.array(p)).items():
            if share > .004:
                (obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)).add([i], share, "REPLACE")
    return obj


def ear_of(spots, eye, side):
    """What stands out past the side of the head at eye level."""
    return spots[(spots[:, 0] * side > .079) & (np.abs(spots[:, 2] - eye[2]) < .05) & (spots[:, 1] > eye[1] + .045)]


def glasses(name):
    """Rectangular frames that sit on this nose and these ears."""
    look = GLASSES[name]
    rig, head = bpy.data.objects["rig"], bpy.data.objects["face"]
    spots = world_points(head)
    eyes = [np.array(base.bone_head(rig, f"eye_{s}")) for s in "lr"]
    eye = np.mean(eyes, axis=0)
    surface = BVHTree.FromPolygons([tuple(p) for p in spots], [tuple(p.vertices) for p in head.data.polygons])
    hit = lambda x, z: surface.ray_cast(Vector((x, eye[1] - .2, z)), Vector((0, 1, 0)))[0]
    bridge_z = eye[2] + look["bridge"]
    front = hit(0, bridge_z).y - .0025
    half_w, half_h = look["lens"]
    apart = abs(eyes[0][0]) + look["apart"]
    tilt, wrap = math.radians(7), .10
    lens_y = min(front + .0045, min(hit(s * x, z).y for s in (-1, 1) for x in (.018, .032, .046) for z in (eye[2] - half_h * .7, eye[2] + half_h)) - .006)
    parts = []
    turn = np.linspace(0, 2 * np.pi, 41)
    power = 4.4
    for s in (-1, 1):
        c, d = np.cos(turn), np.sin(turn)
        r = (np.abs(c) ** power + np.abs(d) ** power) ** (-1 / power)
        x = s * apart + c * r * half_w * np.where(d < 0, .955, 1)
        z = eye[2] + look["drop"] + d * r * half_h
        y = lens_y + (np.abs(x) / .07) ** 2 * wrap * .07 + (eye[2] - z) * math.tan(tilt) * 1.0
        ring = np.stack([x, y, z], 1)
        p, f = tube(ring, .00165, 8, np.interp(d, (0, .6), (.00165, .0022)), (0, 1, 0))
        parts.append((p, f))
        # The arm: from the outer top corner back over the ear, then down behind it.
        ear = ear_of(spots, eye, s)
        high = ear[ear[:, 2].argmax()]
        corner = np.array([s * (apart + half_w + .0010), lens_y + .0095, eye[2] + look["drop"] + half_h * .62])
        side_x = lambda y, z: abs(surface.ray_cast(Vector((s * .14, y, z)), Vector((-s, 0, 0)))[0].x)
        line = [corner + (0, -.004, 0), corner + (s * .0030, .002, 0)]
        for t in np.linspace(.15, 1, 8):
            y = corner[1] + (high[1] - corner[1]) * t
            z = corner[2] + (high[2] + .0015 - corner[2]) * t
            line.append(np.array([s * (max(side_x(y, z), .5 * abs(corner[0]) if t < .3 else 0) + .0030), y, z]))
        for back, down in ((.012, .004), (.021, .014), (.026, .027)):
            y, z = high[1] + back, high[2] - down
            line.append(np.array([s * (min(side_x(y, z), abs(high[0])) - .001), y, z]))
        line = np.array(line)
        # The temple widens where the cheek does; never let it cut across the skin.
        for _ in range(2):
            line[2:-1, 0] = (line[1:-2, 0] + 2 * line[2:-1, 0] + line[3:, 0]) / 4
        parts.append(tube(line, .00125, 6, np.interp(np.linspace(0, 1, len(line)), (0, .2, 1), (.0032, .0026, .0020)), (0, 0, 1)))
        # Nose pads.
        pad = np.array([s * .0078, lens_y + .006, bridge_z - .010])
        parts.append(tube([pad + (0, -.004, .004), pad, pad + (s * .0014, .001, -.006)], (.0006, .0014, .0010), 6))
    inner = apart - half_w
    xs = np.linspace(-inner, inner, 9)
    arch = np.stack([xs, lens_y - .0006 + 0 * xs, bridge_z + .0032 * (1 - (xs / inner) ** 2)], 1)
    parts.append(tube(arch, .0016, 8, .0020, (0, 0, 1)))
    return joined("frames", parts, lambda p: {"look": 1.})


def earphones(name, outfit):
    """White wired earphones: a bud in each ear, two leads that meet on the chest and one that goes to the pocket."""
    rig, head = bpy.data.objects["rig"], bpy.data.objects["face"]
    shirt = bpy.data.objects["solid"]
    spots = world_points(head)
    eye = np.mean([np.array(base.bone_head(rig, f"eye_{s}")) for s in "lr"], axis=0)
    everything = np.vstack([spots, world_points(shirt)])
    faces = [tuple(p.vertices) for p in head.data.polygons] + [tuple(i + len(spots) for i in p.vertices) for p in shirt.data.polygons]
    tree = BVHTree.FromPolygons([tuple(p) for p in everything], faces)
    neck = np.array(base.bone_head(rig, "neck_01"))
    front_y = lambda x, z: tree.ray_cast(Vector((x, eye[1] - .5, z)), Vector((0, 1, 0)))[0].y
    join = np.array([.006, 0, neck[2] - .165])
    join[1] = front_y(join[0], join[2]) - .0025
    parts = []
    for s in (-1, 1):
        ear = ear_of(spots, eye, s)
        low, high = ear.min(0), ear.max(0)
        # The ear canal: in front of the ear's middle, a little below it.
        y, z = low[1] + (high[1] - low[1]) * .30, low[2] + (high[2] - low[2]) * .42
        spot = tree.ray_cast(Vector((s * .14, y, z)), Vector((-s, 0, 0)))[0]
        bud = np.array([spot.x + s * .0010, y, z])
        parts.append(tube([bud - (s * .004, 0, 0), bud - (s * .001, 0, 0), bud + (s * .0030, -.0006, 0), bud + (s * .0050, -.0012, 0)], (.0045, .0072, .0068, .0032), 10))
        stem = [bud + (s * .0030, -.0030, -.002), bud + (s * .0036, -.0045, -.012), bud + (s * .0034, -.0050, -.022)]
        parts.append(tube(stem, (.0024, .0022, .0018), 8))
        # The lead hangs clear of the jaw, lies on the collarbone and runs to the join.
        rest = np.array([s * .056, 0, neck[2] + .004])
        rest[1] = front_y(rest[0], rest[2]) - .003
        keys = np.array([stem[-1], (stem[-1] * .55 + rest * .45) + (s * .002, -.003, 0), rest])
        from mathutils.geometry import interpolate_bezier
        line = []
        slope = np.gradient(keys, axis=0) * .33
        for a, b, u, v in zip(keys[:-1], keys[1:], slope[:-1], slope[1:]):
            line += [np.array(q) for q in interpolate_bezier(Vector(a), Vector(a + u), Vector(b - v), Vector(b), 9)][:-1]
        # On the shirt it follows the cloth.
        t = np.linspace(0, 1, 15)[:, None]
        on = rest + (join - rest) * t + np.array([s * .016, 0, 0]) * np.sin(t * np.pi) * (1 - t)
        on[:, 1] = [front_y(x, z) - .003 for x, _, z in on]
        parts.append(tube(lying(np.vstack([line, on]), tree, len(line)), .00112, 5))
    # One lead from the join down to the front pocket, slack at the belly.
    pocket = np.array([-.120, 0, world_points(shirt)[world_points(shirt)[:, 2] > .8][:, 2].min() + .035])
    t = np.linspace(0, 1, 26)
    line = np.stack([join[0] + (pocket[0] - join[0]) * t ** 2.2 + .010 * np.sin(t * 5), 0 * t, join[2] + (pocket[2] - join[2]) * t], 1)
    line[:, 1] = [front_y(x, z) - .003 for x, _, z in line]
    parts.append(tube(lying(line, tree, 0), .00100, 5))
    parts.append(tube([join + (0, -.0005, .006), join + (0, -.0005, -.006)], (.0021, .0021), 8))

    names = {g.index: g.name for g in shirt.vertex_groups}
    shirt_at = world_points(shirt)
    from mathutils.kdtree import KDTree
    cloud = KDTree(len(shirt_at))
    for i, p in enumerate(shirt_at):
        cloud.insert(Vector(p), i)
    cloud.balance()

    def weights(p):
        """Leads ride on the shirt; between ear and collar they pass smoothly from the head to the shoulders."""
        out = {}
        for _, i, d in cloud.find_n(Vector(p), 8):
            for g in shirt.data.vertices[i].groups:
                out[names[g.group]] = out.get(names[g.group], 0) + g.weight / (d + .006)
        keep = sorted(out.items(), key=lambda kv: -kv[1])[:3]
        total = sum(w for _, w in keep)
        up = float(smooth(neck[2] + .025, eye[2] - .050, p[2]))
        out = {b: w / total * (1 - up) for b, w in keep}
        out["look"] = out.get("look", 0) + up
        return out
    obj = joined("earphones", parts, weights)
    follow_seated(obj, neck[2], outfit)
    return obj


def follow_seated(obj, neck, outfit):
    """Give the lead the seated shape of the shirt it lies on."""
    from mathutils.kdtree import KDTree
    solid = bpy.data.objects["solid"]
    tag = np.load(base.LABELS / f"dress-{outfit}.npz")["light_tag"]
    blocks = solid.data.shape_keys.key_blocks
    at = np.array([tuple(v.co) for v in blocks["Basis"].data])
    to = np.array([tuple(v.co) for v in blocks["seated-kurta"].data])
    faces = [tuple(p.vertices) for p, t in zip(solid.data.polygons, tag) if t == "kurta"]
    rows = np.unique(np.array([i for f in faces for i in f]))
    cloud = KDTree(len(rows))
    for i in rows:
        cloud.insert(Vector(at[i]), int(i))
    cloud.balance()
    tree = BVHTree.FromPolygons([tuple(x) for x in to], faces)
    obj.shape_key_add(name="Basis")
    key = obj.shape_key_add(name="seated-kurta", from_mix=False)
    key.value = 0
    hem = at[rows][np.abs(at[rows][:, 0]) < .15][:, 2].min()
    here = np.array([tuple(v.co) for v in obj.data.vertices])
    move = np.zeros_like(here)
    for i, v in enumerate(obj.data.vertices):
        if v.co.z > neck:
            continue
        near = cloud.find_n(v.co, 6)
        share = np.array([1 / (d + .004) for _, _, d in near])
        place = Vector(np.array(v.co) + share @ np.array([to[k] - at[k] for _, k, _ in near]) / share.sum())
        spot, normal, _, far = tree.find_nearest(place)
        gap = (place - spot).dot(normal)
        # At the hem the shirt rolls up; the lead goes with it instead of being pushed out of the roll.
        if far < .02 and gap < .0012 and v.co.z > hem + .09:
            place = place + normal * (.0012 - gap)
        move[i] = np.array(place) - here[i]
    beside = KDTree(len(here))
    for i, p in enumerate(here):
        beside.insert(Vector(p), i)
    beside.balance()
    ring = [[k for _, k, _ in beside.find_range(Vector(p), .010)] for p in here]
    for _ in range(3):
        move = np.array([move[k].mean(0) for k in ring])
    # The last stretch slips into the fold at the lap, where a wire this thin would only fray.
    move[:, 1] += .070 * (1 - smooth(hem + .100, hem + .125, here[:, 2]))
    for i, p in enumerate(here + move):
        key.data[i].co = p


def lying(line, tree, after):
    """Lift a lead off whatever it would cut into, and let it rest on it from the given point on."""
    line = line.copy()
    for turn_ in range(3):
        for i in range(len(line)):
            near, normal, _, far = tree.find_nearest(Vector(line[i]))
            gap = (Vector(line[i]) - near).dot(normal)
            if gap < .0018 or (i > after and far < .02):
                line[i] = np.array(near + normal * .0018)
        if turn_ < 2:
            line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    return line


def extras(name, outfit):
    """Everything worn on the head or hung round the neck, once the shirt is there to lie on."""
    for key in ("frames", "earphones"):
        old = bpy.data.objects.get(key)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
    if name in GLASSES:
        print(f"frames {triangles(glasses(name))} triangles", flush=True)
    if name in WIRED:
        print(f"earphones {triangles(earphones(name, outfit))} triangles", flush=True)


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
        worn = BUILD / f"extras-{outfit}.blend"
        if name in GLASSES or name in WIRED:
            with bpy.data.libraries.load(str(worn)) as (there, here):
                here.objects = [key for key in EXTRAS if key in there.objects]
            for obj in here.objects:
                bpy.context.scene.collection.objects.link(obj)
            bpy.context.view_layer.update()
        parts = {key: bpy.data.objects[key] for key in ("face", "eyes", "strands", *EXTRAS) if key in bpy.data.objects}
        base.export_babylon(f"{name}-main", rig, None, clips, speed, parts)
        return
    rest = {b.name: rig.matrix_world @ b.matrix_local for b in rig.data.bones}
    base.export_babylon(f"{name}-{outfit}-raw", rig, None, {"idle": [rest]}, 1, {"solid": bpy.data.objects["solid"]})
    (BUILD / f"{name}-{outfit}-raw.drop").write_text(str(bpy.context.scene["drop"]))


EXTRAS = ("frames", "earphones")
PER_OUTFIT = ("cloth", "seat", "dress", "extras")
AFTER = {"body": None, "hair": "body", "cloth": "body", "seat": "cloth", "dress": "seat", "extras": "dress", "export": "dress"}
STAGES = {"body": body, "hair": hair, "cloth": cloth, "seat": seat, "dress": dress, "extras": extras, "export": export}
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
