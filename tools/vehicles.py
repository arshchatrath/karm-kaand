"""Build the vehicle library through the shared Blender lock.

Run python tools/vehicles.py <id> [--round 1|2|3].
The assets live in KARM_ASSETS/vehicles and the moving auto ships in public/traffic.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from place import ROOT, SRC, blender, file_lock

QA = ROOT / "qa" / "vehicles"
LIBRARY = SRC / "vehicles"
SKILL_QA = Path(os.environ.get("USERPROFILE", "")) / ".claude/skills/blender-asset-qa/scripts"
AUTO_BASE = ROOT / "public/traffic/station-auto.babylon"
AUTO_IMAGE = AUTO_BASE.with_suffix(".webp")
AUTO_VARIANTS = {
    "traffic": (318, .66, (.83, .92, .89), ("near", "far")),
    "parked": (92, 1, (.92, .91, .80), ("near",)),
    "station": (111, .82, (.82, .91, 1.02), ("far",)),
    "coaching": (91, .72, (.79, .98, .94), ("near",)),
    "coaching-outer": (141, 1.16, (.88, .83, .72), ("far",)),
    "wreck": (134, 2.6, (.87, .76, .63), ("far",)),
}
MOTORCYCLE_VARIANTS = {
    "kerb": (84, (.87, .94, .89), "far"),
    "side-street": (151, (.71, 1.03, 1.16), "near"),
    "coaching": (264, (.67, .94, 1.12), "near"),
    "coaching-outer": (308, (.95, .81, .73), "far"),
}
TRAIN_VARIANTS = {"platform": "near", "outer": "far"}
TILES = {
    "rubber": ((39, 37, 33), .83, .00),
    "steel": ((148, 142, 128), .39, .74),
    "enamel": ((28, 102, 76), .47, .19),
    "canvas": ((179, 137, 47), .79, .00),
    "seam": ((126, 94, 35), .87, .00),
    "glass": ((87, 118, 124), .13, .05),
    "reflector": ((173, 170, 148), .25, .81),
    "red glass": ((141, 36, 24), .27, .10),
    "amber glass": ((183, 91, 22), .24, .11),
    "vinyl": ((52, 38, 31), .57, .00),
    "dash": ((44, 45, 40), .65, .04),
    "worn alloy": ((113, 105, 92), .5, .58),
    "tread": ((46, 43, 37), .93, .00),
    "wood": ((123, 89, 61), .81, .00),
    "blue canvas": ((46, 81, 87), .88, .00),
    "decal": ((26, 86, 65), .54, .12),
    "plate": ((212, 171, 76), .64, .08),
    "meter": ((35, 40, 38), .57, .00),
    "mirror": ((145, 155, 152), .17, .61),
    "dust": ((110, 91, 70), .88, .00),
    "rope": ((143, 122, 87), .91, .00),
    "headlamp": ((184, 183, 168), .32, .08),
    "bike headlamp": ((113, 117, 116), .32, .12),
    "coach glass": ((38, 53, 52), .23, .16),
    "coach trim": ((133, 135, 124), .52, .64),
    "coach frame": ((65, 64, 55), .75, .32),
    "coach blue": ((47, 70, 89), .50, .25),
    "coach cream": ((158, 142, 109), .52, .14),
    "coach number": ((44, 66, 83), .55, .21),
    "coach roof": ((99, 100, 93), .83, .16),
}


def tile_uv(name, u, v):
    index = list(TILES).index(name)
    # Atlas uses the left 1024px for the source and 128px cells on the right.
    return ((1024 + index % 8 * 128 + 5 + 118 * u) / 2048,
            1 - (index // 8 * 128 + 5 + 118 * (1 - v)) / 1024)


def normal_image(height, gain):
    dy, dx = np.gradient(height.astype(np.float32))
    normal = np.stack((-dx * gain, dy * gain, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return np.clip(normal * 127.5 + 127.5, 0, 255).astype(np.uint8)


def font(name, size):
    from PIL import ImageFont

    windows = Path(os.environ.get("WINDIR", r"C:\Windows"))
    project_font = ROOT / "public" / "fonts" / name
    return ImageFont.truetype(str(project_font if project_font.is_file() else windows / "Fonts" / name), size)


def paint_tile(name, colour, variant):
    from PIL import Image, ImageDraw

    image = Image.fromarray(colour)
    draw = ImageDraw.Draw(image)
    if name == "plate":
        draw.rounded_rectangle((6, 17, 122, 111), 6, outline=(67, 55, 33), width=3)
        text = {"traffic": "CD 27  4821", "parked": "CD 27  1836",
                "station": "CD 27  9014", "wreck": "CD 27  7025",
                "coaching": "CD 27  3176", "coaching-outer": "CD 27  1353",
                "bike-kerb": "CD 29  4867", "bike-side-street": "CD 29  4132",
                "bike-coaching": "CD 29  7216", "bike-coaching-outer": "CD 29  7753"}.get(variant, "CD 27  3517")
        draw.text((64, 64), text, font=font("bahnschrift.ttf", 17), fill=(44, 35, 24), anchor="mm")
    elif name == "decal":
        gold, red = (229, 181, 91), (172, 81, 51)
        greeting = "फिर मिलेंगे" if variant in {"station", "coaching", "wreck"} else "सफ़र जारी है"
        draw.line((14, 22, 114, 22), fill=gold, width=2)
        draw.text((64, 49), greeting, font=font("Hind-SemiBold.ttf", 22), fill=gold, anchor="mm", language="hi")
        for x, y in ((26, 84), (49, 92), (79, 92), (102, 84)):
            for k in range(5):
                angle = math.tau * k / 5
                a, b = x + math.cos(angle) * 6, y + math.sin(angle) * 6
                draw.ellipse((a - 4, b - 4, a + 4, b + 4), fill=red)
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=gold)
    elif name == "coach number":
        number = "15108" if variant == "train-platform" else "15116"
        gold = (226, 197, 138)
        draw.rounded_rectangle((7, 24, 121, 104), 3, outline=(115, 121, 114), width=2)
        draw.text((64, 49), "CD  ?  S2" if variant == "train-platform" else "CD  ?  S3",
                  font=font("bahnschrift.ttf", 20), fill=gold, anchor="mm")
        draw.text((64, 81), number, font=font("bahnschrift.ttf", 24), fill=gold, anchor="mm")
    elif name == "meter":
        draw.rounded_rectangle((11, 20, 117, 106), 10, fill=(28, 37, 34), outline=(112, 105, 82), width=3)
        draw.text((64, 65), "00.00", font=font("consola.ttf", 31), fill=(186, 93, 61), anchor="mm")
    return np.asarray(image)


def make_atlas(folder, variant, revision):
    from PIL import Image, ImageDraw

    seed, weather, tint, _ = AUTO_VARIANTS[variant]
    rng = np.random.default_rng(seed)
    size = 1024
    with Image.open(AUTO_IMAGE) as original:
        source = np.array(original.convert("RGB").resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32)
    body = json.loads(AUTO_BASE.read_text(encoding="utf-8"))["meshes"][0]
    uv = np.array(body["uvs"]).reshape(-1, 2) * [size - 1, 1 - size] + [0, size - 1]
    position = np.array(body["positions"]).reshape(-1, 3)
    atlas_height = Image.new("L", (size, size), 128)
    draw = ImageDraw.Draw(atlas_height)
    screen_image = Image.new("1", (size, size))
    screen_draw = ImageDraw.Draw(screen_image)
    for tri in np.array(body["indices"]).reshape(-1, 3):
        fill = min(255, int(140 * position[tri, 1].mean()))
        polygon = [tuple(pair) for pair in uv[tri]]
        draw.polygon(polygon, fill=fill)
        x, z, y = position[tri].mean(axis=0)
        if abs(x) < .365 and .99 < z < 1.48 and .71 < y < .98:
            screen_draw.polygon(polygon, fill=1)
    height = np.asarray(atlas_height) / 255
    grain = rng.normal(0, 1, (size, size))
    large = Image.fromarray(rng.integers(0, 255, (45, 45), dtype=np.uint8))
    mottled = np.asarray(large.resize((size, size), Image.Resampling.BICUBIC)) / 255
    road = np.clip((.46 - height) * 1.8, 0, .67)
    dust = road * (.18 + .42 * mottled) * weather
    r, g, b = source.transpose(2, 0, 1)
    paint = (g > 1.18 * r) & (g > b * 1.05) & (g > 36)
    cloth = (r > g * 1.07) & (g > b * 1.36) & (g > 64) & (height > .53)
    source[paint] *= tint
    source[cloth] *= (.91, .84, .71) if variant != "station" else (.93, .93, .83)
    screen = np.asarray(screen_image) & (np.max(source, axis=2) < 62)
    if revision >= 2:
        reflected = np.array([57, 74, 76]) if variant != "station" else np.array([63, 77, 83])
        source[screen] = source[screen] * .65 + reflected * (.48 + height[screen, None] * .36)
    source = source * (1 - dust[..., None]) + np.array([124, 105, 78]) * dust[..., None]
    source += grain[..., None] * (2.4 if revision > 1 else 1.0)
    worn = paint & (rng.random((size, size)) > .998) & (mottled > .44)
    if revision >= 3:
        source[worn] = source[worn] * .34 + np.array([105, 94, 69])
    source_rough = np.where(paint, .46, np.where(cloth, .82, .67)) + dust * .19
    source_metal = np.where(paint, .13, .015)
    source_ao = np.clip(.98 - road * .20 - dust * .08, 0, 1)
    if revision >= 2:
        source_rough[screen] = .14
        source_metal[screen] = .03
    colour = np.zeros((size, size * 2, 3), np.uint8)
    normal = np.full_like(colour, (128, 128, 255))
    surface = np.zeros_like(colour)
    colour[:, :size] = np.clip(source, 0, 255)
    normal[:, :size] = normal_image(grain * .037 + mottled * .08, 1.4)
    surface[:, :size] = np.stack((source_ao, source_rough, source_metal), axis=-1) * 255
    finish_atlas(folder, variant, rng, colour, normal, surface)


def finish_atlas(folder, variant, rng, colour, normal, surface):
    from PIL import Image

    size = colour.shape[0]
    yy, xx = np.mgrid[:128, :128]
    for index, (name, (base, rough, metal)) in enumerate(TILES.items()):
        if name == "bike headlamp" and not variant.startswith("bike-"):
            continue
        if name.startswith("coach ") and not variant.startswith("train-"):
            continue
        tile_noise = rng.normal(0, 1, (128, 128))
        relief = tile_noise * .026
        if name in {"canvas", "seam", "vinyl", "blue canvas"}:
            relief += np.sin(xx * 1.7) * np.cos(yy * 1.9) * .067
        if name == "tread":
            relief -= ((xx + abs(yy - 64) // 2) % 19 < 4) * .25
        if name in {"red glass", "amber glass", "glass", "reflector", "headlamp", "bike headlamp"}:
            relief += np.sin(xx * (.12 if name == "glass" else 1.2)) * .055
        if name == "wood":
            relief += np.sin(yy * .56 + np.sin(xx * .039) * 2.4) * .11
        patch = np.clip(np.asarray(base) + relief[..., None] * 49 + tile_noise[..., None] * 1.9, 0, 255).astype(np.uint8)
        rows = slice(index // 8 * 128, (index // 8 + 1) * 128)
        cols = slice(size + index % 8 * 128, size + (index % 8 + 1) * 128)
        colour[rows, cols] = paint_tile(name, patch, variant)
        normal[rows, cols] = normal_image(relief, 2)
        surface[rows, cols] = np.stack((.96 + relief * .1, rough + relief * .17,
                                        np.full_like(relief, metal)), axis=-1).clip(0, 1) * 255
    folder.mkdir(parents=True, exist_ok=True)
    for name, pixels in (("colour", colour), ("normal", normal), ("surface", surface)):
        quality = 89 if name == "colour" else 94
        Image.fromarray(pixels).save(folder / f"{name}.webp", lossless=name == "surface", quality=quality, method=4)
        Image.fromarray(pixels).save(folder / f"{name}.png")


def gltf_maps(source, channels):
    """Read embedded glTF material images without starting Blender."""
    from PIL import Image

    data = source.read_bytes()
    json_size = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + json_size])
    buffer = memoryview(data)[28 + json_size:]

    def image(texture):
        index = gltf["textures"][texture["index"]]["source"]
        part = gltf["bufferViews"][gltf["images"][index]["bufferView"]]
        start = part.get("byteOffset", 0)
        with Image.open(BytesIO(buffer[start:start + part["byteLength"]])) as original:
            return np.asarray(original.convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS))

    images = []
    for material, block, channel in channels:
        finish = gltf["materials"][material]
        images.append(image((finish[block] if block else finish)[channel]))
    return images


def motorcycle_maps(source):
    return gltf_maps(source, [
        (0, "pbrMetallicRoughness", "baseColorTexture"),
        (0, None, "normalTexture"),
        (0, "pbrMetallicRoughness", "metallicRoughnessTexture"),
    ])


def make_train_atlas(folder, source, variant, revision):
    """Retain the coach enamel's source mottling under fictional markings."""
    from PIL import Image

    rng = np.random.default_rng(620 if variant == "platform" else 981)
    source = source.astype(np.float32).copy()
    # Replace all lettering and emblems from the original side and end panels.
    def copy_paint(rect, sample):
        x0, y0, x1, y1 = (round(n * 1.6) for n in rect)
        sx, sy = (round(n * 1.6) for n in sample)
        source[y0:y1, x0:x1] = source[sy:sy + y1 - y0, sx:sx + x1 - x0]

    for offset in (0, 138):
        for rect, sample in (
            ((24, 158, 49, 199), (77, 158)), ((592, 158, 621, 198), (548, 158)),
            ((65, 203, 93, 222), (104, 203)), ((539, 203, 579, 222), (467, 203)),
            ((101, 238, 166, 263), (180, 238)), ((344, 238, 418, 263), (254, 238)),
            ((471, 238, 530, 263), (535, 238)),
        ):
            a, b, c, d = rect
            copy_paint((a, b + offset, c, d + offset), (sample[0], sample[1] + offset))
    for x0, x1 in ((32, 147), (211, 327)):
        xa, xb = round(x0 * 1.6), round(x1 * 1.6)
        grain = rng.normal(0, 2.7, (176, xb - xa, 1))
        source[round(461 * 1.6):round(461 * 1.6) + 176, xa:xb] = (62, 88, 126) + grain
    # Colours follow the platform's dark blue and cream scheme.
    r, g, b = source.transpose(2, 0, 1)
    blue = (b > r * 1.35) & (b > g * 1.16)
    cream = (g > r * 1.30) & (b > r * 1.22) & ~blue
    variation = (source.mean(2) - 112) * .33
    source[blue] = np.array((45, 69, 94) if variant == "platform" else (52, 72, 83)) + variation[blue, None]
    source[cream] = np.array((157, 145, 115)) + variation[cream, None]
    band_height = np.arange(1024)[:, None]
    speckle = rng.normal(0, 1, (1024, 1024))
    streak = np.asarray(Image.fromarray(rng.integers(0, 255, (96, 256), dtype=np.uint8))
                        .resize((1024, 1024), Image.Resampling.BICUBIC)) / 255
    lower = np.maximum.reduce([np.clip((band_height - row) / 45, 0, 1) * (band_height < row + 66)
                              for row in (370, 590)])
    wear = lower * (.07 + .23 * streak) * revision / 3
    source *= 1 - wear[..., None]
    source += wear[..., None] * (108, 93, 71) + speckle[..., None] * 1.65
    relief = (variation / 255 + streak * .012 + speckle * .010)
    finish = np.zeros((1024, 2048, 3), np.uint8)
    normal = np.full_like(finish, (128, 128, 255))
    surface = np.zeros_like(finish)
    finish[:, :1024] = np.clip(source, 0, 255)
    normal[:, :1024] = normal_image(relief, .95)
    rough = np.where(blue | cream, .48, .72) + wear * .40
    metal = np.where(blue | cream, .23, .31) * (1 - wear)
    surface[:, :1024] = np.stack((.98 - wear * .30, rough, metal), axis=-1).clip(0, 1) * 255
    finish_atlas(folder, f"train-{variant}", rng, finish, normal, surface)


