"""Tailor two colour atlases and render CPU inspection sheets for the guard rig."""
from hashlib import sha256
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "qa/street-faces"
OUT = ROOT / "qa/uniforms"
RIG = ROOT / "public/people/guard.babylon"
RIG_HASH = "42dcd4d9aaa291add769421f996e2290908b2c22021dc49230a0d0be68fdb940"
COLOUR_HASH = "fb1353f2312eb45554230713e8bca902e84fa1be9d52e4f22e3cd19b1ca31b93"
SIZE = 2048
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)


def mesh_arrays(mesh):
    positions = np.float32(mesh["positions"]).reshape(-1, 3)
    uv = np.float32(mesh["uvs"]).reshape(-1, 2)
    uv[:, 1] = 1 - uv[:, 1]
    return positions, uv * SIZE - .5, np.int32(mesh["indices"]).reshape(-1, 3)


def raster(positions, coordinates, faces, width, height, *,
           depth_test=False, values=None, alpha=None, initial_depth=None):
    """Interpolate vertex data at texel centres or nearest visible screen pixels."""
    values = positions if values is None else values
    data = np.zeros((height, width, values.shape[1]), np.float32)
    depth = np.full((height, width), np.inf, np.float32)
    if initial_depth is not None:
        depth[:] = initial_depth
    for face in faces:
        triangle = coordinates[face]
        left, top = np.maximum(0, np.floor(triangle.min(axis=0)).astype(int))
        right, bottom = np.minimum((width, height), np.ceil(triangle.max(axis=0)).astype(int) + 1)
        if left >= right or top >= bottom:
            continue
        (ax, ay), (bx, by) = triangle[1:] - triangle[0]
        det = ax * by - ay * bx
        if abs(det) < .0001:
            continue
        y, x = np.ogrid[top:bottom, left:right]
        dx, dy = x - triangle[0, 0], y - triangle[0, 1]
        a, b = (dx * by - dy * bx) / det, (dy * ax - dx * ay) / det
        mask = (a >= -1e-5) & (b >= -1e-5) & (a + b <= 1.00001)
        dst = depth[top:bottom, left:right]
        z = positions[face, 2]
        near = z[0] + a * (z[1] - z[0]) + b * (z[2] - z[0])
        if depth_test:
            mask &= near < dst
        if alpha is not None:
            start, mid, end = values[face, :2]
            uv = start + a[..., None] * (mid - start) + b[..., None] * (end - start)
            mask &= cv2.remap(alpha, uv.astype(np.float32), None, cv2.INTER_LINEAR) >= 82
        if mask.any():
            dst[mask] = near[mask]
            start, mid, end = values[face]
            data[top:bottom, left:right][mask] = (
                start + a[mask, None] * (mid - start) + b[mask, None] * (end - start)
            )
    return data, depth



# Connected UV islands for the pinned rig. The small islands at the top
# mostly belong to individual belt segments, shoe parts and hardware.
SHIRT = (69, 73)
TIE = (58, 74, 128, 135)
TROUSERS = (63, 64, 81, 97)
CAP = (84, 95, 96, 118)
VISOR = (125, 134, 139)
SHOES = (70, 77, 79, 83, 92, 137)
BELT = (1, 5, 9, 14, 15, 16, 17, 18, 19, 20, 21, 24, 26, 27, 28, 29,
        31, 33, 34, 35, 36, 37, 38, 43, 44, 45, 46, 49, 50, 51, 52, 53,
        57, 67, 78, 82, 86, 89, 90, 91, 93, 99, 100, 105, 129, 130, 133, 136, 138)
PALETTES = {
    "guard": dict(shirt=(45, 55, 73), trousers=(29, 32, 40), cap=(33, 41, 55),
                  visor=(26, 29, 38), belt=(31, 30, 34), metal=(134, 140, 145),
                  flap=(37, 48, 67), shoes=(24, 25, 28), label="SECURITY"),
    "police": dict(shirt=(162, 135, 94), trousers=(143, 117, 79), cap=(153, 124, 81),
                   visor=(65, 39, 29), belt=(86, 49, 35), metal=(171, 140, 77),
                   flap=(135, 103, 63), shoes=(61, 37, 28), label="POLICE"),
}


def mix(rgb, mask, colour):
    rgb[mask] = colour


def recolour(rgb, source, mask, colour, contrast):
    """Carry the existing broad shading and small fabric variations into a new dye."""
    sample = source[mask]
    if not len(sample):
        return
    luma = sample @ np.float32([.2126, .7152, .0722])
    relief = np.clip(luma - np.median(luma), -45, 45) * contrast
    mix(rgb, mask, np.asarray(colour) + relief[:, None])


