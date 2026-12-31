"""Stage Kabir's portrait revisions from the backed-up Babylon package."""

import argparse
import base64
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from kabir_wardrobe import triangle_samples


ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "qa/characters-v2"
BASE = QA / "before"
DONOR = "people/skins02/skins/mindfront_aksel_skin/Aksel_Skin_diffuse.png"
JERSEY = "polyhaven/cotton_jersey/cotton_jersey_Diffuse.jpg"
FIELDS = (
    ("positions", "<f4", 3), ("normals", "<f4", 3), ("uvs", "<f4", 2),
    ("indices", "<u4", 3), ("matricesWeights", "<f4", 4), ("matricesIndices", "u1", 4),
)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def reshape(points, part):
    """A continuous rest-space sculpt around the existing eye and neck rig."""
    x, y, z = points.T * 1000
    h, depth = y - 1737, z + 150
    u, side = abs(x), np.tanh(x / 17)
    front = 1 - smooth(31, 76, depth)

    def form(cx, cy, wx, wy):
        return np.exp(-((u - cx) / wx)**2 - ((h - cy) / wy)**2)

    # Keep the eyeball and the spectacle bridge fixed. Close the lid opening
    # by moving the rim towards its own centre on each side.
    lids = form(31, -1, 14, 13) * (1 - smooth(4, 18, depth))
    brow = form(31, 16, 24, 12)
    jaw = form(46, -80, 27, 24)
    cheek = form(48, -29, 20, 17)
    chin = form(5, -94, 27, 17)
    nose = form(5, -30, 13, 20)
    mid = form(19, -52, 34, 31)
    neck = smooth(1530, 1595, y) * (1 - smooth(1625, 1660, y)) * (1 - smooth(49, 72, u))
    shoulder = np.exp(-((u - 165) / 115)**2 - ((y - 1500) / 105)**2)
    dx = side * front * (4.3 * jaw + 1.5 * cheek - 1.4 * form(31, -48, 19, 18))
    dx += x * (.12 * neck + .017 * shoulder)
    dx += .95 * nose
    dy = front * (-.26 * (h + .7 - 1.4 * side) * lids - 2.4 * brow - 7.1 * chin - 3.6 * mid - 1.2 * nose)
    dy += 1.4 * front * side * form(24, -66, 12, 10)
    dz = front * (-4.8 * brow - 3.4 * cheek - 4.1 * chin - 2.7 * nose + 2.1 * form(34, -49, 18, 17))
    dz += neck * (z + 49) * .07
    if part == "solid":
        eyeball = (u > 14) & (u < 48) & (abs(h) < 18) & (z < -122)
        # The caller supplies exact eye islands as a distinct part.
        dz -= .45 * eyeball * lids
    return points + np.column_stack((dx, dy, dz)) / 1000


def deform(points, normals, part):
    if part in ("frames", "earphones", "curls", "eyes"):
        return points, normals
    original = points.astype(np.float64)
    step = np.eye(3) * .0001
    jacobian = np.stack([(reshape(original + d, part) - reshape(original - d, part)) / .0002 for d in step], axis=1)
    directions = np.linalg.solve(jacobian, normals[..., None])[..., 0]
    directions /= np.maximum(np.linalg.norm(directions, axis=1, keepdims=True), 1e-8)
    return reshape(original, part).astype("<f4"), directions.astype("<f4")


def unpack(mesh, blob):
    return {field: np.frombuffer(blob, dtype, mesh[field][1], mesh[field][0]).reshape(-1, width).copy()
            for field, dtype, width in FIELDS}


def pack(mesh, arrays, blob):
    for field, dtype, _ in FIELDS:
        values = arrays[field].astype(dtype, copy=False)
        mesh[field] = [len(blob), values.size]
        blob.extend(values.tobytes())