def make_motorcycle_atlas(folder, source_maps, variant, revision):
    from PIL import Image

    seed, tint, _ = MOTORCYCLE_VARIANTS[variant]
    rng = np.random.default_rng(seed)
    albedo, detail, properties = source_maps
    source = albedo.astype(np.float32)
    # Match the existing placement builders' badge replacements.
    for x0, y0, x1, y1 in ((.488, .225, .525, .28), (.014, .285, .056, .318), (.92, .455, .97, .49)):
        xa, ya, xb, yb = (round(v * 1024) for v in (x0, y0, x1, y1))
        source[ya:yb, xa:xb] = source[yb + 2, xa]
    r, g, b = source.transpose(2, 0, 1)
    paint = (r > 1.4 * g) & (r > 1.3 * b) & (r > 75)
    source[paint] *= tint
    if variant == "coaching":
        source[paint] = source[paint][:, [2, 0, 1]] * (.89, .59, .82) + (18, 9, 21)
    elif variant == "side-street":
        source[paint] = source[paint][:, [2, 1, 0]] * (1.28, 1.20, .63) + (19, 10, 7)
    rough = properties[..., 1].astype(np.float32) / 255
    metal = properties[..., 2].astype(np.float32) / 255
    if revision >= 2:
        neutral = (source.max(2) - source.min(2) < 38) & (source.min(2) > 113)
        source[neutral] *= (.81, .80, .78)
        metal[neutral] = np.maximum(metal[neutral], .40)
        rough[neutral] = np.maximum(rough[neutral], .36)
        if revision >= 3:
            polished_metal = neutral & (properties[..., 2] > 115)
            source[polished_metal] *= (.75, .74, .71)
            rough[polished_metal] = np.maximum(rough[polished_metal], .43)
    mottled = Image.fromarray(rng.integers(0, 255, (64, 64), dtype=np.uint8))
    grain = np.asarray(mottled.resize((1024, 1024), Image.Resampling.BICUBIC)) / 255
    dark = (source.max(2) < 80) & (metal < .30)
    dust = (dark * grain ** 2 * .21 + (.35 - rough).clip(0) * grain * .18) * (revision / 3)
    source = source * (1 - dust[..., None]) + np.array([111, 99, 81]) * dust[..., None]
    source += rng.normal(0, 1.5, (1024, 1024, 1))
    if revision >= 3:
        specks = paint & (grain > .53) & (rng.random(paint.shape) < .003)
        source[specks] = source[specks] * .44 + (75, 68, 57)
    source_ao = np.where(dark, .82, .97) - grain * .05
    finish = np.zeros((1024, 2048, 3), np.uint8)
    normal = np.full_like(finish, (128, 128, 255))
    surface = np.zeros_like(finish)
    finish[:, :1024] = np.clip(source, 0, 255)
    normal[:, :1024] = detail
    surface[:, :1024] = np.stack((source_ao, (rough + dust).clip(0, 1), metal), axis=-1) * 255
    finish_atlas(folder, f"bike-{variant}", rng, finish, normal, surface)


