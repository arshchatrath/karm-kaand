"""Cut flat garment panels to a body's measurements, sew them on with Blender's cloth solver, keep the pattern.

Pattern coordinates are metres on the flat cloth, so weave, seams and prints follow the real grain, and the
same coordinates link the fine simulated cloth to the light game mesh.
"""
import math

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import numpy as np

from people_blender import activate, smooth


def girth(points):
    """Tape measure round a slice of points already in the slice plane."""
    pts = sorted(map(tuple, points))
    if len(pts) < 3:
        return 0

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    ring = np.array(half(pts) + half(pts[::-1]))
    return np.linalg.norm(ring - np.roll(ring, 1, 0), axis=1).sum()


class Measures:
    def __init__(self, body, rig):
        n = len(body.data.vertices)
        flat = np.empty(n * 3)
        body.data.vertices.foreach_get("co", flat)
        self.p = flat.reshape(n, 3)
        names = {g.index: g.name for g in body.vertex_groups}
        arm = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
        self.arm = np.array([sum(g.weight for g in v.groups if names[g.group].startswith(arm)) > .5 for v in body.data.vertices])
        joint = lambda b: np.array(rig.matrix_world @ rig.data.bones[b].head_local)
        self.shoulder, self.elbow, self.wrist, self.neck = (joint(b) for b in ("upperarm_l", "lowerarm_l", "hand_l", "neck_01"))
        self.hip, self.knee, self.ankle = (joint(b) for b in ("thigh_l", "calf_l", "foot_l"))

    def torso(self, z, legs=False):
        near = (np.abs(self.p[:, 2] - z) < .012) & ~self.arm
        return girth(self.p[near][:, :2])

    def sleeve(self, t):
        """Girth at t along the arm: 0 shoulder, 1 elbow, 2 wrist."""
        a, b = (self.shoulder, self.elbow) if t < 1 else (self.elbow, self.wrist)
        way = (b - a) / np.linalg.norm(b - a)
        spot = a + (b - a) * (t % 1 if t < 2 else 1)
        rel = self.p - spot
        near = (np.abs(rel @ way) < .012) & self.arm & (self.p[:, 0] > 0)
        side = np.cross(way, (0, 1, 0))
        side /= np.linalg.norm(side)
        return girth(np.stack([rel[near] @ side, rel[near] @ np.cross(way, side)], 1))


def kurta_outline(m, spec):
    """Half pattern of a kurta or T-shirt (the left side), from the neck point clockwise. Returns points and the kind of edge that follows each."""
    ease = spec["ease"]
    neck_x, neck_z = spec["neck"][0], m.neck[2] + spec["neck"][1]
    out = []
    line = lambda pts, kind: out.extend((np.array(p, dtype=float), kind) for p in pts)
    axis = (m.elbow - m.shoulder)[[0, 2]]
    axis /= np.linalg.norm(axis)
    up = np.array([-axis[1], axis[0]])
    upper = np.linalg.norm(m.elbow - m.shoulder)
    lower = np.linalg.norm(m.wrist - m.elbow)
    top = lambda t: (m.shoulder[[0, 2]] + axis * (upper * min(t, 1) + lower * max(t - 1, 0)))
    half = lambda t: m.sleeve(max(t, .35)) / 4 * spec["sleeve_ease"]
    reach = spec["sleeve"]
    # Over the shoulder and down the outside of the sleeve.
    line([(neck_x, neck_z)], "shoulder")
    line([m.shoulder[[0, 2]] + up * (half(.35) * .92) + axis * .02], "shoulder")
    for t in np.linspace(.35, reach, 6):
        line([top(t) + up * half(t)], "shoulder")
    out[-1] = (out[-1][0], "cuff")
    for t in np.linspace(reach, spec.get("armpit", .74), 6):
        line([top(t) - up * half(t)], "under")
    # The armhole curves into the side seam.
    chest = out[-1][0][1] - .028
    levels = np.linspace(chest, spec["slit"], 9)
    for z in levels:
        if "straight" in spec:  # half widths under the arm and at the hem
            line([(np.interp(z, (spec["hem"], chest), spec["straight"][::-1]), z)], "side")
            continue
        line([(min(max(m.torso(z) / 4 * ease, m.torso(z + .06) / 4 * ease * .93), out[-1][0][0] + .02), z)], "side")
    if spec["slit"] <= spec["hem"]:
        out[-1] = (out[-1][0], "hem")
        return out
    out[-1] = (out[-1][0], "slit")
    flare = out[-1][0][0]
    for z in np.linspace(spec["slit"], spec["hem"], 5)[1:]:
        line([(flare + spec["flare"] * (spec["slit"] - z) / (spec["slit"] - spec["hem"]), z)], "slit")
    out[-1] = (out[-1][0], "hem")
    return out


