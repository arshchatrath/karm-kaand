"""Generate wardrobe proposals and QA from the reviewed Ira and father atlases.

Run from the project root with Python, Pillow and NumPy. Only the offline
authoring step reads Poly Haven sources. The game consumes the resulting WebPs.
"""
import hashlib
import io
import json
import os
from pathlib import Path
from urllib.request import urlopen

for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


ROOT = Path(__file__).resolve().parents[1]
PEOPLE = ROOT / "public" / "people"
QA = ROOT / "qa" / "wardrobe-maps"
LOCAL_JERSEY = Path("C:/dev/karm-assets/polyhaven/cotton_jersey")
CDN = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k"
KINDS = ("colour", "normal", "surface")
BASELINE = {
    "ira": (
        "8223f44390c66634be6758f953ce20d6175b54fe4d3ed17e11396d8c4f56c338",
        "e4cbd2b9b64fafa8d724c57e2186643d9d406250533efefece04e6a7364d4b6d",
        "54ee36c835744b93d4749fbfe6a8d6f2a003ab52ec28e99b4420d2b5c9c83a48",
    ),
    "ira-father": (
        "300092afe95342fdba02e2ca378584a3a2b0079e8738e87bab0c1e12a4fc9cb1",
        "390c57740ec5554bf68e8091b226c920cb5e7e880596205963380ab616571052",
        "309146dd050c6cf5447ee7faf157e46d649165df78429d389ff9635fca6c9072",
    ),
}

# Polygon coordinates use a 400 by 400 reference view of each baked atlas.
# Colour and packed-channel guards refine these outlines at full resolution.
PANELS = {
    "ira": (
        ("kurta", "stretch_poplin", 760, .20, [
            [(0, 156), (124, 156), (137, 162), (198, 172), (197, 217),
             (164, 227), (154, 269), (177, 399), (30, 399), (40, 276),
             (34, 226), (0, 221)],
            [(150, 59), (337, 59), (341, 110), (314, 115), (293, 150),
             (293, 193), (300, 233), (317, 300), (180, 300), (189, 245),
             (196, 168), (174, 122), (149, 116)],
        ]),
        ("jeans", "denim_fabric_05", 832, .23, [
            [(0, 56), (148, 56), (150, 116), (127, 119), (127, 151), (0, 178)],
            [(294, 141), (354, 140), (354, 278), (306, 276), (295, 223)],
            [(162, 296), (291, 311), (295, 359), (237, 364), (165, 361)],
        ]),
        ("dupatta", "stretch_poplin", 710, .18, [
            [(293, 305), (388, 305), (388, 400), (293, 400)],
        ]),
    ),
    "ira-father": (
        ("polo", "cotton_jersey", 780, .20, [
            [(252, 29), (359, 26), (361, 119), (254, 120)],
            [(0, 82), (72, 82), (73, 107), (44, 121), (0, 115)],
            [(294, 300), (369, 298), (379, 361), (360, 378), (353, 400), (291, 400)],
            [(103, 334), (155, 334), (177, 372), (83, 399), (84, 380)],
        ]),
        ("trousers", "poly_wool_herringbone", 840, .15, [
            [(104, 49), (255, 49), (265, 88), (135, 106), (94, 88)],
            [(289, 121), (352, 120), (347, 173), (340, 223), (353, 249),
             (330, 285), (283, 278), (290, 224)],
            [(239, 171), (272, 166), (295, 198), (286, 265), (302, 333),
             (245, 343), (236, 305)],
            [(0, 205), (34, 206), (51, 232), (36, 276), (43, 364), (0, 368)],
        ]),
    ),
}

SEAMS = {
    "kurta": [
        [(37, 393), (104, 393), (165, 391)],
        [(187, 293), (247, 293), (309, 291)],
        [(9, 178), (12, 213)],
        [(188, 176), (183, 210)],
    ],
    "polo": [
        [(353, 32), (353, 73), (354, 112)],
    ],
}

