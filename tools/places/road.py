"""Station Road. Build and ship through tools/place.py.

Blender x/y map directly to the game's x/z. Distances are in metres.
Run `python tools/places/road.py --signs` before the first Blender build.
"""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from random import Random
import sys


ROOT = Path(__file__).resolve().parents[2]
LIBRARY = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
PRINTS = LIBRARY / "places" / "road-signs"
SPEC = json.loads(Path(__file__).with_name("road-effects.json").read_text(encoding="utf-8"))
FONT = ROOT / "public/fonts/Hind-SemiBold.ttf"
ROAD_MASK = PRINTS / "road-wear.png"
ROAD_CUTS = (
    ("x", -8, 6, -2.1, -.9), ("x", 12, 22, 1.15, 2.45), ("x", -32, -26, -.9, 1.05),
    ("x", 29, 36, -3.55, -2.84), ("y", 11, 22, -.75, .57), ("y", -25, -15, 1.44, 2.41),
)

DESTINATIONS = {
    "street": ("कोचिंग गली", "COACHING STREET"),
    "house": ("अमलतास सदन", "AMALTAS HOUSE"),
    "site": ("निर्माण स्थल", "CONSTRUCTION SITE"),
    "junkyard": ("कबाड़ गोदाम", "SCRAP YARD"),
    "office": ("समता परीक्षा कार्यालय", "SAMATA EXAM OFFICE"),
    "platform": ("चन्द्रदीप रोड रेलवे स्टेशन", "CHANDREEP ROAD RAILWAY STATION"),
    "studio": ("दर्पण समाचार", "DARPAN SAMACHAR NEWS"),
    "hall": ("समता परीक्षा केंद्र", "SAMATA EXAM CENTRE"),
}
SHOPS = {
    "tea": ("मोहन चाय भंडार", "MOHAN TEA STALL", "#9c4032", "#f8e5b9"),
    "repair": ("नई राह साइकिल", "NAI RAAH CYCLE REPAIR", "#1f4967", "#ffebbe"),
    "dairy": ("अमलतास डेयरी", "AMALTAS DAIRY", "#e5d3a2", "#224653"),
    "ration": ("जनता किराना", "JANATA GENERAL STORE", "#285844", "#fff2ce"),
    "printing": ("अक्षर प्रिंट", "AKSHAR PRINT & COPY", "#674a69", "#faebd7"),
    "sewing": ("नाप तौल दर्ज़ी", "NAAP TAUL TAILOR", "#643927", "#eee4c6"),
    "spares": ("चौक मोटर पार्ट्स", "CHOWK MOTOR PARTS", "#bf9333", "#2c2520"),
    "paint": ("रंगत हार्डवेयर", "RANGAT HARDWARE", "#b2957e", "#493331"),
}
GUIDES = {
    "eastbound": (("station", "up"), ("site", "left"), ("junkyard", "right")),
    "westbound": (("street", "up"), ("site", "right"), ("junkyard", "left")),
    "to-junction-north": (("street", "right"), ("station", "left"), ("junkyard", "up")),
    "to-junction-south": (("street", "left"), ("station", "right"), ("site", "up")),
}