def stamp(rgb, mask, x, y, bounds, canvas):
    """Transfer an antialiased drawing in world coordinates to its UV islands."""
    left, low, right, high = bounds
    area = mask & (x >= left) & (x <= right) & (y >= low) & (y <= high)
    if not area.any():
        return
    width, height = canvas.size
    coords = np.column_stack(((x[area] - left) / (right - left) * (width - 1),
                              (high - y[area]) / (high - low) * (height - 1)))
    sampled = cv2.remap(np.asarray(canvas), coords.astype(np.float32)[None], None, cv2.INTER_LINEAR)[0]
    alpha = sampled[:, 3:] / 255
    rgb[area] = rgb[area] * (1 - alpha) + sampled[:, :3] * alpha


def label(word, police, cap):
    canvas = Image.new("RGBA", (384, 128))
    draw = ImageDraw.Draw(canvas)
    ink = (235, 218, 169) if police else (228, 234, 239)
    if not cap or police:
        ground = (49, 37, 32) if police else (26, 34, 47)
        border = (188, 153, 93) if police else (103, 123, 143)
        draw.rounded_rectangle((6, 7, 377, 120), radius=15, fill=ground, outline=border, width=5)
        for x in range(18, 365, 14):
            for y in (16, 110):
                draw.line((x, y, x + 6, y), fill=ink + (110,), width=2)
    font = ImageFont.truetype("arialbd.ttf", 68 if not police else 75)
    draw.text((192, 65), word, fill=ink, font=font, anchor="mm",
              stroke_width=2, stroke_fill=(24, 28, 35))
    return canvas


def chest_pocket(police):
    canvas = Image.new("RGBA", (220, 218))
    draw = ImageDraw.Draw(canvas)
    dark = (70, 50, 29) if police else (13, 20, 31)
    light = (211, 179, 123) if police else (97, 117, 143)
    contour = [(12, 19), (207, 19), (202, 178), (169, 202), (50, 202), (17, 178), (12, 19)]
    draw.polygon(contour, fill=light + (18,))
    draw.line(contour, fill=dark + (150,), width=4, joint="curve")
    flap = [(11, 17), (207, 17), (202, 54), (109, 72), (17, 54), (11, 17)]
    draw.polygon(flap, fill=dark + (35,))
    draw.line(flap, fill=dark + (170,), width=4, joint="curve")
    for x in range(27, 196, 12):
        draw.line((x, 27, x + 7, 27), fill=light + (185,), width=3)
    draw.ellipse((100, 44, 118, 62), fill=dark + (240,), outline=light + (220,), width=3)
    draw.arc((104, 47, 114, 57), 190, 345, fill=light + (250,), width=2)
    return canvas


