"""Turn simulated clothes into the light, skinned `solid` mesh, and note what its textures need.

The light mesh is cut from the same flat pattern as the fine cloth, so every light point knows exactly where it
lies on the simulated garment. Folds too small for the light mesh go to the normal map (leads_fabric.py).
"""
import math

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np

import leads_cloth as tailor
import people_blender as base
from people_blender import HumanService, activate, smooth

THICK = .0020
SWATCH, SWATCH_EDGE = .20, .025
STEPS = {"kurta": .0165, "pants": .0200}


def corners_of(mesh):
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    verts, loops = np.empty(n * 3, dtype=int), np.empty(n * 3, dtype=int)
    mesh.loop_triangles.foreach_get("vertices", verts)
    mesh.loop_triangles.foreach_get("loops", loops)
    owner = np.empty(n, dtype=int)
    mesh.loop_triangles.foreach_get("polygon_index", owner)
    return verts.reshape(-1, 3), loops.reshape(-1, 3), owner


def coords(mesh):
    flat = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", flat)
    return flat.reshape(-1, 3)


def vertex_normals(p, tris):
    face = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    out = np.zeros_like(p)
    for k in range(3):
        np.add.at(out, tris[:, k], face)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def links(tris):
    """Unique edges and which of them are open."""
    e = np.sort(np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1)
    edges, count = np.unique(e, axis=0, return_counts=True)
    return edges, count == 1


def iron(p, tris, seams, rounds=3, near=7):
    """Take solver noise out; seams and hems get extra care, open edges only slide along themselves."""
    edges, open_ = links(tris)
    rim = np.zeros(len(p), dtype=bool)
    rim[edges[open_].ravel()] = True
    inner = edges
    sewn = np.zeros(len(p), dtype=bool)
    sewn[seams] = True
    rimmed = np.vstack([edges[open_], edges[sewn[edges].all(1) & ~open_]])
    close = np.zeros(len(p), dtype=bool)
    close[seams] = True
    close |= rim
    for _ in range(2):
        grown = close.copy()
        grown[edges[close[edges[:, 0]], 1]] = True
        grown[edges[close[edges[:, 1]], 0]] = True
        close = grown

    def mean(q, e):
        total, count = np.zeros_like(q), np.zeros(len(q))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(total, e[:, a], q[e[:, b]])
            np.add.at(count, e[:, a], 1)
        return total / np.maximum(count, 1)[:, None]

    q = p.copy()
    for i in range(rounds + near):
        side = np.where((rim | sewn)[:, None], mean(q, rimmed), mean(q, inner))
        share = np.where(close, .55, .45 if i < rounds else 0)[:, None]
        q = q + (side - q) * share
    return q


class Fine:
    """One simulated garment, split by panel, in standing and seated shape."""

    def __init__(self, title, outfit):
        stand = bpy.data.objects[f"{title}-{outfit}"]
        seated = bpy.data.objects.get(f"{title}-seated")
        mesh = stand.data
        tris, loops, owner = corners_of(mesh)
        flat = np.empty(len(mesh.loops) * 2)
        mesh.uv_layers["pattern"].data.foreach_get("uv", flat)
        uv = flat.reshape(-1, 2)[loops]
        back = np.zeros(len(mesh.polygons), dtype=int)
        if "back" in mesh.attributes:
            mesh.attributes["back"].data.foreach_get("value", back)
        self.panel = back[owner]
        both = set(tris[self.panel == 0].ravel()) & set(tris[self.panel == 1].ravel())
        self.tris, self.uv = tris, uv
        seams = np.array(sorted(both), dtype=int)
        self.p = iron(coords(mesh), tris, seams)
        self.sat = iron(coords(seated.data), tris, seams) if seated else None
        self.n = vertex_normals(self.p, tris)
        self.trees = {}
        for side in np.unique(self.panel):
            rows = np.nonzero(self.panel == side)[0]
            flat = [(u, v, 0) for u, v in uv[rows].reshape(-1, 2)]
            self.trees[side] = rows, BVHTree.FromPolygons(flat, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(rows))])

    def at(self, spots, side):
        """Standing and seated places of pattern points."""
        rows, tree = self.trees[side]
        out, sat = np.empty((len(spots), 3)), np.empty((len(spots), 3))
        for i, (u, v) in enumerate(spots):
            near, _, k, _ = tree.find_nearest(Vector((u, v, 0)))
            t = rows[k]
            a, b, c = self.uv[t]
            m = np.array([b - a, c - a]).T
            x, y = np.linalg.lstsq(m, np.array(near)[:2] - a, rcond=None)[0]
            w = np.clip([1 - x - y, x, y], 0, 1)
            w /= w.sum()
            out[i] = w @ self.p[self.tris[t]]
            if self.sat is not None:
                sat[i] = w @ self.sat[self.tris[t]]
        return out, sat if self.sat is not None else None


class Light:
    """The mesh being built: shared places, per-corner atlas spots."""

    def __init__(self):
        self.p, self.sat, self.has, self.tris, self.uv, self.tag, self.owner = [], [], [], [], [], [], []

    def add(self, p, sat, tris, uv, tag):
        first = len(self.p)
        self.p.extend(p)
        self.sat.extend(p if sat is None else sat)
        self.has.extend([sat is not None] * len(p))
        self.owner.extend([tag] * len(p))
        self.tris.extend((np.asarray(tris) + first).tolist())
        self.uv.extend(np.asarray(uv).tolist())
        self.tag.extend([tag] * len(tris))
        return first