def atlas_material(folder):
    import bpy

    material = bpy.data.materials.new(f"Vehicle finish {folder.name}")
    material.use_nodes = True
    nodes, link = material.node_tree.nodes, material.node_tree.links.new
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")

    def image(channel, data=False):
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = bpy.data.images.load(str(folder / f"{channel}.png"), check_existing=True)
        if data:
            texture.image.colorspace_settings.name = "Non-Color"
        texture.image.pack()
        return texture.outputs["Color"]

    link(image("colour"), shader.inputs["Base Color"])
    packed = nodes.new("ShaderNodeSeparateColor")
    link(image("surface", True), packed.inputs["Color"])
    link(packed.outputs["Green"], shader.inputs["Roughness"])
    link(packed.outputs["Blue"], shader.inputs["Metallic"])
    bump = nodes.new("ShaderNodeNormalMap")
    link(image("normal", True), bump.inputs["Color"])
    bump.inputs["Strength"].default_value = .62
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


class Bodywork:
    def __init__(self, material):
        self.material = material
        self.parts = []

    def mesh(self, name, points, faces, tile=None, uvs=None, smooth=False):
        import place_kit as kit

        obj = kit.mesh(name, points, faces, self.material)
        me = obj.data
        layer = me.uv_layers.new(name="UVMap")
        if uvs is None:
            uvs = []
            for face in me.polygons:
                a, b, _ = np.argsort(np.abs(face.normal))
                v = np.asarray([points[vertex] for vertex in face.vertices])[:, [a, b]]
                low, extent = v.min(0), np.maximum(v.max(0) - v.min(0), .0001)
                uvs.extend(tile_uv(tile, *pair) for pair in (v - low) / extent)
        for element, (u, v) in zip(layer.data, uvs, strict=True):
            element.uv = u, v
        for face in me.polygons:
            face.use_smooth = smooth
        self.parts.append(obj)
        return obj

    def block(self, name, lo, hi, tile, bevel=0):
        from place_kit import BOX

        obj = self.mesh(name, [(x, y, z) for x in (lo[0], hi[0])
                        for y in (lo[1], hi[1]) for z in (lo[2], hi[2])],
                        BOX, tile)
        if bevel:
            modifier = obj.modifiers.new("Pressed edge", "BEVEL")
            modifier.width, modifier.segments = bevel, 2
        return obj

    def rod(self, name, start, end, radius, tile, sides=10):
        from mathutils import Vector

        a, b = Vector(start), Vector(end)
        direction = b - a
        basis = direction.to_track_quat("Z", "Y")
        points = [tuple(at + basis @ Vector((radius * math.cos(k * math.tau / sides),
                                             radius * math.sin(k * math.tau / sides), 0)))
                  for at in (a, b) for k in range(sides)]
        faces = [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)]
        faces += [tuple(reversed(range(sides))), tuple(range(sides, sides * 2))]
        obj = self.mesh(name, points, faces, tile, smooth=True)
        for face in list(obj.data.polygons)[-2:]:
            face.use_smooth = False
        return obj

    def pipe(self, name, points, radius, tile, sides=7):
        from mathutils import Vector

        def ring(i, at):
            direction = Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(0, i - 1)])
            basis = direction.to_track_quat("Z", "Y")
            return [tuple(Vector(at) + basis @ Vector((radius * math.cos(j * math.tau / sides),
                     radius * math.sin(j * math.tau / sides), 0))) for j in range(sides)]

        vertices = [vertex for i, at in enumerate(points) for vertex in ring(i, at)]
        faces = [(a + j, a + (j + 1) % sides, a + sides + (j + 1) % sides, a + sides + j)
                 for a in range(0, len(vertices) - sides, sides) for j in range(sides)]
        faces.extend((tuple(reversed(range(sides))), tuple(range(len(vertices) - sides, len(vertices)))))
        return self.mesh(name, vertices, faces, tile, smooth=True)

    def tyre(self, name, at, radius, width, steps, profile=8):
        """Tyre rings run around local +Y, with smoothly rounded shoulders."""
        x, y, z = at
        points = []
        for k in range(steps):
            angle = math.tau * k / steps
            for i in range(profile):
                cross = math.tau * i / profile
                r = radius * (.86 + .14 * math.cos(cross))
                points.append((x + r * math.cos(angle), y + width / 2 * math.sin(cross),
                               z + r * math.sin(angle)))
        faces, uv = [], []
        for k in range(steps):
            for i in range(profile):
                j = (i + 1) % profile
                following = (k + 1) % steps
                faces.append((k * profile + i, k * profile + j, following * profile + j, following * profile + i))
                uv.extend(tile_uv("tread", t / steps, v / profile) for t, v in
                          ((k, i), (k, i + 1), (k + 1, i + 1), (k + 1, i)))
        return self.mesh(name, points, faces, uvs=uv, smooth=True)

    def card(self, name, centre, width, height, tile, side=1, axis="X"):
        x, y, z = centre
        if axis == "X":
            points = [(x, y + side * dw, z + dh) for dw, dh in
                      ((-width / 2, -height / 2), (width / 2, -height / 2),
                       (width / 2, height / 2), (-width / 2, height / 2))]
        else:
            points = [(x - side * dw, y, z + dh) for dw, dh in
                      ((-width / 2, -height / 2), (width / 2, -height / 2),
                       (width / 2, height / 2), (-width / 2, height / 2))]
        return self.mesh(name, points, [(0, 1, 2, 3)],
                         uvs=[tile_uv(tile, u, v) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))])


def original_auto(bodywork, far, variant):
    wreck = variant == "wreck"
    body = json.loads(AUTO_BASE.read_text(encoding="utf-8"))["meshes"][0]
    points = np.asarray(body["positions"]).reshape(-1, 3)[:, [2, 0, 1]]
    uv = np.asarray(body["uvs"]).reshape(-1, 2) * [.499, 1]
    faces = np.array(body["indices"]).reshape(-1, 3)[:, ::-1]
    # Replace the flat inside and tread section of the three original wheels.
    selected = points[faces]
    front = (abs(selected[..., 1]) < .18) & (selected[..., 0] > .805) & (selected[..., 2] < (.32 if wreck else .24))
    back = (abs(selected[..., 1]) > .35) & (abs(selected[..., 0] + .727) < .284) & (selected[..., 2] < (.36 if wreck else .185))
    faces = faces[~(front | back).all(axis=1)]
    _, kept, compact = np.unique(points.round(4), axis=0, return_index=True, return_inverse=True)
    merged = compact[faces]
    valid = (merged[:, 0] != merged[:, 1]) & (merged[:, 0] != merged[:, 2]) & (merged[:, 1] != merged[:, 2])
    faces = faces[valid]
    _, unique = np.unique(np.sort(merged[valid], axis=1), return_index=True, axis=0)
    faces = faces[np.sort(unique)]
    # Retain the original loop UVs and split normals across the welded material boundaries.
    obj = bodywork.mesh("Original pressed panels and passenger canopy", points[kept], compact[faces],
                        uvs=uv[faces].reshape(-1, 2), smooth=True)
    normals = np.asarray(body["normals"]).reshape(-1, 3)[:, [2, 0, 1]]
    obj.data.normals_split_custom_set(normals[faces].reshape(-1, 3).tolist())
    if far:
        modifier = obj.modifiers.new("Far shell reduction", "DECIMATE")
        modifier.ratio = {"wreck": .36, "traffic": .49}.get(variant, .64)
    return obj