def eye_islands(arrays):
    # Two mapped eye islands inside the shared body atlas. Guard with position
    # as well because the edges of the adjacent atlased islands can be close.
    u, v = arrays["uvs"].T
    x, y, z = arrays["positions"].T
    tex = (u > .9137) & (u < .9661) & (((v > .7255) & (v < .7783)) | ((v > .8114) & (v < .8641)))
    position = (abs(x) > .015) & (abs(x) < .047) & (y > 1.723) & (y < 1.755) & (z < -.1235)
    return tex & position


def unit(vector):
    return vector / np.maximum(np.linalg.norm(vector, axis=-1, keepdims=True), 1e-8)


def curl_cards(head, finish):
    """A layered crop of short curls, from tapered ribbons instead of solid coils."""
    rng = np.random.default_rng(589)
    center = np.array((0, 1.752, -.047))
    radii = np.array((.075, .098, .102)) if finish == 2 else np.array((.076, .108, .107))
    positions, normals, uvs, faces, guides = [], [], [], [], []
    for i in range({2: 1470, 3: 1660, 4: 1600}[finish]):
        azimuth = i * 2.399963 + rng.normal(0, .065)
        a, b = math.cos(azimuth), math.sin(azimuth)
        front = max(0., -b)
        back = max(0., b)
        hairline = .19 + (.23 if finish == 2 else .13) * front - .64 * back
        hairline += .055 * math.sin(5 * azimuth) + .03 * math.cos(8 * azimuth)
        latitude = rng.uniform(hairline, 1.0)
        ring = math.sqrt(1 - latitude**2)
        sphere = np.array((ring * a, latitude, ring * b))
        radial = unit(sphere / radii)
        near_edge = smooth(hairline, hairline + .43, latitude)
        flow = np.array((.60, .18, .56)) + rng.normal(0, .39, 3)
        tangent = unit(flow - radial * (radial @ flow))
        cross = np.cross(tangent, radial)

        fine = i >= (1420 if finish == 4 else 1240)
        length = rng.uniform(.019, .040) * (.59 + .47 * near_edge)
        wave = rng.uniform(.0021, .0056) * (.52 + .52 * near_edge)
        turns = rng.uniform(3.6, 6.8)
        lift = rng.uniform(.0040, .014 if finish == 2 else .022) * (.42 + .62 * near_edge)
        if fine:
            length *= rng.uniform(1.03, 1.46)
            wave *= 1.33
            lift *= 1.46
        if finish == 3 and front > .68:
            # Lift one side where the short fringe turns back into the crown.
            lift *= .88 + .42 * max(0., a)
            length *= .87 + .30 * max(0., a)
        if finish == 4:
            if i % 4 == 0:
                lift *= .60
                length *= .78
            if fine:
                lift *= .65
                length *= .81

        t = np.linspace(0, 1, 10)[:, None]
        angle = turns * t
        drift = (length * t + wave * np.sin(angle)) * tangent + wave * (1 - np.cos(angle)) * cross
        scalp = unit(sphere + drift / radii)
        height = -.002 + lift * np.sin(t * 2.51)**.78
        if fine:
            height += .005 * t**1.2
        points = center + scalp * radii + radial * height
        if i % 3 == 0:
            guides.extend(points[[a, a + 1, a + 3]].ravel() for a in (0, 3, 6))
        axis = unit(np.gradient(points, axis=0))
        sideways = unit(np.cross(axis, radial))
        thickness = rng.uniform(.0023, .0048) if not fine else rng.uniform(.00029, .00080)
        width = thickness * (.8 + .3 * np.sin(np.pi * t)) * (1 - .91 * t**2.5)
        patch = i % 4
        cross_card = not fine and (finish != 4 or i % 5 == 0)
        for fin in range(2 if cross_card else 1):
            start = len(positions)
            direction = sideways if fin == 0 else unit(sideways * .36 + np.cross(axis, sideways) * .93)
            for j, (point, oriented, wide, along) in enumerate(zip(points, direction, width, t, strict=True)):
                for side in (-1, 1):
                    positions.append(point + side * oriented * wide[0])
                    normals.append(unit(radial + side * oriented * .43))
                    uvs.append(((patch * 64 + (2 if side < 0 else 62)) / 256, .025 + .95 * along[0]))
                if j:
                    v = start + (j - 1) * 2
                    faces.extend(((v, v + 2, v + 1), (v + 1, v + 2, v + 3)))
    count = len(positions)
    return ({"positions": np.array(positions), "normals": np.array(normals), "uvs": np.array(uvs),
             "indices": np.array(faces), "matricesWeights": np.tile((1, 0, 0, 0), (count, 1)),
             "matricesIndices": np.tile((head, 0, 0, 0), (count, 1))}, guides)