def make_prints():
    """Shape both scripts with the bundled Hind font, entirely offline."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    PRINTS.mkdir(parents=True, exist_ok=True)
    random = Random(176)

    def rows(name, lines, bg, fg, width=1024, row_height=224):
        height = row_height * len(lines)
        im = Image.new("RGB", (width, height), bg)
        draw = ImageDraw.Draw(im)
        draw.rectangle((12, 12, width - 13, height - 13), outline=fg, width=7)
        for i, (hi, en, arrow) in enumerate(lines):
            start = i * row_height
            if i:
                draw.line((21, start, width - 22, start), fill=fg, width=4)
            if arrow:
                angle = {"up": 0, "right": math.pi / 2, "left": -math.pi / 2}[arrow]
                outline = ((0, -49), (44, -3), (14, -3), (14, 52), (-14, 52), (-14, -3), (-44, -3))
                draw.polygon([(93 + x * math.cos(angle) - y * math.sin(angle),
                               start + row_height * .5 + y * math.cos(angle) + x * math.sin(angle))
                              for x, y in outline], fill=fg)
            centre = (width + 125) / 2 if arrow else width / 2
            room = width - (190 if arrow else 80)
            for word, size, y in ((hi, 89, .29), (en, 62, .73)):
                while True:
                    font = ImageFont.truetype(str(FONT), size, layout_engine=ImageFont.Layout.RAQM)
                    left, top, right, bottom = draw.textbbox((0, 0), word, font=font)
                    if right - left <= room:
                        break
                    size -= 2
                draw.text((centre - (left + right) / 2, start + row_height * y - (top + bottom) / 2),
                          word, font=font, fill=fg)
        # Slightly chipped enamel around the edges. Keep the lettering clear.
        for _ in range(170):
            x, y = random.randrange(width), random.randrange(height)
            if min(x, y, width - x, height - y) < 34:
                draw.line((x, y, x + random.randrange(1, 7), y), fill="#827463", width=1)
        im.save(PRINTS / f"{name}.png")

    signs = {
        "platform": ("#ecc45c", "#29231b"),
        "house": ("#526051", "#f7edca"),
        "site": ("#d49540", "#25262b"),
        "junkyard": ("#714737", "#f1e7bd"),
        "office": ("#e8ddbe", "#254451"),
        "hall": ("#803b36", "#f7e9c8"),
    }
    for name, (hi, en) in DESTINATIONS.items():
        rows(name, [(hi, en, None)], *signs.get(name, ("#3a5368", "#f7eed8")))
    for name, (hi, en, bg, fg) in SHOPS.items():
        rows(name, [(hi, en, None)], bg, fg)
    for name, directions in GUIDES.items():
        labels = {**DESTINATIONS, "station": ("रेलवे स्टेशन", "RAILWAY STATION")}
        rows(name, [(*labels[key], arrow) for key, arrow in directions], "#205443", "#f1edde", row_height=194)
    rows("station-road", [("स्टेशन रोड", "STATION ROAD", None)], "#285945", "#f7eed8")

    # Store tar cuts, surface repairs, dust and faded markings in four channels at world scale.
    maps = [Image.new("L", (2700, 2040)) for _ in range(4)]
    painter = [ImageDraw.Draw(channel) for channel in maps]

    def xy(axis, u, v):
        x, y = (u, v) if axis == "x" else (v, u)
        return (x + 45) * 30, (34 - y) * 30

    for axis, a, b, c, d in ROAD_CUTS:
        outline = [(a, c), (a + .18, c - .06), (b - .23, c - .03), (b, c + .09),
                   (b - .14, d), (b - .45, d + .04), (a + .7, d - .07), (a, d - .18)]
        painter[0].polygon([xy(axis, *p) for p in outline], fill=random.randint(148, 222))
    for _ in range(168):
        axis = "x" if random.random() < .66 else "y"
        s = random.uniform(-44, 44) if axis == "x" else random.choice((-1, 1)) * random.uniform(6.3, 32.9)
        half = 4.55 if axis == "x" else 3.10
        t = random.choice((-1, 1)) * random.uniform(half - 1.67, half + .04)
        az = random.uniform(-.32, .32)
        length, width = random.uniform(.22, 1.69), random.uniform(.07, .38)
        outline = []
        for j in range(10):
            angle = j * math.tau / 10
            a = length * math.cos(angle) * random.uniform(.72, 1.3)
            b = width * math.sin(angle) * random.uniform(.53, 1.38)
            outline.append(xy(axis, s + a * math.cos(az) - b * math.sin(az), t + a * math.sin(az) + b * math.cos(az)))
        channel = random.choice((0, 1, 1, 2, 2, 2))
        painter[channel].polygon(outline, fill=random.randint(70, 205))
    for axis, a, b, half in (("x", -45, 45, 4.55), ("y", -34, -5.92, 3.1), ("y", 5.92, 34, 3.1)):
        for side in (-1, 1):
            marks = [a + i * (b - a) / 160 for i in range(161)]
            inner = [xy(axis, m, side * (half - random.uniform(.10, .44))) for m in marks]
            outer = [xy(axis, m, side * (half + .35)) for m in reversed(marks)]
            painter[2].polygon(inner + outer, fill=125)

    def paint(axis, a, b, c, d):
        outline = [(a, c), (b - .03, c + .01), (b, d - .012), (a + .05, d)]
        painter[3].polygon([xy(axis, *p) for p in outline], fill=random.randint(151, 223))
        for _ in range(round((b - a) * (d - c) * 550)):
            x, y = xy(axis, random.uniform(a, b), random.uniform(c, d))
            painter[3].ellipse((x - 1.5, y - .9, x + 1.5, y + .9), fill=random.randint(60, 125))

    for side in (-1, 1):
        for j, s in enumerate(range(9, 42, 5)):
            if side > 0 or j != 2:
                a, b = sorted((side * s, side * (s + random.uniform(1.05, 1.95))))
                paint("x", a, b, -.056, .056)
        for j in range(8):
            y = -3.72 + j * 1.06
            a, b = sorted((side * 6.9, side * (8.1 + random.uniform(-.13, .18))))
            paint("x", a, b, y, y + random.uniform(.26, .43))
        for j in range(6):
            x = -2.69 + j * 1.0
            a, b = sorted((side * 5.65, side * 6.58))
            paint("y", a, b, x, x + .32)
    Image.merge("RGBA", [channel.filter(ImageFilter.GaussianBlur(radius)) for channel, radius
                         in zip(maps, (.72, 1.35, 2.45, .54))]).save(ROAD_MASK)


def build_scene():
    import bpy
    from mathutils import Matrix, Vector
    import place_kit as kit
    from facades import Opening, Panel, city_block, masonry, paste_ups
    from place_kit import box, mesh, part, surface

    random = Random(71627)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    road_width, lane_width = 4.55, 3.1
    obstacles = []
    selected_files = {}
    material_cache, model_cache = {}, {}

    def scan(name, folder, tint, tile, dirt=.45, gain=1):
        mat = surface(name, folder, tint, tile, dirt=dirt, gain=gain)
        tree = mat.node_tree
        bump = next(node for node in tree.nodes if node.type == "BUMP")
        position = next(node for node in tree.nodes if node.type == "NEW_GEOMETRY").outputs["Position"]
        grain = tree.nodes.new("ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value = 47
        grain.inputs["Detail"].default_value = 2.1
        bump.inputs["Distance"].default_value = .011
        tree.links.new(position, grain.inputs["Vector"])
        tree.links.new(grain.outputs["Fac"], bump.inputs["Height"])
        return mat

    def steel(name, tint):
        return surface(name, tint=tint, rough=.72, dirt=.33, metal=.12)

    def simple(name, tint):
        return surface(name, tint=tint, dirt=.48)

    asphalt = scan("Granular tar and wheel wear", "asphalt_01", (.81, .77, .72), 2.4, .35, .96)
    shoulders = scan("Sandy shoulder with aggregate", "dirt_floor", (.66, .58, .48), 3.4, .39)
    paving = scan("Uneven sidewalk", "concrete_pavement", (.72, .68, .6), 3, .5)
    concrete = scan("Worn concrete", "dirty_concrete", (.75, .72, .64), 2.5, .5)
    bricks = scan("Burnt clay brick", "red_brick_03", (.75, .61, .54), 2.5, .5)
    corrugated = scan("Oxidised corrugation", "rusty_corrugated_iron", (.63, .67, .63), 2.7, .43)
    kerbs = [scan("Kerb stone", "dirty_concrete", c, 1.3, .41) for c in ((.86, .83, .74), (.24, .23, .21))]
    tar = simple("Drain silt", (.052, .044, .035))
    damp = surface("Standing gutter water", tint=(.077, .087, .074), rough=.31, dirt=.13)
    black = steel("Dark iron", (.061, .078, .077))
    glass = surface("Smoky glass", tint=(.083, .124, .14), rough=.34, dirt=.15)
    pale = simple("Faded cream enamel", (.63, .56, .39))
    teal = steel("Petrol blue steel", (.105, .227, .247))
    oxide = steel("Oxide red primer", (.31, .13, .084))
    blue = steel("Studio panel blue", (.096, .171, .287))
    timber = simple("Dark timber window frames", (.16, .105, .067))

    tree = asphalt.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    base = shader.inputs["Base Color"].links[0].from_socket
    pos = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    coords = tree.nodes.new("ShaderNodeMapping")
    coords.inputs["Scale"].default_value = (1 / 90, 1 / 68, 1)
    coords.inputs["Location"].default_value = (.5, .5, 0)
    world_mask = tree.nodes.new("ShaderNodeTexImage")
    world_mask.image = bpy.data.images.load(str(ROAD_MASK))
    world_mask.image.colorspace_settings.name = "Non-Color"
    world_mask.image.alpha_mode = "CHANNEL_PACKED"
    world_mask.extension = "EXTEND"
    masks = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(pos, coords.inputs["Vector"])
    tree.links.new(coords.outputs[0], world_mask.inputs["Vector"])
    tree.links.new(world_mask.outputs[0], masks.inputs[0])

    def road_scan(name, tile, tint):
        kit.credit(kit.PH / name, name)
        scan_at = tree.nodes.new("ShaderNodeMapping")
        scan_at.inputs["Scale"].default_value = (1 / tile,) * 3
        tree.links.new(pos, scan_at.inputs["Vector"])
        photo = tree.nodes.new("ShaderNodeTexImage")
        photo.image = bpy.data.images.load(str(kit.PH / name / f"{name}_Diffuse.jpg"), check_existing=True)
        photo.projection = "BOX"
        tree.links.new(scan_at.outputs["Vector"], photo.inputs["Vector"])
        return kit.blend(tree, 1, photo.outputs["Color"], tint, "MULTIPLY")

    dark_tar = kit.blend(tree, 1, base, (.66, .65, .63), "MULTIPLY")
    old_tar = road_scan("road_damaged_2", 3.6, (.8, .77, .72))
    dust = road_scan("dirt_floor", 2.7, (.59, .56, .53))
    color = kit.blend(tree, masks.outputs["Red"], base, dark_tar)
    color = kit.blend(tree, masks.outputs["Green"], color, old_tar)
    color = kit.blend(tree, masks.outputs["Blue"], color, dust)
    color = kit.blend(tree, world_mask.outputs["Alpha"], color, road_scan("dirty_concrete", 1, (1.20, 1.14, .97)))
    tree.links.new(color, shader.inputs["Base Color"])

    def block(name, x0, x1, y0, y1, z0, z1, mat, group):
        return part(box(name, (x0, y0, z0), (x1, y1, z1), mat), group)

    def floor(name, points, height, mat, group):
        return part(mesh(name, [(x, y, height) for x, y in points], [tuple(range(len(points)))], mat), group)

    def rect(name, x0, x1, y0, y1, z, mat, group):
        return floor(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, mat, group)

    def load(name, pick=None):
        if name not in model_cache:
            choices = kit.load(name, {pick} if pick else None)
            model_cache[name] = choices[pick] if pick else next(iter(choices.values()))
        return model_cache[name]

    def slum(name, height=None, limit=1200):
        if name not in model_cache:
            model_cache[name] = kit.model(name, height, limit)
            source = kit.USED[name]
            source["author"] = "AtlasKits"
            selected_files[name] = [LIBRARY / "slum" / f"SM_F05_{name}.glb"]
        return model_cache[name]

    def place(asset, at, yaw, scale, group, limit=None):
        return part(kit.put(asset, at, yaw, scale, limit), group)

    def rod(name, start, end, radius, material, group, sides=6):
        delta = Vector(end) - Vector(start)
        middle = Vector(start).lerp(Vector(end), .5)
        rotation = delta.to_track_quat("Z", "Y")
        verts = [middle + rotation @ Vector((radius * math.cos(k * math.tau / sides),
                                             radius * math.sin(k * math.tau / sides), sign * delta.length / 2))
                 for sign in (-1, 1) for k in range(sides)]
        faces = [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)]
        faces += [tuple(reversed(range(sides))), tuple(range(sides, sides * 2))]
        return part(mesh(name, verts, faces, material), group)

    def along(axis, s, t):
        return (s, t) if axis == "x" else (t, s)

    def strip(axis, start, end, inner, outer, z, mat, group, name):
        a, b = along(axis, start, inner), along(axis, end, outer)
        return rect(name, min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), z, mat, group)

    def kerb_block(axis, start, end, inner, outer, z0, z1, mat, name):
        a, b = along(axis, start, inner), along(axis, end, outer)
        return block(name, min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), z0, z1, mat, "sidewalk")

    # The base remains continuous under the irregular tar, drain channels and ramps.
    for x0, x1, y0, y1 in ((-52, 52, -46, -8), (-52, 52, -8, 8), (-52, 52, 8, 46)):
        rect("Compacted earth", x0, x1, y0, y1, -.17, shoulders, "sidewalk")
    for axis, start, end, half, depth in (
        ("x", -45, 45, road_width, 7.95),
        ("y", -34, -road_width, lane_width, 5.9),
        ("y", road_width, 34, lane_width, 5.9),
    ):
        count = math.ceil((end - start) / 4)
        stations = [start + (end - start) * i / count for i in range(count + 1)]
        wiggle = [(random.uniform(-.19, .2), random.uniform(-.16, .18))
                  if axis == "y" or abs(s) > 8 else (0, 0) for s in stations]
        wiggle[0] = wiggle[-1] = (0, 0)
        for i, (a, b) in enumerate(zip(stations, stations[1:])):
            kl, kr = wiggle[i]
            jl, jr = wiggle[i + 1]
            p = [along(axis, a, -half + kl), along(axis, b, -half + jl),
                 along(axis, b, half + jr), along(axis, a, half + kr)]
            # Keep the road and branch surfaces at the same height through the junction.
            floor("Laid asphalt", p if axis == "x" else p[::-1], 0, asphalt, "ground")
        for sign in (-1, 1):
            intervals = [(-45, -5.9), (5.9, 45)] if axis == "x" else [(start, end)]
            for a, b in intervals:
                for i in range(math.ceil((b - a) / 2.2)):
                    lo = a + i * 2.2
                    hi = min(b, lo + 2.2)
                    if hi - lo < .06:
                        continue
                    inset = sign * (half + .32)
                    lip = sign * (half + .61)
                    far = sign * depth
                    strip(axis, lo, hi, sign * (half - .22), inset, -.033, shoulders, "sidewalk", "Dusty broken verge")
                    main_crossing = axis == "x" and any(lo - .1 < s < hi + .1 for s in ((-27, 20) if sign > 0 else (-20, 27)))
                    if main_crossing or i % 4 != 1 or hi - lo < .55:
                        kerb_block(axis, lo, hi, inset, lip, -.125, .045, paving, "Covered storm drain")
                    else:
                        strip(axis, lo, hi, inset, lip, -.11, tar, "sidewalk", "Open storm drain")
                        kerb_block(axis, lo + .24, hi - .14, inset + sign * .04, lip - sign * .04, -.113, -.091, damp, "Water in drain")
                    kerb_block(axis, lo, hi, lip, lip + sign * .16, -.13, .11, kerbs[(i // 2) % 2], "Roadside kerb")
                    strip(axis, lo, hi, lip + sign * .16, far, .105, paving, "sidewalk", "Uneven concrete sidewalk")
                    if not main_crossing and i % 6 == 2 and hi - lo > .90:
                        for j in range(10):
                            q = lo + .23 + j * .062
                            strip(axis, q, q + .029, inset, lip, .051, black, "sidewalk", "Gutter slot")

    for dx in (-1, 1):
        for dy in (-1, 1):
            a, b = sorted((dx * (lane_width + .77), dx * 5.9))
            edge, join = dy * (road_width - .27), dy * road_width
            coords = [(a, edge, .009), (b, edge, .009), (b, join, .105), (a, join, .105)]
            part(mesh("Sloped curb return", coords, [(0, 1, 2, 3) if dy > 0 else (3, 2, 1, 0)], paving), "sidewalk")
    rect("Coaching lane beyond the arch", -51.5, -45, -3.05, 3.05, 0, asphalt, "ground")

    def frontage(name, x, y, yaw, wall_group="fronts"):
        """Local u points right and depth points away from the street."""
        cx, sx = round(math.cos(yaw)), round(math.sin(yaw))

        def point(u, d, h):
            return x + u * cx - d * sx, y + u * sx + d * cx, h

        def solid(label, a, b, d0, d1, z0, z1, mat, group=wall_group):
            p, q = point(a, d0, z0), point(b, d1, z1)
            return part(box(f"{name} / {label}", tuple(min(i, j) for i, j in zip(p, q)),
                            tuple(max(i, j) for i, j in zip(p, q)), mat), group)

        def plate(key, a, b, d, z0, z1):
            if key not in material_cache:
                material = surface(key, dirt=0)
                tree = material.node_tree
                image = tree.nodes.new("ShaderNodeTexImage")
                image.image = bpy.data.images.load(str(PRINTS / f"{key}.png"), check_existing=True)
                shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
                tree.links.new(image.outputs["Color"], shader.inputs["Base Color"])
                tree.links.new(image.outputs["Color"], shader.inputs["Emission Color"])
                shader.inputs["Emission Strength"].default_value = .42
                material_cache[key] = material
            verts = [point(u, depth, h) for depth in (d, d + .051)
                     for u, h in ((a, z0), (b, z0), (b, z1), (a, z1))]
            faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
            board = part(mesh(key, verts, faces, material_cache[key], [(0, 0), (1, 0), (1, 1), (0, 1)]), "signs")
            board.data.materials.append(black)
            for face in board.data.polygons[1:]:
                face.material_index = 1
            for fraction in ((.5,) if key == "station-road" else (.14, .86)):
                u, h = a + (b - a) * fraction, z0 + (z1 - z0) * .47
                solid("Sign mount", u - .055, u + .055, d + .045, d + .34, h - .035, h + .035, black, "signs")

        def asset(item, u, d, h, scale=1, group="props", limit=None, turn=0):
            return place(item, point(u, d, h), yaw + turn, scale, group, limit)

        def collision(a, b, d0, d1):
            p, q = point(a, d0, 0), point(b, d1, 0)
            obstacles.append([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, abs(p[0] - q[0]), abs(p[1] - q[1])])

        return point, solid, plate, asset, collision

    wall_colors = ((.88, .7, .49), (.53, .71, .66), (.78, .51, .45), (.69, .73, .65), (.72, .65, .61), (.71, .61, .38))
    plaster = [scan(f"Faded plaster {i}", "worn_plaster_wall", tint, 3.65, .37, 1.44) for i, tint in enumerate(wall_colors)]
    exposed_brick = masonry((.78, .69, .62), scan="red_brick_03", tile=1.25, weather=.22)
    notices = [simple("Faded paper", tint) for tint in ((.58, .47, .34), (.52, .54, .46), (.32, .42, .45))]
    shutter = load("rollershutter_door", "rollershutter_door")
    awning = slum("Awning_Tin_Shop_3m", limit=740)
    tank = slum("Tank_Water_Black_500L", limit=380)
    canopy = slum("Plant_Banana_Clump", limit=650)
    laundry = slum("Laundry_Line_Clothes_3m", limit=660)
    benches = slum("Bench_Plank_On_Bricks", limit=360)
    ac = load("exterior_aircon_unit")
    crates = load("plastic_crate_02")
    carton = load("cardboard_box_01")
    plant = slum("Plant_Tin_Sword", limit=300)

    def window(solid, x, base, size, frame, deep=0):
        a, b = x - size / 2, x + size / 2
        solid("Window recess", a - .08, b + .08, deep - .06, deep + .03, base - .07, base + 1.12, frame)
        solid("Window glass", a, b, deep - .073, deep - .061, base, base + 1.06, glass)
        for bar in (a + .15, x, b - .15):
            solid("Window grille", bar - .014, bar + .014, deep - .11, deep - .075, base, base + 1.06, black)
        solid("Window sill", a - .17, b + .17, deep - .17, deep, base - .09, base - .035, concrete)

    def shop(x, y, yaw, width, index, key=None, service=False):
        name = key or "Residential and service frontage"
        point, solid, plate, asset, collision = frontage(name, x, y, yaw, "overhead")
        half = width / 2
        depth = random.uniform(4, 7.2)
        floors = 1 if service else (2 + (index % 5 == 0))
        height = 3.24 + (floors - 1) * 2.55
        mat = plaster[index % len(plaster)] if not service else (bricks if index % 3 else concrete)
        facade = masonry(wall_colors[index % len(plaster)], tile=2.85, weather=.42)
        # Recess the ground floor behind the piers and support the upper floor over it.
        solid("Back of premises", -half, half, 1.03, depth, .07, height, mat, "overhead")
        solid("Backing behind the window reveals", -half, half, .24, 1.04, 3.05, height, mat, "overhead")
        def panel(label, a, b, d, z, top, group="fronts"):
            return Panel(f"{name} / {label}", point(a, d, z)[:2], point(b, d, z)[:2], z, top, group)

        upper = panel("upper", -half, half, 0, 3.05, height, "overhead")
        span = min(1.08, width * .21)
        openings = [Opening(half + u - span / 2, half + u + span / 2, h, h + 1.06, .19)
                    for level in range(floors - 1) for h in (.68 + level * 2.55,)
                    for u in (-width * .25, width * .23)]
        upper.render(facade if not service else mat, openings=openings, brick=exposed_brick, detail="middle")
        for hole in openings:
            upper.window(hole, glass, timber if index % 3 else teal, concrete,
                         shade=index % 3 != 0, grille=False, bevel=False)
        if floors > 1:
            upper.services(oxide if index % 3 == 0 else pale, black, teal)
        for u in (-half, half):
            start, end = ((.24, 0) if u < 0 else (0, .24))
            reveal = Panel(f"{name} / gable edge", point(u, start, 3.05)[:2],
                           point(u, end, 3.05)[:2], 3.05, height, "overhead")
            reveal.render(facade if not service else mat, detail="far")
            a, b = sorted((u, u + math.copysign(.11, u)))
            solid("Gable drain bracket", a, b, 1.51, 1.66, .44, .56, black, "overhead")
            solid("Gable drain bracket", a, b, 1.51, 1.66, height - .54, height - .42, black, "overhead")
            edge = u + math.copysign(.04, u)
            rod("Gable rainwater pipe", point(edge, 1.58, .17), point(edge, 1.58, height + .02),
                .034, oxide, "overhead")
        solid("Soffit over recessed shop", -half, half, 0, .244, 3.05, 3.10, concrete)
        for a, b in ((-half, -half + .28), (half - .34, half), (half - .94, half - .81)):
            solid("Shop pier return", a, b, -.02, 1.025, .07, 3.045, plaster[(index + 1) % len(plaster)], "overhead")
            pier = panel("shop pier", a, b, -.039, .07, 3.045)
            pier.render(facade, detail="middle")
            pier.solid("Pier shoe", -.012, b - a + .013, .01, .28, -.041, .018, concrete)
        corner = panel("shop services", half - .34, half, -.039, .07, 3.045)
        if index % 2 == 0:
            corner.services(oxide, glass, black)
        else:
            paste_ups(corner, (.035, 1.05), notices[:1])
        solid("Entrance plinth", -half, half, -.34, 1.05, .105, .19, concrete, "sidewalk")
        collision(-half, half, -.18, depth + .75)
        if key in ("tea", "ration", "repair", "spares"):
            solid("Shop counter", -half + .42, half - 1.18, .29, .88, .2, .94, timber)
            for j in range(3):
                solid("Stock shelf", -half + .4, half - 1.12, .65, 1.045, 1.16 + j * .39, 1.24 + j * .39, timber)
                for k in range(round(width / .34)):
                    u = -half + .47 + k * .28
                    if u < half - 1.22:
                        w, h = random.uniform(.12, .24), random.uniform(.11, .28)
                        wrapper = random.choice((pale, teal, oxide, plaster[4]))
                        base = 1.24 + j * .39
                        if (k + j + index) % 4 == 0:
                            scale = (w / carton[1][0], .19 / carton[1][1], h / carton[1][2])
                            asset(carton, u + w / 2, .74, base, scale, limit=72)
                        else:
                            solid("Stock on shelves", u, u + w, .63, .86, base, base + h, wrapper, "props")
            for u in (-half + .68, -half + 1.18):
                asset(crates, u, -.38, .105, .8, limit=340)
                collision(u - .2, u + .2, -.59, -.17)
        else:
            wide = max(.85, width - 1.36)
            asset(shutter, -.28, .22, .19, (wide / shutter[1][0], 1, 2.33 / shutter[1][2]), "props", 300)
        if key and index % 3 != 1:
            asset(awning, -.12, -.35, 2.14, ((width - .22) / awning[1][0], .84, .49), "overhead")
        if key:
            plate(key, -half + .20, half - .23, -.10, 2.67, 3.24)
        solid("Roof slab", -half - .12, half + .1, -.18, depth + .1, height - .18, height + .05, concrete, "overhead")
        solid("Parapet", -half, half, -.05, .18, height + .05, height + .63, mat, "overhead")
        solid("Parapet coping", -half - .025, half + .025, -.085, .21, height + .63, height + .70, concrete, "overhead")
        if floors > 1:
            for level in range(floors - 1):
                h = 3.73 + level * 2.55
                if index % 3 == 0:
                    solid("Continuous cantilevered balcony", -half + .21, half - .22, -.87, 0, h - .26, h - .12, concrete)
                    solid("Balcony handrail", -half + .22, half - .24, -.866, -.813, h + .72, h + .78, black)
                    for bar in range(11):
                        u = -half + .25 + (width - .51) * bar / 10
                        solid("Balcony grille", u, u + .024, -.857, -.828, h - .13, h + .75, black)
            if index % 2:
                asset(ac, half - .62, -.19, 3.57, .72, "overhead", 390)
            if index % 3:
                asset(tank, width * .2, depth * .55, height + .03, .94, "overhead")
            if index % 6 == 2:
                asset(laundry, -.24, .67, height + .03, .88, "overhead")
        if index % 4 == 1 and not service:
            asset(plant, half - .65, -.44, .12, .84, limit=300)

    # Market frontages sit on the two sidewalks. Lower workshops lead to the yard.
    market = (
        (-36.7, 7.95, 0, 5.6, "tea"), (-31.6, 8.12, 0, 3.8, "printing"),
        (-19.75, 8.11, 0, 5.9, "dairy"), (-12.95, 7.82, 0, 6.1, "ration"), (-7.65, 8.17, 0, 3.55, None),
        (8.15, 8.05, 0, 4.6, "sewing"), (13.1, 8.13, 0, 4.7, None),
        (27.7, 8.03, 0, 4.65, "paint"), (33.35, 8.17, 0, 5.7, None), (38.85, 7.9, 0, 4.4, None),
        (-37, -8, math.pi, 6, "repair"), (-30.3, -7.87, math.pi, 6.6, None),
        (-25.6, -8.28, math.pi, 2.6, None), (-13.9, -8.04, math.pi, 7.2, "spares"), (-7.8, -8.15, math.pi, 4.3, None),
        (8.35, -8.07, math.pi, 4.55, None), (14.3, -8.0, math.pi, 6.8, "printing"), (20.05, -8.13, math.pi, 4.25, None),
        (33.9, -8.08, math.pi, 4.55, "dairy"), (39, -8.16, math.pi, 5.1, None),
    )
    for index, (x, y, yaw, width, key) in enumerate(market):
        shop(x, y, yaw, width, index, key)
    for index, y in enumerate((-26.4, -20.65, -15, -9.37, 9.3, 15.1, 20.7, 26.2)):
        for side in (-1, 1):
            selected = ("spares" if index == 1 else "repair" if index == 2 else None) if side < 0 else None
            shop(side * (5.92 + .14 * (index % 2)), y, -side * math.pi / 2,
                 5.35, index + (1 if side < 0 else 3), selected, service=y < 0)

    # The deep blocks close gaps behind the playable frontage while retaining its irregular building line.
    for x0, x1, y0, y1 in ((-42, -6.3, -30, -9.1), (6.3, 42, -30, -9.1),
                            (-42, -6.3, 9.1, 30), (6.3, 42, 9.1, 30)):
        obstacles.append([(x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0])

    def doors(key, x, y, yaw, width, material, accent):
        point, solid, plate, asset, collision = frontage(key, x, y, yaw, "overhead")
        half = width / 2
        opening = {"platform": 2.15, "site": 1.9, "junkyard": 1.9, "street": 2.45}.get(key, 1.34)
        height = {"platform": 6.6, "street": 4.52, "site": 4.3, "junkyard": 3.45, "house": 6.15}.get(key, 5.55)
        if key == "street":
            # The lane continues through the arch and turns around the building behind it.
            solid("Arch soffit", -half, half, .83, 3.05, 3.08, height, material)
            solid("Alley wall at bend", -.65, half, 5.45, 6.35, .09, 4.08, plaster[3])
            solid("Far coaching frontage", -half - 1, -.55, 8.42, 9.10, .12, 5.0, plaster[1])
            solid("Far doorway", -3.22, -1.49, 8.34, 8.43, .12, 2.42, teal)
            solid("Alley shop awning", -.53, 2.39, 4.81, 5.45, 2.7, 2.79, concrete)
            solid("Steps around the lane", -.54, 2.47, 5.02, 5.45, .08, .19, concrete)
        elif key == "platform":
            # The station join samples the south return by its exact corners and part name.
            corners = [point(u, d, z) for u in (-half, half) for d in (.83, 4.2) for z in (.12, height)]
            source = [corners[i] for i in kit.BOX[1]]
            part(mesh("Station join paint source", source, [(0, 1, 2, 3)], material), "fronts")
            part(mesh("Station recess shell", corners, kit.BOX[:1] + kit.BOX[2:], material), "overhead")
        else:
            solid("Recess back", -half, half, .83, 4.2, .12, height, material)
        gate_plaster = {"street": 5, "house": 1, "office": 3, "hall": 0}
        for i in (-1, 1):
            a, b = sorted((i * opening, i * half))
            pillar, edge = sorted((i * (opening - .29), i * (opening + .1)))
            solid("Door pillar", pillar, edge, -.35, .08, .105, min(height, 3.36), accent)
            if key in ("platform", "junkyard"):
                split = 3.29
                solid("Lower front wings", a, b, -.004, .86, .14, split, material, "overhead")
                solid("Upper front wings", a, b, -.004, .86, split, height, material)
            else:
                finish = (masonry(wall_colors[gate_plaster[key]], tile=3.25, weather=.45)
                          if key in gate_plaster else material)
                solid("Wing backing", a, b, .23, .86, .14, height, material)
                start, end = point(a, -.004, 0)[:2], point(b, -.004, 0)[:2]
                wing = Panel(f"{key} wing", start, end, .14, 3.28, "fronts")
                upper = Panel(f"{key} upper wing", start, end, 3.28, height, "overhead", seed=wing.seed)
                upper_finish = (masonry(wall_colors[gate_plaster[key]], tile=3.25, weather=.19)
                                if key in gate_plaster else material)
                upper.render(upper_finish, detail="middle")
                if key in ("site", "street"):
                    holes = ()
                else:
                    span = min(1.05, wing.width - .15)
                    holes = (Opening((wing.width - span) / 2, (wing.width + span) / 2, 1.1, 2.16, .19),)
                wing.render(finish, openings=holes, brick=exposed_brick if key in gate_plaster else None)
                for hole in holes:
                    wing.window(hole, glass, accent, concrete, shade=False)
                for u, start, end in ((a, .23, -.004), (b, -.004, .23)):
                    jamb = Panel(f"{key} wing return", point(u, start, 0)[:2],
                                 point(u, end, 0)[:2], .14, height, "overhead")
                    jamb.render(material, detail="far")
                solid("Wing coping", a, b, -.02, .235, height, height + .062, accent)
                solid("Wing footing", a, b, -.024, .234, .049, .151, concrete)
                if key in ("street", "hall") and i > 0:
                    paste_ups(wing, (.42, .69), notices[:2] if wing.width > 1.7 else notices[:1])
            if key == "platform":
                window(solid, i * (half + opening) / 2, 1.24, min(1.05, half - opening - .15), accent)
            if key in ("street", "office", "hall"):
                edge = i * (half - .27)
                rod("Entry service conduit", point(edge, -.038, .31), point(edge, -.038, height - .33),
                    .022, black, "fronts", 8)
                solid("Conduit junction box", edge - .085, edge + .085, -.135, .008, 1.53, 1.78, accent)
        if key != "street":
            solid("Entrance step", -opening, opening, -.47, .87, .105, .20, concrete)
        solid("Lintel", -half, half, -.12, .86, 2.9, 3.28, accent)
        solid("Canopy", -opening - .67, opening + .67, -1.02, .07, 2.85, 2.99, accent)
        if key in ("house", "junkyard", "site", "hall"):
            for j in range(20):
                u = -opening + (2 * opening) * j / 19
                solid("Gate bar", u - .016, u + .016, .43, .47, .21, 2.64, black)
            solid("Gate rail", -opening, opening, .412, .487, 1.04, 1.113, black)
            solid("Gate rail", -opening, opening, .412, .487, 2.32, 2.387, black)
        if key in ("office", "studio", "platform"):
            for j in range(4):
                a = -opening + j * opening / 2
                solid("Recessed door glazing", a + .026, a + opening / 2 - .026, .475, .526, .22, 2.66, glass)
            solid("Glazing rail", -opening, opening, .438, .49, 1.02, 1.08, accent)
        if key == "platform":
            # Railway entrance. The higher brick centre rises over the side ticket windows.
            solid("Ticket hall cornice", -half - .10, half + .10, -.23, .21, 5.12, 5.30, pale)
            for u in (-half + 1.28, half - 1.28):
                window(solid, u, 5.35, 1.45, black)
            solid("Station parapet", -half - .14, half + .14, -.27, .13, 6.58, 6.86, pale)
            solid("Station service flashing", -half, half, .06, 4.29, 6.50, 6.63, concrete)
            for u in (-half + .17, half - .35):
                solid("Brick pilaster edging", u, u + .19, -.16, .21, .23, 5.12, pale)
        elif key == "site":
            columns = (-half + .45, -half / 2, half / 2, half - .50)
            for i, u in enumerate(columns):
                d = .05 if i in (0, len(columns) - 1) else .28
                solid("Exposed concrete column", u - .15, u + .16, d - .11, d + .11, .12, 5.9, concrete)
                for bar in (-.11, .09):
                    a, b = point(u + bar, d, 5.9), point(u + bar, d + .025, 6.55)
                    rod("Column starter bar", a, b, .014, oxide, "overhead", 5)
            solid("Unfinished lintel beam", -half + .23, half - .30, .02, .56, 5.15, 5.46, concrete)
            solid("Rough brick infill", -half + .47, -half / 2, .17, .48, 4.22, 4.95, bricks)
            solid("Rough brick infill", half / 2, half - .47, .17, .48, 4.22, 4.64, bricks)
        elif key == "junkyard":
            for j in range(19):
                u = -half + width * j / 18
                solid("Dented fence rib", u - .035, u + .035, -.095, -.02, .18, 2.48, accent)
        elif key == "house":
            for u in (-half + .57, half - .51):
                asset(plant, u, -.34, .135, 1.08)
            solid("Residential balcony", -half + .31, half - .31, -.73, .32, 4.53, 4.68, accent)
            for j in range(17):
                u = -half + .36 + (width - .72) * j / 16
                solid("Residential balcony grille", u - .012, u + .012, -.695, -.654, 4.67, 5.39, teal)
            solid("Residential balcony top rail", -half + .31, half - .31, -.72, -.62, 5.38, 5.44, teal)
            window(solid, 0, 4.86, 1.38, teal, deep=.16)
        elif key == "studio":
            for j in range(7):
                u = -half + .35 + j * (width - .7) / 6
                solid("Studio cladding seam", u - .017, u + .017, -.045, -.012, 3.35, 5.37, black)
            solid("Studio roof line", -half, half, -.11, .1, 5.18, 5.47, blue)
        centre = min(width / 2 - .20, 3.67 if key == "platform" else 2.63)
        sign_y = 3.30 if key != "platform" else 3.43
        plate(key, -centre, centre, -.285, sign_y, sign_y + centre * (.38 if key == "platform" else .41))
        collision(-half, half, -.10, 4.4)

    doors("street", -42.25, 0, math.pi / 2, 9.80, plaster[5], pale)
    doors("platform", 42.25, 0, -math.pi / 2, 11.2, bricks, pale)
    doors("site", 0, 31.1, 0, 10.7, concrete, oxide)
    doors("junkyard", 0, -31.1, math.pi, 10.65, corrugated, oxide)
    doors("house", -27, 8.02, 0, 5.15, plaster[1], pale)
    doors("office", 20, 8.07, 0, 8.25, plaster[3], teal)
    doors("studio", 27, -8.04, math.pi, 8.95, blue, pale)
    doors("hall", -20, -8.04, math.pi, 8.15, plaster[0], oxide)

    # Continuing boundary walls hide the cut at each end. The planted gaps break up the rooflines.
    for x, y, yaw, start, wall, coping in (
        (-42.27, 0, math.pi / 2, 4.88, plaster[2], pale),
        (42.27, 0, -math.pi / 2, 5.58, bricks, pale),
        (0, 31.15, 0, 5.34, bricks, concrete),
        (0, -31.15, math.pi, 5.31, corrugated, oxide),
    ):
        point, solid, _, asset, _ = frontage("End boundary", x, y, yaw)
        for sign in (-1, 1):
            a, b = sorted((sign * start, sign * 16.0))
            solid("Boundary wall between lots", a, b, -.071, .39, -.18, 2.46, wall, "overhead")
            boundary = Panel("Boundary wall between lots", point(a, -.09, 0)[:2],
                             point(b, -.09, 0)[:2], -.18, 2.46, "overhead")
            material = masonry((.77, .7, .58)) if wall == plaster[2] else wall
            boundary.render(material, detail="middle", brick=exposed_brick if wall == plaster[2] else None)
            solid("Boundary wall coping", a, b, -.15, .43, 2.46, 2.58, coping, "overhead")
            for p in range(4):
                u = sign * (start + p * 2.8 + .18)
                solid("Boundary pilaster", u - .12, u + .12, -.17, .28, -.16, 2.58, coping, "overhead")
            asset(canopy, sign * (start + 2.15), .87, .21, (1.54, 1.52, 1.88), "overhead")
            asset(canopy, sign * (start + 4.65), 1.34, .06, (1.37, 1.4, 1.63), "overhead", turn=.86)

    for key, x, y, yaw in (("eastbound", -8.9, -5.6, -math.pi / 2),
                            ("westbound", 8.65, 5.7, math.pi / 2),
                            ("to-junction-north", -4.7, 8.66, math.pi),
                            ("to-junction-south", 4.76, -8.65, 0)):
        point, solid, plate, _, collision = frontage("Wayfinding", x, y, yaw)
        for u in (-.83, .83):
            rod("Galvanised signpost", point(u, .09, .11), point(u, .09, 3.22), .043, black, "sidewalk")
            collision(u - .07, u + .07, .02, .17)
        plate(key, -1.13, 1.13, -.008, 1.96, 3.28)
    point, solid, plate, _, collision = frontage("Road name", -34.2, 6.1, 0)
    solid("Road name post", -.044, .044, .04, .11, .11, 2.31, black, "sidewalk")
    plate("station-road", -.96, .96, 0, 1.91, 2.36)
    collision(-.075, .075, .01, .16)

    # Thin concrete poles, service drops and roof details. Wire spans stay above head height.
    pole = load("modular_electricity_poles", "pole_large")
    pole_parts = kit.load("modular_electricity_poles", {"connection_large_01", "fuse_02"})
    posts = [(-39.0, -6.15), (-24.2, -5.83), (-10.0, -6.55), (8.15, -6.13), (18.8, -6.05),
             (34.0, -5.82), (35.45, 6.21), (12.4, 6.84), (-10.7, 6.43), (-22.15, 6.42),
             (-4.55, 14.6), (-4.25, 26.2), (4.42, -15.5), (4.36, -26.2)]
    links = [(i, i + 1) for i in range(9)] + [(8, 10), (10, 11), (3, 12), (12, 13), (2, 8)]
    for i, (x, y) in enumerate(posts):
        place(pole, (x, y, .11), 0, (.87, .87, 7.02 / pole[1][2]), "overhead", 420)
        place(pole_parts["connection_large_01"], (x, y, 6.7), math.pi / 2, .86, "overhead", 650)
        if i % 2 == 0:
            place(pole_parts["fuse_02"], (x, y + .13, 5.46), 0, .87, "overhead", 360)
        obstacles.append([x, y, .32, .32])
    wires = []
    for i, j in links:
        a, b = posts[i], posts[j]
        for off, h in ((-.24, 6.7), (0, 6.92), (.25, 6.74), (.06, 6.04)):
            wires.append(((a[0], a[1] + off, h), (b[0], b[1] + off, h), random.uniform(.35, .94)))
    for x, y in posts:
        near = abs(y) < 9
        sx, sy = (x + random.uniform(-3, 2), math.copysign(8.19, y)) if near else (math.copysign(6.22, x), y - 2.1)
        for h in (4.0, 5.13):
            wires.append(((x, y + .11, 6.03), (sx, sy, h), random.uniform(.25, .54)))
    part(kit.wires(wires, thickness=.014, mat=black), "overhead")

    # Older rooflines remain varied behind the market.
    city = kit.model("skyline", 13, 1550)
    for x, y, yaw in ((-35, 49, .5), (35, 50, -.28), (-47, -38, .9), (47, -34, .35), (52, 27, .31), (-52, 23, .7)):
        place(city, (x, y, -2.55), yaw, random.uniform(.7, 1.2), "skyline")
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(12):
                x = sx * random.uniform(11, 43)
                y = sy * random.uniform(15, 39)
                z = random.uniform(4.8, 11.9)
                if abs(y) > 14:
                    w, d = random.uniform(3.5, 7), random.uniform(3.8, 6.1)
                    city_block("Distant road flats", (x - w, y - d, -.1), (x, y, z), detail=i % 4 == 0,
                               facing=("south" if sy > 0 else "north", "east" if sx < 0 else "west"),
                               tint=tuple(.36 * c for c in wall_colors[(i + sx + sy) % len(wall_colors)]))
                    if i % 4 == 1:
                        place(tank, (x - 1, y - .7, z), 0, 1.12, "skyline")
    for x, y in ((-25, 24), (30, -22), (28, 21)):
        mast_top = 18.7 if x == 28 else 13.1
        rod("Rooftop antenna", (x, y, 6), (x, y, mast_top), .048, black, "skyline")
        for h in (mast_top - .66, mast_top - .31):
            rod("Aerial element", (x - .87, y -.55, h), (x + .87, y + .55, h), .022, black, "skyline", 4)

    # Parked at the kerb with room left to approach every door.
    auto = kit.detailed_vehicle("auto", "parked", "near")
    station_auto = kit.detailed_vehicle("auto", "station", "far")
    bike = kit.detailed_vehicle("motorcycle", "side-street", "near")
    kerb_bike = kit.detailed_vehicle("motorcycle", "kerb", "far")
    scooter = kit.detailed_vehicle("scooter", "road", "near")
    far_scooter = kit.detailed_vehicle("scooter", "road-far", "far")
    car = kit.detailed_vehicle("car", "road", "near")
    for name, asset, x, y, yaw, width, depth, limit in (
        ("Auto rickshaw", auto, -31.9, -3.56, .11, 2.7, 1.36, None),
        ("Station auto", station_auto, 32.0, 3.51, math.pi, 2.7, 1.37, None),
        ("Scooter", far_scooter, -16.2, 3.89, .12, 1.86, .69, 2600),
        ("Scooter", scooter, 13.1, -3.73, 3.09, 1.84, .7, 2600),
        ("Motorcycle", kerb_bike, -33.9, 4.08, .08, 2.02, .91, 5200),
        ("Motorcycle", bike, -2.35, -18.9, math.pi / 2, .94, 2.0, 13400),
        ("Covered car", car, 2.17, 17.2, 0 if car[1][1] > car[1][0] else math.pi / 2, 1.85, 3.8, 2000),
    ):
        obj = place(asset, (x, y, .015), yaw, 1, "vehicles", limit)
        obj.name = name
        obstacles.append([x, y, width, depth])
    for x, y, yaw in ((-37.7, 6.91, 0), (19.7, -7.02, math.pi), (36.9, 7.21, 0), (-5.17, 21.2, math.pi / 2)):
        place(benches, (x, y, .11), yaw, .96, "props")
        obstacles.append([x, y, 1.35 if yaw != math.pi / 2 else .45, .47 if yaw != math.pi / 2 else 1.35])
    for name, x, y, size in (("Bags_Cement_Stack", 3.2, 29.1, .84), ("Bricks_Hollow_Stack", -3.37, 29.43, .9),
                              ("Bag_Trash_Tied", -5.13, -18.65, .9), ("Basin_Laundry_Pink", 36.3, -7.48, .75)):
        place(slum(name, limit=510), (x, y, .113), random.uniform(-1, 1), size, "props")
        obstacles.append([x, y, .72, .65])
    tyre = load("old_tyre")
    place(tyre, (-4.48, -26.2, .13), .4, .94, "props", 430)

    world = scene.world = bpy.data.worlds.new("Warm hazy sky fill")
    world.use_nodes = True
    background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value = (.69, .77, .89, 1)
    background.inputs["Strength"].default_value = .79
    sun = bpy.data.lights.new("Late morning sun", "SUN")
    sun.energy, sun.color, sun.angle = 3.15, (1, .9, .77), .094
    sun_obj = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(sun_obj)
    sx, up, sy = SPEC["effects"]["sun"]["to"]
    sun_obj.rotation_euler = Vector((sx, sy, up)).to_track_quat("-Z", "Y").to_euler()
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.exposure = math.log2(SPEC["exposure"])
    scene["fit_light"] = True
    scene.render.threads_mode, scene.render.threads = "FIXED", 5
    bpy.context.preferences.filepaths.save_version = 0
    for group in ("fronts", "skyline"):
        for obj in scene.objects:
            if obj.get("place_part") == group and obj.matrix_basis != Matrix.Identity(4) and obj.type == "MESH":
                obj.data = obj.data.copy()
                obj.data.transform(obj.matrix_basis)
                obj.matrix_basis = Matrix.Identity(4)

    # Credit the exact source files used by the bake as well as the shipped atlases.
    for key, row in kit.USED.items():
        roots = [p for p in (LIBRARY / key, kit.PH / key) if p.is_dir()]
        files = selected_files.get(key, [])
        for folder in roots:
            record = folder / "source.json"
            if record.is_file():
                terms = json.loads(record.read_text(encoding="utf-8")).get("licenseUrl", "")
                if terms:
                    row["licenseUrl"] = terms
                if terms.rstrip("/").endswith("/by/4.0"):
                    row["license"] = "CC-BY-4.0"
                elif terms.rstrip("/").endswith("/zero/1.0"):
                    row["license"] = "CC0-1.0"
            files.extend(f for f in folder.iterdir() if f.suffix in (".glb", ".gltf", ".bin"))
            files.extend(p for image in bpy.data.images
                         if image.filepath and (p := Path(bpy.path.abspath(image.filepath))).is_relative_to(folder)
                         and p.is_file())
            textures = folder / "textures"
            if textures.is_dir():
                files.extend(p for p in textures.iterdir() if p.is_file())
        row["sha256"] = {p.relative_to(LIBRARY).as_posix(): sha256(p.read_bytes()).hexdigest()
                         for p in sorted(set(files))}
        if row["license"] == "Fab Standard License":
            row["licenseUrl"] = "https://www.fab.com/eula"
    sources = list(kit.USED.values()) + [dict(
        name="Hind", author="Indian Type Foundry", license="OFL-1.1", url="https://github.com/itfoundry/hind",
        modifications="Typeset original Hindi and English road signs, rasterized and baked",
        sha256={"public/fonts/Hind-SemiBold.ttf": sha256(FONT.read_bytes()).hexdigest()},
    )]
    count = {}
    for o in scene.objects:
        if o.type == "MESH":
            name = o["place_part"]
            count[name] = count.get(name, 0) + kit.tris(o)
    print("SOURCE TRIANGLES BEFORE VEHICLE/PROP LODS", sum(count.values()), count, flush=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    kit.finish("road", [-41.83, 41.83, -30.83, 30.83], obstacles, SPEC["spawn"], SPEC["exits"][0]["at"],
               {"top": [.42, .60, .79], "horizon": [.91, .82, .64]}, sources=sources, chapter="01–08")


VIEWS = {
    "coaching-approach": ((-38.2, 0, 1.65), (-14, .4, 2.4), 25),
    "coaching-gate": ((-34.6, -.5, 1.65), (-42, 0, 2.85), 24),
    "junction": ((-12.2, -1.15, 1.65), (0.5, -.6, 2.6), 22),
    "wayfinding": ((-14.4, -3.75, 1.65), (-8.8, -5.6, 2.5), 40),
    "railway-approach": ((30.7, -.35, 1.65), (42.1, 0, 3.0), 26),
    "construction-lane": ((.6, 17.2, 1.65), (0, 31, 2.85), 25),
    "scrap-lane": ((-.6, -18.8, 1.65), (0, -31.1, 2.3), 25),
    "house": ((-29.1, 1.0, 1.65), (-26.4, 8.0, 2.65), 26),
    "office": ((18.6, .75, 1.65), (20, 8.1, 2.65), 26),
    "studio": ((26, -.1, 1.65), (27.0, -8.1, 2.65), 26),
    "hall": ((-18.8, -.9, 1.65), (-20, -8.0, 2.6), 26),
    "market-shopfront": ((-16.55, 6.2, 1.65), (-14, 7.82, 2.45), 23),
    "station-service-return": ((40.7, 3.2, 1.65), (44.1, 5.6, 4.0), 24),
}


if __name__ == "__main__":
    if "--signs" in sys.argv:
        make_prints()
    else:
        build_scene()