CROPS = {
    "ira": [("Kurta hem", (74, 364, 112, 398)),
            ("Denim seam", (47, 80, 85, 114)),
            ("Dupatta", (327, 315, 365, 349))],
    "ira-father": [("Polo hem", (319, 62, 357, 96)),
                   ("Trouser weave", (292, 223, 330, 257))],
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_image(data):
    with Image.open(io.BytesIO(data)) as image:
        return np.array(image)


def rounded(pixels):
    return np.clip(np.rint(pixels), 0, 255).astype(np.uint8)


def highpass(image, radius):
    smooth = np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)
    return np.asarray(image, dtype=np.float32) - smooth


def tile(pattern, size):
    return pattern[np.arange(size)[:, None] % pattern.shape[0],
                   np.arange(size)[None, :] % pattern.shape[1]]


def fetch_fabric(name, period, sources):
    source = sources.setdefault(name, {
        "url": f"https://polyhaven.com/a/{name}",
        "author": "colormass (photography), Rico Cilliers (processing)",
        "license": "CC0-1.0",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "files": {},
    })
    maps = {}
    for key, local_stem in (("diff", "Diffuse"), ("nor_gl", "nor_gl"), ("rough", "Rough")):
        if name == "cotton_jersey":
            path = LOCAL_JERSEY / f"{name}_{local_stem}.jpg"
            ref, data = path.as_posix(), path.read_bytes()
        else:
            ref = f"{CDN}/{name}/{name}_{key}_1k.jpg"
            with urlopen(ref, timeout=20) as response:
                data = response.read()
        source["files"][key] = {"source": ref, "sha256": digest(data)}
        with Image.open(io.BytesIO(data)) as im:
            mode = "RGB" if key == "nor_gl" else "L"
            maps[key] = im.convert(mode).resize((period, period), Image.Resampling.LANCZOS)
    grain = highpass(maps["diff"], 8)
    relief = highpass(maps["nor_gl"], 9)[..., :2]
    roughness = highpass(maps["rough"], 8)
    return grain, relief, roughness


def scaled(points, size):
    return [(round(x * size / 400), round(y * size / 400)) for x, y in points]


def panel_weight(colour, surface, label, polygons):
    size = colour.shape[0]
    region = Image.new("L", (size, size))
    draw = ImageDraw.Draw(region)
    for points in polygons:
        draw.polygon(scaled(points, size), fill=255)

    red, green, blue = colour[..., :3].astype(np.int16).transpose(2, 0, 1)
    if label == "jeans":
        fabric = (blue - red > 11) & (blue - green > 3)
    elif label == "kurta":
        fabric = (red - green > 13) & (red - blue > 8)
    elif label == "dupatta":
        fabric = (red > 52) & (red - green > 8) & (green > blue)
    elif label == "polo":
        fabric = (green > 98) & (green >= red - 3) & (blue >= red - 8)
    else:
        fabric = (green > 15) & (green < 75) & (red <= green + 2) & (blue >= red + 1)

    # Footprint matches the nearest packed-surface texel. Reject skin and metal.
    nonmetal = surface[..., 2] <= 9
    nonmetal = np.repeat(np.repeat(nonmetal, 2, axis=0), 2, axis=1)
    eligible = (np.asarray(region) > 0) & fabric & nonmetal & (colour[..., 3] == 255)
    safe = Image.fromarray(eligible.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5))
    weight = np.asarray(safe.filter(ImageFilter.GaussianBlur(1.6)), dtype=np.float32) / 255
    return weight * eligible