def curl_atlas(stage):
    """Four original strand swatches. The alpha taper feathers into empty gutters."""
    rng = np.random.default_rng(121)
    y, x = np.mgrid[:128, :64]
    result = np.zeros((128, 256, 4), np.uint8)
    for i in range(4):
        coverage = np.zeros_like(x, float)
        values = np.zeros_like(x, float)
        for _ in range(38):
            center = rng.uniform(3, 61)
            swing = rng.uniform(-3, 3) * np.sin(y / 68 + rng.uniform(0, 2))
            width = rng.uniform(.34, 1.25)
            fiber = np.exp(-((x - center - swing) / width)**2)
            coverage += fiber
            values += fiber * rng.uniform(15, 63)
        tone = values / np.maximum(coverage, .001)
        feather = (1 - smooth(21, 31, abs(x - 32))) * smooth(3, 22, y) * (1 - smooth(119, 126, y))
        result[:, i * 64:(i + 1) * 64, :3] = np.stack((tone, tone * .76, tone * .65), axis=2).astype(np.uint8)
        result[:, i * 64:(i + 1) * 64, 3] = np.rint(np.clip(coverage * .84, 0, 1) * feather * 255)
    Image.fromarray(result).save(stage / "kabir-curls-colour.webp", lossless=True, exact=True)


def facial_hair(solid, strands, head, finish):
    """Plant the moustache, sparse jaw stubble and brow hairs on their source surfaces."""
    rng = np.random.default_rng(813)
    positions, normals, indices = [], [], []

    def grow(mesh, region, count, length, width, direction):
        points = mesh["positions"][mesh["indices"]]
        directions = mesh["normals"][mesh["indices"]]
        selected, density = region(points.mean(axis=1), directions.mean(axis=1))
        tri = points[selected]
        directions = directions[selected]
        area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) * density[selected]
        choices = rng.choice(len(tri), count, p=area / area.sum())
        barycentric = rng.dirichlet((1, 1, 1), count)
        roots = (barycentric[..., None] * tri[choices]).sum(axis=1)
        surface = unit((barycentric[..., None] * directions[choices]).sum(axis=1))
        for root, normal in zip(roots, surface, strict=True):
            side = 1 if root[0] > 0 else -1
            aim = np.array((side * direction[0], direction[1], 0)) + rng.normal(0, .19, 3)
            tangent = unit(aim - normal * (aim @ normal))
            sideways = unit(np.cross(normal, tangent))
            lean = rng.uniform(-.27, .27)
            size = rng.uniform(*length)
            point = root + normal * .00016
            middle = point + tangent * size * .52 + normal * size * .16
            end = point + (tangent + sideways * lean + normal * .096) * size
            start = len(positions)
            spread = rng.uniform(*width) * sideways * (.66 if finish == 4 else 1)
            positions.extend((point - spread, point + spread, middle - spread * .70,
                              middle + spread * .70, end))
            normals.extend((normal,) * 5)
            indices.extend(((start, start + 1, start + 2), (start + 1, start + 3, start + 2),
                            (start + 2, start + 3, start + 4)))

    def lip(p, n):
        x, y, z = p.T
        arch = 1.677 - 8 * (abs(x) - .006)**2
        mask = (abs(x) > .002) & (abs(x) < .027) & (abs(y - arch) < .005) & (z < -.151) & (n[:, 2] < -.48)
        return mask, np.exp(-((y - arch) / .0033)**2)

    def jaw(p, n):
        x, y, z = p.T
        limit = 1.647 + .46 * abs(x)
        mask = (y > 1.625) & (y < limit) & (n[:, 2] < -.36) & (z < -.100) & (abs(x) < .063)
        return mask, (.29 + .71 * np.exp(-((y - (limit - .008)) / .010)**2))

    def brow(p, n):
        x, y, z = p.T
        mask = (abs(x) > .011) & (abs(x) < .060) & (y > 1.744) & (y < 1.762) & (z < -.132)
        return mask, np.ones(len(x))

    grow(solid, lip, 248, (.0008, .0029), (.00005, .00012), (.74, -.73))
    grow(solid, jaw, 560 if finish == 4 else 770, (.00036, .00138), (.000034, .000086), (.14, -.92))
    grow(strands, brow, 392, (.0015, .0037), (.000049, .00012), (.89, .29))
    count = len(positions)
    return {"positions": np.asarray(positions), "normals": np.asarray(normals), "uvs": np.zeros((count, 2)),
            "indices": np.asarray(indices), "matricesWeights": np.tile((1, 0, 0, 0), (count, 1)),
            "matricesIndices": np.tile((head, 0, 0, 0), (count, 1))}