def auto_details(body, variant, revision, far):
    high = not far
    circumference = 32 if high else (16 if variant == "traffic" else 18)
    wreck = variant == "wreck"
    for i, (x, y, radius, width) in enumerate(((1.038, 0, .23, .157),
                                               (-.727, -.51, .24, .175),
                                               (-.727, .51, .24, .175))):
        body.tyre(f"Rounded tyre {i}", (x, y, radius), radius, width, circumference, 8 if high else 6)
        for sign in (-1, 1) if i == 0 else (math.copysign(1, y),):
            lip = y + sign * width * .49
            body.rod("Rolled steel wheel lip", (x, lip - sign * .033, radius),
                     (x, lip + sign * .005, radius), radius * .72, "worn alloy", circumference)
            body.rod("Recessed wheel dish", (x, lip + sign * .004, radius),
                     (x, lip + sign * .009, radius), radius * .61, "dash", circumference)
            body.rod("Pressed hub cap", (x, lip + sign * .008, radius),
                     (x, lip + sign * .026, radius), radius * .27, "steel", 16 if high else 10)
            if high and revision >= 2:
                for lug in range(4):
                    angle = math.tau * lug / 4
                    xx, zz = x + radius * .41 * math.cos(angle), radius * (1 + .41 * math.sin(angle))
                    body.rod("Wheel nut", (xx, lip + sign * .007, zz),
                             (xx, lip + sign * .019, zz), .014, "steel", 6)
    for sign in (-1, 1):
        y = sign * (.32 if revision == 3 else .39)
        lamp_z = .728 if revision == 3 else .65
        face = {1: 1.053, 2: 1.028, 3: 1.062}[revision]
        body.rod("Headlamp gasket", (.988, y, lamp_z), (face, y, lamp_z), .085, "rubber", 22 if high else 12)
        body.rod("Stamped reflector", (face - .006, y, lamp_z), (face + .008, y, lamp_z), .074, "reflector", 22 if high else 12)
        body.rod("Fluted headlamp lens", (face + .007, y, lamp_z), (face + .015, y, lamp_z), .064,
                 "headlamp" if revision == 3 else "glass", 22 if high else 12)
        yr = sign * .412
        body.block("Rear lamp gasket", (-1.255, yr - .054, .525),
                   (-1.196, yr + .054, .733), "rubber", .018 if high else 0)
        for z, tile in ((.589, "red glass"), (.685, "amber glass")):
            body.block("Prismatic tail lens", (-1.269, yr - .046, z - .037),
                       (-1.25, yr + .046, z + .036), tile, .014 if high else 0)
        body.pipe("Entry rubber channel", [(-.531, sign * .56, .854),
                 (-.48, sign * .563, .48), (-.385, sign * .553, .306),
                 (.08, sign * .523, .304), (.39, sign * .49, .358)], .013, "rubber")
        if revision >= 2:
            body.pipe("Folded roof piping", [(xx, sign * yy, zz) for xx, yy, zz in
                      ((-.955, .492, 1.421), (-.798, .555, 1.503), (-.565, .574, 1.542),
                       (-.22, .574, 1.541), (.21, .557, 1.535), (.60, .48, 1.515),
                       (.718, .402, 1.509))], .006 if revision == 3 else .01, "seam")
            body.pipe("Passenger grab handle", [(-.505, sign * .525, 1.015), (-.447, sign * .502, 1.045),
                      (-.432, sign * .505, 1.267), (-.492, sign * .522, 1.318)], .015, "steel")
            for xx in (-.56, -.34, -.09, .16):
                yy, zz = .558, 1.534
                body.rod("Canopy pop rivet", (xx, sign * yy, zz), (xx, sign * (yy + .01), zz),
                         .007, "steel", 6)
    body.block("Mudflap left", (-1.004, -.61, .158), (-.987, -.383, .385), "rubber", .008 if high else 0)
    body.block("Mudflap right", (-1.004, .383, .158), (-.987, .61, .385), "rubber", .008 if high else 0)
    body.pipe("Exhaust tailpipe", [(-.39, -.265, .192), (-.75, -.276, .171),
              (-1.02, -.311, .184), (-1.271, -.352, .208)], .026, "worn alloy", 10)
    body.block("Registration mounting bracket", (-1.275, -.121, .435),
               (-1.205, .121, .545), "dash", .008 if high else 0)
    body.card("Fictional registration", (-1.277, 0, .49), .229, .097, "plate", side=-1)
    if revision >= 2:
        if not wreck and (high or variant != "traffic"):
            body.card("Signwritten rear panel", (-1.248, 0, .782), .42, .147, "decal", side=-1)
        body.pipe("Windshield wiper", [(.924, -.17, 1.001), (.874, -.074, 1.144),
                  (.823, .042, 1.315)], .009, "rubber", 6)
        body.pipe("Windshield wiper blade", [(.871, -.084, 1.134), (.834, .02, 1.280)],
                  .013, "dash", 6)
        body.mesh("Tinted windscreen sun strip",
                  [(.753, -.388, 1.414), (.754, .385, 1.414),
                   (.737, .358, 1.48), (.737, -.359, 1.48)], [(0, 1, 2, 3)], "dash")
        body.block("Meter housing", (.669, -.28, .935), (.752, -.139, 1.018), "dash", .013 if high else 0)
        body.card("Meter display", (.668, -.209, .973), .121, .058, "meter", side=-1)
        body.pipe("Steering bar", [(.546, -.31, .884), (.591, -.16, .931), (.635, 0, .944),
                  (.591, .16, .931), (.546, .31, .884)], .015, "worn alloy", 8)
        body.rod("Steering column", (.635, 0, .944), (.813, 0, .82), .032, "dash")
    if revision == 3:
        if wreck:
            body.block("Pressed underside floor pan", (-.67, -.29, .218), (.45, .29, .344), "dash", .026)
            for y in (-.33, .33):
                body.pipe("Exposed frame rail", [(-1.05, y, .29), (-.71, y, .196), (-.25, y, .181),
                          (.40, y * .76, .194), (.81, y * .33, .264)], .039, "worn alloy", 6)
            body.rod("Drive axle", (-.727, -.52, .24), (-.727, .52, .24), .042, "steel", 12)
            body.block("Differential casting", (-.847, -.113, .165), (-.608, .113, .317), "dash", .021)
            body.rod("Transmission shaft", (-.78, -.018, .201), (.18, -.045, .239), .027, "worn alloy")
        for sign in (-1, 1):
            if wreck and sign == 1:
                continue
            y = sign * .575
            body.pipe("Mirror stay", [(.754, sign * .419, 1.022), (.757, y, 1.076),
                      (.726, y, 1.178)], .012, "steel")
            body.block("Mirror shell", (.704, y - .045, 1.153), (.733, y + .045, 1.264),
                       "dash", .017 if high else 0)
            body.card("Exposed mirror silvering", (.702, y, 1.207), .075, .092, "mirror", side=-1)
        if high:
            for y in (-.456, .456):
                body.pipe("Welded floor rails", [(-1.145, y, .182), (-.78, y, .233),
                          (.34, y * .62, .254), (.776, y * .35, .303)], .021, "worn alloy", 8)
                body.pipe("Passenger seat piping", [(-.679, y, .626), (-.465, y, .611),
                          (-.411, y, .563)], .013, "vinyl", 6)


def evaluated_join(body, name):
    import bpy

    graph = bpy.context.evaluated_depsgraph_get()
    for obj in body.parts:
        if obj.modifiers:
            obj.data = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph)
            obj.modifiers.clear()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in body.parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = body.parts[0]
    bpy.ops.object.join()
    result = body.parts[0]
    result.name = result.data.name = name
    return result