def stitching(label, size):
    seam = Image.new("L", (size, size))
    thread = Image.new("L", (size, size))
    seam_draw = ImageDraw.Draw(seam)
    thread_draw = ImageDraw.Draw(thread)
    for path in SEAMS.get(label, ()):
        path = scaled(path, size)
        seam_draw.line(path, fill=255, width=2)
        along = 0
        for start, end in zip(path, path[1:]):
            origin = np.array(start, dtype=float)
            direction = np.array(end) - origin
            length = float(np.linalg.norm(direction))
            direction /= length
            while along + 3 <= length:
                thread_draw.line((tuple(origin + along * direction),
                                  tuple(origin + (along + 3) * direction)), fill=255)
                along += 7
            along = max(0, along - length)
    soft_seam = np.asarray(seam.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255
    stitches = np.asarray(thread, dtype=np.float32) / 255
    return soft_seam, stitches


def improve(before, person, fabrics):
    colour, normal, surface = before
    size = colour.shape[0]
    if (colour.shape, normal.shape, surface.shape) != (
            (2048, 2048, 4), (2048, 2048, 3), (1024, 1024, 3)):
        raise ValueError(f"Unexpected atlas layout for {person}")
    new_colour, new_normal, new_surface = (array.copy() for array in before)
    folds = highpass(Image.fromarray(normal).filter(ImageFilter.GaussianBlur(2)), 14)[..., :2]
    coverage = np.zeros((size, size), dtype=bool)
    surface_coverage = np.zeros(surface.shape[:2], dtype=bool)

    for label, fabric, period, strength, polygons in PANELS[person]:
        weight = panel_weight(colour, surface, label, polygons)
        active = weight > 0
        if np.any(active & coverage):
            raise ValueError(f"Garment masks overlap at {person} {label}")
        coverage |= active
        grain, relief, roughness = fabrics[fabric, period]
        seam, thread = stitching(label, size)
        colour_change = np.clip(tile(grain, size) * .24, -4, 4) - seam * 4 + thread * 9
        if label == "jeans":
            colour_change *= 1.25
        new_colour[active, :3] = rounded(
            colour[active, :3] + (weight * colour_change)[active, None])

        # Retain the existing baked slope, lightly reinforce its broad folds,
        # then layer the source fabric and the small relief along sewn edges.
        baked = normal[active].astype(np.float32) / 127.5 - 1
        baked_length = np.linalg.norm(baked, axis=1)
        valid = (np.abs(baked_length - 1) <= .07) & (baked[:, 2] > .4)
        fabric_slope = np.clip(tile(relief, size)[active] / 127.5, -.45, .45)
        seam_y, seam_x = np.gradient(seam * .16 + thread * .05)
        sewn_slope = np.stack((-seam_x[active], seam_y[active]), axis=1)
        detail = strength * fabric_slope + folds[active] * .18 / 127.5 + sewn_slope
        normals = baked.copy()
        normals[:, :2] += detail
        lengths = np.linalg.norm(normals, axis=1)
        normalized = normals / np.maximum(lengths[:, None], .001)
        blended = baked + (valid * weight[active])[:, None] * (normalized - baked)
        new_normal[active] = rounded((blended + 1) * 127.5)

        half_weight = weight.reshape(1024, 2, 1024, 2).min(axis=(1, 3))
        fine_rough = tile(roughness, size).reshape(1024, 2, 1024, 2).mean(axis=(1, 3))
        # Full coverage of each 2x2 footprint keeps packed seams and skin intact.
        new_surface[..., 1] = rounded(new_surface[..., 1] +
                                     half_weight * np.clip(fine_rough * .4 + 1, -4, 5))
        surface_coverage |= half_weight > 0
        print(f"{person} {label}: {np.count_nonzero(active):,} editable texels")

    return (new_colour, new_normal, new_surface), (coverage, coverage, surface_coverage)


def contact_sheet(person, before, after):
    cases = CROPS[person]
    sheet = Image.new("RGB", (840, 50 + 204 * len(cases)), "#171b20")
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 8), f"{person} wardrobe | 1:1 atlas crops", fill="white")
    headings = ("Colour before", "Colour after", "Raking light before", "Raking light after")
    for column, heading in enumerate(headings):
        draw.text((12 + 207 * column, 28), heading, fill="white")
    for row, (label, bounds) in enumerate(cases):
        y = 48 + row * 204
        draw.text((12, y), label, fill="white")
        left, top, right, bottom = [round(v * 2048 / 400) for v in bounds]
        for column, maps in enumerate((before, after)):
            colour, normal, _ = maps
            base = colour[top:bottom, left:right, :3]
            slopes = normal[top:bottom, left:right].astype(np.float32) / 127.5 - 1
            light = np.clip(.71 * slopes[..., 0] + .64 * slopes[..., 1] +
                            .29 * slopes[..., 2], 0, 1)
            shaded = rounded(base * (.62 + 1.30 * light[..., None]))
            sheet.paste(Image.fromarray(base), (12 + 207 * column, y + 20))
            sheet.paste(Image.fromarray(shaded), (426 + 207 * column, y + 20))
    sheet.save(QA / f"{person}-before-after.png")


