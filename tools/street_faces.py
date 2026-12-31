"""Refine the shipped street atlases into QA candidates with the existing UVs."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from zipfile import ZipFile

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[variable] = "1"

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public" / "people"
OUT = ROOT / "qa" / "street-faces"
PACKS = "https://static.makehumancommunity.org/assets/assetpacks/"
LUMA = np.array([.2126, .7152, .0722], dtype=np.float32)

# Similarities in top-left image coordinates, matched to the original skin bake.
# Eye tuples are pupil X, pupil Y and iris radius, measured on the shipped maps.
# Each strand box contains an existing eyebrow or moustache card group.
CAST = {
    "student-strap": {
        "transform": ((.86, 0, -1104.5), (0, .86, 515.8)),
        "skin": "male", "stubble": .75,
        "eyes": ((1923.6, 334.9, 23.0), (1922.2, 507.4, 23.0)),
        "brows": ((612, 1880, 34, 162), (8, 1972, 162, 34)),
        "moustache": (), "fabric_sample": (1030, 350), "face_y": 1.745,
    },
    "shopkeeper": {
        "transform": ((.97303, 0, -1273.08), (0, .97303, 347.02)),
        "skin": "old", "stubble": .48,
        "eyes": ((642.8, 810.9, 26.0), (1440.1, 1160.9, 26.0)),
        "brows": ((34, 1308, 58, 146), (804, 1652, 56, 146)),
        "moustache": ((594, 536, 92, 92), (1254, 1450, 88, 90)),
        "fabric_sample": (1170, 545), "face_y": 1.568,
    },
    "guard": {
        "transform": ((.88831, 0, -1161.69), (0, .88831, 493.15)),
        "skin": "male", "stubble": .92,
        "eyes": ((647.2, 440.8, 23.0), (1326.1, 373.7, 23.0)),
        "brows": ((6, 1362, 44, 198), (4, 1970, 200, 44)),
        "moustache": ((1458, 186, 90, 90), (1784, 1578, 88, 88)),
        "fabric_sample": (730, 635), "face_y": 1.634,
    },
    "student-phone": {
        "transform": ((-1.00925, .09331, 2824.06), (-.09331, -1.00925, 2354.65)),
        "skin": "female", "stubble": 0,
        "eyes": ((360.4, 241.0, 28.0), (573.4, 241.3, 28.0)),
        "brows": ((6, 1366, 38, 204), (382, 1508, 206, 38)),
        "moustache": (), "fabric_sample": (530, 1100), "face_y": 1.458,
    },
}

SOURCES = {
    "male": ("people/skins02/skins/mindfront_skin_male_african_middleage/skin_male_african_middleage.png",
             "Male African Middleage", "Mindfront", PACKS + "skins02.html"),
    "old": ("people/system/skins/old_asian_male/old_lightskinned_male_diffuse2.png",
            "Old Asian Male", "MakeHuman Community", PACKS + "makehuman_system_assets.html"),
    "female": ("people/skins01/skins/cutoff3d_indian_female_enhanced/indian_skin3e.png",
               "Enhanced Indian Female", "CutOff3D", PACKS + "skins01.html"),
    "iris": ("people/system_eye_materials01/eyes.zip!eyes/materials/mindfront_brown_eye_02/brown_eye_02.png",
             "Brown Eye 02", "Mindfront", PACKS + "system_eye_materials01.html"),
    "cotton": ("polyhaven/cotton_jersey/cotton_jersey_Diffuse.jpg",
               "Cotton Jersey diffuse", "colormass and Rico Cilliers", "https://polyhaven.com/a/cotton_jersey"),
    "cotton_normal": ("polyhaven/cotton_jersey/cotton_jersey_nor_gl.jpg",
                      "Cotton Jersey GL normal", "colormass and Rico Cilliers", "https://polyhaven.com/a/cotton_jersey"),
}


def source_images(library):
    images, credits = {}, {}
    for key, (path, title, author, url) in SOURCES.items():
        filename, _, member = path.partition("!")
        if member:
            with ZipFile(library / filename) as archive:
                data = archive.read(member)
        else:
            data = (library / filename).read_bytes()
        with Image.open(BytesIO(data)) as image:
            images[key] = np.asarray(image.convert("RGB"), dtype=np.float32)
        credits[key] = dict(path=path, title=title, author=author, url=url,
                            license="CC0-1.0", sha256=sha256(data).hexdigest())
    return images, credits


def smooth(lo, hi, value):
    t = np.clip((value - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def blur(image, radius):
    return cv2.GaussianBlur(image, (0, 0), radius)


def ellipse(x, y, cx, cy, rx, ry):
    return 1 - smooth(.58, 1, np.hypot((x - cx) / rx, (y - cy) / ry))


def skin_detail(base, donor, skin, config, grid, seed):
    y, x = grid
    transform = np.float32(config["transform"])
    inverse = cv2.invertAffineTransform(transform)
    sx = inverse[0, 0] * x + inverse[0, 1] * y + inverse[0, 2]
    sy = inverse[1, 0] * x + inverse[1, 1] * y + inverse[1, 2]
    mask = ellipse(sx, sy, 1770, 1050, 238, 275) * smooth(165, 245, skin)
    # Use actual photographed luminance variation. Exclude lips and eye rims
    # from the transfer and avoid bringing the donor's complexion across.
    mask *= 1 - ellipse(sx, sy, 1857, 1058, 47, 77)
    for ey in (978, 1129):
        mask *= 1 - ellipse(sx, sy, 1716, ey, 26, 54)
    aligned = cv2.warpAffine(donor @ LUMA, transform, (base.shape[1], base.shape[0]))
    fine = blur(aligned, .70) - blur(aligned, 2.65)
    baked = base[..., :3] @ LUMA
    detail = np.clip(fine, -8, 8) * .82 + np.clip(blur(baked, .55) - blur(baked, 2.2), -8, 8) * .35
    height = np.clip(fine, -5, 5) * mask

    # Lower face only. Draw sparse, tapered shafts in the direction of growth,
    # with a soft density falloff into the beard perimeter.
    stubble = config["stubble"]
    hair = np.zeros_like(aligned)
    if stubble:
        jaw = np.maximum(ellipse(sx, sy, 1920, 1058, 73, 145),
                         np.maximum(ellipse(sx, sy, 1877, 913, 81, 83),
                                    ellipse(sx, sy, 1877, 1203, 81, 86)))
        jaw *= (1 - ellipse(sx, sy, 1855, 1058, 53, 85)) * mask
        ys, xs = np.nonzero(jaw > .10)
        rng = np.random.default_rng(seed)
        points = rng.choice(len(xs), min(2050, len(xs)), replace=False)
        direction = transform[:, 0] / np.linalg.norm(transform[:, 0])
        across = transform[:, 1] / np.linalg.norm(transform[:, 1])
        for p in points:
            iy, ix = int(ys[p]), int(xs[p])
            if rng.random() > jaw[iy, ix]:
                continue
            lean = np.clip((sy[iy, ix] - 1058) / 200, -.5, .5)
            shift = (direction + across * (lean + rng.normal(0, .18))) * rng.uniform(.8, 2.6)
            start = (ix * 16, iy * 16)
            end = tuple(np.rint(np.array(start) + shift * 16).astype(int))
            cv2.line(hair, start, end, float(rng.uniform(.55, 1)), 1, shift=4)
        hair = blur(hair, .64) * jaw * stubble
    return detail * mask - 23 * hair, height + 2.4 * hair


def refine_irises(colour, donor, eyes):
    # Donor and stock use different iris scales. Rotate the donor independently
    # for each eye and blend only the radial fibres around the existing pupil.
    sx, sy, radius = 299.3, 717.7, 109
    for index, (cx, cy, target_radius) in enumerate(eyes):
        left, top = int(cx - target_radius), int(cy - target_radius)
        end_x, end_y = int(cx + target_radius + 2), int(cy + target_radius + 2)
        y, x = np.indices((end_y - top, end_x - left), dtype=np.float32)
        dx, dy = (x + left - cx) / target_radius, (y + top - cy) / target_radius
        r = np.hypot(dx, dy)
        angle = .47 if index else -.32
        c, s = np.float32([np.cos(angle), np.sin(angle)])
        u = dx * c - dy * s
        v = dx * s + dy * c
        aligned = cv2.remap(donor, sx + u * radius, sy + v * radius, cv2.INTER_LINEAR)
        retrieved = aligned @ LUMA
        fibres = np.clip(retrieved - blur(retrieved, 2.05), -12, 12)
        crop = colour[top:end_y, left:end_x, :3]
        luma = crop @ LUMA
        weight = smooth(.34, .51, r) * (1 - smooth(.78, .98, r))
        brown = luma[..., None] * np.float32([1.32, .95, .72])
        toned = .42 * crop + .58 * brown
        contrast = np.clip(luma - blur(luma, 1.2), -9, 9)
        result = toned + (fibres * 1.05 + contrast * .28 + 4.7 * (1 - r))[..., None]
        crop[:] += (result - crop) * weight[..., None]


def refine_strands(colour, boxes, moustache):
    for left, top, width, height in boxes:
        region = colour[max(0, top - 3):top + height + 3, max(0, left - 3):left + width + 3]
        alpha = region[..., 3] / 255
        luma = region[..., :3] @ LUMA
        # Use the strand silhouettes and their existing luminance. Normalized
        # blur prevents the transparent backing from outlining each hair card.
        weighted = blur(luma * alpha, 1.65) / np.maximum(blur(alpha, 1.65), .05)
        structure = np.clip(luma - weighted, -20, 20)
        edges = np.clip(alpha - blur(alpha, 1.03), -.3, .35)
        lift = 1.4 if moustache else 2.1
        change = (structure * .95 + edges * 23 + lift) * smooth(.20, .73, alpha)
        region[..., :3] += change[..., None] * np.float32([1.03, 1, .95])


def cotton_detail(base, surface, donor, donor_normal, grid, seed):
    y, x = grid
    ao, roughness, skin = cv2.resize(surface, base.shape[1::-1], interpolation=cv2.INTER_LINEAR).transpose(2, 0, 1)
    mask = smooth(184, 203, roughness) * (1 - smooth(4, 55, skin))
    mask *= smooth(178, 249, base[..., 3]) * smooth(115, 181, ao)
    # Keep seam relief from the bake and add the scan's yarn-scale variation.
    # Repeat the tile at a different orientation on each character.
    angle = (.30, -.29, .51, -.12)[seed]
    c, s = np.float32([np.cos(angle), np.sin(angle)])
    u = (c * x - s * y) * 1.22 + 120 * seed
    v = (s * x + c * y) * 1.22 + 70 * seed
    cotton = donor @ LUMA
    yarn = np.clip(blur(cotton, .57) - blur(cotton, 6), -16, 16)
    grain = cv2.remap(yarn, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    dark_weight = .48 + .52 * smooth(14, 160, base[..., :3] @ LUMA)
    colour = grain * mask * dark_weight * 1.65
    relief = donor_normal[..., :2] - blur(donor_normal[..., :2], 5)
    normal = cv2.remap(relief, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    normal_x, normal_y = normal.transpose(2, 0, 1)
    # The scan is GL (+Y upward), while image-space Y points downward.
    return colour, (c * normal_x - s * normal_y) * mask * .49, (s * normal_x + c * normal_y) * mask * .49


def refine(base, normal, surface, sources, config, seed):
    grid = np.indices(base.shape[:2], dtype=np.float32)
    skin = cv2.resize(surface[..., 2], base.shape[1::-1], interpolation=cv2.INTER_LINEAR)
    skin_colour, height = skin_detail(base, sources[config["skin"]], skin, config, grid, seed)
    cloth_colour, nx, ny = cotton_detail(base, surface, sources["cotton"], sources["cotton_normal"], grid, seed)
    colour = base.copy()
    colour[..., :3] += (skin_colour + cloth_colour)[..., None]
    refine_irises(colour, sources["iris"], config["eyes"])
    refine_strands(colour, config["brows"], False)
    refine_strands(colour, config["moustache"], True)
    normal = normal.copy()
    relief_y, relief_x = np.gradient(height)
    nx -= relief_x * 2.1
    ny += relief_y * 2.1
    changed = np.hypot(nx, ny) > .40
    rated = (normal[changed] - 127.5) / 127.5
    rated[:, 0] += nx[changed] / 127.5
    rated[:, 1] += ny[changed] / 127.5
    rated /= np.maximum(np.linalg.norm(rated, axis=1, keepdims=True), .01)
    normal[changed] = 127.5 + rated * 127.5
    return colour, normal


def encode(pixels, budget):
    image = Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))
    low, high = 66, 96
    best = None
    while low <= high:
        quality = (low + high) // 2
        with BytesIO() as stream:
            image.save(stream, format="WEBP", quality=quality, method=4, exact=True)
            data = stream.getvalue()
        if len(data) <= budget:
            best = data, quality
            low = quality + 1
        else:
            high = quality - 1
    if best is None:
        raise ValueError(f"No WebP candidate within the {budget:,} byte budget")
    return best


def write_candidate(name, kind, pixels, old_data, original, sources, edit):
    if pixels is None:
        data, quality = old_data, None
    else:
        data, quality = encode(pixels, len(old_data))
    filename = f"{name}-{kind}.webp"
    with Image.open(BytesIO(data)) as decoded:
        assert decoded.size == original.size and decoded.mode == original.mode, filename
        if kind == "colour":
            assert decoded.getchannel("A").tobytes() == original.getchannel("A").tobytes(), filename
        result = decoded.copy()
    assert len(data) <= len(old_data), filename
    (OUT / filename).write_bytes(data)
    return result, dict(path=filename, baseline=f"public/people/{filename}",
                        baselineSha256=sha256(old_data).hexdigest(), baselineBytes=len(old_data),
                        bytes=len(data), sha256=sha256(data).hexdigest(), dimensions=original.size,
                        mode=original.mode, webpQuality=quality, edit=edit, sources=sources,
                        baselineCredits="docs/assets.json")


def portrait(meshes, textures, face_y):
    """Orthographic CPU inspection of the shipped rest mesh and decoded maps."""
    size, scale = 384, 1160
    atlas = np.asarray(textures["colour"], dtype=np.uint8)
    depth = np.full((size, size), np.inf, np.float32)
    sampled_uv = np.full((size, size, 2), -1, np.float32)
    basis = np.zeros((size, size, 3, 3), np.float32)
    angle = .13
    view = np.float32([[np.cos(angle), 0, np.sin(angle)], [0, 1, 0],
                       [-np.sin(angle), 0, np.cos(angle)]])
    for mesh in meshes:
        positions = np.float32(mesh["positions"]).reshape(-1, 3) @ view.T
        normals = np.float32(mesh["normals"]).reshape(-1, 3) @ view.T
        uv = np.float32(mesh["uvs"]).reshape(-1, 2)
        projected = positions[:, :2] * [scale, -scale] + [size / 2, 139 + face_y * scale]
        for face in np.int32(mesh["indices"]).reshape(-1, 3):
            screen = projected[face]
            low = np.maximum(np.floor(screen.min(axis=0)).astype(int), 0)
            high = np.minimum(np.ceil(screen.max(axis=0)).astype(int) + 1, size)
            left, top = low
            right, bottom = high
            if np.any(low >= high):
                continue
            edges = screen[1:] - screen[0]
            determinant = np.linalg.det(edges)
            triangle_uv = uv[face]
            uv_edges = triangle_uv[1:] - triangle_uv[0]
            if abs(determinant) < .01 or abs(np.linalg.det(uv_edges)) < 1e-9:
                continue
            y, x = np.mgrid[top:bottom, left:right]
            dx, dy = x + .5 - screen[0, 0], y + .5 - screen[0, 1]
            a = (dx * edges[1, 1] - dy * edges[1, 0]) / determinant
            b = (dy * edges[0, 0] - dx * edges[0, 1]) / determinant
            tri = positions[face]
            xyz_edges = tri[1:] - tri[0]
            z = tri[0, 2] + a * xyz_edges[0, 2] + b * xyz_edges[1, 2]
            dst = depth[top:bottom, left:right]
            mask = (a >= 0) & (b >= 0) & (a + b <= 1) & (z < dst)
            if not np.any(mask):
                continue
            sx = triangle_uv[0, 0] + a * uv_edges[0, 0] + b * uv_edges[1, 0]
            sy = triangle_uv[0, 1] + a * uv_edges[0, 1] + b * uv_edges[1, 1]
            uv_x, uv_y = sx * atlas.shape[1] - .5, (1 - sy) * atlas.shape[0] - .5
            if mesh["name"] == "strands":
                alpha = cv2.remap(atlas[..., 3], uv_x.astype(np.float32), uv_y.astype(np.float32), cv2.INTER_LINEAR)
                mask &= alpha >= 82
                if not np.any(mask):
                    continue
            dst[mask] = z[mask]
            sampled_uv[top:bottom, left:right][mask] = np.column_stack((uv_x[mask], uv_y[mask]))
            tn = normals[face]
            normal = tn[0] + a[mask, None] * (tn[1] - tn[0]) + b[mask, None] * (tn[2] - tn[0])
            normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), .001)
            tangent, bitangent = np.linalg.solve(uv_edges, xyz_edges)
            handed = np.sign(np.cross(tangent, bitangent) @ normal.T)
            tangent = tangent - (normal @ tangent)[:, None] * normal
            tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), .001)
            bitangent = np.cross(normal, tangent) * handed[:, None]
            basis[top:bottom, left:right][mask] = np.stack((tangent, bitangent, normal), axis=2)
    uv_x, uv_y = sampled_uv.transpose(2, 0, 1)
    colour = cv2.remap(atlas[..., :3], uv_x, uv_y, cv2.INTER_LINEAR).astype(np.float32)
    nts = cv2.remap(np.asarray(textures["normal"]), uv_x, uv_y, cv2.INTER_LINEAR).astype(np.float32)
    nts = (nts / 127.5 - 1) * [-1, -1, 1]
    world = (basis * nts[..., None, :]).sum(axis=-1)
    world /= np.maximum(np.linalg.norm(world, axis=2, keepdims=True), .001)
    direct = np.clip(world @ np.float32([-.42, .63, -.65]), 0, 1)
    rgb = colour * (.77 + direct[..., None] * .34)
    rgb[np.isinf(depth)] = (37, 36, 35)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def crop(image, cx, cy, width, height=None):
    height = width if height is None else height
    return image.crop((round(cx - width / 2), round(cy - height / 2),
                       round(cx + width / 2), round(cy + height / 2)))


def composite_crop(image):
    background = Image.new("RGB", image.size, "#302e2b")
    background.paste(image, mask=image.getchannel("A"))
    return background


def detail_panel(colour, normal, config):
    left, top, width, height = config["brows"][0]
    brow = composite_crop(crop(colour, left + width / 2, top + height / 2, width, height))
    if height > width:
        brow = brow.transpose(Image.Transpose.ROTATE_90)
    cx, cy, _ = config["eyes"][0]
    eye = crop(colour, cx, cy, 70).resize((140, 140), Image.Resampling.NEAREST)
    fx, fy = config["fabric_sample"]
    fabric = crop(colour, fx, fy, 112).resize((140, 140), Image.Resampling.LANCZOS)
    fabric_normal = crop(normal, fx, fy, 112).resize((140, 140), Image.Resampling.LANCZOS)
    ax, ay = np.float32(config["transform"]) @ [1800, 950, 1]
    cheek = crop(colour, ax, ay, 107).resize((140, 140), Image.Resampling.LANCZOS)
    if config["moustache"]:
        left, top, width, height = config["moustache"][0]
        facial_hair = composite_crop(crop(colour, left + width / 2, top + height / 2, width, height))
    else:
        ax, ay = np.float32(config["transform"]) @ [1910, 1058, 1]
        facial_hair = crop(colour, ax, ay, 90)
    panel = Image.new("RGB", (760, 142), "#232221")
    for point, sample in zip((0, 148, 296, 444, 592), (cheek, eye, fabric, fabric_normal, facial_hair)):
        sample.thumbnail((140, 140))
        panel.paste(sample, (point, 0))
    brow.thumbnail((142, 45))
    panel.paste(brow, (592, 96))
    return panel


def generate(library):
    OUT.mkdir(parents=True, exist_ok=True)
    sources, credits = source_images(library)
    output_rows, mesh_inputs = [], []
    sheet = Image.new("RGB", (1554, 830), "#232221")
    details = Image.new("RGB", (1554, 750), "#232221")
    labels, detail_labels = ImageDraw.Draw(sheet), ImageDraw.Draw(details)
    font = ImageFont.truetype("arial.ttf", 15)
    for draw, titles in ((labels, ("SHIPPED", "TRIAL")),
                         (detail_labels, ("SHIPPED DECODED  •  CHEEK / IRIS / FABRIC / NORMAL / HAIR",
                                          "TRIAL DECODED  •  SAME CROPS"))):
        for column, title in enumerate(titles):
            draw.text((12 + column * 774, 12), title, fill="#eeeeea", font=font)

    for index, (name, config) in enumerate(CAST.items()):
        kinds = ("colour", "normal", "surface")
        old = {kind: (PUBLIC / f"{name}-{kind}.webp").read_bytes() for kind in kinds}
        original = {kind: Image.open(BytesIO(data)) for kind, data in old.items()}
        arrays = {kind: np.asarray(im, dtype=np.float32) for kind, im in original.items()}
        assert arrays["colour"].shape == (2048, 2048, 4)
        assert arrays["normal"].shape == (2048, 2048, 3)
        assert arrays["surface"].shape == (1024, 1024, 3)
        colour, normal = refine(arrays["colour"], arrays["normal"], arrays["surface"], sources, config, index)
        edits = {
            "colour": (colour, [config["skin"], "iris", "cotton"],
                       "Band-limited skin luminance, registered iris fibres, existing brow and moustache card contrast, "
                       "cotton yarn variation, and sparse lower-face stubble on the male characters. Exact decoded alpha."),
            "normal": (normal, [config["skin"], "cotton_normal"],
                       "Layered fine skin and fabric relief into the original tangent normals with vector renormalization."),
            "surface": (None, [], "Byte-for-byte copy. R ambient occlusion, G roughness, B skin mask."),
        }
        trial = {}
        for kind, (pixels, inputs, edit) in edits.items():
            trial[kind], row = write_candidate(name, kind, pixels, old[kind], original[kind], inputs, edit)
            output_rows.append(row)
            print(f"{row['path']:<30} {row['bytes']:>7,} / {row['baselineBytes']:>7,} bytes", flush=True)
        mesh_path = PUBLIC / f"{name}.babylon"
        mesh_data = mesh_path.read_bytes()
        mesh_inputs.append(dict(path=mesh_path.relative_to(ROOT).as_posix(), sha256=sha256(mesh_data).hexdigest()))
        meshes = json.loads(mesh_data)["meshes"]
        # Pair of same-scale portraits in each row. Keep decoded examples next
        # to the mesh render so areas smaller than the camera can be inspected.
        for column, textures in enumerate((original, trial)):
            image = portrait(meshes, textures, config["face_y"])
            x = 12 + column * 774 + (index % 2) * 380
            y = 43 + (index // 2) * 388
            labels.text((x, y), name, fill="#eeeeea", font=font)
            sheet.paste(image.resize((362, 362), Image.Resampling.LANCZOS), (x, y + 20))
            x = 12 + column * 774
            y = 42 + index * 174
            detail_labels.text((x, y), name, fill="#eeeeea", font=font)
            details.paste(detail_panel(textures["colour"], textures["normal"], config), (x, y + 21))
    sheet.save(OUT / "comparison.jpg", quality=94, subsampling=0)
    details.save(OUT / "details.jpg", quality=94, subsampling=0)
    (OUT / "credits.json").write_text(json.dumps(dict(sources=credits, candidates=output_rows,
                                                     qaMeshInputs=mesh_inputs), indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=Path("C:/dev/karm-assets"), help="saved project asset library")
    generate(parser.parse_args().assets)


if __name__ == "__main__":
    main()