def orient_panels(mesh):
    import bmesh

    # Orient each continuous skin before separating the few shared folds that
    # make the scanned surface impossible to wind consistently as a whole.
    assigned = {}
    for first in mesh.faces:
        if first in assigned:
            continue
        assigned[first] = False
        component = [first]
        for face in component:
            for loop in face.loops:
                if not loop.edge.is_manifold:
                    continue
                other = loop.link_loop_radial_next
                if other.face not in assigned:
                    assigned[other.face] = assigned[face] ^ (loop.vert == other.vert)
                    component.append(other.face)
        area = sum(face.calc_area() * (-1 if assigned[face] else 1) for face in component)
        for face in component:
            if assigned[face] ^ (area < 0):
                face.normal_flip()
    folds = [edge for edge in mesh.edges if edge.is_manifold and not edge.is_contiguous]
    if folds:
        bmesh.ops.split_edges(mesh, edges=folds)
    bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))


# Centres of isolated source splinters found in the first coach geometry check.
TRAIN_REMNANTS = (
    (1.04, .945, .349), (1.38, 6.595, .53), (1.343, 6.462, .54),
    (1.106, -2.024, .441), (1.168, 5.61, .825), (1.168, -5.61, .825),
    (.057, -2.669, 3.945), (.057, 2.22, 3.945), (.41, 10.677, 1.497),
)


def clean_vehicle_mesh(obj, *, auto=False, motorcycle_source=False, train_source=False, train_final=False):
    import bmesh
    from mathutils import Matrix

    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    if train_source:
        bmesh.ops.remove_doubles(mesh, verts=list(mesh.verts), dist=.00006)
    bmesh.ops.dissolve_degenerate(mesh, dist=1e-7, edges=list(mesh.edges))
    bmesh.ops.triangulate(mesh, faces=list(mesh.faces))
    bad = {face for face in mesh.faces if face.calc_area() < 1e-10}
    for edge in mesh.edges:
        if len(edge.link_faces) > 2:
            # The scanned shell can leave a smaller internal face folded into a panel seam.
            bad.update(sorted(edge.link_faces, key=lambda face: face.calc_area(), reverse=True)[2:])
    if bad:
        bmesh.ops.delete(mesh, geom=list(bad), context="FACES")
    # The source has tiny remnants on the rear panel and open side trim.
    remaining = set(mesh.verts)
    remnants = []
    while remaining:
        first = remaining.pop()
        connected = [first]
        for vertex in connected:
            for edge in vertex.link_edges:
                adjacent = edge.other_vert(vertex)
                if adjacent in remaining:
                    connected.append(adjacent)
                    remaining.remove(adjacent)
        centre = sum((v.co for v in connected), first.co * 0) / len(connected)
        source_remnant = auto and (
            (centre.x < -1.2 and abs(centre.z - .596) < .03 and len(connected) <= 3)
            or (abs(centre.x - .04) < .03 and abs(centre.z - 1.355) < .03 and len(connected) <= 8)
        )
        if motorcycle_source and len(connected) < 55:
            x, y, z = centre
            source_remnant = (z < .30 or (-.49 < x < -.32 and .14 < abs(y) < .34 and .88 < z < 1.04))
        if (train_source or train_final) and len(connected) < 140:
            x, y, z = centre
            source_remnant = (train_source and len(connected) < 10) or any(
                abs(abs(x) - ax) < .11 and abs(y - ay) < .18 and abs(z - az) < .10
                for ax, ay, az in TRAIN_REMNANTS
            )
        if source_remnant or not first.link_faces:
            remnants.extend(connected)
    bmesh.ops.delete(mesh, geom=remnants, context="VERTS")
    orient_panels(mesh)
    texture_uv = mesh.loops.layers.uv.active
    for face in mesh.faces:
        corners = [loop[texture_uv].uv for loop in face.loops]
        a, b, c = corners
        if abs((b - a).cross(c - a)) < 1e-11:
            b.x = min(a.x + .0002, .99999)
            b.y = a.y
            c.x = a.x
            c.y = min(a.y + .0002, .99999)
    mesh.to_mesh(obj.data)
    mesh.free()
    if auto:
        bounds = np.array([vertex.co[:] for vertex in obj.data.vertices])
        low, high = bounds.min(0), bounds.max(0)
        centred = Matrix.Translation((-(high[0] + low[0]) * .5, 0, -low[2]))
        scale = Matrix.Scale(2.6 / (high[0] - low[0]), 4, (1, 0, 0))
        obj.data.transform(scale @ centred)
    obj.data.update()


def clean_separate_vehicle_parts(obj, floating=()):
    """Drop the specified source fragments and orient small closed volumes outward."""
    import bmesh
    from mathutils import Vector

    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    pending = set(mesh.verts)
    discard = []
    while pending:
        first = pending.pop()
        group = [first]
        for vertex in group:
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in pending:
                    pending.remove(other)
                    group.append(other)
        bounds = np.asarray([vertex.co[:] for vertex in group])
        centre = Vector((bounds.min(0) + bounds.max(0)) * .5)
        if any(len(group) == part["island_verts"] and
               (centre - Vector(part["center"])).length < .001 for part in floating):
            discard.extend(group)
            continue
        faces = {face for vertex in group for face in vertex.link_faces}
        edges = {edge for vertex in group for edge in vertex.link_edges}
        if edges and all(edge.is_manifold for edge in edges):
            origin = first.co
            volume = 0
            for face in faces:
                a, b, c = (vertex.co - origin for vertex in face.verts)
                volume += a.dot(b.cross(c))
            if volume < -6e-9:
                for face in faces:
                    face.normal_flip()
    if discard:
        bmesh.ops.delete(mesh, geom=discard, context="VERTS")
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def vehicle_mesh_findings():
    sys.path.insert(0, str(SKILL_QA))
    import qa_check

    return qa_check.run(objects=["Vehicle"], profile="game", eps=.0004, tol=.005)


def remove_vehicle_overlays(obj):
    """Remove smaller same-facing triangles that overlay a source panel."""
    import bmesh
    from mathutils.bvhtree import BVHTree

    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    mesh.verts.index_update()
    faces = list(mesh.faces)
    tree = BVHTree.FromPolygons([v.co for v in mesh.verts],
                                [[v.index for v in f.verts] for f in faces], all_triangles=True)
    discard = set()
    for index, face in enumerate(faces):
        if face in discard:
            continue
        centre = face.calc_center_median()
        samples = [centre, *(centre.lerp(v.co, .6) for v in face.verts)]
        members = set(face.verts)
        for sample in samples:
            for at, normal, other, _ in tree.find_nearest_range(sample, .0004):
                if other == index or normal.dot(face.normal) < .999 or faces[other] in discard:
                    continue
                if members.intersection(faces[other].verts):
                    continue
                difference = sample - at
                if (difference - normal * difference.dot(normal)).length > .000005:
                    continue
                smaller = min((face, faces[other]), key=lambda item: item.calc_area())
                discard.add(smaller)
            if face in discard:
                break
    if discard:
        bmesh.ops.delete(mesh, geom=list(discard), context="FACES")
        mesh.to_mesh(obj.data)
        obj.data.update()
    mesh.free()


def runtime_mesh(obj, path, name="Station Road auto", mesh_id="station-road-auto", longitudinal="X"):
    """Keep the existing one-draw Babylon traffic format and metre scale."""
    me = obj.data
    me.calc_loop_triangles()
    vertices, normal, texcoords, indices = [], [], [], []
    indexed = {}
    uv = me.uv_layers.active.data
    normals = me.corner_normals
    for triangle in me.loop_triangles:
        for i in reversed(triangle.loops):
            x, y, z = me.vertices[me.loops[i].vertex_index].co
            nx, ny, nz = normals[i].vector
            u, v = uv[i].uv
            coords = (y, z, x, ny, nz, nx) if longitudinal == "X" else (x, z, y, nx, nz, ny)
            key = tuple(round(value, 6) for value in (*coords, u, v))
            if key not in indexed:
                indexed[key] = len(indexed)
                vertices.extend(key[:3])
                normal.extend(key[3:6])
                texcoords.extend(key[6:])
            indices.append(indexed[key])
    write_json(path, {"meshes": [dict(name=name, id=mesh_id,
               position=[0, 0, 0], rotation=[0, 0, 0], scaling=[1, 1, 1], isVisible=True,
               isEnabled=True, positions=vertices, normals=normal, uvs=texcoords, indices=indices)]},
               compact=True)