def dense(points, kinds, step):
    """Even samples along an outline, one kind per sample."""
    spots, tags = [], []
    for (a, b, kind) in zip(points, np.roll(points, -1, 0), kinds):
        n = max(1, int(round(np.linalg.norm(b - a) / step)))
        for i in range(n):
            spots.append(a + (b - a) * i / n)
            tags.append(kind)
    return np.array(spots), tags


def panel(outline, neck, step, seed=1):
    """Triangulate a whole panel from its half outline. neck lists the neckline points from the centre out."""
    half = np.array([p for p, _ in outline])
    kinds = [k for _, k in outline]
    left = [(-p[0], p[1]) for p in half[::-1]]
    ring = np.vstack([half, left, [(-x, z) for x, z in neck[::-1][1:-1]], neck[:-1]])
    return fill(ring, kinds + [*kinds[:-1][::-1], "neck"] + ["neck"] * (2 * len(neck) - 3), step, seed)


def fill(ring, tags, step, seed=1):
    spots, marks = dense(ring, tags, step)
    low, high = ring.min(0), ring.max(0)
    rows = np.arange(low[1], high[1], step * .866)
    inner = [(x + (i % 2) * step / 2, z) for i, z in enumerate(rows) for x in np.arange(low[0], high[0], step)]
    inner = np.array(inner) + np.random.default_rng(seed).normal(0, step * .06, (len(inner), 2))
    inside = np.zeros(len(inner), dtype=bool)
    gap = np.full(len(inner), 1e9)
    for a, b in zip(spots, np.roll(spots, -1, 0)):
        gap = np.minimum(gap, np.hypot(*(inner - a).T))
        crosses = (a[1] > inner[:, 1]) != (b[1] > inner[:, 1])
        inside ^= crosses & (inner[:, 0] < (b[0] - a[0]) * (inner[:, 1] - a[1]) / (b[1] - a[1] + 1e-15) + a[0])
    inner = inner[inside & (gap > step * .62)]
    everything = [Vector(p) for p in np.vstack([spots, inner])]
    border = [list(range(len(spots)))]
    out, _, faces, origin, *_ = delaunay_2d_cdt(everything, [], border, 1, 1e-7)
    assert len(out) == len(everything), "pattern points merged"
    faces = [f for f in faces]
    # Same winding everywhere: facing the viewer at -Y.
    fixed = []
    for f in faces:
        a, b, c = (out[i] for i in f[:3])
        fixed.append(tuple(f) if (b - a).cross(c - a) > 0 else tuple(f[::-1]))
    return np.array([tuple(p) for p in out]), fixed, marks


