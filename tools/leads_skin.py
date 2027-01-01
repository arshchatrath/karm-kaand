"""Paint a lead's face and eye maps from scratch: melanin, blood, pores, oil and fine creases.

    python tools/leads_skin.py face|eyes|strands <face.npz> <name> <out folder> <vertex_indices.json> <size>

Everything is computed from positions on the finished face, so there is no photograph, no baked
light and no seam. Images are kept bottom row first until they are saved.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

from leads_face import ATLAS, HAIRLINE, LEADS, around, atlas_uv, brow_hairs, scalp, smooth

LANDMARKS = (1225, 1888, 1052, 367, 1719, 1722, 2199, 1447, 966, 3661, 4390, 3927, 3924, 2608, 3272, 4088, 3443, 268, 493,
             1914, 2044, 1401, 3615, 4240, 4114, 2734, 2509)
SKINS = {
    "ira": dict(base=(.715, .540, .435), melanin=.20, blood=.62, pores=1.3, under_eye=.8, stubble=0, kajal=.55, seed=20,
                brow=(.205, .140, .110), hair=(.165, .112, .084), lip=(.17, .36),
                # x, y on the face in cm, size in cm, strength
                marks=((-1.95, -1.05, .062, .85), (3.25, .55, .040, .45), (2.6, -4.3, .035, .40), (-4.3, 1.4, .030, .35),
                       (.8, 7.4, .028, .30))),
    "kabir": dict(base=(.665, .508, .418), melanin=.23, blood=.48, pores=1.75, under_eye=1.45, stubble=1., kajal=0, seed=51,
                  brow=(.080, .062, .054), under=.80, hair=(.066, .054, .048), fibre=1.5, dull=.86, lip=(.09, .40),
                  marks=((2.95, -1.6, .050, .80), (-3.6, -2.9, .034, .45), (-1.1, 6.4, .030, .40), (4.4, .2, .036, .35),
                         (-2.7, 1.0, .026, .30))),
}
def raster(corners, values, size):
    """Interpolate per-corner values over triangles given in 0..1 texture coordinates."""
    out = np.zeros((size, size, values.shape[-1]), dtype=np.float32)
    seen = np.zeros((size, size), dtype=bool)
    spots = corners * size - .5
    low = np.floor(spots.min(1)).astype(int).clip(0, size - 1)
    high = np.ceil(spots.max(1)).astype(int).clip(0, size - 1)
    for (a, b, c), value, (x0, y0), (x1, y1) in zip(spots, values, low, high):
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9:
            continue
        x, y = np.arange(x0, x1 + 1)[None], np.arange(y0, y1 + 1)[:, None]
        v = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / area
        w = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / area
        inside = (v >= -.002) & (w >= -.002) & (v + w <= 1.002)
        if not inside.any():
            continue
        rows, columns = np.nonzero(inside)
        v, w = v[rows, columns][:, None], w[rows, columns][:, None]
        out[rows + y0, columns + x0] = value[0] * (1 - v - w) + value[1] * v + value[2] * w
        seen[rows + y0, columns + x0] = True
    return out, seen


def nostrils(place, tris, reach=1.3, rays=40):
    """How closed in each corner is around the nose holes, 0 open to 1 deep inside, by casting short rays."""
    box = lambda q, m: (np.abs(q[:, 0]) < 1.6 + m) & (q[:, 1] > -1.6 - m) & (q[:, 1] < 1.2 + m) & (q[:, 2] > 6.5 - m)
    a, b, c = (place[tris[:, k]] for k in range(3))
    normal = np.zeros_like(place)
    for k in range(3):
        np.add.at(normal, tris[:, k], np.cross(b - a, c - a))
    normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-12
    near = box((a + b + c) / 3, 1.)
    a, e1, e2 = a[near], (b - a)[near], (c - a)[near]
    way = np.random.default_rng(3).normal(size=(rays, 3))
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    shut = np.zeros(len(place))
    for i in np.nonzero(box(place, 0))[0]:
        d = way * np.sign(way @ normal[i])[:, None]
        start = place[i] + normal[i] * .01
        h = np.cross(d[:, None], e2[None])
        det = (h * e1).sum(-1)
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        s = start - a
        u = (h * s).sum(-1) / det
        q = np.cross(s, e1)
        v = (d @ q.T) / det
        t = (q * e2).sum(-1) / det
        shut[i] = ((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < reach)).any(1).mean()
    return smooth(.62, .92, shut)[tris]


def split(quads):
    """Triangles as (face, three corner numbers)."""
    whole = np.arange(len(quads))
    second = whole[quads[:, 3] >= 0]
    return np.concatenate([whole, second]), np.concatenate([np.tile((0, 1, 2), (len(whole), 1)), np.tile((0, 2, 3), (len(second), 1))])


def spread(image, seen):
    """Bleed the edge colours into the empty space, so mipmaps never pull in black."""
    nearest = ndimage.distance_transform_edt(~seen, return_distances=False, return_indices=True)
    return image[tuple(nearest)]


def noise(p, scale, seed, octaves=3):
    """Smooth value noise on positions, -1..1; scale is the feature size in cm."""
    rng, total, share, weight = np.random.default_rng(seed), 0, 1., 0
    for _ in range(octaves):
        grid = rng.uniform(-1, 1, (32, 32, 32)).astype(np.float32)
        total = total + share * ndimage.map_coordinates(grid, np.moveaxis(p / scale, -1, 0), order=1, mode="grid-wrap")
        weight += share
        share, scale = share * .5, scale * .47
    return total / weight * 1.6


def ring(points, x, y):
    """Signed distance to a closed outline seen from the front, negative inside."""
    best, inside = np.full(x.shape, 1e9, dtype=np.float32), np.zeros(x.shape, dtype=bool)
    for (ax, ay), (bx, by) in zip(points, np.roll(points, -1, 0)):
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * ex, y - ay - t * ey))
        crosses = (ay > y) != (by > y)
        inside ^= crosses & (x < ex * (y - ay) / (ey if ey else 1e-9) + ax)
    return np.where(inside, -best, best)


def rounded(points, steps=8):
    """A smooth closed curve through the landmarks."""
    from scipy.interpolate import splev, splprep
    loop = np.vstack([points, points[:1]])
    knots, _ = splprep(loop.T, s=0, per=True)
    return np.stack(splev(np.linspace(0, 1, len(points) * steps, endpoint=False), knots), 1)


def save(path, image):
    Image.fromarray((np.clip(image[::-1], 0, 1) * 255 + .5).astype(np.uint8)).save(path)


def strokes(size, starts, ends, bends, widths, power):
    """Draw tapering hairs into a coverage map; coordinates in pixels."""
    cover = np.zeros((size, size), dtype=np.float32)
    for a, b, bend, width, strong in zip(starts, ends, bends, widths, power):
        steps = int(max(4, np.hypot(*(b - a)) * 1.3))
        t = np.linspace(0, 1, steps)[:, None]
        side = np.array([a[1] - b[1], b[0] - a[0]])
        path = a + (b - a) * t + side * bend * np.sin(np.pi * t * .5) * t
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                x, y = np.floor(path[:, 0]).astype(int) + dx, np.floor(path[:, 1]).astype(int) + dy
                gap = np.hypot(x + .5 - path[:, 0], y + .5 - path[:, 1])
                value = np.clip(width * (1 - t[:, 0]) ** .6 + .35 - gap, 0, 1) * strong
                ok = (x >= 0) & (y >= 0) & (x < size) & (y < size)
                np.maximum.at(cover, (y[ok], x[ok]), value[ok])
    return cover


def beard(p, lip, jaw, seed):
    """How thickly a light beard grows, 0 to 1: moustache, chin, and a band along the jaw up to the sideburns."""
    x, y, a = p[..., 0], p[..., 1], around(p)
    order = np.argsort(around(jaw))
    above = y - np.interp(a, around(jaw)[order], jaw[order, 1])
    top = np.interp(a, (0, 18, 40, 58, 70, 80), (1.9, 1.6, 1.5, 2.3, 3.6, 5.5))
    band = smooth(-2.6, -.9, above) * smooth(top + .5, top - 1.6, above) * smooth(100, 70, a)
    band *= np.interp(a, (0, 16, 30, 55, 72, 92), (1., .90, .62, .55, .38, .30))
    corner = jaw[8, 1] + 3.05
    upper = smooth(.02, .16, lip) * smooth(1.12, .72, lip) * smooth(corner - .35, corner + .25, y) * smooth(2.9, 2.3, np.abs(x))
    upper *= .72 + .28 * smooth(.12, .5, np.abs(x))
    grown = np.maximum(band, upper) * smooth(.0, .22, lip) * smooth(5.2, 6.4, p[..., 2] + .055 * a)
    return np.clip(grown * (1 + .55 * noise(p, .9, seed, 2)), 0, 1)


def bristles(p, thick, scale, rng, size, per_cm):
    """Short whiskers that lie down along the skin, as strokes on the sheet."""
    area = (scale[0] * scale[1] * thick).ravel()
    count = int(area.sum(dtype=np.float64) * per_cm)
    picks = np.searchsorted(np.cumsum(area, dtype=np.float64), np.sort(rng.random(count)) * area.sum(dtype=np.float64)).clip(0, size * size - 1)
    rows, columns = np.divmod(picks, size)
    along = p[rows, (columns + 4).clip(0, size - 1)] - p[rows, (columns - 4).clip(0, size - 1)]
    across = p[(rows + 4).clip(0, size - 1), columns] - p[(rows - 4).clip(0, size - 1), columns]
    side = np.sign(p[rows, columns, 0])
    way = np.stack([side * .45 + rng.normal(0, .35, count), -1 + rng.normal(0, .25, count), 0 * side], -1)
    way *= (rng.uniform(.05, .13, count) / np.linalg.norm(way, axis=1))[:, None]
    # How far that is on the sheet: solve for the step along u and v that moves this much on the skin.
    j = np.stack([along, across], -1) / 8
    step = np.linalg.solve(np.einsum("nki,nkj->nij", j, j) + 1e-9 * np.eye(2), np.einsum("nki,nk->ni", j, way)[..., None])[..., 0]
    good = np.linalg.norm(step, axis=1) < size * .012
    start = np.stack([columns, rows], -1)[good].astype(np.float32)
    return strokes(size, start, start + step[good], rng.normal(0, .15, good.sum()), np.full(good.sum(), max(.45, .80 * size / 4096)),
                   rng.uniform(.6, 1, good.sum()))


def face(data, name, out, size):
    spec = SKINS[name]
    rng = np.random.default_rng(spec["seed"])
    use = np.isin(data["mats"], list(ATLAS))
    quads, corners, mats, place = data["quads"][use], data["uvi"][use], data["mats"][use], data["neutral"]
    uv = atlas_uv(data["vt"], corners, mats)
    which, three = split(quads)
    tri_uv = uv[which[:, None], three]
    kind = np.array([list(ATLAS).index(m) for m in mats])[which]
    where = place[quads[which[:, None], three]]
    first = np.concatenate([where, np.repeat(kind[:, None, None], 3, 1)], -1).astype(np.float32)
    first = np.concatenate([first, nostrils(place, quads[which[:, None], three])[..., None]], -1).astype(np.float32)
    image, seen = raster(tri_uv, first, size)
    image = spread(image, seen)
    p, part = image[..., :3], np.round(image[..., 3]).astype(np.int8)
    inside_nose = image[..., 4]
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    skin = part <= 1
    marks = place[list(LANDMARKS) + list(LIPS_EYES)]
    front = smooth(6.5, 8.2, z)
    blob = lambda cx, cy, rx, ry: np.exp(-(((np.abs(x) - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)) * front

    lips = place[list(LIP)][:, :2]
    lip = ring(rounded(lips), x, y)
    lip = np.where(front > .5, lip, 5)
    eyes = np.minimum(*(ring(rounded(place[list(e)][:, :2]), x, y) for e in (EYE_R, EYE_L)))
    eyes = np.where(front > .2, eyes, 5)
    eye = place[list(EYE_L)].mean(0)
    on_lip = smooth(.09, -.12, lip + .035 * noise(p, .16, 60, 2))

    melanin = np.full(x.shape, spec["melanin"], dtype=np.float32)
    blood = np.zeros_like(melanin)
    melanin += .030 * noise(p, 2.6, 1) + .028 * noise(p, .8, 2) + .045 * noise(p, .22, 3, 2)
    blood += .045 * noise(p, 1.5, 4) + .07 * noise(p, .42, 5, 2)
    melanin += .10 * smooth(5.5, 9.0, y) * front + .05 * smooth(-3.5, -7.5, y)
    # Under-eye: a soft brown-violet crescent, stronger towards the nose.
    dx, dy = np.abs(x) - eye[0], y - eye[1]
    crescent = np.exp(-((dy + .85 - .05 * dx ** 2) / .42) ** 2) * np.exp(-((dx + .25) / 1.25) ** 2) * front
    melanin += spec["under_eye"] * .17 * crescent
    blood += spec["under_eye"] * .16 * crescent
    lid = np.exp(-((dy - .72 + .12 * dx ** 2) / .40) ** 2) * np.exp(-(dx / 1.5) ** 2) * front
    melanin += .13 * lid
    blood += .10 * lid + .30 * smooth(.16, .0, eyes)
    nose = blob(0, .55, .85, .75) + .8 * blob(.95, -.15, .45, .5)
    cheek = blob(3.6, -.2, 1.7, 1.5)
    ears = smooth(6.25, 6.9, np.abs(x)) * smooth(-2.5, -1., y) * smooth(5.6, 4.6, y)
    blood += spec["blood"] * (.20 * nose + .17 * cheek + .15 * ears + .08 * blob(0, -5.2, 1.0, .8))
    fold = np.exp(-(((np.abs(x) - 1.45 - .28 * (-.6 - y)) / .28) ** 2)) * smooth(-2.6, -1.2, y) * smooth(.4, -.3, y) * front
    melanin += .06 * fold + .07 * np.exp(-((lip - .22) / .28) ** 2) * smooth(-2.2, -3.0, y) + .05 * np.exp(-((lip - .15) / .3) ** 2)
    corner = blob(2.05, -2.55, .28, .30)
    melanin += .12 * corner
    for mx, my, r, strong in spec["marks"]:
        spot = np.hypot(x - mx, y - my) * (1 + .12 * noise(p, .05, 9, 1))
        melanin += strong * smooth(r * 1.25, r * .55, spot) * front

    # Lips: colour rises toward the wet line, with vertical creases.
    crease = np.abs(noise(np.stack([x * 1., y * .16, z * .3], -1), .075, 11, 2))
    melanin += on_lip * (spec["lip"][1] + .10 * smooth(-.05, -.30, lip) * 0 + .06 * noise(p, .3, 12, 2)) - melanin * on_lip * .5
    blood += on_lip * spec["lip"][0] * (1 + .25 * noise(p, .5, 13, 2)) + on_lip * .20 * smooth(.25, 0, crease)

    # Pores: thousands of little pits, bigger on the nose and inner cheeks, almost none on the lips and lids.
    span = np.linalg.norm(np.gradient(p, axis=1), axis=-1), np.linalg.norm(np.gradient(p, axis=0), axis=-1)
    scale = [np.clip(ndimage.uniform_filter(s, 9), .002, .08) for s in span]  # cm per pixel along u and v
    height = np.zeros((size, size), dtype=np.float32)
    tone = np.zeros((size, size), dtype=np.float32)
    area = (scale[0] * scale[1] * (part == 0) * smooth(-14, -11, y)).ravel()
    count = int(area.sum() * 210)
    picks = np.searchsorted(np.cumsum(area, dtype=np.float64), np.sort(rng.random(count)) * area.sum(dtype=np.float64)).clip(0, size * size - 1)
    rows, columns = np.divmod(picks, size)
    zone = (.45 + .85 * nose + .75 * blob(1.9, .4, 1.2, 1.3) + .25 * blob(0, 7, 2.5, 1.2) + .3 * blob(0, -5, 1.4, .9))[rows, columns]
    zone *= (smooth(.05, .30, lip) * smooth(.05, .5, eyes) * (1 - .6 * lid) * (1 - .5 * crescent))[rows, columns]
    zone *= np.where(z[rows, columns] < 5, .55, 1)
    radius = np.clip(rng.lognormal(-4.75, .28, count) * (.75 + .45 * zone), .0045, .017)
    depth = zone * rng.uniform(.45, 1.2, count)
    reach = 7
    for ox in range(-reach, reach + 1):
        for oy in range(-reach, reach + 1):
            r, c = rows + oy, columns + ox
            ok = (r >= 0) & (c >= 0) & (r < size) & (c < size)
            d = np.hypot(ox * scale[0][rows, columns], oy * scale[1][rows, columns]) / radius
            pit = np.exp(-(d ** 2)) * depth
            use_it = ok & (pit > .02)
            np.maximum.at(tone, (r[use_it], c[use_it]), pit[use_it])
    # Faint sun freckles: a few round dots over the nose and cheeks.
    few = rng.random(count) < .0016 * (cheek + .9 * nose + .06)[rows, columns]
    for ox in range(-14, 15):
        for oy in range(-14, 15):
            r, c = (rows[few] + oy).clip(0, size - 1), (columns[few] + ox).clip(0, size - 1)
            wide = radius[few] * 2.6
            d = np.hypot(ox * scale[0][rows[few], columns[few]], oy * scale[1][rows[few], columns[few]]) / wide
            np.add.at(melanin, (r, c), .11 * np.exp(-d ** 2) * depth[few])
    height -= tone * .0034 * spec["pores"]
    melanin += tone * .075
    # The net of fine lines between pores, then the creases that belong to a face.
    net = np.abs(noise(p, .055, 21, 2)) * .5 + np.abs(noise(p * [1, 2.1, 1], .10, 22, 2)) * .5
    height -= .0011 * smooth(.30, 0, net) * (1 - on_lip) * (.6 + .4 * noise(p, 1, 23, 1))
    height += .0010 * noise(p, .12, 24, 2) * (1 - on_lip)
    height -= on_lip * .0085 * smooth(.30, 0, crease) * smooth(.04, -.10, lip)
    lines = np.abs(noise(p * [.35, 1.8, 1], .22, 25, 2))
    height -= .0016 * smooth(.16, 0, lines) * (crescent + .7 * lid)
    height -= .0010 * smooth(.10, 0, np.abs(noise(p * [.10, 1.0, .1], .55, 26, 1))) * blob(0, 7.2, 3.2, 1.2)

    # Eyebrow and scalp roots painted under the real hair cards.
    hair = np.zeros((size, size), dtype=np.float32)
    grid = near_pixels(p, part, size)
    for side, ids in ((-1, BROW_R), (1, BROW_L)):
        root, tip, bend = brow_hairs(place[list(ids)][:, :2], spec["seed"] + side, full=LEADS[name].get("brow", 1.))
        a, b = grid(root), grid(tip)
        good = np.linalg.norm(a - b, axis=1) < size * .06
        hair = np.maximum(hair, strokes(size, a[good], b[good], bend[good], np.full(good.sum(), .62 * size / 4096), np.full(good.sum(), .95)))
        cloud = ndimage.gaussian_filter(hair, size / 4096 * 9)
        hair = np.maximum(hair, np.clip(cloud * 1.25, 0, spec.get("under", .62)))
    whiskers, shade = np.zeros((size, size), dtype=np.float32), np.zeros((size, size), dtype=np.float32)
    if spec["stubble"]:
        thick = beard(p, lip, place[list(JAW)], spec["seed"] + 3) * (part == 0)
        whiskers = bristles(p, thick, scale, rng, size, 420) * spec["stubble"]
        # Under the whiskers the shaved roots leave a cool grey cast.
        shade = ndimage.gaussian_filter(thick, size / 4096 * 14) * spec["stubble"]
        melanin += .06 * shade
        blood -= .10 * shade
        height += .0022 * whiskers
    # Roots along the hairline, combed back, so the edge is made of hairs instead of a border.
    rng_ = np.random.default_rng(spec["seed"] + 77)
    turn = np.radians(rng_.uniform(-62, 62, 1500))
    level = np.interp(np.degrees(np.abs(turn)), HAIRLINE[:, 0], HAIRLINE[:, 1]) + rng_.normal(.05, .30, 1500)
    root = np.stack([np.sin(turn) * 7.0, level], 1)
    side = np.sign(root[:, 0] - 1)
    tip = root + np.stack([side * rng_.uniform(.05, .5, 1500), rng_.uniform(.6, 1.3, 1500)], 1) * [1, 1]
    a, b = grid(root), grid(tip)
    good = (np.linalg.norm(a - b, axis=1) < size * .07) & (np.linalg.norm(a - b, axis=1) > size * .004)
    fringe = strokes(size, a[good], b[good], rng_.normal(0, .12, good.sum()), np.full(good.sum(), .60 * size / 4096), np.full(good.sum(), .70)) * skin
    # Combed strands: lines that run back over the crown and back along the sides.
    lie = smooth(4.2, 6.4, np.abs(x))
    combed = (1 - lie) * noise(p * [1, .05, .05], .085, 33, 2) + lie * noise(p * [.05, 1, .05], .085, 34, 2)
    grown = scalp(p + np.stack([0 * x, .42 * combed, 0 * x], -1)) * skin
    stipple = .62 + .38 * noise(p * [1, .5, 1], .06, 31, 2)
    stipple = stipple + (.94 + .06 * noise(p * [1, .4, .4], .05, 32, 1) - stipple) * smooth(.55, .95, scalp(p, 1.0))
    grown = np.clip(grown * (.55 + .62 * smooth(.35, 1, scalp(p, 1.1))) * stipple, 0, .93)
    grown = np.maximum(grown, fringe)

    skin_colour = np.array(spec["base"], dtype=np.float32) * np.exp(
        -melanin[..., None] * np.array([.62, .95, 1.25]) - blood[..., None] * np.array([.10, .72, .58]))
    skin_colour *= 1 - shade[..., None] * np.array([.36, .31, .25])
    kajal = smooth(.10, -.01, eyes) * (z > 8) * spec["kajal"]
    skin_colour *= 1 - kajal[..., None] * np.array([.78, .80, .80])
    skin_colour += (np.array(spec["brow"]) - skin_colour) * np.maximum(hair, .92 * whiskers)[..., None]
    # Lips lean to rose; blood under brown skin alone comes out orange.
    skin_colour *= 1 + on_lip[..., None] * np.array([-.06, -.05, .10])
    skin_colour += (np.array(spec["hair"]) * (1 + .55 * np.clip(combed, -1, 1))[..., None] - skin_colour) * grown[..., None]

    oily = .75 * blob(0, 1.2, .8, 2.0) + .55 * blob(0, 7, 2.6, 1.3) + .35 * blob(0, -5.2, 1.0, .8) + .22 * blob(3.3, 1.0, 1.2, .9)
    rough = .56 - .17 * np.clip(oily, 0, 1) + .045 * noise(p, .9, 41, 2) + .05 * noise(p, .10, 42, 1) + .10 * tone
    rough += .05 * smooth(-6.5, -8, y)
    rough = rough + (.37 + .07 * noise(p, .25, 43, 2) - rough) * on_lip
    rough = rough + (.30 - rough) * smooth(.06, -.02, eyes)
    rough = rough + (.80 - rough) * np.maximum(grown, np.maximum(hair, whiskers) * .7)
    if "dull" in spec:  # the scalp shows between curls, where any shine turns into white dots in the sun
        rough = rough + (1 - rough) * smooth(.55, .85, grown)
    through = np.clip(.46 + .9 * blood, .3, 1) * (1 - .8 * grown)

    # Inside the nose the lining is dark and wet red, and hardly any light gets there.
    skin_colour *= 1 - inside_nose[..., None] * np.array([.72, .84, .86])
    rough += .2 * inside_nose
    through *= 1 - .9 * inside_nose

    colour = skin_colour
    gums, teeth = part == 2, part == 3
    meat = np.array([.50, .235, .225]) * (1 + .12 * noise(p, .35, 51)[..., None])
    meat *= .72 * (.45 + .55 * smooth(4.5, 8.5, z))[..., None]
    bone = np.array([.80, .745, .64]) * (1 + .035 * noise(p, .3, 52)[..., None])
    bone *= .80 * (.40 + .60 * smooth(6.8, 9.6, z))[..., None]
    for region, paint, r in ((gums, meat, .34), (teeth, bone, .24)):
        colour[region], rough[region], through[region] = paint[region], r, .75 if r > .3 else .25
        height[region] = (.004 * noise(p, .09, 53, 2))[region] if r > .3 else 0

    slope = [ndimage.sobel(height, axis=a) / 8 / s for a, s in ((1, scale[0]), (0, scale[1]))]
    normal = np.stack([-slope[0], -slope[1], np.ones_like(height)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    save(out / f"{name}-face-colour.png", colour)
    save(out / f"{name}-face-normal.png", normal * .5 + .5)
    save(out / f"{name}-face-surface.png", np.stack([np.ones_like(rough), rough, through], -1))
    print(f"{name}: face maps {size}px, {count:,} pores")


def near_pixels(p, part, size):
    """Turn front-view positions into texture pixels."""
    from scipy.spatial import cKDTree
    step = 4
    rows, columns = np.mgrid[0:size:step, 0:size:step]
    spots, ok = p[::step, ::step], (part[::step, ::step] == 0) & (p[::step, ::step, 2] > 4)
    tree, r, c = cKDTree(spots[ok][:, :2]), rows[ok], columns[ok]

    def find(xy):
        gap, near = tree.query(xy, k=6)
        share = 1 / (gap + 1e-4)
        share /= share.sum(1, keepdims=True)
        return np.stack([(c[near] * share).sum(1), (r[near] * share).sum(1)], -1)
    return find


def strands(name, out, size=2048):
    """Hair sheet. Upper three quarters: eight clumps, roots at the bottom of each tile, dense to wispy.
    Bottom quarter: lash cluster, brow tuft, baby hair, and a plain patch for the hair tie."""
    rng = np.random.default_rng(SKINS[name]["seed"] + 9)
    alpha, tone = np.zeros((size, size), dtype=np.float32), np.ones((size, size), dtype=np.float32)
    lean = np.zeros((size, size), dtype=np.float32)

    def lay(x0, y0, w, h, locks, count, thick, spread_, wave, short=.55, curve=0., ragged=.05, tall=1.):
        """Strands gather into locks that start raggedly and taper, so the card keeps its shape when it is small on screen."""
        v = (np.arange(h) + .5) / h
        middles = np.linspace(.5 - spread_, .5 + spread_, locks) + rng.normal(0, .02, locks) if locks > 1 else np.array([.5])
        for k, middle in enumerate(middles):
            side = abs(middle - .5) / max(spread_, .01)
            starts, ends = ragged * rng.uniform(.0, 1) + .05 * side * (ragged > 0), tall * rng.uniform(short, 1.) * (1 - .18 * side)
            bend, turn, tip = rng.uniform(4, 8), rng.uniform(0, 6.3), .5 + (middle - .5) * .55 + rng.normal(0, .04)
            for _ in range(count):
                stray = rng.random() < .07
                offset = rng.normal(0, .42) * .19 * (2.4 if stray else 1)
                begin = starts + ragged * rng.exponential(.5)
                reach = ends * rng.uniform(.80, 1) if not stray else tall * rng.uniform(short, 1)
                thin = np.interp(v, (0, .15, .6, 1), (.8, 1, .75, .15))
                x = middle + (tip - middle) * v ** 1.4 + offset * thin + wave * np.sin(v * bend + turn) * v + curve * v ** 2
                x = x + .006 * np.sin(v * rng.uniform(9, 18) + rng.uniform(0, 6))
                centre = x0 + np.clip(x, .02, .98) * w
                fade = np.clip((reach - v) / reach * 3, 0, 1) ** .6 * np.clip((v - begin) / .02, 0, 1)
                half, shade = thick * rng.uniform(.6, 1.25), rng.uniform(.55, 1.55)
                for step in range(-4, 5):
                    column = np.floor(centre).astype(int) + step
                    gap = column + .5 - centre
                    cover = np.clip(half * fade + .5 - np.abs(gap), 0, 1) * (v < reach) * (v > begin)
                    ok = (column >= x0) & (column < x0 + w)
                    r, c, a = np.arange(h)[ok] + y0, column[ok], cover[ok]
                    wins = (a > alpha[r, c] - .25 * (rng.random() < .5)) & (a > .02)
                    r, c = r[wins], c[wins]
                    alpha[r, c] = np.maximum(alpha[r, c], a[wins])
                    tone[r, c] = shade
                    lean[r, c] = np.clip(gap[ok][wins] / (half + .5), -1, 1)

    tile, base = size // 8, size // 4
    for i, (locks, count, wide) in enumerate(((6, 46, .34), (6, 42, .34), (5, 42, .32), (4, 40, .30), (2, 50, .17), (1, 60, 0), (1, 30, 0), (2, 8, .26))):
        lay(i * tile, base, tile, size - base, locks, count, 1.5, wide, .012 + .010 * i, .72 if i < 5 else .75, ragged=.022)
    lay(0, 0, tile * 2, base, 9, 2, 3.0, .43, .01, .55, ragged=0, tall=.74)
    lay(tile * 2, 0, tile * 2, base, 3, 9, 3.0, .20, .02, .7, .06, ragged=.03, tall=.9)
    lay(tile * 4, 0, tile * 2, base, 3, 7, 2.0, .22, .05, .5, .10, ragged=.04)
    alpha[:base, tile * 6:] = 1
    fibre = SKINS[name].get("fibre", 1.)  # how far single hairs stand out from the lock
    colour = np.array(SKINS[name]["hair"], dtype=np.float32) * tone[..., None] ** fibre
    v = np.clip((np.mgrid[0:size, 0:size][0] - base) / (size - base), 0, 1)
    colour = colour * (.80 + .55 * v[..., None] * np.array([1.15, .95, .75]))
    colour[:base, :tile * 2] = (.115, .080, .068)
    colour[:base, tile * 2:tile * 4] = np.array(SKINS[name]["brow"]) * tone[:base, tile * 2:tile * 4, None] ** .5
    weave = .8 + .2 * np.sin(np.arange(tile * 2) * .35)[None] * np.sin(np.arange(base) * .35)[:, None]
    colour[:base, tile * 6:] = np.array([.20, .055, .06]) * weave[..., None]
    known = alpha > .3
    colour = spread(colour, known)
    normal = np.stack([lean * .75, np.zeros_like(lean), np.sqrt(1 - (lean * .75) ** 2)], -1)
    rough = np.clip(SKINS[name].get("dull", .46) + .10 * fibre * (tone - 1), .3, .98)
    image = np.concatenate([colour, np.clip(alpha * 1.15, 0, 1)[..., None]], -1)
    save(out / f"{name}-strands-colour.png", image)
    save(out / f"{name}-strands-normal.png", normal * .5 + .5)
    save(out / f"{name}-strands-surface.png", np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], -1))


def eyes(name, out, size=1024):
    """Both eyes side by side on top, the tear line below. Radii are shares of one eye's square."""
    rng = np.random.default_rng(SKINS[name]["seed"] + 5)
    colour = np.ones((size, size, 3), dtype=np.float32) * np.array([.52, .37, .32])
    rough = np.full((size, size), .12, dtype=np.float32)
    height = np.zeros((size, size), dtype=np.float32)
    half = size // 2
    v, u = (np.mgrid[0:half, 0:half] + .5) / half - .5
    r, angle = np.hypot(u, v), np.arctan2(v, u)
    for side in (0, 1):
        spin = rng.uniform(0, 6.28)
        fibre = lambda count, twist, seed: ndimage.map_coordinates(
            np.random.default_rng(seed + side).uniform(-1, 1, (24, count)).astype(np.float32),
            [r / IRIS * 9, ((angle + spin) / (2 * np.pi) % 1 + twist * r) * count], order=1, mode="grid-wrap")
        t = np.clip(r / IRIS, 0, 1.4)
        strands = .55 * fibre(170, .02, 7) + .45 * fibre(64, -.03, 9)
        brown = np.array([.205, .105, .052]) * (1 + .55 * strands[..., None])
        warm = np.array([.36, .195, .085]) * (1 + .5 * strands[..., None])
        collar = np.exp(-((t - .52 - .03 * fibre(40, 0, 3)) / .13) ** 2)
        iris = brown + (warm - brown) * (.75 * collar)[..., None]
        iris *= (1 - .80 * smooth(.78, 1.0, t))[..., None]
        iris *= smooth(.33, .41, t + .012 * fibre(60, 0, 4))[..., None] * .97 + .012
        white = np.array([.665, .625, .585]) * (1 - .16 * smooth(.33, .5, r))[..., None]
        white *= 1 - np.array([.0, .14, .15]) * (smooth(.24, .42, np.abs(u)) * .9)[..., None]
        veins = np.zeros((half, half), dtype=np.float32)
        for _ in range(26):
            a = rng.choice([0, np.pi]) + rng.normal(0, .55)
            path_r, spot = np.linspace(.49, rng.uniform(.27, .36), 90), a
            for q in path_r:
                spot += rng.normal(0, .012)
                cx, cy = (np.array([np.cos(spot), np.sin(spot)]) * q + .5) * half
                if 1 <= cx < half - 2 and 1 <= cy < half - 2:
                    veins[int(cy), int(cx)] = max(veins[int(cy), int(cx)], .55 * (q - .2) / .29)
        veins = ndimage.gaussian_filter(veins, .75) * 1.6
        white *= 1 - np.array([.05, .42, .45]) * np.clip(veins, 0, 1)[..., None]
        edge = smooth(IRIS * .955, IRIS * 1.07, r)[..., None]
        block = iris + (white - iris) * edge
        x0 = side * half
        colour[half:, x0:x0 + half] = block
        rough[half:, x0:x0 + half] = .13 + .06 * edge[..., 0]
        height[half:, x0:x0 + half] = edge[..., 0] * (.5 * veins + .25 * ndimage.gaussian_filter(rng.normal(0, 1, (half, half)), 5) * 5)
    slope = [ndimage.sobel(height, axis=a) / 8 * .35 for a in (1, 0)]
    normal = np.stack([-slope[0], -slope[1], np.ones_like(height)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    save(out / f"{name}-eyes-colour.png", colour)
    save(out / f"{name}-eyes-normal.png", normal * .5 + .5)
    # The lids and lashes keep skylight off the upper half of the ball.
    shut = np.ones_like(rough)
    shut[half:] = np.tile(1 - .62 * smooth(.02, .30, v) - .20 * smooth(.30, .46, r), (1, 2))
    save(out / f"{name}-eyes-surface.png", np.stack([shut, rough, np.zeros_like(rough)], -1))


IRIS = .20
LIPS_EYES = ()
BROW_R, BROW_L = LANDMARKS[17:22], LANDMARKS[22:27]
EYE_R = EYE_L = LIP = JAW = ()


def landmarks(path):
    """The model's own list of 68 points; outlines used above are filled from it."""
    global EYE_R, EYE_L, LIP, JAW, BROW_R, BROW_L
    import json
    ids = json.loads(Path(path).read_text(encoding="utf-8"))["idx_to_landmark_verts"]
    BROW_R, BROW_L, EYE_R, EYE_L, LIP, JAW = ids[17:22], ids[22:27], ids[36:42], ids[42:48], ids[48:60], ids[:17]


if __name__ == "__main__":
    part, source, name, folder, points, size = sys.argv[1:]
    landmarks(points)
    folder = Path(folder)
    {"face": lambda: face(np.load(source), name, folder, int(size)), "eyes": lambda: eyes(name, folder),
     "strands": lambda: strands(name, folder)}[part]()