def tailoring(base, labels, xyz, protected, style):
    police = style == "police"
    palette = PALETTES[style]
    original = base[..., :3].astype(np.float32)
    rgb = original.copy()
    x, y, z = xyz.transpose((2, 0, 1))
    ux, uy = np.meshgrid(np.arange(SIZE, dtype=np.float32), np.arange(SIZE, dtype=np.float32))
    grain = .8 * np.sin(ux * 1.91 + uy * .26) + .6 * np.sin(uy * 2.28)
    shirt = np.isin(labels, SHIRT)
    front = (labels == 69) & (z < -.083)
    tie = np.isin(labels, TIE)
    cap = np.isin(labels, CAP)
    trousers = np.isin(labels, TROUSERS)
    flaps = np.isin(labels, (2, 3, 8, 66))
    strap = np.isin(labels, (6, 7))
    regions = (
        (shirt, "shirt", .68 if police else .48),
        (tie, "shirt", .04),
        (trousers, "trousers", .42),
        (cap, "cap", .43),
        (np.isin(labels, VISOR), "visor", .42),
        (np.isin(labels, BELT), "belt", .33),
        (np.isin(labels, (22, 32)), "metal", .45),
        (flaps, "flap", .12),
        (np.isin(labels, SHOES), "shoes", .56),
    )
    edited = np.zeros(labels.shape, bool)
    for mask, key, contrast in regions:
        recolour(rgb, original, mask, palette[key], contrast)
        if key in {"shirt", "trousers", "cap", "flap"}:
            rgb[mask] += grain[mask, None]
        edited |= mask

    # Suppress the previous baked crest, sleeve artwork and striped tie.
    mix(rgb, labels == 118, palette["cap"])
    mix(rgb, flaps, np.asarray(palette["flap"]) + grain[flaps, None])
    recolour(rgb, original, strap, (112, 52, 37) if police else (33, 42, 57), .17)
    edited |= strap

    # Collar and placket follow the original shirt and raised tie geometry.
    collar = shirt & (y > 1.462) & (np.abs(x) < .086)
    rgb[collar] += (7, 5, 1) if police else (5, 7, 12)
    join = (tie | front) & (y > 1.054) & (y < 1.424) & (np.abs(x) < .011)
    rgb[join] += (-14, -13, -12)
    edge = join & (np.abs(np.abs(x) - .008) < .0014)
    rgb[edge] += (15, 14, 11)
    if police:
        for height in (1.107, 1.181, 1.255, 1.329, 1.403):
            head = join & ((x / .0046) ** 2 + ((y - height) / .0046) ** 2 < 1)
            mix(rgb, head, palette["metal"])
    else:
        zipline = join & (np.abs(x) < .0026)
        rgb[zipline] += (11 + 12 * (np.sin(y[zipline] * 1520) > 0))[:, None]
        pull = join & (np.abs(x) < .0048) & (y > 1.353) & (y < 1.373)
        mix(rgb, pull, (91, 104, 117))

    for side in (-1, 1):
        pocket_top = 1.299 if police else 1.278
        stamp(rgb, front, x * side, y, (.052, pocket_top - .097, .140, pocket_top),
              chest_pocket(police))
        shoulder = np.isin(labels, (2, 3))
        shoulder_center = (shoulder & (np.abs(np.abs(x) - .104) < .008) &
                           (np.abs(z + .006) < .008))
        if police:
            mix(rgb, shoulder_center, (176, 142, 77))
            for offset in (.126, .149):
                pin = (shoulder & (np.abs(np.abs(x) - offset) + np.abs(z + .007) < .007))
                mix(rgb, pin, (209, 177, 109))

    if police:
        band = cap & (y < 1.680)
        mix(rgb, band, np.asarray((76, 49, 33)) + grain[band, None])
    cap_front = cap & (z < -.113)
    stamp(rgb, cap_front, x, y, (-.043, 1.689, .043, 1.718),
          label(palette["label"], police, cap=True))
    plate = labels == 126
    mix(rgb, plate, (49, 37, 32) if police else (26, 34, 47))
    stamp(rgb, plate, x, y, (-.128, 1.190, -.056, 1.210),
          label(palette["label"], police, cap=False))
    edited |= plate

    # Only extend edits into unoccupied UV gutters. Preserve every used skin,
    # eye, hair and cutout texel, including pixels underneath transparent cards.
    edited &= ~protected
    _, nearest = cv2.distanceTransformWithLabels(
        (~edited).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    distance = cv2.distanceTransform((~edited).astype(np.uint8), cv2.DIST_L2, 5)
    pad = (labels == 0) & ~protected & (distance <= 5)
    rgb[pad] = rgb[edited][nearest[pad] - 1]
    changed = edited | pad
    result = base.copy()
    result[changed, :3] = np.clip(np.rint(rgb[changed]), 0, 255).astype(np.uint8)
    return result, changed


def preview_samples(meshes, alpha, angle, size, scale, mid_y):
    width, height = size
    depth = None
    yaw = np.deg2rad(angle)
    rotation = np.float32([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0],
                           [-np.sin(yaw), 0, np.cos(yaw)]])
    for mesh in meshes:
        xyz, uv, faces = mesh_arrays(mesh)
        xyz = xyz @ rotation.T
        normals = np.float32(mesh["normals"]).reshape(-1, 3) @ rotation.T
        projected = xyz[:, :2] * (scale, -scale) + (width / 2, height / 2 + mid_y * scale)
        cutout = mesh["name"] == "strands"
        atlas_data = np.column_stack((uv, normals))
        samples, next_depth = raster(xyz, projected, faces, width, height, depth_test=True,
                                     values=atlas_data, alpha=alpha if cutout else None,
                                     initial_depth=depth)
        if depth is None:
            combined = samples
        else:
            visible = next_depth < depth
            combined[visible] = samples[visible]
        depth = next_depth
    uv = combined[..., :2].copy()
    normal = combined[..., 2:]
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), .001)
    light = .72 + np.clip(normal @ np.float32([-.34, .68, -.65]), 0, 1) * .34
    return uv, light, np.isfinite(depth)


