"""Build and check CPU-only portrait map candidates under qa/portrait-maps."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public" / "people"
OUTPUT = ROOT / "qa" / "portrait-maps"
STUDY = ROOT / "qa" / "skin-study"
PACK = "https://static.makehumancommunity.org/assets/assetpacks/"
NORMAL = ("skins02/skins/mindfront_skin_male_african_middleage/"
          "skin_male_african_middleage_NRM.png")
LUMA = np.float32([.2126, .7152, .0722])
FACE_NAMES = ("ira", "ira-father")
RADIUS = 315

# Existing atlas registration measured in qa/skin-study. Feature coordinates
# below are in its upright portrait frame with a 240-pixel half-width crop.
REGISTRATION = {
    "ira": dict(centre=(1000, 934), turn=-27,
                affine=((.596630, -1.345965, 1347.709), (1.346023, .596649, -2097.232)),
                eyes=((140.6, 361.0), (362.8, 150.2)),
                lids=((120, 127), (342, 139)), lips=(224, 345),
                brows=(((40, 103), (104, 79), (144, 82), (192, 103), (205, 111)),
                       ((265, 116), (290, 104), (333, 91), (361, 95), (431, 126)))),
    "ira-father": dict(centre=(1044, 1147), turn=153,
                       affine=((-.619442, 1.397454, 648.440), (-1.397454, -.619442, 4307.026)),
                       eyes=((140.8, 361.5), (362.7, 149.8)),
                       lids=((157, 125), (381, 138)), lips=(262, 352),
                       brows=(((87, 112), (125, 88), (154, 76), (190, 79), (217, 97)),
                              ((315, 110), (341, 89), (385, 85), (416, 94), (462, 121)))),
}


def digest(data):
    return sha256(data).hexdigest()


def checked(condition, description):
    if not condition:
        raise ValueError(description)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def ellipse(x, y, centre, radii):
    return np.exp(-2 * (((x - centre[0]) / radii[0]) ** 2 + ((y - centre[1]) / radii[1]) ** 2))


def blur(pixels, sigma):
    return cv2.GaussianBlur(pixels, (0, 0), sigma)


def sample_source(pixels, config, origin, dimensions):
    transform = np.float32(config["affine"])
    transform[:, 2] -= origin
    return cv2.warpAffine(pixels, transform, dimensions, flags=cv2.INTER_LINEAR)


def open_image(data):
    with Image.open(BytesIO(data)) as image:
        image.load()
        return image


def face_context(colour, surface, config):
    cx, cy = config["centre"]
    box = cx - RADIUS, cy - RADIUS, cx + RADIUS, cy + RADIUS
    crop = np.asarray(colour.crop(box))
    sx, sy = surface.width / colour.width, surface.height / colour.height
    surface_box = box[0] * sx, box[1] * sy, box[2] * sx, box[3] * sy
    packed = surface.resize(crop.shape[1::-1], Image.Resampling.BILINEAR, box=surface_box)
    ao, _, scatter = np.asarray(packed, dtype=np.float32).transpose(2, 0, 1)
    py, px = np.indices(crop.shape[:2], dtype=np.float32) - RADIUS + .5
    theta = np.deg2rad(config["turn"])
    x = np.cos(theta) * px + np.sin(theta) * py + 239.5
    y = -np.sin(theta) * px + np.cos(theta) * py + 239.5
    margin = cv2.distanceTransform((crop[..., 3] == 255).astype(np.uint8), cv2.DIST_L2, 3)
    skin = smooth(7, 22, margin) * smooth(78, 108, scatter)
    skin *= 1 - smooth(.73, 1, np.hypot((x - 247) / 218, (y - 235) / 248))
    lids = sum(ellipse(x, y, centre, (65, 37)) for centre in config["lids"])
    eye_openings = sum(ellipse(x, y, centre, (51, 18)) for centre in config["lids"])
    nose = ellipse(x, y, (config["lips"][0] + 3, 251), (44, 31))
    lip_x, lip_y = config["lips"]
    mouth_line = lip_y + .06 * (x - lip_x)
    lips = ellipse(x, y, (lip_x, lip_y), (70, 43))
    opening = ellipse(x, y, (lip_x, lip_y), (59, 14)) * (1 - smooth(2, 7, abs(y - mouth_line)))
    brow = np.zeros_like(x)
    for path in config["brows"]:
        bx, by = np.float32(path).T
        dist = y - np.interp(x, bx, by).astype(np.float32)
        along = smooth(bx[0], bx[0] + 21, x) * (1 - smooth(bx[-1] - 22, bx[-1], x))
        brow += np.exp(-.5 * ((dist - 3) / 8) ** 2) * along
    clear_skin = skin * (1 - np.clip(1.5 * lids + 1.35 * lips + .8 * nose + brow, 0, 1))
    return box, crop, (x, y), (skin, clear_skin, lids, eye_openings, nose, lips, opening, brow), ao


def update_face(colour, context, donor, config, father):
    box, crop, (x, y), masks, ao = context
    skin, clear, lids, eyes, nose, lips, mouth, brow = masks
    rgb = crop[..., :3].astype(np.float32)
    luminance = rgb @ LUMA
    aligned = sample_source(donor, config, box[:2], (crop.shape[1], crop.shape[0]))
    fine = np.clip(blur(aligned, .75) - blur(aligned, 3.1), -6, 6)
    # Invert the existing bake's AO multiplier in the facial skin. Fade near
    # apertures and retain the packed AO channel for the runtime material.
    bake_ao = .45 + .55 * np.clip(ao / 255, .35, 1)
    recovery = skin * (1 - np.clip(.94 * eyes + .82 * nose + .76 * mouth, 0, 1))
    recovery *= .94 if father else .63
    rgb += (rgb + 14.025) * ((bake_ao ** (-1 / 2.4) - 1) * recovery)[..., None]
    rgb += (fine * clear * (.65 if father else .82))[..., None]

    shift = -17 if father else 0
    cheeks = (.9 * ellipse(x, y, (124 - shift, 211), (98, 64)) +
              .75 * ellipse(x, y, (341 - shift, 225), (103, 65)))
    bridge = ellipse(x, y, (239 - shift, 221), (48, 65))
    forehead = ellipse(x, y, (241 - shift, 52), (167, 66))
    rgb += (
        cheeks[..., None] * np.float32([5.0, -.7, -1.2]) +
        bridge[..., None] * np.float32([4.5, .1, -.8]) +
        forehead[..., None] * np.float32([-.5, -2.5, -1.8])
    ) * clear[..., None]

    # Keep the brow cards as the silhouette. Lift the hard, flat painted fill
    # underneath them while retaining the existing hairline and root colour.
    local_skin = cv2.morphologyEx(luminance, cv2.MORPH_CLOSE,
                                  cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    roots = np.clip(local_skin - luminance, 0, 35) * brow * skin
    rgb += (roots * (.32 if father else .48))[..., None]
    lip_colour = smooth(25, 64, crop[..., 0].astype(np.float32) - crop[..., 1])
    lip_mask = lips * lip_colour * skin * (1 - mouth) * (1 - eyes)
    rgb += (np.float32([2, -2.5, -.5]) + fine[..., None] * .52) * lip_mask[..., None]

    if father:
        beard = (ellipse(x, y, (260, 383), (112, 69)) +
                 .66 * ellipse(x, y, (177, 327), (49, 75)) +
                 .70 * ellipse(x, y, (351, 340), (52, 75)))
        philtrum = ellipse(x, y, (261, 302), (62, 25))
        follicles = np.clip(-(luminance - blur(luminance, 2.7)), 0, 5)
        stubble = (beard + .57 * philtrum) * clear
        rgb += (np.float32([-6., -4., -2.4]) - follicles[..., None] * .43) * stubble[..., None]

    pixels = crop.copy()
    pixels[..., :3] = np.rint(np.clip(rgb, 0, 255)).astype(np.uint8)
    image = colour.copy()
    image.paste(Image.fromarray(pixels), box)
    return image


def update_normal(normal, context, donor, config, father):
    box, crop, _, masks, _ = context
    clear = masks[1]
    aligned = sample_source(donor, config, box[:2], (crop.shape[1], crop.shape[0]))
    detail = blur(aligned, .58) - blur(aligned, 3.15)
    # Donor normals use Y up, while the affine is in image coordinates.
    # Rotate the donor tangent offsets into the packed atlas tangent frame.
    axes = np.float32(config["affine"])[:, :2]
    axes /= np.linalg.norm(axes[:, 0])
    axes[0, 1] *= -1
    axes[1, 0] *= -1
    delta = np.clip(detail @ axes.T, -10, 10) * (clear * (.38 if father else .78))[..., None]
    base = np.asarray(normal.crop(box), dtype=np.float32)
    out = base.copy()
    out[..., :2] += delta
    # Preserve the original normal's magnitude in the affected texels. Use
    # only a few code values of slope so pore detail stays below wrinkle scale.
    old_tangent = base[..., :2] - 127.5
    new_tangent = out[..., :2] - 127.5
    depth = (base[..., 2] - 127.5) ** 2
    depth += np.sum(old_tangent ** 2 - new_tangent ** 2, axis=-1)
    out[..., 2] = np.sqrt(np.maximum(depth, 0)) + 127.5
    pixels = np.rint(np.clip(out, 0, 255)).astype(np.uint8)
    image = normal.copy()
    image.paste(Image.fromarray(pixels), box)
    return image


def update_eyes(colour, donor, config, father):
    pixels = np.array(colour)
    original = pixels[..., :3].astype(np.float32)
    rgb = original.copy()
    y, x = np.indices(original.shape[:2], dtype=np.float32)
    donor_centres = ((299.3, 717.7), (721.9, 306.8))
    alpha = smooth(230, 255, pixels[..., 3].astype(np.float32))
    alpha *= smooth(5, 16, cv2.distanceTransform((alpha > .95).astype(np.uint8), cv2.DIST_L2, 3))
    for (cx, cy), (sx, sy) in zip(config["eyes"], donor_centres):
        dx, dy = (x - cx) / 65.5, (y - cy) / 65.5
        radius = np.hypot(dx, dy)
        iris = smooth(.34, .50, radius) * (1 - smooth(.79, .94, radius))
        aligned = cv2.remap(donor, sx + dx * 109, sy + dy * 109, cv2.INTER_LINEAR)
        detail = np.clip(aligned @ LUMA - blur(aligned @ LUMA, 1.65), -11, 11)
        tint = iris
        if father:
            tint = smooth(.29, .41, radius) * (1 - smooth(.86, .98, radius))
        rgb += detail[..., None] * (.62 if father else .57) * iris[..., None]
        rgb += np.float32([-5, 1.5, 1.8] if father else [1, .8, -.6]) * tint[..., None]
        sclera = smooth(.99, 1.27, radius) * (1 - smooth(1.77, 2.04, radius)) * alpha
        # Pigment transition from ivory around the iris to a muted pink at
        # the periphery. Existing blood vessels supply the small-scale detail.
        near = 1 - smooth(1.34, 1.83, radius)
        tone = near[..., None] * np.float32([4, 4, 4]) + (1 - near[..., None]) * np.float32([3, -1.5, -.6])
        rgb += sclera[..., None] * tone
    pixels[..., :3] = np.rint(np.clip(rgb, 0, 255)).astype(np.uint8)
    return Image.fromarray(pixels)


def encode(image, budget, minimum_quality):
    def at(quality):
        output = BytesIO()
        image.save(output, format="WEBP", quality=quality, method=4, exact=True)
        return output.getvalue()

    low, high = minimum_quality, 100
    result = None
    while low <= high:
        quality = (low + high) // 2
        data = at(quality)
        if len(data) <= budget:
            result = (data, quality)
            low = quality + 1
        else:
            high = quality - 1
    checked(result is not None, f"Could not fit the {budget:,}-byte budget at Q{minimum_quality}.")
    return result


def save_candidate(name, candidate, atlas, edit, sources, manifest):
    path = PUBLIC / name
    baseline = path.read_bytes()
    original = open_image(baseline)
    colour = name.endswith("-colour.webp")
    packed = name.endswith("-surface.webp")
    if candidate is None:
        data, quality = baseline, None
    else:
        data, quality = encode(candidate, len(baseline), 80 if colour else 70)
    decoded = open_image(data)
    checked(len(data) <= len(baseline), f"{name}: exceeds existing budget")
    checked((original.mode, original.size) == (decoded.mode, decoded.size),
            f"{name}: image mode or dimensions changed")
    if colour:
        checked(original.getchannel("A").tobytes() == decoded.getchannel("A").tobytes(),
                f"{name}: alpha changed")
    if packed:
        checked(data == baseline, f"{name}: packed surface bytes changed")
    metrics = dict(byteIdentical=data == baseline)
    if colour:
        metrics["exactAlpha"] = True
    if candidate is not None:
        if atlas is None:
            atlas = (0, 0, original.width, original.height)
        original_roi = np.asarray(original.crop(atlas), dtype=np.int16)[..., :3]
        decoded_roi = np.asarray(decoded.crop(atlas), dtype=np.int16)[..., :3]
        target_roi = np.asarray(candidate.crop(atlas), dtype=np.int16)[..., :3]
        mask = np.any(target_roi != original_roi, axis=-1)
        checked(np.any(mask), f"{name}: no painted pixels")
        difference = abs(decoded_roi - original_roi)
        encoding_error = abs(decoded_roi - target_roi)
        metrics.update(
            authoredTexels=int(mask.sum()),
            meanEditedRgbDelta=round(float(difference[mask].mean()), 3),
            meanEditedEncodeError=round(float(encoding_error[mask].mean()), 3),
            p95EditedRgbDelta=float(np.percentile(difference[mask], 95)),
        )
        if colour:
            alpha = np.asarray(original.getchannel("A").crop(atlas))
            untouched = (alpha == 255) & ~mask
            metrics["meanUneditedRgbDeltaInCrop"] = round(float(difference[untouched].mean()), 3)
        if name.endswith("-normal.webp"):
            a = original_roi[mask].astype(np.float32) / 127.5 - 1
            b = decoded_roi[mask].astype(np.float32) / 127.5 - 1
            cosine = np.sum(a * b, axis=1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1))
            metrics["p95EditedAngleDegrees"] = round(float(np.percentile(
                np.degrees(np.arccos(np.clip(cosine, -1, 1))), 95)), 3)
    record = {
        "path": path.relative_to(ROOT).as_posix(),
        "candidatePath": (OUTPUT / name).relative_to(ROOT).as_posix(),
        "shippedBytes": len(data),
        "sha256": digest(data),
        "originalBytes": len(baseline),
        "baselineSha256": digest(baseline),
        "underlyingSources": sources,
        "modifications": edit,
        "portraitBuildScript": "tools/portrait_maps.py",
        "dimensions": list(decoded.size),
        "webpQuality": quality,
        "checks": metrics,
    }
    manifest.append(record)
    (OUTPUT / name).write_bytes(data)
    print(f"{name}: {len(baseline):,} -> {len(data):,} bytes, {metrics}", flush=True)
    return original, decoded


def preview_crop(image, tag, config):
    if tag.startswith("face"):
        cx, cy = config["centre"]
        snap = image.crop((cx - 240, cy - 240, cx + 240, cy + 240)).convert("RGB")
        snap = snap.rotate(config["turn"], Image.Resampling.BICUBIC)
        return snap.crop((58, 52, 432, 426))
    cx, cy = map(round, config["eyes"][1])
    snap = image.crop((cx - 90, cy - 90, cx + 90, cy + 90)).convert("RGB")
    return snap.resize((310, 310), Image.Resampling.LANCZOS)


def crop_sheet(previews, kind, filename):
    is_face = kind.startswith("face")
    tile = 374 if is_face else 310
    image = Image.new("RGB", (2 * tile + 52, 2 * tile + 92), "#201e1c")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=15)
    for row, name in enumerate(FACE_NAMES):
        y = 32 + row * (tile + 38)
        for col, label in enumerate(("Live WebP", "Candidate WebP")):
            x = 18 + col * (tile + 16)
            draw.text((x, y - 22), f"{name} / {label}", font=font, fill="#f2eae2")
            image.paste(previews[(name, kind)][col], (x, y))
    image.save(OUTPUT / filename, quality=94, subsampling=0, optimize=True)


def generate(assets):
    study = json.loads((STUDY / "credits.json").read_text(encoding="utf-8"))
    eye, ira_skin, father_skin = study["sources"][:3]
    normal = dict(path=NORMAL, title="Skin Male African Middleage (normal)", author="Mindfront",
                  license="CC0-1.0", url=PACK + "skins02.html")
    normal_bytes = (assets / NORMAL).read_bytes()
    normal["sha256"] = digest(normal_bytes)
    normal_pixels = np.asarray(open_image(normal_bytes))[..., :2].astype(np.float32)
    archive, member = eye["path"].split("!", 1)
    with ZipFile(assets / archive) as pack:
        eye_bytes = pack.read(member)
    checked(digest(eye_bytes) == eye["sha256"], "Brown Eye 02 input hash changed.")
    eye_pixels = np.asarray(open_image(eye_bytes), dtype=np.float32)[..., :3].copy()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    previews = {}
    records = []
    for name, skin_source in zip(FACE_NAMES, (ira_skin, father_skin)):
        config = REGISTRATION[name]
        father = name == "ira-father"
        surface_path = PUBLIC / f"{name}-face-surface.webp"
        surface = open_image(surface_path.read_bytes())
        colour = open_image((PUBLIC / f"{name}-face-colour.webp").read_bytes())
        face_normal = open_image((PUBLIC / f"{name}-face-normal.webp").read_bytes())
        eyes = open_image((PUBLIC / f"{name}-eyes-colour.webp").read_bytes())
        skin_bytes = (assets / skin_source["path"]).read_bytes()
        checked(digest(skin_bytes) == skin_source["sha256"], f"{name}: skin donor input hash changed")
        donor_luma = np.asarray(open_image(skin_bytes).convert("L"), dtype=np.float32)
        context = face_context(colour, surface, config)
        skin_map = dict(path=surface_path.relative_to(ROOT).as_posix(),
                        sha256=digest(surface_path.read_bytes()), role="Packed skin and AO masks")
        colour_edit = ("Feathered donor detail and skin pigment, facial correction of baked AO tint, "
                       "brow root and lip refinement." + (" Restrained jaw and philtrum stubble." if father else ""))
        for tag, image, sources, edit in (
            ("face-colour", update_face(colour, context, donor_luma, config, father), [skin_source, skin_map], colour_edit),
            ("face-normal", update_normal(face_normal, context, normal_pixels, config, father), [normal, skin_map],
             "Band-limited, tangent-rotated skin micro-normal within the exposed facial skin."),
            ("eyes-colour", update_eyes(eyes, eye_pixels, config, father), [eye],
             "Co-registered brown iris fibres and muted scleral pigmentation. Pupil, limbus and UVs retained."),
            ("eyes-normal", None, [], "Byte-identical corneal normal."),
            ("eyes-surface", None, [], "Byte-identical packed eye surface."),
            ("face-surface", None, [], "Byte-identical packed facial AO, roughness and scattering mask."),
        ):
            atlas = context[0] if tag.startswith("face") else None
            pair = save_candidate(f"{name}-{tag}.webp", image, atlas, edit, sources, records)
            if image is not None:
                previews[(name, tag)] = tuple(preview_crop(frame, tag, config) for frame in pair)

    crop_sheet(previews, "face-colour", "faces-before-after.jpg")
    crop_sheet(previews, "eyes-colour", "eyes-before-after.jpg")
    crop_sheet(previews, "face-normal", "normals-before-after.jpg")
    totals = {field: sum(entry[field] for entry in records) for field in ("originalBytes", "shippedBytes")}
    (OUTPUT / "credits.json").write_text(json.dumps({
        "baselineCredits": "docs/assets.json",
        "underlyingSources": [ira_skin, father_skin, eye, normal],
        "candidates": records,
        "totals": totals,
        "sourceReview": [
            "Inspected the live maps, qa/skin-study, saved MakeHuman system/skin/eye packs and Desktop/resources.",
            "Searched Poly Haven and ambientCG for aligned skin or eye maps with no suitable result.",
            "Sketchfab Human Materials 1 (CC0) is tileable with no anatomical registration. "
            "The Fab eye candidate in qa/skin-study was marked NoAI. Local donors fit the existing UVs.",
        ],
        "surfaceDecision": ("All packed masks are byte-identical. Lossless encoding of even the untouched "
                            "packed maps exceeded their current budgets, so roughness was preserved."),
        "review": "CPU atlas crops and decoded file checks. No mesh, Blender or runtime rendering performed.",
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Total: {totals['originalBytes']:,} -> {totals['shippedBytes']:,} bytes", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=Path("C:/dev/karm-assets/people"))
    cv2.setNumThreads(1)
    generate(parser.parse_args().assets)