def main():
    QA.mkdir(parents=True, exist_ok=True)
    inputs = {}
    baseline_bytes = {}
    for person, hashes in BASELINE.items():
        names = [f"{person}-solid-{kind}.webp" for kind in KINDS]
        data = [(PEOPLE / name).read_bytes() for name in names]
        for name, source, expected in zip(names, data, hashes):
            if digest(source) != expected:
                raise ValueError(f"{name} differs from the reviewed atlas baseline")
            baseline_bytes[name] = source
        inputs[person] = tuple(map(read_image, data))

    sources = {}
    fabrics = {}
    for panels in PANELS.values():
        for _, fabric, period, _, _ in panels:
            if (fabric, period) not in fabrics:
                fabrics[fabric, period] = fetch_fabric(fabric, period, sources)
    report = {
        "edits": {
            "colour": "Zero-centered photographic fabric grain and restrained stitches along existing hems. Original dye, pattern and alpha retained.",
            "normal": "High-pass source tangent detail plus a small boost to baked folds and seams. Edited normals renormalized.",
            "surface": "Small woven roughness modulation in green only. Red AO and blue metal/skin channel retained.",
        },
        "inherited_credits": "Use existing character and garment credits from docs/assets.json for the same atlas filenames.",
        "fabric_sources": sources,
        "panel_materials": {p: {label: fabric for label, fabric, *_ in panels}
                            for p, panels in PANELS.items()},
        "outputs": {},
    }
    for person, before in inputs.items():
        after, masks = improve(before, person, fabrics)
        for kind, original, proposal, mask in zip(KINDS, before, after, masks):
            path = QA / f"{person}-solid-{kind}.webp"
            image = Image.fromarray(proposal)
            image.save(path, lossless=True, method=5, exact=True)
            encoded = path.read_bytes()
            decoded = read_image(encoded)
            assert np.array_equal(decoded, proposal), path.name
            assert np.array_equal(decoded[~mask], original[~mask]), path.name
            if kind == "colour":
                assert np.array_equal(decoded[..., 3], original[..., 3]), path.name
            if kind == "surface":
                assert np.array_equal(decoded[..., [0, 2]], original[..., [0, 2]]), path.name
            delta = np.abs(decoded.astype(np.int16) - original)
            changed = int(np.count_nonzero(delta.any(axis=2)))
            assert changed > 0, path.name
            report["outputs"][path.name] = {
                "base_sha256": digest(baseline_bytes[path.name]),
                "proposal_sha256": digest(encoded),
                "changed_texels": changed,
                "maximum_channel_delta": int(delta.max()),
                "base_bytes": len(baseline_bytes[path.name]),
                "proposal_bytes": len(encoded),
            }
            print(f"{path.name}: {changed:,} changed texels; max delta {delta.max()}; {len(encoded):,} bytes")
        contact_sheet(person, before, after)

    for name, data in baseline_bytes.items():
        assert (PEOPLE / name).read_bytes() == data, name
    (QA / "provenance.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Verified exact decoded pixels outside garment masks, alpha, packed AO/metal/skin, and source files.")


if __name__ == "__main__":
    main()