def smooth_head(arrays, eye_vertices):
    """Split larger face edges while preserving the garment and lid topology."""
    p = arrays["positions"]
    n = arrays["normals"]
    faces = arrays["indices"]
    added = {key: [] for key, _, _ in FIELDS if key != "indices"}
    edges = {}
    refined = []

    def midpoint(a, b):
        edge = min(a, b), max(a, b)
        if edge in edges:
            return edges[edge]
        if (min(p[a, 1], p[b, 1]) <= 1.616 or max(p[a, 1], p[b, 1]) >= 1.835
                or eye_vertices[a] or eye_vertices[b] or np.linalg.norm(p[a] - p[b]) < .0095
                or n[a] @ n[b] < .42):
            edges[edge] = None
            return None
        center = (p[a] + p[b]) * .5
        cut = (n[a] * ((p[a] - center) @ n[a]) + n[b] * ((p[b] - center) @ n[b])) * .4
        size = np.linalg.norm(cut)
        center += cut * min(1., .00175 / max(size, 1e-10))
        weights = {}
        for point in edge:
            for joint, weight in zip(arrays["matricesIndices"][point], arrays["matricesWeights"][point], strict=True):
                weights[joint] = weights.get(joint, 0) + weight
        chosen = sorted(weights, key=weights.get, reverse=True)[:4]
        chosen += [0] * (4 - len(chosen))
        amounts = np.array([weights.get(joint, 0) if i == chosen.index(joint) else 0
                            for i, joint in enumerate(chosen)])
        edges[edge] = len(p) + len(added["positions"])
        added["positions"].append(center)
        added["normals"].append(unit(n[a] + n[b]))
        added["uvs"].append((arrays["uvs"][a] + arrays["uvs"][b]) * .5)
        added["matricesIndices"].append(chosen)
        added["matricesWeights"].append(amounts / amounts.sum())
        return edges[edge]

    for a, b, c in faces:
        vertices = (a, b, c)
        mids = (midpoint(a, b), midpoint(b, c), midpoint(c, a))
        count = sum(mid is not None for mid in mids)
        if not count:
            refined.append(vertices)
        elif count == 3:
            ab, bc, ca = mids
            refined.extend(((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)))
        else:
            # Rotate the triangle so the first edge is the sole split edge,
            # or the sole unsplit edge when the other two edges split.
            start = next(i for i, mid in enumerate(mids) if (mid is not None) == (count == 1))
            a, b, c = (vertices[(start + i) % 3] for i in range(3))
            ab, bc, ca = (mids[(start + i) % 3] for i in range(3))
            if count == 1:
                refined.extend(((a, ab, c), (ab, b, c)))
            else:
                refined.extend(((a, b, bc), (a, bc, ca), (ca, bc, c)))
    return {**{key: np.concatenate((arrays[key], extra)) for key, extra in added.items()},
            "indices": np.array(refined)}