def trouser_outline(m, spec):
    """Half pattern of straight trousers: waist centre, out, down the side, round the hem and up the inside leg."""
    out = [(np.array([0., spec["waist"]]), "waist")]
    crotch = m.hip[2] - .085

    def leg(z):
        z = max(z, spec.get("lowest", 0))  # below this the tape would run round the foot
        for band in (.012, .024, .040):  # long shins have few points, so look a little further there
            near = (np.abs(m.p[:, 2] - z) < band) & ~m.arm & (m.p[:, 0] > 0)
            if near.sum() >= 8:
                break
        t = np.clip((m.hip[2] - z) / (m.hip[2] - m.ankle[2]), 0, 1)
        return girth(m.p[near][:, :2]) / 4 * np.interp(z, spec["ease"][0], spec["ease"][1]), m.hip[0] + (m.ankle[0] - m.hip[0]) * t

    for z in np.linspace(spec["waist"], crotch, 6):
        out.append((np.array([m.torso(z) / 4 * spec["ease"][1][-1], z]), "side"))
    downs = np.linspace(crotch - .04, spec["hem"], 9)
    for z in downs:
        half, middle = leg(z)
        out.append((np.array([middle + half, z]), "side"))
    out[-1] = (out[-1][0], "hem")
    for z in downs[::-1]:
        half, middle = leg(z)
        out.append((np.array([max(middle - half, .004), z]), "inseam"))
    out.append((np.array([0., crotch - .012]), "inseam"))
    return out


def closed_panel(outline, step):
    """A panel whose half outline starts and ends on the centre line."""
    half = np.array([p for p, _ in outline])
    kinds = [k for _, k in outline]
    ring = np.vstack([half, half[1:-1][::-1] * [-1, 1]])
    return fill(ring, kinds[:-1] + kinds[:-1][::-1], step)


SEWN = {"shoulder", "under", "side", "inseam"}


def lay(points, faces, tree, sign, gap):
    """Depth for a panel resting on the body: on the skin where there is some, level with its middle beyond the outline."""
    depth, middle, known = np.zeros(len(points)), np.zeros(len(points)), np.zeros(len(points), dtype=bool)
    for i, (x, z) in enumerate(points):
        a = tree.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0]
        b = tree.ray_cast(Vector((x, 1, z)), Vector((0, -1, 0)))[0]
        if a is not None and b is not None:
            known[i], depth[i], middle[i] = True, (a.y if sign < 0 else b.y) + sign * gap, (a.y + b.y) / 2
    inside = np.nonzero(known)[0]
    for i in np.nonzero(~known)[0]:
        near = inside[np.argmin(((points[inside] - points[i]) ** 2).sum(1))]
        beyond = abs(points[i][0]) > np.abs(points[inside][np.abs(points[inside][:, 1] - points[i][1]) < .02][:, 0]).max(initial=0)
        # Between the legs the panel spans from thigh to thigh; outside the body it turns the corner.
        depth[i] = middle[near] + sign * .004 if beyond else depth[near] + sign * .012
    floor = depth.copy()
    pairs = np.array([(f[k], f[(k + 1) % len(f)]) for f in faces for k in range(len(f))])
    count = np.bincount(pairs.ravel(), minlength=len(points))
    for _ in range(25):
        total = np.bincount(pairs[:, 0], depth[pairs[:, 1]], len(points)) + np.bincount(pairs[:, 1], depth[pairs[:, 0]], len(points))
        eased = total / np.maximum(count, 1)
        depth = np.where(known, np.minimum(eased, floor) if sign < 0 else np.maximum(eased, floor), eased)
    return depth