def build(vehicle, revision, selected=None):
    import bpy
    import place_kit as kit

    folder = LIBRARY / vehicle
    for variant, (_, _, _, lods) in AUTO_VARIANTS.items():
        if selected and selected != variant:
            continue
        for lod in lods:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            scene = bpy.context.scene
            scene.unit_settings.system = "METRIC"
            finish = folder / variant
            body = Bodywork(atlas_material(finish))
            original_auto(body, lod == "far", variant)
            auto_details(body, variant, revision, lod == "far")
            obj = evaluated_join(body, "Vehicle")
            if revision == 3:
                clean_vehicle_mesh(obj, auto=True)
            runtime_mesh(obj, finish / f"{lod}.babylon")
            tris = kit.tris(obj)
            if (lod == "near" and tris > 25000) or (lod == "far" and tris > 9500):
                raise ValueError(f"{variant}/{lod} uses {tris:,} triangles")
            scene.render.engine = "BLENDER_EEVEE"
            scene.view_settings.view_transform = "Khronos PBR Neutral"
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(finish / f"{lod}.blend"), compress=True)
            print("BUILT", variant, lod, tris, tuple(round(value, 4) for value in obj.dimensions), flush=True)
            if revision == 3:
                result = inspect_mesh(vehicle, variant, lod)
                if variant == "parked" and result["pass"]:
                    review_mesh(vehicle)


def motorcycle_shell(body, far, revision):
    import bpy
    import place_kit as kit

    mesh, _ = kit.vehicle("motorcycle", 1.95)
    mesh.materials.clear()
    mesh.materials.append(body.material)
    uv = mesh.uv_layers.active
    uv.name = "UVMap"
    for loop in uv.data:
        loop.uv.x *= .499
    original = bpy.data.objects.new("Commuter motorcycle body and spoked wheels", mesh)
    bpy.context.scene.collection.objects.link(original)
    reducer = original.modifiers.new("Detail retained from the local model", "DECIMATE")
    reducer.ratio = .15 if far else (.51 if revision == 1 else .40)
    if revision >= 2:
        graph = bpy.context.evaluated_depsgraph_get()
        original.data = bpy.data.meshes.new_from_object(original.evaluated_get(graph), depsgraph=graph)
        original.modifiers.clear()
        clean_vehicle_mesh(original, motorcycle_source=True)
    body.parts.append(original)


def motorcycle_details(body, revision, far):
    segments = 16 if far else 28
    body.rod("Headlamp rubber seal", (-.514, 0, .930), (-.546, 0, .930), .083, "rubber", segments)
    body.rod("Round lamp reflector", (-.545, 0, .930), (-.557, 0, .930), .077, "reflector", segments)
    body.rod("Ribbed headlamp glass", (-.552, 0, .930), (-.561, 0, .930), .072,
             "bike headlamp" if revision >= 3 else "headlamp", segments)
    body.block("Rear lamp seal", (.86, -.073, .778), (.911, .073, .852), "rubber", .013)
    body.block("Red prism tail glass", (.907, -.065, .784), (.926, .065, .846), "red glass", .012)
    body.block("Plate bracket", (.875, -.095, .658), (.925, .095, .710), "dash", .005)
    body.card("Fictional rear registration", (.927, 0, .684), .179, .047, "plate")
    if revision >= 2:
        body.pipe("Steel handlebar", [(-.367, -.352, 1.000), (-.368, -.178, 1.004), (-.331, -.094, .973),
                  (-.327, .094, .973), (-.367, .174, 1.004), (-.366, .369, 1.000)], .012, "steel", 10)
        for side in (-1, 1):
            body.rod("Rubber handlebar grip", (-.367, side * .247, 1.001), (-.367, side * .354, 1.002),
                     .017, "tread", 12)
            body.rod("Front turn signal stay", (-.442, side * .091, .932), (-.449, side * .262, .916),
                     .013, "rubber", 10)
            body.rod("Front turn signal housing", (-.437, side * .273, .919), (-.471, side * .273, .919),
                     .028, "dash", 12)
            body.rod("Front indicator lens", (-.466, side * .273, .919), (-.480, side * .273, .919),
                     .025, "amber glass", 12)
            if revision >= 3:
                body.rod("Rear indicator stay", (.890, side * .062, .794), (.869, side * .146, .794),
                         .012, "rubber", 10)
                body.rod("Rear indicator housing", (.845, side * .143, .794), (.874, side * .143, .794),
                         .025, "dash", 12)
            body.rod("Rear indicator lens", (.857, side * .143, .794), (.888, side * .143, .794),
                     .023, "amber glass", 12)
            body.rod("Mirror backing and seal", (-.287, side * .420, 1.182), (-.265, side * .420, 1.182),
                     .055, "rubber", segments)
            body.rod("Mirror silvering", (-.266, side * .420, 1.182), (-.261, side * .420, 1.182),
                     .049, "mirror", segments)
        for x, radius, width in ((-.651, .253, .040), (.598, .250, .052)):
            z = .313 if x < 0 else .307
            hub_radius = .073
            if revision >= 3 and x > 0:
                # The simplified hub is more faceted and needs extra clearance from the source drum.
                hub_radius = .086 if far else .078
            body.rod("Drum hub", (x, -width, z), (x, width, z), hub_radius, "worn alloy", segments)
            spokes = 10 if far else 16
            for side in (-1, 1):
                for i in range(spokes):
                    a = math.tau * i / spokes + side * .06
                    b = a + side * .34 * (-1 if i % 2 else 1)
                    start = (x + .066 * math.cos(a), side * width * .84, z + .066 * math.sin(a))
                    end = (x + radius * math.cos(b), side * .016, z + radius * math.sin(b))
                    body.rod("Laced steel spoke", start, end, .0031, "steel", 6)
    if revision >= 3 and not far:
        body.pipe("Front brake hose", [(-.372, .117, 1.013), (-.435, .099, .909), (-.554, .099, .62),
                  (-.631, .053, .396), (-.650, .057, .312)], .006, "rubber", 8)
        body.rod("Headstock grease collar", (-.443, -.136, .885), (-.443, -.103, .885), .027, "steel", 12)
        body.pipe("Lower frame seam", [(-.402, -.07, .489), (-.264, -.096, .296), (.143, -.103, .29),
                  (.348, -.093, .472)], .011, "worn alloy", 8)


def build_motorcycle(revision, selected=None):
    import bpy
    import place_kit as kit

    for variant, (_, _, lod) in MOTORCYCLE_VARIANTS.items():
        if selected and selected != variant:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.system = "METRIC"
        finish = LIBRARY / "motorcycle" / variant
        body = Bodywork(atlas_material(finish))
        motorcycle_shell(body, lod == "far", revision)
        motorcycle_details(body, revision, lod == "far")
        obj = evaluated_join(body, "Vehicle")
        clean_vehicle_mesh(obj)
        count = kit.tris(obj)
        limit = 25000 if lod == "near" else 10000
        if count > limit:
            raise ValueError(f"{variant}/{lod} uses {count:,} triangles")
        runtime_mesh(obj, finish / f"{lod}.babylon", "Parked motorcycle", "parked-motorcycle")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(finish / f"{lod}.blend"), compress=True)
        print("BUILT", variant, lod, count, tuple(round(value, 4) for value in obj.dimensions), flush=True)
        result = inspect_mesh("motorcycle", variant, lod)
        if revision == 3 and variant == "side-street" and result["pass"]:
            review_mesh("motorcycle")


def train_shell(body, far):
    import bmesh
    import bpy
    from mathutils import Matrix
    import place_kit as kit

    bpy.ops.import_scene.gltf(filepath=str(SRC / "train" / "train.glb"))
    objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    geometry = np.concatenate([np.array([obj.matrix_world @ vertex.co for vertex in obj.data.vertices])
                               for obj in objects])
    low, high = geometry.min(0), geometry.max(0)
    size = high - low
    target_size = np.array((3.20, 22.7, 4.05))
    centre = -(low + high) / 2
    centre[2] = -low[2]
    normalize = Matrix.Diagonal((*list(target_size / size), 1.0)) @ Matrix.Translation(centre)
    transforms = [obj.matrix_world.copy() for obj in objects]
    for obj, world in zip(objects, transforms, strict=True):
        original = obj.data.materials[0].name
        obj.data.transform(normalize @ world)
        if world.determinant() < 0:
            obj.data.flip_normals()
        obj.parent = None
        obj.matrix_world = Matrix.Identity(4)
        if not original.endswith("3SG"):
            source_mesh = bmesh.new()
            source_mesh.from_mesh(obj.data)
            bmesh.ops.remove_doubles(source_mesh, verts=list(source_mesh.verts), dist=.00008)
            source_mesh.to_mesh(obj.data)
            source_mesh.free()
        uv = obj.data.uv_layers.active or obj.data.uv_layers.new(name="UVMap")
        uv.name = "UVMap"
        if original.endswith("5SG"):
            budget = 3300 if far else 9000
            for loop in uv.data:
                loop.uv.x *= .499
        else:
            window = original.endswith("3SG")
            tile = "coach glass" if window else "coach roof" if original.endswith("2SG") else "coach frame"
            budget = 250 if window and far else 300 if window else (155 if far else 650)
            for loop in obj.data.loops:
                vertex = obj.data.vertices[loop.vertex_index]
                x, y, z = vertex.co
                loop_uv = uv.data[loop.index]
                loop_uv.uv = tile_uv(tile, (y % 1.75) / 1.75, (z % 1.0))
            if window:
                for vertex in obj.data.vertices:
                    if abs(vertex.co.x) > 1.55:
                        vertex.co.x -= math.copysign(.008, vertex.co.x)
        obj.data.materials.clear()
        obj.data.materials.append(body.material)
        if kit.tris(obj) > budget:
            modifier = obj.modifiers.new("Retain large profiles on the carriage", "DECIMATE")
            modifier.ratio = budget / kit.tris(obj)
        body.parts.append(obj)