def drawable_faces(arrays):
    faces = arrays["indices"]
    a, b, c = arrays["positions"][faces].transpose(1, 0, 2)
    uv_a, uv_b, uv_c = arrays["uvs"][faces].transpose(1, 0, 2)
    u, v = (uv_b - uv_a).T, (uv_c - uv_a).T
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    uv_area = abs(u[0] * v[1] - u[1] * v[0])
    return faces[(area > 2e-10) & (uv_area > 3e-10)]


def stage_model(stage, finish, groom_atlas=None):
    data = json.loads((BASE / "kabir.babylon").read_bytes())
    source = (BASE / "kabir.bin").read_bytes()
    blob = bytearray()
    original = {}
    revised = {}
    if any(mesh["morphs"] for mesh in data["meshes"]):
        raise ValueError("Kabir's source gained morphs. Preserve their binary ranges before rest-shape edits.")
    head = next(i for i, bone in enumerate(data["skeletons"][0]["bones"]) if bone["name"] == "head")
    for mesh in data["meshes"]:
        name = mesh["name"]
        arrays = unpack(mesh, source)
        original[name] = arrays.copy()
        positions, normals = deform(arrays["positions"], arrays["normals"], name)
        if name == "solid":
            eyes = eye_islands(arrays)
            if eyes.sum() != 96:
                raise ValueError(f"Unexpected Kabir eye island layout ({eyes.sum()} vertices)")
            positions[eyes] = arrays["positions"][eyes]
            normals[eyes] = arrays["normals"][eyes]
        if name == "moustache" and finish > 1:
            # The inner hairs can otherwise float over the new lip volume.
            positions[:, 2] += .0015
        arrays["positions"], arrays["normals"] = positions, normals
        if name == "solid" and finish >= 3:
            arrays = smooth_head(arrays, eyes)
            if finish == 4:
                arrays["indices"] = drawable_faces(arrays)
        if name == "strands" and finish == 4:
            # The old cards include a solid frontal band built to conceal the
            # former tube roots. Keep the brows, lids and low temple details.
            indices = arrays["indices"]
            top = arrays["positions"][indices, 1].max(axis=1)
            indices = indices[top < 1.767]
            selected, remap = np.unique(indices, return_inverse=True)
            arrays = {key: values[selected] for key, values in arrays.items() if key != "indices"}
            arrays["indices"] = remap.reshape(-1, 3)
        if name == "curls" and finish > 1:
            arrays, guides = curl_cards(head, finish)
            mesh["metadata"] = {**(mesh.get("metadata") or {}), "portraitGroom": groom_atlas}
            if finish == 4:
                fibres = np.rint(np.array(guides) * 10000).astype("<i2")
                data["skeletons"][0]["metadata"]["fibres"] = base64.b64encode(fibres.tobytes()).decode("ascii")
        if name == "moustache" and finish >= 3:
            arrays = facial_hair(revised["solid"], revised["strands"], head, finish)
        revised[name] = arrays
        pack(mesh, arrays, blob)
    (stage / "kabir.babylon").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    (stage / "kabir.bin").write_bytes(blob)
    return original


def image_array(path, mode=None):
    with Image.open(path) as image:
        return np.asarray(image.convert(mode) if mode else image).copy()


def write_map(path, values, quality):
    Image.fromarray(np.clip(np.rint(values), 0, 255).astype(np.uint8)).save(
        path, quality=quality, method=4, exact=True
    )