def two_panels(fine, front, back):
    """Merge sewn border points of front and back; returns places, triangles, pattern spots and panel per corner."""
    (fp, ff, marks), (bp, bf, _) = front, back
    n = len(fp)
    a, sa = fine.at(fp, 0)
    b, sb = fine.at(bp, 1)
    join = np.arange(n + len(bp))
    for i, kind in enumerate(marks):
        if kind != "neck" and (kind in tailor.SEWN or marks[i - 1] in tailor.SEWN):
            a[i] = (a[i] + b[i]) / 2
            if sa is not None:
                sa[i] = (sa[i] + sb[i]) / 2
            join[i + n] = i
    raw = np.array([tuple(f) for f in ff] + [tuple(i + n for i in f[::-1]) for f in bf])
    spots = np.vstack([fp, bp])
    panel = np.r_[np.zeros(len(ff), dtype=int), np.ones(len(bf), dtype=int)]
    used, index = np.unique(join[raw], return_inverse=True)
    places = np.vstack([a, b])[used]
    sat = None if sa is None else np.vstack([sa, sb])[used]
    return places, sat, index.reshape(-1, 3), spots[raw], panel


def rim_distance(p, tris):
    edges, open_ = links(tris)
    points = np.unique(edges[open_])
    tree = KDTree(len(points))
    for k, i in enumerate(points):
        tree.insert(Vector(p[i]), k)
    tree.balance()
    return np.array([tree.find(Vector(q))[2] for q in p]), edges[open_]


def swatch_uv(spots, corner, scale):
    """Send each inside triangle to the plain piece of the same cloth."""
    low = np.floor(spots.mean(1) / SWATCH) * SWATCH
    return (spots - low[:, None]) * scale + np.array(corner) + SWATCH_EDGE * scale


def lined(light, tag, p, sat, tris, spots, atlas, choose, corner, scale):
    """Add the outside, a second layer inside where it can be seen, and the folded edge joining the two."""
    n = vertex_normals(p, tris)
    light.add(p, sat, tris, atlas, tag)
    inside = tris[choose]
    used, index = np.unique(inside, return_inverse=True)
    q = p[used] - n[used] * THICK
    qs = None
    if sat is not None:
        ns = vertex_normals(sat, tris)
        qs = sat[used] - ns[used] * THICK
    light.add(q, qs, index.reshape(-1, 3)[:, ::-1], swatch_uv(spots[choose], corner, scale)[:, ::-1], tag)
    # Edge strip.
    _, open_ = rim_distance(p, tris)
    rim = {tuple(e) for e in open_.tolist()}
    where = {v: i for i, v in enumerate(used)}
    places, seated, faces, uv = [], [], [], []
    for t, tri in enumerate(tris):
        for k in range(3):
            a, b = int(tri[k]), int(tri[(k + 1) % 3])
            if (min(a, b), max(a, b)) in rim and a in where and b in where:
                m = len(places)
                places += [p[a], p[b], q[where[b]], q[where[a]]]
                if sat is not None:
                    seated += [sat[a], sat[b], qs[where[b]], qs[where[a]]]
                faces += [(m + 1, m, m + 3), (m + 1, m + 3, m + 2)]
                ua, ub = atlas[t][k], atlas[t][(k + 1) % 3]
                uv += [(ub, ua, ua), (ub, ua, ub)]
    if faces:
        light.add(np.array(places), np.array(seated) if sat is not None else None, faces, uv, tag)