def train_details(body, revision, far):
    def casing(name, side, ymin, ymax, zmin, zmax, tile, width=.051, bevel=.008):
        x0, x1 = sorted((side * (1.599 - width), side * 1.599))
        body.block(name, (x0, ymin, zmin), (x1, ymax, zmax), tile, 0 if far else bevel)

    for side in (-1, 1):
        for window in range(-4, 4):
            left = .152 + window * 1.8954
            right = left + 1.132
            # The thin outer flange crosses the original enamel opening.
            for y in (left, right):
                casing("Window vertical seal", side, y - .022, y + .022, 2.119, 2.783, "rubber")
            for z in (2.140, 2.761):
                casing("Window sill and gasket", side, left + .013, right - .013,
                       z - .020, z + .020, "coach trim")
            if revision >= 2:
                for level in (2.285, 2.454, 2.622) if not far else (2.443,):
                    body.rod("Window safety grille", (side * 1.575, left + .013, level),
                             (side * 1.575, right - .013, level), .011, "coach trim", 6)
        for y in (-10.115, 9.669):
            if revision >= 2:
                for yedge in (y - .381, y + .381):
                    body.pipe("Bent entry handrail",
                              [(side * 1.488, yedge, 1.40), (side * 1.567, yedge, 1.50),
                               (side * 1.567, yedge, 2.31), (side * 1.489, yedge, 2.40)],
                              .025, "coach trim", 8)
                for level, reach in ((.68, 1.59), (.86, 1.52), (1.04, 1.48)):
                    x0, x1 = sorted((side * 1.20, side * reach))
                    body.block("Pressed entry tread", (x0, y - .352, level - .052),
                               (x1, y + .352, level), "coach frame", .013)
                if far:
                    x0, x1 = sorted((side * 1.09, side * 1.26))
                    body.block("Entry step support", (x0, y - .24, .641),
                               (x1, y + .24, 1.46), "coach frame")
                body.pipe("Door pull", [(side * 1.513, y + .232, 1.60), (side * 1.545, y + .235, 1.62),
                          (side * 1.545, y + .235, 1.83), (side * 1.513, y + .232, 1.85)],
                          .014, "coach trim", 7)
        if revision >= 3:
            # The small class plaque sits below the window band on each side.
            casing("Class plaque backing", side, 3.31, 3.80, 1.785, 1.977, "coach blue", .039)
            points = [(side * 1.600, 3.555 + side * y, 1.881 + z)
                      for y, z in ((-.238, -.088), (.238, -.088), (.238, .088), (-.238, .088))]
            body.mesh("Fictional coach class and number", points, [(0, 1, 2, 3)],
                      uvs=[tile_uv("coach number", u, v) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))])
    if revision >= 3:
        if far:
            for end in (-1, 1):
                y0, y1 = sorted((end * 10.70, end * 11.02))
                body.block("Coupler mounting bracket", (-.158, y0, .59),
                           (.158, y1, 1.29), "coach frame")
        vents = ((-7.14, 3.65), (0, 3.78), (7.14, 3.65))
        if not far:
            vents += ((-3.57, 3.84), (3.57, 3.84))
        for y, z in vents:
            body.block("Low roof ventilator", (-.143, y - .159, z - .018),
                       (.143, y + .159, z + .114), "coach roof", .039)


def build_train(revision, selected=None):
    import bpy
    import place_kit as kit

    for variant, lod in TRAIN_VARIANTS.items():
        if selected and variant != selected:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        finish = LIBRARY / "train" / variant
        body = Bodywork(atlas_material(finish))
        train_shell(body, lod == "far")
        shell = evaluated_join(body, "Matched coach shell")
        clean_vehicle_mesh(shell, train_source=True)
        body.parts = [shell]
        train_details(body, revision, lod == "far")
        obj = evaluated_join(body, "Vehicle")
        clean_vehicle_mesh(obj, train_final=revision >= 3)
        if revision == 3:
            if lod == "far":
                remove_vehicle_overlays(obj)
            result = vehicle_mesh_findings()
            fragments = [part for part in result["floating"] if part["island_verts"] < 85
                         and part["center"][2] < 1.04]
            clean_separate_vehicle_parts(obj, fragments)
        count = kit.tris(obj)
        limit = 40000 if lod == "near" else 16000
        if count > limit:
            raise ValueError(f"{variant}/{lod} uses {count:,} triangles")
        runtime_mesh(obj, finish / f"{lod}.babylon", "Express coach", "express-coach", longitudinal="Y")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(finish / f"{lod}.blend"), compress=True)
        print("BUILT", variant, lod, count, tuple(round(value, 4) for value in obj.dimensions), flush=True)
        result = inspect_mesh("train", variant, lod)
        if revision == 3 and variant == "platform" and result["pass"]:
            review_mesh("train")


def inspect_mesh(vehicle, variant, lod):
    result = vehicle_mesh_findings()
    write_json(QA / vehicle / f"{variant}-{lod}-mesh-check.json", result)
    errors = result["errors"]
    print("VEHICLE QA", variant, lod, result["pass"], len(errors), errors[:8], flush=True)
    return result


def review_mesh(vehicle):
    import review_shots

    for mode in ("solid", "wire"):
        output = QA / vehicle / f"topology-{mode}.png"
        review_shots.run(objects=["Vehicle"], views=["three_quarter", "back"],
                         mode=mode, out=str(output), res=400)


def check(vehicle, variant, lod):
    import bpy

    bpy.ops.wm.open_mainfile(filepath=str(LIBRARY / vehicle / variant / f"{lod}.blend"), load_ui=False)
    inspect_mesh(vehicle, variant, lod)