class Tubes:
    """Starts a garment as round tubes exactly as wide as its pattern. Two flat panels would keep a ridge along the seams for good."""

    def __init__(self, m, outline, legs):
        self.legs = legs
        rows = lambda kinds: np.array(sorted((p[1], p[0]) for p, k in outline if k in kinds))
        self.outer = rows({"side", "hem"})
        if legs:
            inner = np.array(sorted((p[1], p[0]) for p, k in outline if k == "inseam"))
            self.inner = np.vstack([[(self.outer[0, 0], inner[0, 1])], inner])
            self.crotch = outline[-1][0][1]
        self.top = self.outer[-1, 0]
        levels, middles = np.linspace(self.outer[0, 0], self.top, 24), []
        for z in levels:
            near = ~m.arm
            if legs:
                near = near & (m.p[:, 0] > 0)
            y = m.p[near & (np.abs(m.p[:, 2] - max(z, .12)) < .03), 1]
            middles.append((y.min() + y.max()) / 2)
        self.levels, self.middles = levels, np.convolve(np.pad(middles, 2, "edge"), np.ones(5) / 5, "valid")

    def ring(self, u, w, y, sign, flat):
        """Pattern distance u of a half width w on an ellipse with the same way round; flat is width over depth."""
        b = 2 * w / np.pi / np.sqrt((flat ** 2 + 1) / 2)
        turn = np.clip(u / w, -1, 1) * np.pi / 2
        return b * flat * np.sin(turn), y + sign * b * np.cos(turn)

    def place(self, points, depth, sign):
        x, z = points.T
        w, y = np.interp(z, *self.outer.T), np.interp(z, self.levels, self.middles)
        tx, ty = self.ring(x, w, y, sign, 1.6 if self.legs else 1.45)
        if self.legs:
            low = np.interp(z, *self.inner.T)
            middle, half = (w + low) / 2, np.maximum((w - low) / 2, .02)
            side = np.where(x < 0, -1, 1)
            lx, ly = self.ring(np.abs(x) - middle, half, y, sign, np.interp(z, (self.crotch - .30, self.crotch), (1., 1.15)))
            # At the top both legs meet in the middle.
            reach = self.ring(half, half, y, sign, np.interp(z, (self.crotch - .30, self.crotch), (1., 1.15)))[0]
            middle = middle + (low + reach - middle) * smooth(self.crotch - .22, self.crotch, z)
            share = smooth(self.crotch - .03, self.crotch + .15, z)
            return np.stack([side * (middle + lx) * (1 - share) + tx * share, ly * (1 - share) + ty * share, z], 1)
        share = 1 - smooth(self.top - .13, self.top - .01, z)
        return np.stack([x + (tx - x) * share, depth + (ty - depth) * share, z], 1)