def atlas_samples(arrays, dims, accept):
    width, height = dims
    uv = arrays["uvs"] * (width, -height) + (-.5, height - .5)
    faces = arrays["indices"]
    points = arrays["positions"]
    faces = faces[accept(points[faces].mean(axis=1))]
    for face in faces:
        samples = triangle_samples(uv[face], width, height)
        if samples is not None:
            row, col, weights = samples
            yield row, col, weights @ points[face]


def skin_region(points):
    x, y, z = points.T
    return (abs(x) < .094) & (y > 1.538) & (y < 1.83) & (z < -.042)


def eyes_colour(colour):
    # The iris centres come from the two existing colour islands, in pixels at 2K.
    for cx, cy in ((1922.8, 333.1), (1924.3, 507.7)):
        left, top = round(cx) - 48, round(cy) - 48
        region = colour[top:top + 97, left:left + 97, :3]
        src = region.astype(np.float32)
        y, x = np.indices(src.shape[:2], dtype=np.float32)
        x0, y0 = cx - left, cy - top
        r = np.hypot(x - x0, y - y0)
        move = (.14 * (1 - smooth(28, 43, r))).astype(np.float32)
        changed = cv2.remap(src, x + (x - x0) * move, y + (y - y0) * move, cv2.INTER_LINEAR)
        sclera = smooth(19, 25, r) * (1 - smooth(40, 47, r))
        shade = np.clip((y0 - y + 2) / 32, 0, 1) * sclera
        ink = np.array((.90, .92, .91))
        changed *= 1 - sclera[..., None] * (1 - ink)
        changed -= shade[..., None] * (8, 10, 10)
        region[:] = np.clip(changed, 0, 255).astype(np.uint8)