def ship_auto():
    import auto_asset

    folder = LIBRARY / "auto"
    for variant, (_, _, _, lods) in AUTO_VARIANTS.items():
        for lod in lods:
            check = QA / "auto" / f"{variant}-{lod}-mesh-check.json"
            if not json.loads(check.read_text(encoding="utf-8"))["pass"]:
                raise ValueError(f"Resolve topology errors in {variant}/{lod} before shipping")
    info = source_info(auto_asset.SOURCE.parent, auto_asset.SOURCE,
                       "Retained original panels and canopy; welded seams; rebuilt wheel tread and hubs; "
                       "added lamps, mirrors, trim, fictional signage and weathering; reduced the far mesh.")
    if info["sourceSha256"] != auto_asset.SOURCE_SHA256:
        raise ValueError("The rickshaw source differs from the licensed download")
    write_json(folder / "source.json", info)
    output = AUTO_BASE.parent
    lods = [json.loads((folder / "traffic" / f"{lod}.babylon").read_text(encoding="utf-8"))["meshes"][0]
            for lod in ("near", "far")]
    lods[1].update(name="Station Road auto far", id="station-road-auto-far")
    label_ranges = [(tile_uv(tile, 0, 0), tile_uv(tile, 1, 1)) for tile in ("decal", "plate", "meter")]
    # The stationary builders stage the mesh in Blender's handedness. The moving
    # mesh keeps the original Babylon road axes, so these authored labels read across the other way.
    for mesh in lods:
        uv = mesh["uvs"]
        for index in range(0, len(uv), 2):
            for (u0, v0), (u1, v1) in label_ranges:
                if u0 - 1e-6 <= uv[index] <= u1 + 1e-6 and v0 - 1e-6 <= uv[index + 1] <= v1 + 1e-6:
                    uv[index] = round(u0 + u1 - uv[index], 6)
                    break
    model = output / "auto-detailed.babylon"
    files = [("traffic model", model)]
    for channel in ("colour", "normal", "surface"):
        target = output / f"auto-{channel}.webp"
        shutil.copyfile(folder / "traffic" / f"{channel}.webp", target)
        files.append((f"traffic {channel}", target))
    write_json(model, {"meshes": lods}, compact=True)
    entries = []
    for channel, path in files:
        entries.append(dict(info, channel=channel, place="road", source=info["url"],
                            authors=[info["author"]], attribution=True, redistribution=True,
                            originalBytes=auto_asset.SOURCE.stat().st_size, shippedBytes=path.stat().st_size,
                            path=path.relative_to(ROOT).as_posix(), sha256=digest(path)))
    fragment = QA / "assets-fragment.json"
    records = json.loads(fragment.read_text(encoding="utf-8")) if fragment.exists() else {}
    refreshed = {entry["path"] for entry in entries}
    records["assets"] = [entry for entry in records.get("assets", []) if entry["path"] not in refreshed] + entries
    write_json(fragment, records)
    refresh_auto_manifest(entries)
    for lod in lods:
        print("SHIPPED", lod["name"], len(lod["indices"]) // 3, "triangles", flush=True)
    print("TRAFFIC TOTAL", sum(path.stat().st_size for _, path in files), "bytes", flush=True)


def record_placements(vehicle, variants):
    """Record bake inputs for the orchestrator without listing them as public runtime files."""
    root = LIBRARY / vehicle
    record = json.loads((root / "source.json").read_text(encoding="utf-8"))
    record["vehicle"] = vehicle
    record["files"] = []
    for variant, lod in variants.items():
        check = QA / vehicle / f"{variant}-{lod}-mesh-check.json"
        if not json.loads(check.read_text(encoding="utf-8"))["pass"]:
            raise ValueError(f"Resolve topology errors in {vehicle}/{variant}/{lod} before recording it")
        names = [f"{lod}.blend", f"{lod}.babylon"]
        names.extend(f"{channel}.{ext}" for channel in ("colour", "normal", "surface") for ext in ("png", "webp"))
        for extra in ("source-uv.json", "preview.glb"):
            if (root / variant / extra).is_file():
                names.append(extra)
        for name in names:
            path = root / variant / name
            record["files"].append(dict(path=path.relative_to(SRC).as_posix(), sha256=digest(path),
                                        bytes=path.stat().st_size))
    path = QA / "assets-fragment.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"assets": []}
    data["placementSources"] = [value for value in data.get("placementSources", []) if value["vehicle"] != vehicle]
    data["placementSources"].append(record)
    write_json(path, data)


def refresh_auto_manifest(entries):
    """Refresh the four existing records without reformatting the shared file."""
    manifest = ROOT / "docs" / "assets.json"
    with file_lock("asset-manifest"):
        original = manifest.read_bytes().decode("utf-8")
        updated = original
        for entry in entries:
            path = re.escape(entry["path"])
            pattern = (rf'("shippedBytes"\s*:\s*)\d+'
                       rf'(,\s*"path"\s*:\s*"{path}",\s*"sha256"\s*:\s*")[a-f0-9]{{64}}')
            updated, count = re.subn(pattern, lambda match: (match[1] + str(entry["shippedBytes"])
                                     + match[2] + entry["sha256"]), updated)
            if count != 1:
                raise ValueError(f"Expected one existing asset record for {entry['path']}")
        if updated != original:
            temp = manifest.with_name("assets.vehicle-refresh.tmp")
            temp.write_bytes(updated.encode("utf-8"))
            temp.replace(manifest)


def source_info(folder, source, notes):
    info = json.loads((folder / "source.json").read_text(encoding="utf-8"))
    normalized = {"CC Attribution": "CC-BY-4.0", "CC0 Public Domain": "CC0-1.0"}
    info["license"] = normalized[info["license"]]
    info["sourceSha256"] = digest(source)
    info["modifications"] = notes
    return info


def digest(path):
    with path.open("rb") as source:
        from hashlib import file_digest

        return file_digest(source, sha256).hexdigest()


def write_json(path, value, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                               separators=(",", ":") if compact else None) + "\n", encoding="utf-8")


def probe(name):
    """Measure the authored placement before adding any detail."""
    import bpy
    import place_kit as kit

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if name == "auto":
        mesh, _ = kit.vehicle("auto-simple", 2.6)
    elif name == "motorcycle":
        mesh, _ = kit.vehicle("motorcycle", 1.95)
    p = np.array([v.co[:] for v in mesh.vertices])
    print("BOUNDS", p.min(0).round(4).tolist(), p.max(0).round(4).tolist(), flush=True)
    for x in np.linspace(p[:, 0].min(), p[:, 0].max(), 21):
        section = p[abs(p[:, 0] - x) < .08]
        if len(section):
            print("SLICE", round(x, 3), len(section), section.min(0).round(3), section.max(0).round(3))
    for material in mesh.materials:
        print("MATERIAL", material.name, [(n.image.name, tuple(n.image.size))
              for n in material.node_tree.nodes if n.type == "TEX_IMAGE"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vehicle", choices=("auto", "motorcycle", "train"))
    parser.add_argument("--round", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--ship", action="store_true")
    parser.add_argument("--record", action="store_true", help="record final assets used by place bakes")
    parser.add_argument("--reuse-atlas", action="store_true", help="rebuild geometry with the saved finish")
    parser.add_argument("--variant", help="rebuild a single placement")
    options = parser.parse_args()
    auto = options.vehicle == "auto"
    vehicle = options.vehicle
    variants = {"auto": AUTO_VARIANTS, "motorcycle": MOTORCYCLE_VARIANTS, "train": TRAIN_VARIANTS}[vehicle]
    if options.variant and options.variant not in variants:
        parser.error(f"{options.vehicle} variants: {', '.join(variants)}")
    if options.probe and vehicle == "train":
        parser.error("train geometry is inspected per variant with --check")
    if options.ship:
        if not auto:
            parser.error("only the moving auto has a standalone runtime bundle")
        ship_auto()
        return
    if options.record:
        if auto:
            parser.error("the auto uses its existing runtime credit records")
        record_placements(vehicle, variants if vehicle == "train" else
                          {key: value[-1] for key, value in variants.items()})
        return
    if options.check:
        default = {"auto": "traffic", "motorcycle": "side-street", "train": "platform"}
        variant = options.variant or default[vehicle]
        blender(Path(__file__).resolve(), "check", vehicle, options.round, variant)
        return
    if not options.probe and not options.reuse_atlas:
        selected = (options.variant,) if options.variant else variants
        source = SRC / vehicle / f"{vehicle}.glb"
        if vehicle == "train":
            [maps] = gltf_maps(source, [(3, "pbrMetallicRoughness", "baseColorTexture")])
        elif vehicle == "motorcycle":
            maps = motorcycle_maps(source)
        for variant in selected:
            folder = LIBRARY / vehicle / variant
            if auto:
                make_atlas(folder, variant, options.round)
            elif vehicle == "train":
                make_train_atlas(folder, maps, variant, options.round)
            else:
                make_motorcycle_atlas(folder, maps, variant, options.round)
        if not auto:
            modifications = {
                "motorcycle": "Retained the original commuter body and full texture detail. Removed badges and "
                              "weathered the finish. Added laced wheel spokes, licence plates, lamp lenses, "
                              "mirror faces, wiring and indicator hardware.",
                "train": "Preserved the Indian coach body, running gear and source enamel texture. Removed original "
                         "markings and weathered a fictional livery. Added recessed window trim, safety bars, "
                         "handrails, entry treads, number plaques and roof ventilators.",
            }
            info = source_info(source.parent, source, modifications[vehicle])
            write_json(LIBRARY / vehicle / "source.json", info)
    args = ["probe" if options.probe else "build", options.vehicle, options.round]
    if options.variant:
        args.append(options.variant)
    blender(Path(__file__).resolve(), *args)


if __name__ == "__main__":
    if "--" in sys.argv:
        command, vehicle, revision, *variants = sys.argv[sys.argv.index("--") + 1:]
        if command == "probe":
            probe(vehicle)
        elif command == "check":
            variant = variants[0]
            if vehicle == "auto":
                lods = AUTO_VARIANTS[variant][-1]
            elif vehicle == "train":
                lods = (TRAIN_VARIANTS[variant],)
            else:
                lods = (MOTORCYCLE_VARIANTS[variant][-1],)
            for lod in lods:
                check(vehicle, variant, lod)
        elif vehicle == "auto":
            build(vehicle, int(revision), *variants)
        elif vehicle == "train":
            build_train(int(revision), *variants)
        else:
            build_motorcycle(int(revision), *variants)
    else:
        main()