def islands(tris, uv):
    """Group triangles whose corners share a vertex and its texture spot."""
    parent = {}

    def root(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    keys = [[(int(v), round(float(u[0]), 5), round(float(u[1]), 5)) for v, u in zip(t, us)] for t, us in zip(tris, uv)]
    for a, b, c in keys:
        parent[root(a)] = root(b)
        parent[root(b)] = root(c)
    names = {}
    return np.array([names.setdefault(root(k[0]), len(names)) for k in keys])


def pack(sizes, box, gap=.004):
    """Rows of rectangles in a box at the largest shared scale that fits; returns scale and corners."""
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
    for scale in np.geomspace(3, .02, 260):
        x, y, row, spots = 0, 0, 0, {}
        for i in order:
            w, h = sizes[i][0] * scale + gap, sizes[i][1] * scale + gap
            if x + w > box[2]:
                x, y, row = 0, y + row, 0
            if w > box[2] or y + h > box[3]:
                break
            spots[i] = (box[0] + x + gap / 2, box[1] + y + gap / 2)
            x, row = x + w, max(row, h)
        else:
            return scale, [spots[i] for i in range(len(sizes))]
    raise ValueError("parts do not fit")


def shoes_for(name, macro, race, look):
    """Fit the shoe model on a fresh copy of the same body, and return it alone."""
    from people_blender import TargetService
    before = set(bpy.data.objects)
    detail = TargetService.get_default_macro_info_dict()
    detail.update(macro, race=race)
    figure = HumanService.create_human(macro_detail_dict=detail)
    shoe = base.wear(figure, look["stem"], "Clothes")
    activate(shoe)
    for mod in list(shoe.modifiers):
        shoe.modifiers.remove(mod)
    mod = shoe.modifiers.new("reduce", "DECIMATE")
    mod.ratio = look["triangles"] / base.triangles(shoe)
    bpy.ops.object.modifier_apply(modifier="reduce")
    world = shoe.matrix_world.copy()
    shoe.parent = None
    shoe.matrix_world = world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # Calm the curled tip.
    spots = coords(shoe.data)
    tip = spots[:, 1].min()
    share = 1 - smooth(tip, tip + .055, spots[:, 1])
    spots[:, 2] -= share * (spots[:, 2] - spots[:, 2].min()) * look["flat"]
    shoe.data.vertices.foreach_set("co", spots.astype(np.float32).ravel())
    for obj in set(bpy.data.objects) - before - {shoe}:
        bpy.data.objects.remove(obj, do_unlink=True)
    if "cut" in look:  # the model's sock would come through the trousers
        import bmesh
        grid = bmesh.new()
        grid.from_mesh(shoe.data)
        bmesh.ops.delete(grid, geom=[f for f in grid.faces if f.calc_center_median().z > look["cut"]], context="FACES")
        grid.to_mesh(shoe.data)
        grid.free()
    shoe.name = "shoes"
    return shoe


def weights_of(obj, bones):
    names = {g.index: bones[g.name] for g in obj.vertex_groups if g.name in bones}
    out = np.zeros((len(obj.data.vertices), len(bones)))
    for v in obj.data.vertices:
        for g in v.groups:
            if g.group in names:
                out[v.index, names[g.group]] = g.weight
    return out / np.maximum(out.sum(1, keepdims=True), 1e-9)


def nearest_weights(p, source, table):
    """Weights at the closest spot of a source surface."""
    tris, _, _ = corners_of(source.data)
    q = coords(source.data)
    tree = BVHTree.FromPolygons([tuple(x) for x in q], tris.tolist())
    out = np.empty((len(p), table.shape[1]))
    for i, x in enumerate(p):
        near, _, k, _ = tree.find_nearest(Vector(x))
        a, b, c = q[tris[k]]
        m = np.array([b - a, c - a]).T
        s, t = np.linalg.lstsq(m, np.array(near) - a, rcond=None)[0]
        w = np.clip([1 - s - t, s, t], 0, 1)
        out[i] = (w / w.sum()) @ table[tris[k]]
    return out


def ease_weights(w, p, tris, share, rounds):
    """Blur weights along the cloth, but across coincident copies of a point too."""
    key = {}
    same = np.array([key.setdefault(tuple(np.round(x, 5)), i) for i, x in enumerate(p)])
    edges, _ = links(same[tris])
    for _ in range(rounds):
        total, count = np.zeros_like(w), np.zeros(len(w))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(total, edges[:, a], w[edges[:, b]])
            np.add.at(count, edges[:, a], 1)
        mean = total / np.maximum(count, 1)[:, None]
        w = np.where(count[:, None] > 0, w + (mean - w) * share[:, None] * .6, w)
        w = w[same]
    return w


def four(w):
    keep = np.argsort(-w, axis=1)[:, :4]
    out = np.zeros_like(w)
    np.put_along_axis(out, keep, np.take_along_axis(w, keep, 1), 1)
    out[out < .004] = 0
    return out / out.sum(1, keepdims=True)


def occlusion(p, n, tree, rays=36, far=.16, seed=2):
    rng = np.random.default_rng(seed)
    z = np.sqrt(1 - (np.arange(rays) + .5) / rays)
    turn = np.arange(rays) * 2.39996
    fan = np.stack([np.cos(turn) * np.sqrt(1 - z * z), np.sin(turn) * np.sqrt(1 - z * z), z], 1)
    out = np.empty(len(p))
    for i in range(len(p)):
        a = np.cross(n[i], (0, 0, 1) if abs(n[i][2]) < .9 else (1, 0, 0))
        a /= np.linalg.norm(a)
        way = fan @ np.stack([a, np.cross(n[i], a), n[i]])
        start = Vector(p[i] + n[i] * .0014)
        shut = 0
        for d in way:
            hit = tree.ray_cast(start, Vector(d), far)[3]
            if hit is not None:
                shut += 1 - (hit / far) ** .7 * .8
        out[i] = 1 - shut / rays
    return out


def capped(step, most):
    """Where joints fold hard the way back is nearly undefined and a small push would come out metres long."""
    return step * min(1, most / max(np.linalg.norm(step), 1e-9))


def dress(name, outfit, spec):
    """spec: kurta, trousers, scarf, shoes, macro, race, cast."""
    import leads_motion
    rig, body, under, face = (bpy.data.objects[k] for k in ("rig", "body", "under", "face"))
    for obj in (body, under, face):
        for mod in list(obj.modifiers):
            obj.modifiers.remove(mod)
    measures = tailor.Measures(under, rig)
    light = Light()
    rings, fines = [], {}

    # Pattern pieces and where they lie on the atlas.
    outline = tailor.kurta_outline(measures, spec["kurta"])
    neck_x, neck_z = outline[0][0]
    curve = lambda drop: [(neck_x * math.sin(a), neck_z - drop * max(math.cos(a), 0) ** .8) for a in np.linspace(0, math.pi / 2, 9)]
    kurta = [tailor.panel(outline, curve(spec["kurta"][k]), STEPS["kurta"]) for k in ("front_drop", "back_drop")]
    leg = tailor.trouser_outline(measures, spec["trousers"])
    pants = [tailor.closed_panel(leg, STEPS["pants"])] * 2
    wrap = spec["scarf"]
    spans = {("kurta", 0): kurta[0][0], ("kurta", 1): kurta[1][0], ("pants", 0): pants[0][0], ("pants", 1): pants[1][0]}
    if wrap:
        spans["dupatta", 0] = np.array([(0, 0), (wrap["wide"], wrap["long"])])
    lie = {key: key[0] != "kurta" for key in spans}
    size = {key: (np.ptp(v, 0)[::-1] if lie[key] else np.ptp(v, 0)) + .016 for key, v in spans.items()}
    piece = SWATCH + 2 * SWATCH_EDGE + .008
    size.update({("swatch", "kurta"): (piece, piece), ("swatch", "dupatta"): (piece, piece)})
    if wrap:
        size.update({("skin", 0): (.44, size["kurta", 0][1]), ("shoes", 0): (.46, size["dupatta", 0][1])})
        rows = [[["kurta", 0], ["kurta", 1], ["skin", 0]], [["dupatta", 0], ["shoes", 0]],
                [["pants", 0], ["pants", 1], [("swatch", "kurta"), ("swatch", "dupatta")]]]
    else:
        size.update({("skin", 0): (.50, 1.05), ("shoes", 0): (.36, .50)})
        rows = [[["kurta", 0], ["kurta", 1], ["skin", 0]], [["pants", 0], ["shoes", 0]], [["pants", 1], [("swatch", "kurta")]]]
    corner, y, widest = {}, 0, 0
    for row in rows:
        x, tall = 0, 0
        for column in row:
            stack = [tuple(column)] if not isinstance(column[0], tuple) else column
            up = y
            for key in stack:
                corner[key] = np.array([x, up])
                up += size[key][1]
            x += max(size[key][0] for key in stack)
            tall = max(tall, *(size[key][1] for key in stack) if len(stack) > 1 else (size[stack[0]][1],)) if key[0] != "skin" or wrap else tall
        widest, y = max(widest, x), y + tall
    scale = .994 / max(widest, y)

    def atlas_of(key, spots):
        """Pattern metres to atlas; long pieces lie on their side."""
        spots = np.asarray(spots) - spans[key].min(0) + .008
        return ((spots[..., ::-1] if lie[key] else spots) + corner[key]) * scale + .003
    swatches = {k: corner["swatch", k] * scale + .003 for k in ("kurta", "dupatta") if ("swatch", k) in corner}
    # The upper thigh of the trousers never shows, so its cloth lines the legs.
    swatches["pants"] = atlas_of(("pants", 0), (.05, spec["trousers"]["waist"] - .30))
    if lie["pants", 0]:
        swatches["pants"] = swatches["pants"] - (.004 * scale, .004 * scale)
    print(f"atlas {widest:.2f} x {y:.2f} m, {scale * 4096 / 1000:.2f} px/mm", flush=True)

    # Kurta.
    fine = fines["kurta"] = Fine("kurta", outfit)
    p, sat, tris, spots, panel = two_panels(fine, *kurta)
    if wrap:
        over = Fine("dupatta", outfit)
        shell = BVHTree.FromPolygons([tuple(x) for x in over.p], over.tris.tolist())
        inward = vertex_normals(p, tris)
        gap = np.array([shell.find_nearest(Vector(x))[3] for x in p])
        p = p - inward * (.0045 * (1 - smooth(.006, .022, gap)))[:, None]
    atlas = np.where(panel[:, None, None], atlas_of(("kurta", 1), spots), atlas_of(("kurta", 0), spots))
    away, kurta_rim = rim_distance(p, tris)
    # A cuff clears the arm all round, or the elbow would show through it when it bends.
    arm_tree = BVHTree.FromPolygons([tuple(x) for x in coords(body.data)], corners_of(body.data)[0].tolist())
    for i in np.nonzero((np.abs(p[:, 0]) > .22) & (p[:, 2] > measures.hip[2]) & (away < .09))[0]:
        near, normal, _, _ = arm_tree.find_nearest(Vector(p[i]))
        short = .0085 * (1 - float(smooth(.04, .09, away[i]))) - (Vector(p[i]) - near).dot(normal)
        if short > 0:
            p[i] += np.array(normal) * short
    shown = (away[tris].min(1) < .05) | (spots[..., 1].mean(1) < spec["kurta"]["slit"] + spec["kurta"].get("lining", .03))
    kurta_p, kurta_tris, kurta_n = p, tris, vertex_normals(p, tris)
    lined(light, "kurta", p, sat, tris, spots, atlas, shown, swatches["kurta"], scale)
    for side, (points, _, marks) in enumerate(kurta):
        ring = points[:len(marks)]
        rings.append(dict(garment="kurta", side=side, at=atlas_of(("kurta", side), ring), flat=ring, kinds=marks))

    # Trousers: only what the kurta does not hide for good.
    fine = fines["pants"] = Fine("pants", outfit)
    p, sat, tris, spots, panel = two_panels(fine, *pants)
    atlas = np.where(panel[:, None, None], atlas_of(("pants", 1), spots), atlas_of(("pants", 0), spots))
    cover = BVHTree.FromPolygons([tuple(x) for x in kurta_p], kurta_tris.tolist())
    edge = KDTree(len(kurta_rim))
    for i, (a, b) in enumerate(kurta_rim):
        edge.insert(Vector((kurta_p[a] + kurta_p[b]) / 2), i)
    edge.balance()
    n = vertex_normals(p, tris)

    def hidden(q, m, reach, margin):
        out = np.zeros(len(q), dtype=bool)
        for i in range(len(q)):
            spot = cover.ray_cast(Vector(q[i]), Vector(m[i]), reach)[0]
            out[i] = spot is not None and edge.find(spot)[2] > margin
        return out
    # Where the kurta covers them they only have to fill the gap, so they step back and never poke through.
    under_kurta = hidden(p, n, .12, .03)
    deep = np.where(under_kurta, .009, 0)
    edges, _ = links(tris)
    for _ in range(6):
        total, count = np.zeros(len(p)), np.zeros(len(p))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(total, edges[:, a], deep[edges[:, b]])
            np.add.at(count, edges[:, a], 1)
        deep = (deep + total / np.maximum(count, 1)) / 2
    p = p - n * deep[:, None]
    # At the ankle the hem stands clear of the leg all the way round.
    leg_tree = BVHTree.FromPolygons([tuple(x) for x in coords(body.data)], corners_of(body.data)[0].tolist())
    for i in np.nonzero(p[:, 2] < .30)[0]:
        near, normal, _, _ = leg_tree.find_nearest(Vector(p[i]))
        inner = (Vector(p[i]) - near).dot(normal)
        if inner < .0045:
            p[i] = np.array(near + normal * .0045)
    keep = p[tris][..., 2].min(1) < max(measures.hip[2] + .01, spec["kurta"]["hem"] + .13)
    hem = spots[..., 1].max(1) < spec["trousers"]["hem"] + .05
    lined(light, "pants", p, None, tris[keep], spots[keep], atlas[keep], hem[keep], swatches["pants"], scale)
    for side in (0, 1):
        points, _, marks = pants[side]
        ring = points[:len(marks)]
        rings.append(dict(garment="pants", side=side, at=atlas_of(("pants", side), ring), flat=ring, kinds=marks))

    if wrap:
        fine = fines["dupatta"] = Fine("dupatta", outfit)
        rows = 88
        folds = np.array(bpy.data.objects["dupatta-seated"]["folds"]) * wrap["wide"]
        folds = np.unique(np.r_[folds[::7], folds[4::7], (folds[::7][:-1] + folds[4::7]) / 2, (folds[4::7] + folds[7::7]) / 2, folds[2::7][:0]])
        columns = len(folds) - 1
        # The cloth runs along the atlas: u is its length, v its width.
        grid = np.array([(folds[j], wrap["long"] * i / rows) for i in range(rows + 1) for j in range(columns + 1)])
        high_uv = np.array([fine.uv.reshape(-1, 2)[:, 0].max(), fine.uv.reshape(-1, 2)[:, 1].max()])
        p, sat = fine.at(np.minimum(grid, high_uv), 0)
        n = columns + 1
        quads = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(rows) for j in range(columns)]
        tris = np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])
        if (vertex_normals(p, tris) * vertex_normals(fine.p, fine.tris)[[np.argmin(((fine.p - x) ** 2).sum(1)) for x in p]]).sum() < 0:
            tris = tris[:, ::-1]
        # Never inside the kurta, not even by a millimetre: walking would open that up.
        over_kurta = BVHTree.FromPolygons([tuple(x) for x in kurta_p], kurta_tris.tolist())
        for i in range(len(p)):
            near, normal, _, gap = over_kurta.find_nearest(Vector(p[i]))
            inner = (Vector(p[i]) - near).dot(normal)
            if gap < .03 and inner < .005:
                p[i] = np.array(near + normal * .005)
        spots = grid[tris]
        atlas = atlas_of(("dupatta", 0), spots)
        lined(light, "dupatta", p, sat, tris, spots, atlas, np.ones(len(tris), dtype=bool), swatches["dupatta"], scale)
        w, l = wrap["wide"], wrap["long"]
        ring = np.array([(0, 0), (w, 0), (w, l), (0, l)], dtype=float)
        rings.append(dict(garment="dupatta", side=0, at=atlas_of(("dupatta", 0), ring), flat=ring, kinds=["end", "border", "end", "border"]))

    # Shoes and the skin that shows.
    shoe = shoes_for(name, spec["macro"], spec["race"], spec["shoes"])
    sp = coords(shoe.data)
    drop = sp[:, 2].min()
    st, sl, _ = corners_of(shoe.data)
    flat = np.empty(len(shoe.data.loops) * 2)
    shoe.data.uv_layers[0].data.foreach_get("uv", flat)
    shoe_uv = flat.reshape(-1, 2)[sl]
    q = coords(body.data)
    bt, bl, _ = corners_of(body.data)
    flat = np.empty(len(body.data.loops) * 2)
    body.data.uv_layers[0].data.foreach_get("uv", flat)
    skin_uv = flat.reshape(-1, 2)[bl]
    m = vertex_normals(q, bt)
    # The simulated cloth decides what skin shows; the light kurta is pulled in under the dupatta.
    layers = [(fines["kurta"].p, fines["kurta"].tris), (fines["pants"].p, fines["pants"].tris), (sp, st)]
    starts = np.cumsum([0] + [len(a) for a, _ in layers])
    everything = BVHTree.FromPolygons([tuple(x) for x in np.vstack([a for a, _ in layers])],
                                      np.vstack([b + s for (_, b), s in zip(layers, starts)]).tolist())
    seen = np.array([everything.ray_cast(Vector(a), Vector(b), .07)[0] is None for a, b in zip(q, m)])
    seen &= q[:, 2] > spec["shoes"].get("sock", 0)
    arm = np.abs(q[:, 0]) > .17
    # The head model fills the neckline, and nothing between it and the shins ever shows.
    skip = (q[:, 2] > .35) & ~(measures.arm & arm)
    seen &= ~skip
    edges, _ = links(bt)
    open_skin = seen.copy()
    for _ in range(5):
        grown = seen.copy()
        grown[edges[seen[edges[:, 0]], 1]] = True
        grown[edges[seen[edges[:, 1]], 0]] = True
        seen = grown & ~skip & (q[:, 2] > spec["shoes"].get("sock", 0))
    # Toes stay inside the shoes.
    inside_shoe = np.zeros(len(q), dtype=bool)
    shoe_tree = BVHTree.FromPolygons([tuple(x) for x in sp], st.tolist())
    for i in np.nonzero(q[:, 2] < .09)[0]:
        inside_shoe[i] = shoe_tree.ray_cast(Vector(q[i]), Vector(m[i]), .03)[0] is not None
    choose = seen[bt].all(1) & ~inside_shoe[bt].all(1)
    bt, skin_uv = bt[choose], skin_uv[choose]
    used, index = np.unique(bt, return_inverse=True)
    # Skin that only runs on under a cuff or hem draws back a little, so it cannot break through the cloth.
    skin_p = q[used] - m[used] * (.004 * ~(open_skin | (q[:, 2] < .10)))[used][:, None]
    skin_t = index.reshape(-1, 3)

    room = lambda key: (*(corner[key] * scale + .003), *(np.array(size[key]) * scale - .004))
    skin_box, shoe_box = room(("skin", 0)), room(("shoes", 0))
    sources = {}
    for tag, ps, ts, us, area in (("skin", skin_p, skin_t, skin_uv, skin_box), ("shoes", sp, st, shoe_uv, shoe_box)):
        group = islands(ts, us)
        lows = np.array([us[group == g].reshape(-1, 2).min(0) for g in range(group.max() + 1)])
        highs = np.array([us[group == g].reshape(-1, 2).max(0) for g in range(group.max() + 1)])
        # Texture spots carry no size, so each island is scaled by its real area.
        real = np.linalg.norm(np.cross(ps[ts[:, 1]] - ps[ts[:, 0]], ps[ts[:, 2]] - ps[ts[:, 0]]), axis=1)
        a, b = us[:, 1] - us[:, 0], us[:, 2] - us[:, 0]
        drawn = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])
        grow = np.array([math.sqrt(real[group == g].sum() / max(drawn[group == g].sum(), 1e-9)) for g in range(len(lows))])
        share, at = pack([(h - l) * s for l, h, s in zip(lows, highs, grow)], area)
        k = (grow * share)[group][:, None, None]
        atlas = (us - lows[group][:, None]) * k + np.array(at)[group][:, None]
        light.add(ps, None, ts, atlas, tag)
        sources[tag] = (atlas, us)
        print(f"{tag}: {len(ts)} triangles, {len(lows)} pieces, {share * 4096 / 1000:.2f} px/mm", flush=True)

    P, S = np.array(light.p), np.array(light.sat)
    T, UV = np.array(light.tris), np.array(light.uv)
    owner, tag = np.array(light.owner), np.array(light.tag)
    print({k: int((tag == k).sum()) for k in np.unique(tag)}, "total", len(T), flush=True)

    # Weights: the body under each point, blurred over the skirt so it swings as one cloth.
    bones = {b.name: i for i, b in enumerate(rig.data.bones)}
    table = weights_of(under, bones)
    W = nearest_weights(P, under, table)
    for side in "lr":
        own = W[owner == "shoes"]
        own *= 0
        W[owner == "shoes"] = own
    real = P[owner == "shoes"]
    for side, sign in (("l", 1), ("r", -1)):
        rows = np.nonzero((owner == "shoes") & (P[:, 0] * sign > 0))[0]
        toe = base.bone_head(rig, f"ball_{side}")[1]
        front = smooth(toe + .012, toe - .012, P[rows, 1])
        W[rows, bones[f"ball_{side}"]] = front
        W[rows, bones[f"foot_{side}"]] = 1 - front
    hip = measures.hip[2]
    cloth = owner == "kurta"
    legs = [bones[b] for b in ("thigh_l", "thigh_r", "calf_l", "calf_r")]
    arms = [i for b, i in bones.items() if b.startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))]
    wrap_rows = owner == "dupatta"
    share = np.zeros(len(P))
    share[cloth] = .15 + .85 * (1 - smooth(hip - .02, hip + .14, P[cloth, 2]))
    sleeve = cloth & (np.abs(P[:, 0]) > .20) & (P[:, 2] > hip + .1)
    share[sleeve] = .10
    share[owner == "pants"] = .12
    W = ease_weights(W, P, T, share, 34)
    if wrap_rows.any():
        # The dupatta moves exactly like the kurta it lies on, so a rising thigh carries both.
        torso = cloth & ~sleeve
        tree = KDTree(int(torso.sum()))
        for i, row in enumerate(np.nonzero(torso)[0]):
            tree.insert(Vector(P[row]), i)
        tree.balance()
        source = W[torso]
        for row in np.nonzero(wrap_rows)[0]:
            found = tree.find_n(Vector(P[row]), 6)
            near = np.array([1 / (d + .004) for _, _, d in found])
            W[row] = (source[[i for _, i, _ in found]] * near[:, None]).sum(0) / near.sum()
        W[np.ix_(wrap_rows, arms)] *= .12
        W[wrap_rows] /= W[wrap_rows].sum(1, keepdims=True)
        W = ease_weights(W, P, T, np.where(wrap_rows, .8, 0), 6)
    W = four(W)

    # Seated shape: undo the skinning of the sit pose, so the game lands exactly on the simulated cloth.
    clips, speed, slide = leads_motion.poses(name, rig, spec["cast"])
    pose = clips["sit"][0]
    names = list(bones)
    move = np.array([np.array(pose[b] @ (rig.matrix_world @ rig.data.bones[b].matrix_local).inverted()) for b in names])
    has = np.array(light.has)
    # How the hands meet the lap: the lowest tenth of each hand against the seated cloth, in millimetres.
    posed = np.einsum("vb,bij,vj->vi", W, move, np.c_[P, np.ones(len(P))])[:, :3]
    fell = cloth | wrap_rows
    lap_tris = T[fell[T].all(1) & has[T].all(1)]
    lap_tree = BVHTree.FromPolygons([tuple(x) for x in S], lap_tris.tolist())
    for side, sign in (("l", 1), ("r", -1)):
        palm = [i for b, i in bones.items() if b.endswith("_" + side) and b.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))]
        rows = np.nonzero((owner == "skin") & (W[:, palm].sum(1) > .9))[0]
        above = []
        for x in posed[rows]:
            top = lap_tree.ray_cast(Vector(x) + Vector((0, 0, .15)), Vector((0, 0, -1)), .4)[0]
            if top is not None:
                above.append(x[2] - top.z)
        if above:
            print(f"hand {side}: {np.percentile(above, 10) * 1000:.0f} mm above the lap, {np.mean(np.array(above) < 0) * 100:.0f}% under the cloth", flush=True)
    blend = np.einsum("vb,bij->vij", W, move)
    # Without the seated shape (a loader may leave it off) the trousers must still stay under the kurta.
    cover, own = (T[(owner[T] == key).all(1)] for key in ("kurta", "pants"))
    # A short shirt covers too little of them for this to matter.
    for turn in range(3 if spec["kurta"]["hem"] < hip - .15 else 0):
        now = np.einsum("vij,vj->vi", blend[:, :3, :3], P) + blend[:, :3, 3]
        tree_out = BVHTree.FromPolygons([tuple(x) for x in now], cover.tolist())
        normals, shown = vertex_normals(now, own), 0
        for row in np.unique(own):
            n = Vector(normals[row])
            spot, _, _, far = tree_out.ray_cast(Vector(now[row]) - n * .06, n, .08)
            if spot is not None and far < .06 + .006:
                shown += far < .06
                P[row] += capped(np.linalg.inv(blend[row, :3, :3]) @ (np.array(n) * max(far - .06 - .006, -.035)), .030)
        print(f"  trousers through the kurta without the seated shape: {shown}", flush=True)
    back = np.linalg.inv(blend)
    moved = np.einsum("vij,vj->vi", back[:, :3, :3], S) + back[:, :3, 3]
    delta = np.where(has[:, None], moved - P, 0)
    low, high = spec["kurta"].get("follows", (.06, .22))  # above the hips the seated shape fades out
    high_cloth = np.where(owner == "kurta", 1 - smooth(hip + low, hip + high, P[:, 2]), 1)
    high_cloth[sleeve] = 0
    delta *= high_cloth[:, None]
    limit = .32
    print(f"seated-kurta: largest move {np.abs(delta).max():.3f} m, over limit {(np.abs(delta) > limit).any(1).sum()}", flush=True)
    spots = np.nonzero((np.abs(delta) > limit).any(1))[0]
    if len(spots):
        print("  cut short:", {str(k): int((owner[spots] == k).sum()) for k in np.unique(owner[spots])}, "within", P[spots].min(0).round(2), P[spots].max(0).round(2))
    delta = np.clip(delta, -limit, limit)
    # In the final seated shape every inner layer steps back under the one that covers it.
    seat_of = lambda: np.einsum("vij,vj->vi", blend[:, :3, :3], P + delta) + blend[:, :3, 3]
    turn_back = np.linalg.inv(blend[:, :3, :3])
    deep, air = .045, .007
    # Turned-in edges face the body. Pushed along their own normal they would come out, so theirs is turned round.
    skin_tree = BVHTree.FromPolygons([tuple(x) for x in coords(under.data)], corners_of(under.data)[0].tolist())
    facing = vertex_normals(P, T)
    turned_in = np.array([skin_tree.find_nearest(Vector(a))[1].dot(Vector(b)) < -.2 for a, b in zip(P, facing)])
    print("  turned in:", {str(k): int(turned_in[owner == k].sum()) for k in np.unique(owner)}, flush=True)
    for inner, outer in (("kurta", "dupatta"), ("pants", "kurta")):
        cover = T[(owner[T] == outer).all(1)]
        if not len(cover):
            continue
        for final in (False, False, True):
            now = seat_of()
            tree_out = BVHTree.FromPolygons([tuple(x) for x in now], cover.tolist())
            own = T[(owner[T] == inner).all(1)]
            normals = vertex_normals(now, own)
            shown = 0
            for row in np.unique(own):
                n = Vector(normals[row]) * (-1 if turned_in[row] else 1)
                spot, _, _, far = tree_out.ray_cast(Vector(now[row]) - n * deep, n, deep + .03)
                if spot is None or far > deep + air:
                    continue
                shown += far < deep
                if not final:
                    delta[row] += capped(turn_back[row] @ (np.array(n) * (far - deep - air)), .045)
            print(f"  {inner} through {outer}: {shown} points {'left' if final else 'moved'}", flush=True)
    delta = np.clip(delta, -limit, limit)

    # One mesh, shaded smooth.
    mesh = bpy.data.meshes.new("solid")
    mesh.from_pydata([tuple(x) for x in P], [], T.tolist())
    solid = bpy.data.objects.new("solid", mesh)
    bpy.context.scene.collection.objects.link(solid)
    layer = mesh.uv_layers.new(name="atlas")
    layer.data.foreach_set("uv", UV.astype(np.float32).ravel())
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    N = np.array([tuple(v.normal) for v in mesh.vertices])
    strip = np.zeros(len(P), dtype=bool)
    mesh.normals_split_custom_set_from_vertices([tuple(x) for x in N])
    for b, i in bones.items():
        rows = np.nonzero(W[:, i] > 0)[0]
        if len(rows):
            group = solid.vertex_groups.new(name=b)
            for r in rows:
                group.add([int(r)], float(W[r, i]), "REPLACE")
    solid.shape_key_add(name="Basis")
    key = solid.shape_key_add(name="seated-kurta", from_mix=False)
    key.value = 0
    key.data.foreach_set("co", (P + delta).astype(np.float32).ravel())

    # What the painter needs: folds and occlusion of the fine cloth, in atlas space.
    worn = [f for f in fines.values()]
    shut = [(f.p, f.tris) for f in worn] + [(sp, st), (coords(under.data), corners_of(under.data)[0]), (coords(face.data), corners_of(face.data)[0])]
    all_p, all_t, first = [], [], 0
    for a, b in shut:
        all_p.append(a)
        all_t.append(b + first)
        first += len(a)
    tree = BVHTree.FromPolygons([tuple(x) for x in np.vstack(all_p)], np.vstack(all_t).tolist())
    saved = dict(light_p=P[T], light_n=N[T], light_uv=UV, light_tag=tag.astype("U8"),
                 scale=scale, swatch_names=np.array(list(swatches)), swatch_at=np.array(list(swatches.values())),
                 skin_to=sources["skin"][0], skin_from=sources["skin"][1], shoe_to=sources["shoes"][0], shoe_from=sources["shoes"][1],
                 armhole=np.array([measures.shoulder[0], measures.shoulder[2]]), neck=np.array([neck_x, neck_z]))
    for title, f in fines.items():
        shade = occlusion(f.p, f.n, tree)
        if title == "pants":
            shade = np.maximum(shade, spec["trousers"].get("open", 0))  # a short shirt rides up and lets light in
        at = np.where(f.panel[:, None, None] > 0, atlas_of((title, 1 if title != "dupatta" else 0), f.uv), atlas_of((title, 0), f.uv))
        saved.update({f"{title}_uv": at, f"{title}_n": f.n[f.tris], f"{title}_ao": shade[f.tris], f"{title}_flat": f.uv, f"{title}_side": f.panel})
    for i, ring in enumerate(rings):
        saved.update({f"ring{i}_at": ring["at"], f"ring{i}_flat": ring["flat"], f"ring{i}_kinds": np.array(ring["kinds"]),
                      f"ring{i}_name": np.array([ring["garment"], str(ring["side"])])})
    np.savez_compressed(base.LABELS / f"dress-{outfit}.npz", **saved)
    bpy.context.scene["drop"] = float(drop)
    return solid
