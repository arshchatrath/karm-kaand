"""Weave, sew, dye and wear the clothes of a lead: colour, normal and surface maps for one outfit.

    python tools/leads_fabric.py <dress-outfit.npz> <face colour map> <skin image> <shoe image> <name> <outfit> <out folder> <size>

Folds come from the simulated cloth, threads and seams are drawn in pattern metres, so nothing stretches.
Images are kept bottom row first until they are saved.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

from leads_face import smooth
from leads_skin import raster, save, spread

LOOKS = {
    "ira-formal": dict(
        kurta=dict(colour=(.350, .335, .190), weave="slub", thread=.00105, rough=.86, sheen=.10, stitch=(.60, .47, .20),
                   trim=dict(colour=(.66, .52, .25), neck=.0085, cuff=.011, hem=.013), placket=(.150, 5)),
        dupatta=dict(colour=(.745, .530, .165), weave="gauze", thread=.00115, rough=.80, sheen=.14, stitch=(.60, .30, .05),
                     bands=((.012, .010, (.42, .16, .07)), (.028, .004, (.42, .16, .07))), motif=(.082, (.93, .80, .48), "dot")),
        pants=dict(colour=(.780, .755, .690), weave="plain", thread=.00095, rough=.88, sheen=.08, uneven=.35, stitch=(.72, .68, .60)),
        shoes=dict(colour=(.46, .275, .135), rough=.52)),
    "ira-casual": dict(
        kurta=dict(colour=(.470, .290, .255), weave="plain", thread=.00100, rough=.88, sheen=.09, stitch=(.62, .33, .26),
                   trim=dict(colour=(.86, .77, .64), neck=.006, cuff=.007, hem=.007), motif=(.046, (.88, .79, .66), "leaf")),
        pants=dict(colour=(.170, .235, .345), weave="twill", thread=.00110, rough=.84, sheen=.05, stitch=(.62, .40, .17), faded=.5),
        shoes=dict(colour=(.30, .165, .085), rough=.50)),
    "kabir-plain": dict(
        neck=(.03, .11),  # below the stubble
        kurta=dict(colour=(.132, .146, .190), fold=2.1, weave="jersey", thread=.00125, rough=.90, sheen=.06, stitch=(.140, .152, .192), rib=.019, uneven=.6),
        pants=dict(colour=(.165, .212, .295), weft=.20, fold=1.6, weave="twill", thread=.00100, rough=.86, sheen=.05, stitch=(.60, .40, .19), faded=.75, worn=(.70, .49),
                   pockets=(.098, .945, .070, .150)),
        # detail: how strongly the source picture's own shading shows; blank: spots of its sheet to wipe clean (left, top, right, bottom).
        shoes=dict(colour=(.80, .795, .775), rough=.60, detail=1., blank=((.345, .49, .405, .63), (.560, .49, .620, .63)))),
}


def grain(shape, cells, seed, octaves=3):
    """Soft random cloud, about -1..1; cells is the feature size in pixels."""
    rng, total, share = np.random.default_rng(seed), np.zeros(shape, dtype=np.float32), 1.
    cells = np.atleast_1d(cells) * np.ones(2)
    for _ in range(octaves):
        grid = rng.normal(0, 1, [int(n / c) + 4 for n, c in zip(shape, cells)]).astype(np.float32)
        total += share * ndimage.zoom(grid, [(n + 2 * c) / g for n, c, g in zip(shape, cells, [int(n / c) + 4 for n, c in zip(shape, cells)])],
                                      order=1)[:shape[0], :shape[1]]
        share, cells = share * .55, np.maximum(cells * .48, 1.01)
    return total / 1.4


def threads(kind, a, b, pitch, seed):
    """Height (0..1) of woven yarns at pattern metres (a across, b along), and which yarn lies on top."""
    rng = np.random.default_rng(seed)
    warp, weft = a / pitch, b / pitch
    # Yarns wander and vary in thickness: that is what reads as cloth rather than a grid.
    lots = rng.normal(0, 1, (2, 4096)).astype(np.float32)
    i, j = np.floor(warp).astype(int), np.floor(weft).astype(int)
    wide = .10 if kind != "slub" else .22
    slub_a = ndimage.map_coordinates(lots, [np.zeros_like(warp), (i * 7.13 + b / .031) % 4095], order=1)
    slub_b = ndimage.map_coordinates(lots, [np.ones_like(warp), (j * 5.37 + a / .027) % 4095], order=1)
    x, y = warp - i - .5, weft - j - .5
    round_a = np.sqrt(np.clip(1 - (x / (.50 + wide * .5 * slub_a).clip(.3, .75)) ** 2, 0, 1))
    round_b = np.sqrt(np.clip(1 - (y / (.50 + wide * .5 * slub_b).clip(.3, .75)) ** 2, 0, 1))
    if kind == "jersey":
        # Knit: columns of little Vs, no crossing yarns.
        lean = weft - np.abs(x) * 1.1
        height = np.sqrt(np.clip(1 - (np.abs(np.abs(x) - .25) / .25) ** 2, 0, 1)) * (.72 + .28 * np.cos(2 * np.pi * lean))
        return height.astype(np.float32), (.6 * slub_a).astype(np.float32), np.ones_like(i, dtype=bool)
    if kind == "twill":
        over = ((i + j) % 3 != 0)
    else:
        over = ((i + j) % 2 == 0)
    high = np.where(over, round_a * (.75 + .25 * np.cos(np.pi * y)), round_b * (.75 + .25 * np.cos(np.pi * x)))
    low = np.where(over, round_b, round_a) * .45
    height = np.maximum(high, low)
    if kind == "gauze":
        height *= .9
    tint = np.where(over, slub_a, slub_b)
    return height.astype(np.float32), tint.astype(np.float32), over


def motif(kind, a, b, pitch):
    """A small hand-block repeat, half-dropped every other column; 0..1 coverage."""
    column = np.floor(a / pitch)
    u = a / pitch - column - .5
    v = b / pitch + .5 * (column % 2)
    row = np.floor(v)
    v = v - row - .5
    wobble = .012 * np.sin(column * 12.9 + row * 78.2)
    u, v = (u + wobble) * pitch, (v - wobble) * pitch
    if kind == "dot":
        r, t = np.hypot(u, v), np.arctan2(v, u)
        flower = r - .0042 * (1 + .30 * np.cos(5 * t))
        return smooth(.0006, -.0006, flower) * smooth(.0008, .0014, np.abs(r - .0016) + .0006)
    out = np.zeros_like(u)
    for angle, size, dy in ((0, 1, .0035), (.85, .72, -.0010), (-.85, .72, -.0010)):
        c, s = np.cos(angle), np.sin(angle)
        x, y = c * u - s * (v - dy), s * u + c * (v - dy)
        y = y - .0048 * size
        leaf = np.abs(x) - .0024 * size * np.clip(1 - (y / (.0052 * size)) ** 2, 0, 1)
        vein = smooth(.00025, .0006, np.abs(x)) * .8 + .2
        out = np.maximum(out, smooth(.0004, -.0004, leaf) * (np.abs(y) < .0052 * size) * vein)
    stem = (np.abs(u) < .0005) & (v < .001) & (v > -.0085)
    return np.maximum(out, stem)


def tangent_frame(corners, spots):
    """Directions in space in which the atlas u and v grow, one pair per triangle."""
    a, b = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    s, t = spots[:, 1] - spots[:, 0], spots[:, 2] - spots[:, 0]
    area = s[:, 0] * t[:, 1] - s[:, 1] * t[:, 0]
    area = np.where(np.abs(area) < 1e-14, 1e-14, area)[:, None]
    return (a * t[:, 1:] - b * s[:, 1:]) / area, (b * s[:, :1] - a * t[:, :1]) / area


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def grow(image, size):
    return ndimage.zoom(image, (size / image.shape[0], size / image.shape[1]) + (1,) * (image.ndim - 2), order=1) if image.shape[0] != size else image


def paint(data, face_map, skin_map, shoe_map, name, outfit, out, size):
    looks = LOOKS[f"{name}-{outfit}"]
    metre = float(data["scale"]) * size  # pixels per metre of cloth
    half = size // 2
    colour = np.full((size, size, 3), .3, dtype=np.float32)
    height = np.zeros((size, size), dtype=np.float32)     # metres
    shade = np.ones((size, size), dtype=np.float32)
    rough = np.full((size, size), .85, dtype=np.float32)
    through = np.zeros((size, size), dtype=np.float32)
    bend = np.zeros((half, half, 3), dtype=np.float32)
    bend[..., 2] = 1
    filled = np.zeros((size, size), dtype=bool)
    tags, light_uv = data["light_tag"], data["light_uv"]
    frame = tangent_frame(data["light_p"], light_uv)

    for title in ("kurta", "pants", "dupatta"):
        if f"{title}_uv" not in data:
            continue
        look = looks[title]
        # Folds: fine cloth normals seen from the light mesh.
        spots = data[f"{title}_uv"]
        first = np.concatenate([data[f"{title}_n"], data[f"{title}_ao"][..., None], data[f"{title}_flat"],
                                np.repeat(data[f"{title}_side"][:, None, None], 3, 1)], -1).astype(np.float32)
        image, seen = raster(spots, first, half)
        low, high = np.nonzero(seen)
        y0, y1, x0, x1 = max(low.min() - 6, 0), min(low.max() + 7, half), max(high.min() - 6, 0), min(high.max() + 7, half)
        box, big = np.s_[y0:y1, x0:x1], np.s_[2 * y0:2 * y1, 2 * x0:2 * x1]
        image, seen = image[box], seen[box]
        blank = ndimage.binary_dilation(seen, iterations=5)
        image = spread(image, seen)
        mine = tags == title
        rows = np.nonzero(mine)[0]
        # The lining borrows a corner of the same sheet, but faces the other way.
        own = np.array([t for t in rows if seen_centre(light_uv[t], half, y0, x0, seen, image, data["light_n"][t].mean(0),
                                                           data["light_p"][t].mean(0)[2] if title == "pants" else None)])
        about = np.concatenate([data["light_n"][own], np.repeat(frame[0][own][:, None], 3, 1), np.repeat(frame[1][own][:, None], 3, 1)], -1)
        base, on = raster((light_uv[own] * half - (x0, y0)) / max(seen.shape), about.astype(np.float32), max(seen.shape))
        base, on = base[:seen.shape[0], :seen.shape[1]], on[:seen.shape[0], :seen.shape[1]]
        base = spread(base, on)
        n, t, b = unit(base[..., :3]), base[..., 3:6], base[..., 6:9]
        t, b = unit(t - n * (t * n).sum(-1, keepdims=True)), unit(b - n * (b * n).sum(-1, keepdims=True))
        fine = unit(ndimage.gaussian_filter(image[..., :3], (1.2, 1.2, 0)))
        local = np.stack([(fine * t).sum(-1), (fine * b).sum(-1), (fine * n).sum(-1).clip(.25)], -1)
        local = unit(local * np.array([look.get("fold", 1.25)] * 2 + [1]))
        bend[box] = np.where(blank[..., None], local, bend[box])

        # Everything woven or sewn, at full size.
        want = (2 * (y1 - y0), 2 * (x1 - x0))
        up = lambda layer: ndimage.zoom(layer, 2, order=1)
        a, c = up(image[..., 4]), up(image[..., 5])
        side = np.round(ndimage.zoom(image[..., 6], 2, order=0))
        mask = ndimage.zoom(blank, 2, order=0)
        seed = 100 + sum(map(ord, title))
        # Whole pixels per thread, or the weave beats against the pixel grid.
        pitch_ = max(3, round(look["thread"] * metre)) / metre
        yarn, tint, over = threads(look["weave"], a, c, pitch_, seed)
        lift = .00016 if look["weave"] != "twill" else .00020
        high_ = yarn * lift
        tone = 1 + .055 * look.get("uneven", 1) * tint + .20 * (yarn - .72) + .055 * grain(want, 210, seed + 1) + .03 * grain(want, 28, seed + 2)
        dye = np.array(look["colour"], dtype=np.float32) * np.ones((*want, 1), dtype=np.float32)
        if look["weave"] == "twill":
            pale = np.array([.52, .56, .62])
            share = np.where(over, 0, look.get("weft", .38)) + .10 * tint.clip(-1, 1)
            # Rubbed knees and thighs.
            z = c
            thigh, knee = look.get("worn", (.62, .43))
            worn = np.exp(-((z - thigh) / .16) ** 2) * .55 + np.exp(-((z - knee) / .06) ** 2) * .30
            share = share + look.get("faded", 0) * worn * (.7 + .3 * grain(want, 60, seed + 3)) * smooth(0, .6, np.exp(-((np.abs(a) - .11) / .06) ** 2))
            dye = dye + (pale - dye) * np.clip(share, 0, .75)[..., None]
        ao = up(image[..., 3]).clip(0, 1)
        r = look["rough"] + .05 * (yarn - .7) + .03 * grain(want, 90, seed + 4)

        edges = seam_lines(data, title)
        flat = np.stack([a, c], -1)
        near = ndimage.binary_dilation(mask, iterations=1) & mask
        for kind, tree, along, sides in edges:
            choose = near & (np.isin(side, list(sides)))
            pick = np.nonzero(choose)
            gap = np.full(want, 9., dtype=np.float32)
            run = np.zeros(want, dtype=np.float32)
            d, k = tree.query(np.concatenate([flat[pick], side[pick][:, None] * 10], 1), distance_upper_bound=.05, workers=4)
            found = np.isfinite(d)
            gap[pick[0][found], pick[1][found]] = d[found]
            run[pick[0][found], pick[1][found]] = along[k[found]]
            sew(kind, look, title, gap, run, high_, dye, tone, r, ao)
        if "bands" in look:
            data_ring = edges_for_bands(data, title)
            across = np.minimum(a - data_ring[0], data_ring[1] - a)
            for at, thick, paint_ in look["bands"]:
                line = smooth(thick / 2 + .0003, thick / 2 - .0003, np.abs(across - at))
                dye += (np.array(paint_) - dye) * (line * .88)[..., None]
                high_ += line * .00008
        if "motif" in look:
            pitch, paint_, kind = look["motif"]
            print_ = motif(kind, a, c, pitch) * (.80 + .16 * grain(want, 5, seed + 6)).clip(0, 1)
            if "bands" in look:
                print_ *= across > .045
            dye += (np.array(paint_, dtype=np.float32) - dye) * (print_ * .82)[..., None]
        if "placket" in look:
            placket(look, a, c, side, float(data["neck"][1]), high_, dye, tone, r, data, title)
        if "pockets" in look:
            pockets(look, a, c, side, high_, dye, tone)
        view = mask
        colour[big] = np.where(view[..., None], dye * tone[..., None].clip(.45, 1.5), colour[big])
        height[big] = np.where(view, high_, height[big])
        shade[big] = np.where(view, ao, shade[big])
        rough[big] = np.where(view, r, rough[big])
        filled[big] |= view

        # A plain piece of the same cloth lines the inside; it sits a little darker.
        if title != "pants":
            corner = data["swatch_at"][list(data["swatch_names"]).index(title)]
            span = int(.25 * metre) + 2
            sx, sy = (np.array(corner) * size).astype(int)
            gx, gy = np.meshgrid((np.arange(span) + sx - corner[0] * size) / metre, (np.arange(span) + sy - corner[1] * size) / metre)
            yarn, tint, _ = threads(look["weave"], gx, gy, max(3, round(look["thread"] * metre)) / metre, seed + 9)
            area = np.s_[sy:sy + span, sx:sx + span]
            colour[area] = np.array(look["colour"]) * (.86 + .07 * tint + .20 * (yarn - .72))[..., None]
            height[area], shade[area], rough[area] = yarn * lift, .62, look["rough"]
            filled[area] = True

    skin(data, face_map, skin_map, colour, height, shade, rough, through, filled, size, looks.get("neck", (.16, .30)))
    leather(data, shoe_map, looks["shoes"], colour, height, shade, rough, filled, size)

    colour = spread(colour, filled)
    slope = [ndimage.sobel(height, axis=k) / 8 * metre for k in (1, 0)]
    normal = grow(bend, size)
    normal[..., 0] -= slope[0] * normal[..., 2]
    normal[..., 1] -= slope[1] * normal[..., 2]
    normal = unit(normal)
    # Deep folds hold a little less light and more dust; the loader multiplies occlusion only into soft light.
    save(out / f"{name}-{outfit}-solid-colour.png", colour)
    save(out / f"{name}-{outfit}-solid-normal.png", normal * .5 + .5)
    save(out / f"{name}-{outfit}-solid-surface.png", np.stack([shade, rough, through], -1))
    print(f"{name} {outfit}: cloth maps {size}px, {metre / 1000:.2f} px/mm")


def seen_centre(spots, half, y0, x0, seen, fine, normal, z):
    x, y = (spots.mean(0) * half - (x0, y0)).astype(int)
    if not (0 <= y < seen.shape[0] and 0 <= x < seen.shape[1] and seen[y, x] and fine[y, x, :3] @ normal > 0):
        return False
    return z is None or abs(z - fine[y, x, 5]) < .2  # a trouser pattern is drawn at its own height


def edges_for_bands(data, title):
    flat = data[f"{title}_flat"].reshape(-1, 2)
    return flat[:, 0].min(), flat[:, 0].max()


def seam_lines(data, title):
    """Pattern edges as searchable points with the distance run along them, grouped by kind."""
    groups, i = {}, 0
    while f"ring{i}_flat" in data:
        garment, side = data[f"ring{i}_name"]
        if garment == title:
            ring, kinds = data[f"ring{i}_flat"], data[f"ring{i}_kinds"]
            for a, b, kind in zip(ring, np.roll(ring, -1, 0), kinds):
                n = max(2, int(np.linalg.norm(b - a) / .0006))
                t = np.linspace(0, 1, n, endpoint=False)[:, None]
                points, runs, sides = groups.setdefault(str(kind), ([], [], set()))
                start = runs[-1][-1] + .0006 if runs else 0
                points.append(np.c_[a + (b - a) * t, np.full(n, float(side) * 10)])
                runs.append(start + np.linalg.norm(b - a) * t[:, 0])
                sides.add(int(side))
        i += 1
    if title == "kurta":
        # The armhole seam a tailor would add: from the shoulder line down to the armpit.
        x, z = data["armhole"]
        t = np.linspace(-1, 1, 500)
        for s in (-1, 1):
            for side in (0, 1):
                line = np.stack([s * (x + .004 - .016 * np.cos(t * 1.4)), z - .055 + .125 * t], 1)
                points, runs, sides = groups.setdefault("armhole", ([], [], set()))
                points.append(np.c_[line, np.full(500, side * 10.)])
                runs.append((t + 1) * .125 + (0 if not runs else runs[-1][-1]))
                sides.add(side)
    return [(k, cKDTree(np.vstack(p)), np.concatenate(r), s) for k, (p, r, s) in groups.items()]


def sew(kind, look, title, gap, run, height, dye, tone, rough, ao):
    """Seams sink, hems are double cloth with a stitch line, trims carry a woven braid."""
    step = lambda low, high: smooth(low, high, gap)
    trim = look.get("trim", {})
    stitches = lambda at, pitch=.0030, w=.00042: (np.abs(gap - at) < w) & ((run / pitch) % 1 < .68)
    braid = trim.get(kind if kind != "slit" else "hem", 0)
    if kind in ("side", "shoulder", "under", "inseam", "armhole"):
        height -= .00055 * (1 - step(0, .0011))
        height += .00016 * np.exp(-((gap - .0032) / .0016) ** 2)
        pucker = np.sin(run / .0062 * 2 * np.pi + np.sin(run / .021) * 2) * np.exp(-(gap / .0055) ** 2)
        height += .00009 * pucker
        tone *= 1 - .16 * (1 - step(0, .0012))
        if look["weave"] == "twill" and kind in ("inseam", "side"):
            for at in (.0045, .0085) if kind == "inseam" else (.0045,):
                line = stitches(at)
                dye[line] = look["stitch"]
                height[line] += .00025
    if kind in ("neck", "cuff", "hem", "slit", "end", "border"):
        fold = {"neck": .011, "cuff": .018, "hem": .022, "slit": .013, "end": .012, "border": .003}[kind]
        height += .00034 * (1 - step(fold - .0008, fold + .0008))
        pucker = np.sin(run / .0068 * 2 * np.pi + np.sin(run / .017) * 2) * np.exp(-((gap - fold) / .005) ** 2)
        height += .00012 * pucker
        if kind != "border":
            line = stitches(fold - .0012)
            dye[line] = look["stitch"]
            height[line] += .00022
        tone *= 1 + .05 * np.exp(-(gap / .0012) ** 2)
        rough += .02 * np.exp(-(gap / .002) ** 2)
    if kind == "neck" and "rib" in look:
        # A knitted band: fine ribs across it and a sunken seam where it joins.
        band = gap < look["rib"]
        height += np.where(band, .00030 + .00022 * np.cos(run / .0021 * 2 * np.pi), 0)
        tone *= np.where(band, 1 + .07 * np.cos(run / .0021 * 2 * np.pi), 1)
        height -= .0006 * np.exp(-((gap - look["rib"]) / .0009) ** 2)
        tone *= 1 - .20 * np.exp(-((gap - look["rib"]) / .0011) ** 2)
    if braid:
        at = {"neck": .0065, "cuff": .010, "hem": .013, "slit": .008}[kind]
        half = braid / 2 * (.6 if kind == "slit" else 1)
        across = (gap - at) / half
        band = smooth(1.06, .94, np.abs(across))
        phase = run / (half * 2.2)
        # A little chain of diamonds between two cords.
        diamond = smooth(.12, -.12, np.abs((phase % 1) - .5) * 2 + np.abs(across) * 1.5 - .95)
        cord = smooth(.16, .06, np.abs(np.abs(across) - .86))
        cover = band * np.maximum(diamond, cord)
        dye += (np.array(trim["colour"], dtype=np.float32) - dye) * (cover * .9)[..., None]
        twist = .5 + .5 * np.sin((run + gap * 1.2) / .0011 * 2 * np.pi)
        height += cover * (.00030 + .00012 * twist)
        rough -= cover * .16


def pockets(look, a, c, side, height, dye, tone):
    """Two patch pockets on the back of the jeans, sewn on with a double line."""
    middle, top, half, tall = look["pockets"]
    x, down = np.abs(np.abs(a) - middle), top - c
    point = tall - .020 * smooth(0, half, x)
    inside = np.minimum(np.minimum(half - .006 * down / tall - x, down), point - down)
    back = side > .5
    height += np.where(back, .00055 * smooth(-.0004, .0006, inside), 0)
    tone *= np.where(back, 1 - .22 * np.exp(-(np.minimum(inside, 0) / .0016) ** 2) * (inside < .0004), 1)
    dash = ((a + c) / .0033) % 1 < .66
    for at in (.0028, .0088):
        line = back & (np.abs(inside - at) < .00045) & dash
        dye[line] = look["stitch"]
        height[line] += .00025


def placket(look, a, c, side, neck_z, height, dye, tone, rough, data, title):
    """The buttoned slit under the neckline."""
    length, count = look["placket"]
    ring = data["ring0_flat"][data["ring0_kinds"] == "neck"]
    top = ring[np.argmin(np.abs(ring[:, 0]))][1]
    front = side < .5
    down = top - c
    inside = front & (down > -.002) & (down < length)
    wide = .0125
    edge = np.maximum(np.abs(a) - wide, down - length)
    band = front & (down > 0) & (edge < 0)
    height += np.where(front & (down > 0), .00040 * smooth(.0006, -.0006, edge), 0)
    line = front & (down > .001) & (np.abs(edge + .0022) < .0004) & (((c + a) / .0030) % 1 < .68)
    dye[line] = look["stitch"]
    cut = inside & (np.abs(a - .0105) < .0007)
    height[cut] -= .0007
    tone[cut] *= .72
    for i in range(count):
        z = top - length * (i + .55) / count
        r = np.hypot(a, c - z)
        knob = front & (r < .0056)
        dye[knob] = np.array([.42, .27, .13]) * (1 + .25 * np.sin((a[knob] * .8 + c[knob] * .3) / .0011))[:, None]
        tone[knob] = 1
        height += np.where(front, .0011 * smooth(.0058, .0046, r) - .0005 * smooth(.0036, .0024, r), 0)
        rough[knob] = .42
        for dx, dz in ((-.0009, -.0009), (.0009, .0009), (-.0009, .0009), (.0009, -.0009)):
            hole = front & (np.hypot(a - dx, c - z - dz) < .00042)
            dye[hole] = .08


def sample(image, uv):
    h, w = image.shape[:2]
    at = [(uv[..., 1] % 1) * h - .5, (uv[..., 0] % 1) * w - .5]
    return np.stack([ndimage.map_coordinates(image[..., k], at, order=1, mode="nearest") for k in range(3)], -1)


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)[::-1] / 255


def region(data, key, size, low=0):
    image, seen = raster(data[f"{key}_to"], data[f"{key}_from"].astype(np.float32), size)
    rows, columns = np.nonzero(seen)
    box = np.s_[max(rows.min() - 8, 0):rows.max() + 9, max(columns.min() - 8, 0):columns.max() + 9]
    wide = ndimage.binary_dilation(seen[box], iterations=6)
    # Continue the source coordinates past the island edge instead of smearing colour.
    return box, wide, spread(image[box], seen[box])


def skin(data, face_map, skin_map, colour, height, shade, rough, through, filled, size, neck):
    """Hands, forearms and feet in the tone of the painted face."""
    box, wide, uv = region(data, "skin", size)
    photo = load(skin_map)
    face = load(face_map)
    h, w = face.shape[:2]
    # Neck and jaw give the tone: the forehead is darker and the cheeks redder than hands.
    tone = np.median(face[int(h * neck[0]):int(h * neck[1]), int(w * .30):int(w * .50)].reshape(-1, 3), 0)
    found = sample(photo, uv)
    middle = np.median(found[wide], 0)
    soft = np.stack([ndimage.gaussian_filter(found[..., k], 40 * size / 4096) for k in range(3)], -1)
    ratio = (found / np.maximum(soft, .02)) ** 1.25 * (soft / middle) ** .75
    paint_ = tone * ratio.clip(.45, 1.6)
    grey = ratio.mean(-1)
    fine = grain(wide.shape, 2.6 * size / 4096 + 1, 71, 2)
    height[box] = np.where(wide, (grey - 1) * .00055 + fine * .000022, height[box])
    colour[box] = np.where(wide[..., None], paint_ * (1 + .02 * grain(wide.shape, 60, 72))[..., None], colour[box])
    rough[box] = np.where(wide, .58 + .05 * fine - .08 * (grey - 1).clip(0, 1), rough[box])
    shade[box] = np.where(wide, 1, shade[box])
    through[box] = np.where(wide, .62, through[box])
    filled[box] |= wide


def leather(data, shoe_map, look, colour, height, shade, rough, filled, size):
    box, wide, uv = region(data, "shoe", size)
    sheet = load(shoe_map)
    h, w = sheet.shape[:2]
    for left, top, right, bottom in look.get("blank", ()):
        spot = np.s_[int((1 - bottom) * h):int((1 - top) * h), int(left * w):int(right * w)]
        sheet[spot] = np.median(sheet[spot].reshape(-1, 3), 0)
    photo = sample(sheet, uv)
    # The brightest channel leaves coloured print on white leather invisible.
    grey = photo.max(-1) if "detail" in look else photo.mean(-1)
    grey = grey / max(np.median(grey[wide]), .05)
    pores = grain(wide.shape, 4, 81, 2)
    creases = np.abs(grain(wide.shape, 26, 82, 2))
    colour[box] = np.where(wide[..., None], np.array(look["colour"]) * (grey.clip(.7, 1.3) ** .25 if "detail" not in look else grey.clip(.12, 1.12) ** look["detail"])[..., None] * ( (1 + .05 * pores - .10 * smooth(.12, 0, creases)))[..., None], colour[box])
    height[box] = np.where(wide, .00004 * pores - .00010 * smooth(.14, 0, creases), height[box])
    rough[box] = np.where(wide, look["rough"] + .06 * pores + .10 * smooth(.14, 0, creases), rough[box])
    shade[box] = np.where(wide, .95, shade[box])
    filled[box] |= wide


if __name__ == "__main__":
    source, face_map, skin_map, shoe_map, name, outfit, out, size = sys.argv[1:]
    with np.load(source) as stored:
        paint({k: stored[k] for k in stored.files}, face_map, skin_map, shoe_map, name, outfit, Path(out), int(size))
