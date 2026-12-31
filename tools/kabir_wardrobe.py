"""Make the standalone Kabir wardrobe on the student-strap UV atlas."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "public/people/student-strap.babylon"
OUT = ROOT / "qa/kabir-wardrobe"
REFERENCE = Path("C:/Users/arshc/.t3/userdata/attachments/"
                 "3ff5fa14-4185-4d95-a5e4-a4c580d1f1bd-319fc89b-106a-4db6-b16d-6b086beba796.png")
BASES = (ROOT / "qa/hair-maps", ROOT / "qa/street-faces")
KINDS = ("colour", "normal", "surface")
LAYOUT = "554d8c521b99634e796f55e269b615321c24184f3d0690469c5987ab1248bf16"
SHIRT = slice(5200, 7098)
JEANS = slice(7098, 8339)
JERSEY = "polyhaven/cotton_jersey/cotton_jersey_Diffuse.jpg"
JEANS_DIFFUSE = "people/pants02/clothes/punkduck_male_classic_jeans/male-classic-jeans.png"
POLO_DIFFUSE = "people/shirts01/clothes/namuhekam_male_polo_shirt/Polo_Base_Color.png"


def digest(data):
    return sha256(data).hexdigest()


def encode(values):
    return np.rint(np.clip(values, 0, 255)).astype(np.uint8)


def smoothstep(start, end, values):
    t = np.clip((values - start) / (end - start), 0, 1)
    return t * t * (3 - 2 * t)


def read_mesh(mesh):
    faces = np.asarray(mesh["indices"], dtype=np.int32).reshape(-1, 3)
    uv = np.asarray(mesh["uvs"], dtype="<f4").reshape(-1, 2)[faces]
    positions = np.asarray(mesh["positions"], dtype=np.float32).reshape(-1, 3)[faces]
    normals = np.asarray(mesh["normals"], dtype=np.float32).reshape(-1, 3)[faces]
    return uv, positions, normals


def triangle_samples(triangle, width, height):
    """Return pixel centers covered by the triangle and their barycentric weights."""
    left, top = np.maximum(np.ceil(triangle.min(axis=0)).astype(int), 0)
    right, bottom = np.minimum(np.floor(triangle.max(axis=0)).astype(int), (width - 1, height - 1))
    origin, first, second = triangle
    ax, ay = first - origin
    bx, by = second - origin
    area = ax * by - ay * bx
    if right < left or bottom < top or abs(area) < 1e-5:
        return None
    x = np.arange(left, right + 1)[None, :] - origin[0]
    y = np.arange(top, bottom + 1)[:, None] - origin[1]
    a = (x * by - y * bx) / area
    b = (ax * y - ay * x) / area
    c = 1 - a - b
    row, col = np.nonzero(np.minimum(np.minimum(a, b), c) >= -1e-5)
    return row + top, col + left, np.stack((c[row, col], a[row, col], b[row, col]), axis=1)


def atlas_regions(uv, positions, strand_uv, shape):
    height, width = shape
    pixels = uv * (width, -height) + (-.5, height - .5)
    protected_uv = np.concatenate((pixels[:SHIRT.start], pixels[JEANS.stop:],
                                   strand_uv * (width, -height) + (-.5, height - .5)))
    protected = np.zeros(shape, np.uint8)
    for triangle in np.rint(protected_uv * 4).astype(np.int32):
        cv2.fillConvexPoly(protected, triangle, 1, shift=2)
    regions = {}
    for name, span in (("shirt", SHIRT), ("jeans", JEANS)):
        region = np.zeros(shape, bool)
        world = np.zeros((*shape, 3), np.float32)
        for triangle, points in zip(pixels[span], positions[span], strict=True):
            sample = triangle_samples(triangle, width, height)
            if sample is not None:
                row, col, weight = sample
                region[row, col] = True
                world[row, col] = weight @ points
        regions[name] = region, world
    return protected.astype(bool), regions


def cubic(points):
    start, first, second, end = np.asarray(points, dtype=np.float32)
    t = np.linspace(0, 1, 31)[:, None]
    return (1 - t) ** 3 * start + 3 * (1 - t) ** 2 * t * first + 3 * (1 - t) * t ** 2 * second + t ** 3 * end


def floral_panel():
    """Draw original fine botanical linework in projected metres."""
    scale = 2000
    panel = Image.new("L", (1600, 1100))
    draw = ImageDraw.Draw(panel)

    def stroke(points, tone, width=4):
        coords = np.rint((points - (-.4, 1.47)) * (scale, -scale)).astype(int)
        draw.line([tuple(point) for point in coords], fill=tone, width=width, joint="curve")

    def leaf(root, angle, length, spread, tone):
        root = np.asarray(root)
        axis = np.array((math.cos(angle), math.sin(angle)))
        cross = np.array((-axis[1], axis[0])) * spread
        end = root + axis * length
        for side in (-1, 1):
            stroke(cubic((root, root + axis * length * .29 + cross * side,
                          end - axis * length * .36 + cross * side * .62, end)), tone)
        for offset in (-.53, 0, .52):
            stroke(cubic((root, root + axis * length * .32 + cross * offset,
                          end - axis * length * .26 + cross * offset * .55, end)), round(tone * .70), 2)

    plants = (
        ((-.177, .946), (-.213, 1.028), (-.117, 1.139), (-.136, 1.263), .050),
        ((-.126, .947), (-.048, 1.032), (-.113, 1.097), (-.058, 1.169), .038),
        ((-.022, .950), (-.008, 1.015), (.083, 1.069), (.102, 1.156), .048),
        ((.062, .948), (.149, 1.008), (.131, 1.072), (.172, 1.122), .039),
        ((.153, .953), (.122, .997), (.186, 1.028), (.170, 1.074), .033),
        ((-.190, .941), (-.122, .979), (-.197, 1.094), (-.175, 1.155), .035),
        ((-.109, .938), (-.126, .982), (-.011, 1.021), (-.012, 1.087), .037),
        ((.028, .934), (.055, .982), (.030, 1.024), (.057, 1.061), .033),
        ((-.352, 1.329), (-.319, 1.327), (-.319, 1.389), (-.300, 1.413), .029),
        ((-.309, 1.306), (-.295, 1.343), (-.263, 1.362), (-.266, 1.389), .024),
        ((.257, 1.318), (.282, 1.336), (.292, 1.378), (.318, 1.401), .031),
        ((.305, 1.312), (.341, 1.337), (.335, 1.357), (.354, 1.390), .023),
    )
    for index, (*controls, radius) in enumerate(plants):
        stem = cubic(controls)
        tone = 179 + index % 3 * 17
        stroke(stem, tone)
        for branch, anchor in enumerate((8, 13, 19, 23)):
            tangent = stem[anchor + 1] - stem[anchor - 1]
            angle = math.atan2(tangent[1], tangent[0]) + (-1) ** branch * (.62 + .12 * (index % 2))
            length = radius * (.85 + .32 * (branch % 2))
            leaf(stem[anchor], angle, length, length * .34, tone)
        blossom = stem[-1]
        lean = (index % 5 - 2) * .15
        for petal, offset in enumerate(np.linspace(-1.34, 1.35, 7)):
            length = radius * (1.02 - .18 * abs(offset) + .07 * (petal % 2))
            leaf(blossom, math.pi / 2 + lean + offset, length, length * .39, tone)
    for side in (-1, 1):
        seam = cubic(((side * .248, 1.307), (side * .283, 1.309),
                      (side * .337, 1.328), (side * .360, 1.348)))
        stroke(seam, 117)
        stroke(seam + (0, .0035), 137, 2)
    return cv2.GaussianBlur(np.asarray(panel, dtype=np.float32), (0, 0), .85) / 255


def padding_coords(region, eligible):
    grown = cv2.dilate(region.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    pad = grown & eligible & ~region
    _, nearest = cv2.distanceTransformWithLabels((~region).astype(np.uint8), cv2.DIST_L2, 5,
                                                 labelType=cv2.DIST_LABEL_PIXEL)
    lookup = np.empty((nearest.max() + 1, 2), dtype=np.int32)
    lookup[nearest[region]] = np.argwhere(region)
    return pad, lookup[nearest[pad]]


def recolour(base, regions, protected, jersey):
    result = base.copy()
    decoration = floral_panel()
    fibre = jersey - cv2.GaussianBlur(jersey, (0, 0), 2.3)
    coverage = {}
    for name, (region, world) in regions.items():
        other = regions["jeans" if name == "shirt" else "shirt"][0]
        allowed = ~protected & ~other & (base[..., 3] == 255)
        region = region & allowed
        original = base[region, :3].astype(np.float32)
        x, y, z = world[region].T
        if name == "shirt":
            old = original @ np.array((.49, .42, .09))
            tone = np.clip((old - 51) * .57, -12, 8)
            weave = fibre[((y + 2) * 1550).astype(int) % fibre.shape[0],
                          ((x + .6) * 1550).astype(int) % fibre.shape[1]]
            colour = np.array((23, 26, 31)) + (tone + np.clip(weave * .15, -2.5, 2.5))[:, None]
            pattern_x = np.clip(np.rint((x + .4) * 2000).astype(int), 0, decoration.shape[1] - 1)
            pattern_y = np.clip(np.rint((1.47 - y) * 2000).astype(int), 0, decoration.shape[0] - 1)
            near_front = smoothstep(.052, -.058, z)
            around_cuff = smoothstep(.222, .280, abs(x))
            ink = decoration[pattern_y, pattern_x] * np.maximum(near_front, around_cuff)
            ink *= ((y <= 1.47) & (y >= .92)) * np.clip(1 + weave * .014, .80, 1.12)
            tint = np.array((92, 84, 72)) + (14 * np.sin(y * 43 + x * 30))[:, None]
            colour += (ink * .70)[:, None] * (tint - colour)
        else:
            old = original @ np.array((.20, .68, .12))
            fade = smoothstep(.035, -.112, z) * np.exp(-((y - .64) / .32) ** 2)
            waistband = smoothstep(.945, 1.040, y)
            tone = (old - 34) * 1.47 + 16 * fade - 23 * waistband
            colour = np.array((91, 109, 130)) + tone[:, None]
        result[region, :3] = encode(colour)

        # Recolour two pixels of matching bake bleed around each island for
        # bilinear sampling, with the neighbouring garment and all other UVs excluded.
        guard = cv2.dilate((protected | other).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        red, green, blue = base[..., :3].astype(np.int16).transpose(2, 0, 1)
        matches = (red - green > 18) if name == "shirt" else (blue - red > 5)
        pad, location = padding_coords(region, allowed & ~guard & matches)
        result[pad, :3] = result[location[:, 0], location[:, 1], :3]
        coverage[name] = region | pad
    return result, coverage


def preview_samples(meshes, alpha):
    width, height, scale = 960, 1320, 680
    depth = np.full((height, width), np.inf, dtype=np.float32)
    texels = np.zeros((height, width, 2), dtype=np.int32)
    lighting = np.zeros((height, width), dtype=np.float32)
    for uv, positions, normals in meshes:
        points = positions[..., :2] * (scale, -scale) + (width / 2, height - 34)
        for tri, pos, coords, normal in zip(points, positions, uv, normals, strict=True):
            sample = triangle_samples(tri, width, height)
            if sample is None:
                continue
            row, col, weights = sample
            z = weights @ pos[:, 2]
            map_x, map_y = np.clip(((weights @ coords) * (2048, -2048) + (0, 2048)),
                                   0, 2047).astype(int).T
            visible = (z < depth[row, col]) & (alpha[map_y, map_x] >= 110)
            row, col = row[visible], col[visible]
            depth[row, col] = z[visible]
            texels[row, col] = np.stack((map_y[visible], map_x[visible]), axis=1)
            normals_at_pixel = weights[visible] @ normal
            lighting[row, col] = .77 + .32 * np.clip(normals_at_pixel @ (-.35, .45, -.82), 0, 1)
    return texels, lighting


def comparison(meshes, before, after, path):
    texels, lighting = preview_samples(meshes, before[..., 3])
    yy, xx = texels.transpose(2, 0, 1)
    sheet = Image.new("RGB", (1330, 735), "#242a32")
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 12), "Kabir wardrobe  /  unchanged student-strap mesh and UVs",
              font_size=23, fill="white")
    for side, (label, texture) in enumerate((("Student-strap base", before), ("Kabir wardrobe", after))):
        pixels = encode(texture[yy, xx, :3] * lighting[..., None])
        pixels[lighting == 0] = (52, 61, 72)
        frame = Image.fromarray(pixels).resize((480, 660), Image.Resampling.LANCZOS)
        x = 20 + 480 * side
        draw.text((x, 46), label, font_size=16, fill="#d8e0e7")
        sheet.paste(frame, (x, 69))
        detail = frame.crop((123, 167, 358, 325)).resize((335, 225), Image.Resampling.LANCZOS)
        sheet.paste(detail, (985, 69 + 310 * side))
        draw.text((985, 46 + 310 * side), label + " / garment detail", font_size=16, fill="#d8e0e7")
    sheet.save(path, optimize=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    parser.add_argument("--library", type=Path, default=Path("C:/dev/karm-assets"))
    options = parser.parse_args()
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    reference = options.reference.read_bytes()
    base = next(folder for folder in BASES if all((folder / f"student-strap-{kind}.webp").is_file() for kind in KINDS))
    files = {kind: base / f"student-strap-{kind}.webp" for kind in KINDS}
    inputs = {kind: path.read_bytes() for kind, path in files.items()}
    with Image.open(BytesIO(inputs["colour"])) as image:
        if image.mode != "RGBA" or image.size != (2048, 2048):
            raise ValueError("The student-strap colour atlas does not match the expected layout")
        original = np.array(image)
    for kind, expected in (("normal", (2048, 2048)), ("surface", (1024, 1024))):
        with Image.open(BytesIO(inputs[kind])) as image:
            if image.mode != "RGB" or image.size != expected:
                raise ValueError(f"The student-strap {kind} atlas does not match the expected layout")

    model = MODEL.read_bytes()
    parts = {mesh["name"]: read_mesh(mesh) for mesh in json.loads(model)["meshes"]}
    uv, positions, _ = parts["solid"]
    if digest(uv.tobytes()) != LAYOUT:
        raise ValueError("The student-strap UV layout changed. Recheck the shirt and jeans triangle ranges.")
    protected, regions = atlas_regions(uv, positions, parts["strands"][0], original.shape[:2])
    with Image.open(options.library / JERSEY) as image:
        jersey = np.array(image.convert("L"), dtype=np.float32)
    edited, coverage = recolour(original, regions, protected, jersey)
    changed = np.any(edited != original, axis=2)
    if np.any(changed & (protected | ~(coverage["shirt"] | coverage["jeans"]))) or np.any(edited[..., 3] != original[..., 3]):
        raise ValueError("The wardrobe pass modified protected pixels or alpha")
    counts = {name: int(np.count_nonzero(changed & mask)) for name, mask in coverage.items()}
    if not all(counts.values()):
        raise ValueError("Both garments should contain changed texels")

    OUT.mkdir(parents=True, exist_ok=True)
    colour_path = OUT / "kabir-colour.webp"
    Image.fromarray(edited).save(colour_path, lossless=True, exact=True, method=6)
    with Image.open(colour_path) as image:
        if not np.array_equal(np.array(image), edited):
            raise ValueError("Wardrobe colour failed exact WebP round-trip")
    for kind in ("normal", "surface"):
        (OUT / f"kabir-{kind}.webp").write_bytes(inputs[kind])
    preview = OUT / "comparison.png"
    comparison((parts["solid"], parts["strands"]), original, edited, preview)

    local_sources = []
    for path, author, license_, url, use in (
            (POLO_DIFFUSE, "namuhekam", "CC0-1.0",
             "https://static.makehumancommunity.org/assets/assetpacks/shirts01.html", "Baked collar and seams"),
            (JEANS_DIFFUSE, "punkduck", "CC-BY-4.0",
             "https://static.makehumancommunity.org/assets/assetpacks/pants02.html", "Baked seams and denim shading"),
            (JERSEY, "colormass and Rico Cilliers", "CC0-1.0", "https://polyhaven.com/a/cotton_jersey",
             "Subtle diffuse weave for the shirt")):
        local_sources.append({"path": path, "author": author, "license": license_, "source": url,
                              "use": use, "sha256": digest((options.library / path).read_bytes())})
    assets = []
    for kind in KINDS:
        output = OUT / f"kabir-{kind}.webp"
        assets.append({"path": output.relative_to(ROOT).as_posix(), "sha256": digest(output.read_bytes()),
                       "bytes": output.stat().st_size, "source": files[kind].relative_to(ROOT).as_posix(),
                       "sourceSha256": digest(inputs[kind]), "author": "Project Margin",
                       "license": "CC-BY-4.0", "modifications": (
                           "Recoloured polo and jeans and painted original hem and cuff linework."
                           if kind == "colour" else "Byte-for-byte copy of the selected base map.")})
    credits = {
        "assets": assets, "localSources": local_sources,
        "reference": {"file": options.reference.name, "sha256": digest(reference),
                      "source": "User-supplied Kabir outfit reference",
                      "author": "Unspecified", "license": "Unspecified, visual reference only",
                      "use": "Palette and placement reference for original linework. No image pixels copied."},
        "sourcing": "Searched local MakeHuman wardrobe and Poly Haven fabric files, then checked Poly Haven, "
                    "ambientCG, Fab and Sketchfab. All-over jacquard and repeating floral candidates differed "
                    "from the localized fine linework in the reference.",
        "inheritedCredits": ["docs/assets.json", (base / "credits.json").relative_to(ROOT).as_posix()],
        "model": {"path": MODEL.relative_to(ROOT).as_posix(), "sha256": digest(model), "solidUvSha256": LAYOUT},
        "comparison": {"path": preview.relative_to(ROOT).as_posix(), "sha256": digest(preview.read_bytes()),
                       "method": "CPU orthographic raster of the existing student-strap bind pose"},
        "changedTexels": counts,
    }
    (OUT / "credits.json").write_text(json.dumps(credits, indent=2) + "\n", encoding="utf-8")
    print(f"Kabir changed texels: {counts['shirt']:,} shirt, {counts['jeans']:,} jeans")
    print("Exact alpha and protected pixels verified. Normal and surface copied byte for byte.")


if __name__ == "__main__":
    main()
