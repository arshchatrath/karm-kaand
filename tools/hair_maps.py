"""Prepare CPU-only hair and brow atlas candidates from the existing UV bakes."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa/hair-maps"
PUBLIC = ROOT / "public/people"
KINDS = ("colour", "normal", "surface")
SYSTEM_ASSETS = "https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html"
LUMA = np.array([.2126, .7152, .0722], dtype=np.float32)

# Triangle spans in exported strands order. The other triangles in each atlas
# are protected, including the eyelashes and Ira's father's facial hair.
CAST = {
    "student-strap": {
        "source": ROOT / "qa/street-faces",
        "model": ROOT / "qa/portraits/student-strap.babylon",
        "hair": ((0, 2200),), "brow": ((2200, 2392),), "total": 2760,
        "layout": "25e8d486eb9289a3ae64976f079c9a4dfe7b03b506601847e842f4687ead9cf4",
        "hair_tone": .88, "system": ("hair/short01/short01_diffuse.png", "eyebrows/eyebrow002/eyebrow002.png"),
        "quality": (90, 90, 85), "hair_roughness": 218,
        "crops": ((1478, 84, 1632, 266), (8, 1971, 171, 2007)),
    },
    "ira-strands": {
        "source": PUBLIC, "model": PUBLIC / "ira.babylon",
        "hair": ((0, 5352), (5912, 6664)), "brow": ((5352, 5544),), "total": 6664,
        "layout": "d9ad243bbb38af496f39df5a13be9093199dcd3473f46deddf55a00dbaa6abde",
        "hair_tone": .91, "system": ("hair/ponytail01/ponytail01_diffuse.png", "eyebrows/eyebrow002/eyebrow002.png"),
        "quality": (85, 76, 72), "hair_roughness": 211,
        "crops": ((554, 1158, 971, 1528), (755, 308, 1472, 460)),
    },
    "ira-father-strands": {
        "source": PUBLIC, "model": PUBLIC / "ira-father.babylon",
        "hair": ((560, 7376),), "brow": ((0, 192),), "total": 8295,
        "layout": "0cccdc992db7c23a92f329ffea8603575a0ac992a363457d9ff90d43102ae0cb",
        "hair_tone": .97, "system": ("eyebrows/eyebrow006/eyebrow006.png",),
        "quality": (90, 74, 68), "hair_roughness": 207,
        "crops": ((4, 30, 274, 198), (319, 1768, 1538, 2045)),
    },
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def atlas_triangles(path, expected, layout):
    mesh = next(mesh for mesh in json.loads(path.read_text(encoding="utf-8"))["meshes"]
                if mesh["name"] == "strands")
    packed = len(mesh["indices"]) == 2
    payload = path.with_suffix(".bin").read_bytes() if packed else None

    def channel(key, dtype, width):
        values = mesh[key]
        if packed:
            offset, count = values
            values = np.frombuffer(payload, dtype=dtype, count=count, offset=offset)
        return np.asarray(values, dtype=dtype).reshape(-1, width)

    faces = channel("indices", "<u4", 3)
    if len(faces) != expected:
        raise ValueError(f"{path.name} has a different strands layout")
    face_uvs = channel("uvs", "<f4", 2)[faces]
    if sha256(face_uvs.tobytes()).hexdigest() != layout:
        raise ValueError(f"{path.name} UVs changed. Recheck the source atlas and triangle spans.")
    return face_uvs * (1, -1) + (0, 1)


def coverage(config, triangles, size):
    # Use a two-bit subpixel grid and exclude texels shared with protected
    # triangles, including after a downsample to the surface-map resolution.
    height, width = size
    points = np.rint((triangles * (width, height) - .5) * 4).astype(np.int32)
    labels = np.zeros(len(points), np.uint8)
    for label, region in enumerate(("hair", "brow"), 1):
        for start, end in config[region]:
            labels[start:end] = label

    def raster(label):
        mask = np.zeros(size, np.uint8)
        for triangle in points[labels == label]:
            cv2.fillConvexPoly(mask, triangle, 1, shift=2)
        return mask.astype(bool)

    protected, hair, brow = [raster(label) for label in range(3)]
    return hair & ~protected & ~brow, brow & ~protected & ~hair


def smooth(image, sigma):
    return cv2.GaussianBlur(image, (0, 0), sigma)


def fibres(colour, region, brow):
    # Use the registered diffuse again as relief. Normalized convolution keeps
    # gaps in the cards from turning into dark halos or deep grooves.
    alpha = colour[..., 3].astype(np.float32) / 255
    luminance = colour[..., :3] @ LUMA
    weight = alpha * region
    slow = smooth(luminance * weight, 3.2) / np.maximum(smooth(weight, 3.2), .001)
    fine_tone = np.clip((luminance - slow) / np.maximum(slow, 20), -.32, .32)
    silhouette_detail = np.clip(alpha - smooth(alpha, 1.5), -.35, .35)
    height = (fine_tone + silhouette_detail * (.45 if brow else .19)) * weight
    return fine_tone, smooth(height, .68), alpha


def encode(values):
    return np.rint(np.clip(values, 0, 255)).astype(np.uint8)


def refine(config, original, masks):
    output = {kind: pixels.copy() for kind, pixels in original.items()}
    colour, normal, surface = [original[kind] for kind in KINDS]
    for index, region in enumerate(masks["colour"]):
        brow = index == 1
        contrast, relief, alpha = fibres(colour, region, brow)
        visible = region & (alpha > 0)
        tone = 1 + alpha[visible] * ((.98 if brow else config["hair_tone"]) - 1)
        tone += contrast[visible] * alpha[visible] * (.34 if brow else .68)
        output["colour"][visible, :3] = encode(colour[visible, :3] * tone[:, None])

        # Retain the existing tangent-space normal and add shallow, band-
        # limited slopes. The image Y derivative has the opposite UV sign.
        dx = cv2.Sobel(relief, cv2.CV_32F, 1, 0, ksize=3, scale=.125)
        dy = cv2.Sobel(relief, cv2.CV_32F, 0, 1, ksize=3, scale=.125)
        normal_region = masks["normal"][index] & visible
        vectors = normal[normal_region, :3].astype(np.float32) / 127.5 - 1
        gain = .75 if brow else 1.28
        vectors[:, 0] -= np.clip(dx[normal_region] * gain, -.13, .13)
        vectors[:, 1] += np.clip(dy[normal_region] * gain, -.13, .13)
        lengths = np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), .001)
        output["normal"][normal_region, :3] = encode((vectors / lengths + 1) * 127.5)

        size = surface.shape[1::-1]
        covered = cv2.resize((alpha * region).astype(np.float32), size, interpolation=cv2.INTER_AREA)
        grain = cv2.resize(contrast * alpha * region, size, interpolation=cv2.INTER_AREA)
        surface_region = masks["surface"][index] & (covered > .015)
        rough = surface[..., 1].astype(np.float32)
        target = (196 if brow else config["hair_roughness"]) - (15 if brow else 29) * grain
        change = np.maximum(target - rough, 0) * np.clip(covered * (2.4 if brow else 3.0), 0, 1)
        output["surface"][surface_region, 1] = encode((rough + change)[surface_region])
    return output


def verify_edits(original, staged, masks, kind):
    if staged.shape != original.shape:
        raise ValueError("Staged map dimensions or channels changed")
    difference = original != staged
    count = int(np.count_nonzero(difference.any(axis=-1)))
    if not count or difference[~(masks[0] | masks[1])].any():
        raise ValueError("Expected changed texels only inside hair and brow UVs")
    if original.shape[-1] == 4 and difference[..., 3].any():
        raise ValueError("Source alpha changed")
    if kind == "surface" and difference[..., (0, 2)].any():
        raise ValueError("AO or skin mask changed")
    return count


def preview_tile(maps, crop, mode, dimensions, mask):
    if mode == "Roughness":
        rough = Image.fromarray(maps["surface"][..., 1])
        rough = rough.resize(maps["colour"].shape[1::-1], Image.Resampling.BILINEAR)
        tile = Image.merge("RGBA", (rough, rough, rough, Image.fromarray(maps["colour"][..., 3])))
    elif mode == "Normal":
        # Magnify XY to make the small normal slopes visible on the sheet.
        normal = maps["normal"].astype(np.float32)
        normal[..., :2] = (normal[..., :2] - 128) * 3 + 128
        tile = Image.fromarray(encode(normal)).convert("RGBA")
    else:
        tile = Image.fromarray(maps["colour"])
    opacity = np.where(mask, maps["colour"][..., 3], 0)
    tile.putalpha(Image.fromarray(opacity))
    tile = tile.crop(crop)
    tile.thumbnail(dimensions, Image.Resampling.LANCZOS)
    return tile


def write_preview(panels, path):
    sheet = Image.new("RGB", (1326, 986), "#20252b")
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 17), "Hair and brow texture review  /  existing UVs", fill="white", font_size=23)
    for row, (name, config, original, staged, masks) in enumerate(panels):
        top = 57 + 306 * row
        draw.text((20, top), name, fill="white", font_size=18)
        for column, (label, region, mode) in enumerate((
                ("Scalp colour", 0, "Colour"), ("Brow colour", 1, "Colour"),
                ("Scalp roughness", 0, "Roughness"), ("Scalp normal (3× XY)", 0, "Normal"))):
            x = 20 + column * 326
            draw.text((x, top + 26), label, fill="#c2cbd4", font_size=14)
            for index, maps in enumerate((original, staged)):
                left = x + index * 155
                draw.text((left, top + 48), ("Before", "After")[index], fill="white", font_size=13)
                background = "#424a54"
                draw.rectangle((left, top + 70, left + 149, top + 258), fill=background)
                tile = preview_tile(maps, config["crops"][region], mode, (148, 185), masks[region])
                sheet.paste(tile, (left + (150 - tile.width) // 2, top + 70 + (189 - tile.height) // 2), tile)
    sheet.save(path, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, default=Path("C:/dev/karm-assets"))
    parser.add_argument("--lossless", action="store_true", help="Keep exact RGB at a larger file size")
    options = parser.parse_args()
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    OUT.mkdir(parents=True, exist_ok=True)
    entries, panels = [], []
    for name, config in CAST.items():
        inputs = {kind: config["source"] / f"{name}-{kind}.webp" for kind in KINDS}
        original = {}
        for kind, path in inputs.items():
            with Image.open(path) as image:
                original[kind] = np.array(image)
        triangles = atlas_triangles(config["model"], config["total"], config["layout"])
        masks_by_size = {size: coverage(config, triangles, size)
                         for size in {image.shape[:2] for image in original.values()}}
        masks = {kind: masks_by_size[image.shape[:2]] for kind, image in original.items()}
        staged = refine(config, original, masks)
        for (kind, pixels), quality in zip(staged.items(), config["quality"], strict=True):
            source = inputs[kind]
            path = OUT / source.name
            changed = verify_edits(original[kind], pixels, masks[kind], kind)
            Image.fromarray(pixels).save(path, lossless=options.lossless, exact=True, method=6,
                                         quality=100 if options.lossless else quality, alpha_quality=100)
            with Image.open(path) as image:
                decoded = np.array(image)
            if decoded.shape != pixels.shape or (options.lossless and not np.array_equal(decoded, pixels)):
                raise ValueError(f"{path.name} did not round-trip in the expected format")
            if decoded.shape[-1] == 4 and not np.array_equal(decoded[..., 3], pixels[..., 3]):
                raise ValueError(f"{path.name} did not preserve exact source alpha")
            outside = ~(masks[kind][0] | masks[kind][1])
            drift = np.abs(decoded[outside, :3].astype(np.int16) - pixels[outside, :3])
            mean_drift = round(float(drift.mean()), 3)
            p99_drift = int(np.percentile(drift, 99))
            edits = {
                "colour": "Toned scalp highlights and lifted contrast in registered hair and brow fibres.",
                "normal": "Added shallow tangent-space slopes derived from the registered fibres.",
                "surface": "Raised and varied green-channel roughness on scalp and brow texels.",
            }
            entries.append({
                "path": path.relative_to(ROOT).as_posix(), "sha256": digest(path),
                "source": source.relative_to(ROOT).as_posix(), "sourceSha256": digest(source),
                "sourceBytes": source.stat().st_size, "bytes": path.stat().st_size,
                "width": pixels.shape[1], "height": pixels.shape[0],
                "editedTexelsBeforeEncoding": changed,
                "protectedRgbMeanAbsoluteError": mean_drift,
                "protectedRgb99thPercentileAbsoluteError": p99_drift,
                "modifications": edits[kind], "author": "Project Margin",
                "license": "CC-BY-4.0 (inherited atlas credit in docs/assets.json)",
            })
            print(f"{path.name}: {changed:,} edited texels, "
                  f"{source.stat().st_size:,} -> {path.stat().st_size:,} bytes, outside RGB MAE {mean_drift}")
            staged[kind] = decoded
        assets = []
        for local in config["system"]:
            asset = options.library / "people/system" / local
            assets.append({"path": f"people/system/{local}", "sha256": digest(asset),
                           "source": SYSTEM_ASSETS, "author": "MakeHuman Community",
                           "license": "CC0-1.0", "use": "Reused as registered detail in the input bake"})
        for entry in entries[-len(KINDS):]:
            entry["underlyingHairAndBrowSources"] = assets
            entry["inheritedCredits"] = ("docs/assets.json and qa/street-faces/credits.json"
                                         if name == "student-strap" else "docs/assets.json")
            entry["uvModel"] = config["model"].relative_to(ROOT).as_posix()
            if name == "ira-father-strands":
                entry["projectHairSource"] = "Project Margin groom atlas generated by tools/people_father.py"
        panels.append((name, config, original, staged, masks["colour"]))

    preview = OUT / "preview.png"
    write_preview(panels, preview)
    credits = {
        "assets": entries,
        "preview": {"path": preview.relative_to(ROOT).as_posix(), "sha256": digest(preview)},
        "sourcing": "Checked the local MakeHuman system and Hair 02 packs and searched Sketchfab and Fab. "
                    "Used the licensed texture detail already registered in the input bakes.",
        "review": "CPU texture sheet with atlas crops. Source UVs and exact decoded alpha preserved. "
                  "Lossy RGB compression may shift protected texels by the amounts recorded above."
                  if not options.lossless else "CPU texture sheet with atlas crops and exact protected pixels.",
    }
    (OUT / "credits.json").write_text(json.dumps(credits, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