def together(objects):
    """One searchable surface out of everything already worn."""
    spots, faces = [], []
    for obj in objects:
        first = len(spots)
        spots += [tuple(v.co) for v in obj.data.vertices]
        faces += [tuple(i + first for i in p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(spots, faces)


def sew(name, front, back, layers, spec):
    """Hang both panels, pull the seams shut, weld them and let the cloth settle."""
    (fp, ff, marks), (bp, bf, back_marks) = front, back
    n = len(fp)
    # Both rings start at the neck point and end with the neckline, so sewn border points share their number.
    shared = marks.index("neck") if "neck" in marks else len(marks)
    assert marks[:shared] == back_marks[:shared]
    ring = [i for i, k in enumerate(marks) if k != "neck"]
    tree = together(layers)
    place = []
    for points, own, sign in ((fp, ff, -1), (bp, bf, 1)):
        depth = lay(points, own, tree, sign, spec["gap"])
        place += [tuple(p) for p in (spec["tubes"].place(points, depth, sign) if spec.get("tubes") else np.c_[points[:, 0], depth, points[:, 1]])]
    faces = ff + [tuple(i + n for i in f[::-1]) for f in bf]
    sewn = lambda i: marks[i] in SEWN or marks[i - 1] in SEWN
    edges = [(i, i + n) for i in ring if sewn(i)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(place, edges, faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    pattern = np.vstack([fp, bp])
    side = np.r_[np.zeros(n), np.ones(len(bp))]
    for key, values in (("px", pattern[:, 0]), ("pz", pattern[:, 1]), ("panel", side)):
        layer = mesh.attributes.new(key, "FLOAT", "POINT")
        layer.data.foreach_set("value", values.astype(np.float32))
    held = [i + shift for shift in (0, n) for i, k in enumerate(marks) if k == "waist" or marks[i - 1] == "waist"]
    if held:
        obj.vertex_groups.new(name="pin").add(held, 1, "REPLACE")
    return obj, edges


def scarf(name, tree, spec, step=.0105):
    """A long cloth laid in pleats over one shoulder, front end first."""
    wide, long, x0 = spec["wide"], spec["long"], spec["x"]
    # The line it follows: up the front, over the shoulder, down the back.
    path = []
    for z in np.arange(spec["front"], 1.60, .01):
        hit = tree.ray_cast(Vector((x0, -1, z)), Vector((0, 1, 0)))[0]
        if hit is None:
            break
        path.append((min(hit.y - .016, path[-1][0] + .02 if path else 9), z))
    top = path[-1][1] + .012
    hits = [(tree.ray_cast(Vector((x0, 1, z)), Vector((0, -1, 0)))[0], z) for z in np.arange(path[-1][1], .5, -.01)]
    behind = [(h.y + .016, z) for h, z in hits if h is not None]
    path = np.array(path + [(path[-1][0] + .012, top), ((path[-1][0] + behind[0][0]) / 2, top + .008), (behind[0][0] - .012, top)] + behind)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    rows = int(long / step)
    s = np.linspace(0, long, rows + 1)
    y, z = np.interp(s, along, path[:, 0]), np.interp(s, along, path[:, 1])
    extra = np.maximum(s - along[-1], 0)
    z, middle = z - extra, int(np.argmax(z))
    out = np.gradient(np.stack([y, z], 1), axis=0)
    out = np.stack([-out[:, 1], out[:, 0]], 1) / np.linalg.norm(out, axis=1, keepdims=True)
    # Knife pleats: each fold runs forward, then back under itself, neat at the shoulder and looser at the ends.
    pleats, one = spec["pleats"], wide / spec["pleats"]
    ahead_, back_ = 4, 3
    columns = pleats * (ahead_ + back_)
    w, along_x, lift = [0.], [np.zeros(rows + 1)], [0.]
    held = spec["held"] + (spec["open"] - spec["held"]) * smooth(.12, .55, np.abs(s - s[middle]))
    for _ in range(pleats):
        for count, sign in ((ahead_, 1), (back_, -1)):
            for k in range(count):
                w.append(w[-1] + (ahead_ / 7 if sign > 0 else back_ / 7) * one / count)
                along_x.append(along_x[-1] + sign * (one + sign * held / pleats) / 2 / count)
                lift.append((k + 1) / count if sign > 0 else 1 - (k + 1) / count)
    w, along_x, lift = np.array(w) / wide, np.array(along_x).T, np.array(lift) * spec["deep"]
    place = [(x0 + along_x[i, j] - held[i] / 2, y[i] + out[i, 0] * lift[j], z[i] + out[i, 1] * lift[j])
             for i in range(rows + 1) for j in range(columns + 1)]
    n = columns + 1
    faces = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(rows) for j in range(columns)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(place, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    layer = mesh.uv_layers.new(name="pattern")
    for loop, uv in zip(mesh.loops, layer.data):
        i, j = divmod(loop.vertex_index, n)
        uv.uv = (w[j] * wide, s[i])
    obj["columns"], obj["top"] = n, middle
    obj["folds"] = [float(v) for v in w]
    return obj


def solver(obj, stiff, bend, sewing=0, distance=.003, gravity=1., self_hit=False, pin=None, quality=7, mass=.18):
    mod = obj.modifiers.new("cloth", "CLOTH")
    s, c = mod.settings, mod.collision_settings
    s.quality, s.mass, s.air_damping = quality, mass, 1.5
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness = stiff * .5, bend
    s.tension_damping = s.compression_damping = s.shear_damping = 8
    s.bending_damping = .6
    s.effector_weights.gravity = gravity
    if sewing:
        s.use_sewing_springs, s.sewing_force_max = True, sewing
    if pin:
        s.vertex_group_mass, s.pin_stiffness = pin, 1
    c.use_collision, c.distance_min, c.collision_quality = True, distance, 4
    c.use_self_collision, c.self_distance_min = self_hit, .0025
    return mod


def run(objects, frames):
    """Play the solver and freeze its last frame into each mesh. Several cloths fall together."""
    objects = objects if isinstance(objects, (list, tuple)) else [objects]
    scene = bpy.context.scene
    for obj in objects:
        cache = obj.modifiers["cloth"].point_cache
        cache.frame_start, cache.frame_end = 1, frames
    scene.frame_start, scene.frame_end = 1, frames
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
    graph, ends = bpy.context.evaluated_depsgraph_get(), []
    for obj in objects:
        done = obj.evaluated_get(graph).to_mesh()
        flat = np.empty(len(done.vertices) * 3, dtype=np.float32)
        done.vertices.foreach_get("co", flat)
        obj.evaluated_get(graph).to_mesh_clear()
        ends.append(flat)
    for obj, flat in zip(objects, ends):
        for mod in list(obj.modifiers):
            if mod.type in ("CLOTH", "ARMATURE"):
                obj.modifiers.remove(mod)
        obj.data.vertices.foreach_set("co", flat)
        obj.data.update()
    return [flat.reshape(-1, 3) for flat in ends]


def collider(obj, thick=.002, friction=6):
    mod = obj.modifiers.new("hit", "COLLISION")
    obj.collision.thickness_outer = thick
    obj.collision.thickness_inner = .02
    obj.collision.cloth_friction = friction
    obj.collision.damping = .6
    return mod


def weld(obj, edges):
    """Join sewn pairs into one vertex; panels keep their own pattern values on the corners."""
    mesh = obj.data
    n = len(mesh.vertices)
    values = {}
    for key in ("px", "pz", "panel"):
        flat = np.empty(n, dtype=np.float32)
        mesh.attributes[key].data.foreach_get("value", flat)
        values[key] = flat
    corners = np.empty(len(mesh.loops), dtype=int)
    mesh.loops.foreach_get("vertex_index", corners)
    panels = [int(values["panel"][p.vertices[0]]) for p in mesh.polygons]
    layer = mesh.uv_layers.new(name="pattern")
    layer.data.foreach_set("uv", np.stack([values["px"][corners], values["pz"][corners]], 1).astype(np.float32).ravel())
    mark = mesh.attributes.new("back", "INT", "FACE")
    mark.data.foreach_set("value", panels)
    grid = bmesh.new()
    grid.from_mesh(mesh)
    grid.verts.ensure_lookup_table()
    pairs = {grid.verts[b]: grid.verts[a] for a, b in edges}
    for b, a in pairs.items():
        a.co = (a.co + b.co) / 2
    bmesh.ops.weld_verts(grid, targetmap=pairs)
    loose = [e for e in grid.edges if not e.link_faces]
    bmesh.ops.delete(grid, geom=loose, context="EDGES")
    grid.to_mesh(mesh)
    grid.free()
    for key in ("px", "pz", "panel"):
        mesh.attributes.remove(mesh.attributes[key])


def round_seams(obj, solid, least, reach=7, rounds=22):
    """The solver treats the shape it starts from as relaxed, so a sharp seam would stay a ridge for good. Soften it first."""
    grid = bmesh.new()
    grid.from_mesh(obj.data)
    back = grid.faces.layers.int["back"]
    near = {v for v in grid.verts if len({f[back] for f in v.link_faces}) > 1}
    for _ in range(reach):
        near |= {e.other_vert(v) for v in near for e in v.link_edges}
    free = [v for v in near if not v.is_boundary]
    for _ in range(rounds):
        bmesh.ops.smooth_vert(grid, verts=free, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    grid.to_mesh(obj.data)
    grid.free()
    return push_out(obj, solid, least)


def push_out(obj, solid, least):
    """Last safety: nothing of the garment may end up inside the body."""
    tree = BVHTree.FromPolygons([tuple(solid.matrix_world @ v.co) for v in solid.data.vertices], [tuple(p.vertices) for p in solid.data.polygons])
    moved = 0
    for v in obj.data.vertices:
        near, normal, _, gap = tree.find_nearest(v.co)
        depth = (v.co - near).dot(normal)
        if depth < least and gap < .05:
            v.co = near + normal * least
            moved += 1
    return moved