def texture_maps(stage, arrays, library, finish):
    colour = image_array(BASE / "kabir-colour.webp", "RGBA")
    normal = image_array(BASE / "kabir-normal.webp", "RGB")
    surface = image_array(BASE / "kabir-surface.webp", "RGB")
    donor = image_array(library / DONOR, "L").astype(np.float32)
    # Use microcontrast from a patch of cheek only. The palette and facial
    # features come from the existing fictional Kabir package.
    cheek = donor[1210:1288, 1737:1819]
    detail = cheek - cv2.GaussianBlur(cheek, (0, 0), 2.9)
    detail -= detail.mean()
    dy, dx = np.gradient(cv2.GaussianBlur(detail, (0, 0), .58))
    h, w = colour.shape[:2]
    skin = cv2.resize(surface[..., 2], (w, h), interpolation=cv2.INTER_LINEAR)
    for row, col, p in atlas_samples(arrays, (w, h), skin_region):
        strength = smooth(38, 143, skin[row, col].astype(float))
        strength *= colour[row, col, 3] == 255
        x, y, z = p.T
        pigment = detail[(row + row // 49 * 37) % len(detail), (col + col // 51 * 31) % detail.shape[1]]

        def area(a, b, rx, ry):
            return np.exp(-((abs(x) - a) / rx)**2 - ((y - b) / ry)**2)

        nose = area(.003, 1.698, .019, .020)
        ears = area(.073, 1.707, .016, .031) * smooth(-.114, -.072, z)
        lids = area(.031, 1.739, .019, .008)
        lips = area(.004, 1.670, .021, .009)
        beard = smooth(.003, .025, 1.648 - y + .43 * abs(x)) * (1 - smooth(1.705, 1.716, y))
        beard *= smooth(1.574, 1.633, y) * (1 - .94 * lips)
        cheek_flush = area(.045, 1.706, .024, .018)
        warmth = nose + 1.26 * ears + .42 * cheek_flush + .47 * lips
        change = warmth[:, None] * (9, -4, -3) - lids[:, None] * (9, 10, 10)
        change += beard[:, None] * (-10, -7, -4)
        change += (pigment * (1 - .8 * lids - .75 * lips))[:, None] * (1.65, 1.43, 1.29)
        colour[row, col, :3] = np.clip(colour[row, col, :3] + change * strength[:, None], 0, 255)
        if finish > 1:
            nrow = (row + row // 49 * 37) % len(detail)
            ncol = (col + col // 51 * 31) % detail.shape[1]
            gradient = np.column_stack((dx[nrow, ncol], -dy[nrow, ncol]))
            rest = normal[row, col, :2].astype(float)
            grain = (1 - .75 * lids - .60 * lips) * strength
            normal[row, col, :2] = np.clip(rest + gradient * grain[:, None] * 3.8, 0, 255)

    eye_mask = eye_islands(arrays)
    eyes_colour(colour)
    height, width = surface.shape[:2]
    for row, col, p in atlas_samples(arrays, (width, height), skin_region):
        x, y, z = p.T
        pigment = detail[row % len(detail), col % detail.shape[1]]
        marked = surface[row, col, 2] > 50
        ear = smooth(.051, .084, abs(x)) * smooth(-.13, -.067, z)
        tzone = np.exp(-(x / .025)**2 - ((y - 1.722) / .067)**2)
        rough = 160 + 27 * (1 - tzone) + np.clip(pigment * 3, -18, 18)
        surface[row[marked], col[marked], 1] = rough[marked]
        surface[row[marked], col[marked], 2] = np.maximum(surface[row[marked], col[marked], 2], (ear[marked] * 255).astype(np.uint8))
    for y in (.248, .163):
        yy, xx = np.ogrid[:height, :width]
        r = np.hypot(xx - .939 * width, yy - y * height)
        field = r < 20 * width / 1024
        surface[field, 1] = np.minimum(surface[field, 1], 64)
    if finish >= 3:
        cotton = image_array(library / JERSEY, "L").astype(np.float32)
        cotton = cv2.resize(cotton, (470, 470), interpolation=cv2.INTER_AREA)
        cotton -= cv2.GaussianBlur(cotton, (0, 0), 2.0)
        cloth = {**arrays, "indices": arrays["indices"][5200:7098]}
        # The existing polo island supplies seams and broad folds. Only add the
        # small-scale weave where that shirt's triangles cover the shared atlas.
        for row, col, p in atlas_samples(cloth, (w, h), lambda p: np.ones(len(p), dtype=bool)):
            mark = (colour[row, col, 3] == 255) & (skin[row, col] < 14)
            row, col, p = row[mark], col[mark], p[mark]
            tx = np.rint((p[:, 0] + .006 * np.sin(31 * p[:, 2])) * 1540).astype(int)
            ty = np.rint(p[:, 1] * 1540).astype(int)
            grain = np.clip(cotton[ty % cotton.shape[0], tx % cotton.shape[1]], -15, 15)
            px = colour[row, col, :3].astype(float)
            shade = .45 * grain + 2 * np.exp(-((p[:, 1] - 1.44) / .12)**2)
            colour[row, col, :3] = np.clip(px + shade[:, None] * (1, 1, .88), 0, 255)
    assert eye_mask.sum() == 96
    for kind, values, quality in (("colour", colour, 94), ("normal", normal, 92), ("surface", surface, 95)):
        write_map(stage / f"kabir-{kind}.webp", values, quality)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("round", type=int, choices=(1, 2, 3, 4))
    parser.add_argument("--library", type=Path, default=Path("C:/dev/karm-assets"))
    args = parser.parse_args()
    stage = QA / f"round-{args.round}" / "people"
    stage.mkdir(parents=True, exist_ok=True)
    atlas = None
    if args.round > 1:
        curl_atlas(stage)
        atlas = base64.b64encode((stage / "kabir-curls-colour.webp").read_bytes()).decode("ascii")
    meshes = stage_model(stage, args.round, atlas)
    if args.round > 1:
        texture_maps(stage, meshes["solid"], args.library, args.round)
    print(f"Staged {stage}")


if __name__ == "__main__":
    main()