def render_sheet(meshes, atlases, filename, views):
    width, height = views[0][1]
    sheet = Image.new("RGB", (width * len(atlases), (height + 31) * len(views)), "#252a32")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("arialbd.ttf", 17)
    for row, (angle, size, scale, centre) in enumerate(views):
        alpha = next(iter(atlases.values()))[..., 3].copy()
        uv, light, visible = preview_samples(meshes, alpha, angle, size, scale, centre)
        background = np.linspace((76, 82, 91), (43, 48, 57), height)[:, None, :]
        for col, (title, atlas) in enumerate(atlases.items()):
            sampled = cv2.remap(atlas[..., :3], uv, None, cv2.INTER_LINEAR)
            rgb = np.where(visible[..., None], sampled * light[..., None], background)
            left, top = col * width, row * (height + 31)
            draw.text((left + 12, top + 7), title, fill="#f0eeea", font=font)
            sheet.paste(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), (left, top + 31))
    sheet.save(OUT / filename, quality=94, subsampling=0)


def credit(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=sha256(data).hexdigest(),
                bytes=len(data))


def main():
    if credit(RIG)["sha256"] != RIG_HASH:
        raise ValueError("Guard geometry or UVs changed. Review island assignments before rebaking.")
    inputs = {kind: SOURCE / f"guard-{kind}.webp" for kind in ("colour", "normal", "surface")}
    if credit(inputs["colour"])["sha256"] != COLOUR_HASH:
        raise ValueError("Guard source colours changed. Review tailoring against the new baseline.")
    OUT.mkdir(parents=True, exist_ok=True)
    meshes = json.loads(RIG.read_bytes())["meshes"]
    base = np.array(Image.open(inputs["colour"]).convert("RGBA"))
    surface = np.array(Image.open(inputs["surface"]))
    assert base.shape == (SIZE, SIZE, 4) and surface.shape == (1024, 1024, 3)

    xyz, solid_depth = raster(*mesh_arrays(meshes[0]), SIZE, SIZE)
    _, labels = cv2.connectedComponents(np.isfinite(solid_depth).astype(np.uint8), connectivity=8,
                                        ltype=cv2.CV_32S)
    _, strand_depth = raster(*mesh_arrays(meshes[1]), SIZE, SIZE)
    skin = cv2.resize(surface[..., 2], (SIZE, SIZE), interpolation=cv2.INTER_NEAREST) >= 160
    skin = cv2.dilate(skin.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    protected = skin | np.isfinite(strand_depth) | np.isin(labels, (65, 71, 75, 76, 80, 85,
                                                                  87, 88, 94, 98, 104, 123))
    atlases = {"Source": base}
    output_credits = []
    for style in PALETTES:
        pixels, changed = tailoring(base, labels, xyz, protected, style)
        path = OUT / f"{style}-colour.webp"
        Image.fromarray(pixels).save(path, lossless=True, quality=100, method=4, exact=True)
        decoded = np.array(Image.open(path))
        np.testing.assert_array_equal(decoded, pixels)
        np.testing.assert_array_equal(decoded[..., 3], base[..., 3])
        np.testing.assert_array_equal(decoded[protected | ~changed], base[protected | ~changed])
        assert changed.sum() > 900_000
        output_credits.append(credit(path))
        atlases[{"guard": "Private security", "police": "Khaki police"}[style]] = decoded
        print(f"{path.name}: {path.stat().st_size:,} bytes, {changed.sum():,} editable texels, "
              "exact decoded alpha and protected regions")

    render_sheet(meshes, atlases, "comparison.jpg", [(9, (410, 654), 334, .866),
                                                    (159, (410, 654), 334, .866)])
    render_sheet(meshes, atlases, "details.jpg", [(0, (540, 466), 620, 1.383)])
    manifest = json.loads((ROOT / "docs/assets.json").read_bytes())
    source_entry = next(entry for entry in manifest["assets"] if entry.get("name") == "guard-colour")
    face_entry = json.loads((SOURCE / "credits.json").read_bytes())
    report = dict(
        license="CC-BY-4.0",
        licenseUrl="https://creativecommons.org/licenses/by/4.0/",
        underlyingSources=source_entry["underlyingSources"],
        streetFaceSources={key: face_entry["sources"][key] for key in ("male", "iris", "cotton", "cotton_normal")},
        baseline=[credit(RIG), *(credit(path) for path in inputs.values())],
        edits={
            "guard": "Navy jacket-like finish with a painted zipper, dark trousers, faux stitched "
                     "pockets, black belt and SECURITY lettering on existing cap and chest.",
            "police": "Khaki fabric, painted pocket flaps and placket, brown leather accents, "
                      "fictional shoulder pins and POLICE lettering.",
        },
        outputs=output_credits,
        previews=[credit(OUT / name) for name in ("comparison.jpg", "details.jpg")],
    )
    (OUT / "credits.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Protected mask covers {protected.sum():,} texels. Wrote CPU comparison and detail sheets.")


if __name__ == "__main__":
    main()

