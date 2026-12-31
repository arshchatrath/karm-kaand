"""Runs inside Blender; called by coaching.py. Slims the building, swaps in our materials, dresses the street."""
import json
import math
from pathlib import Path
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

source, out, MODE, *requested_views = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = Path(source), Path(out)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coaching_export import OBSTACLES, WALK
from place_kit import BOX, USED, box, credit, detailed_vehicle, islands, load, mesh, model, part, put, shade, sign_material, surface, tris, vehicle, wires
from facades import Opening, Panel, masonry

random.seed(1729)
scene = bpy.context.scene



def slim(o, mat):
    """Window bars and railings become plain boxes; screws, hinges and handles go."""
    verts, faces = [], []
    for _, lo, hi in zip(*islands(o)):
        size = np.sort(hi - lo)
        if size[2] < .09 or (size[2] < .2 and size[1] < .06):
            continue
        k = len(verts)
        if size[1] < .06 and hi[2] - lo[2] == size[2] and hi[1] < -6:  # an upright bar on the front: two faces, edge towards the street
            verts += [(x, y, z) for x, y in ((lo[0], hi[1]), ((lo[0] + hi[0]) / 2, lo[1]), (hi[0], hi[1])) for z in (lo[2], hi[2])]
            faces += [(k, k + 2, k + 3, k + 1), (k + 2, k + 4, k + 5, k + 3)]
            continue
        verts += [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        faces += [tuple(k + i for i in f) for f in BOX]
    mesh(o.name + "-slim", verts, faces, mat)
    bpy.data.objects.remove(o)


# ---------- materials ----------
# ---------- building ----------
credit(SRC / "coaching-building", "residential_building")
before = 0
wall = surface("wall", "painted_plaster_wall", (.98, .84, .6), 3, gain=1.25, dirt=.75)
trim = surface("trim", "dirty_concrete", (.47, .55, .45), 3, gain=1.3, dirt=.75)
stone = surface("stone", "dirty_concrete", (.75, .7, .62), 2, dirt=.6)
frame = surface("frame", tint=(.16, .1, .065), rough=.5, dirt=.4)
dark = surface("dark", tint=(.045, .045, .045), rough=.6, dirt=0)
glass = surface("glass", tint=(.022, .03, .033), rough=.07, dirt=0)
steel = surface("steel", tint=(.3, .29, .27), rough=.5, metal=.7, dirt=.5)
black = surface("black", tint=(.018, .018, .02), rough=.42, dirt=.3)
SWAP = {"Plaster": wall, "Plaster.001": trim, "Frame": frame, "Darkk": dark, "Roof": trim,
        "m.GlassReal.002": glass, "m.StoneTile.001": stone, "m.StoneTile.002": stone}
for o in list(scene.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)
for o in list(scene.objects):
    before += tris(o)
    o.modifiers.clear()
    if o.name in ("roof", "fence.003"):  # Indian roofs are flat, and the steps need no rail
        bpy.data.objects.remove(o)
    elif o.name.startswith(("fence", "frame")):
        slim(o, steel if o.name.startswith("fence") else dark if o.name == "frame.004" else frame)
    else:
        for s in o.material_slots:
            s.material = SWAP[s.material.name]
columns = sorted({round(float((a + b) / 2), 1) for _, l, h in [islands(bpy.data.objects["column"])] for a, b in zip(l[:, 0], h[:, 0])})
building = [o for o in scene.objects if o.type == "MESH"]
print("SLIM", before, "->", sum(map(tris, building)), "columns", columns, flush=True)

# ---------- roof ----------
box("slab", (-12.2, -8, 19.3), (12.2, 10, 19.5), trim)
for lo, hi in (((-12.4, -8.2, 19.4), (12.4, -8, 20.4)), ((-12.4, 9.9, 19.4), (12.4, 10.1, 20.4)),
               ((-12.4, -8.2, 19.4), (-12.2, 10.1, 20.4)), ((12.2, -8.2, 19.4), (12.4, 10.1, 20.4))):
    box("parapet", lo, hi, wall)
box("stair-head", (5, 1, 19.5), (10, 6, 22.3), wall)


def tank(x, y, z, r=.62, n=18, mat=None):
    """Compact ribbed tank for the small stands on the neighbouring roofs."""
    ring = [(0, r), (.12, r)] + [(.12 + .19 * i + d, r + e) for i in range(6) for d, e in ((.03, -.03), (.08, -.03), (.12, 0), (.19, 0))]
    top = ring[-1][0]
    ring += [(top + .12, r * .8), (top + .22, r * .4), (top + .22, r * .28), (top + .3, r * .28), (top + .3, 0)]
    verts = [(x + q * math.cos(a * math.tau / n), y + q * math.sin(a * math.tau / n), z + h) for h, q in ring for a in range(n)]
    faces = [(k * n + a, k * n + (a + 1) % n, k * n + n + (a + 1) % n, k * n + n + a) for k in range(len(ring) - 1) for a in range(n)]
    o = mesh("tank", verts, faces, mat or black)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


box("tank-base", (-10.6, -7.2, 19.5), (-6.6, -5.2, 21), wall)
roof_tank, tank_size = model("water-tank", 1.3)
dx, dy, yaw = (random.uniform(-.05, .05) for _ in range(3))
roof_tank.materials.clear()
roof_tank.materials.append(black)
put((roof_tank, tank_size), (-8.6 + dx, -6.2 + dy, 21), yaw,
    scale=(1, min(1, 1.85 / tank_size[1]), 1))
USED["water-tank"]["modifications"] = "Rescaled, replaced the original finish with unbranded black plastic, and baked into the street"


# ---------- signs ----------
def sign(name, x0, x1, z0, z1, y, depth=.12, tilt=0):
    o = mesh(name, [(x0, y, z0), (x1, y, z0), (x1, y - tilt, z1), (x0, y - tilt, z1)], [(0, 1, 2, 3)],
             sign_material(name), [(0, 0), (1, 0), (1, 1), (0, 1)])
    box(name + "-back", (x0 - .04, y + .01, z0 - .04), (x1 + .04, y + depth, z1 + .04), steel)
    return o


sign("main", -11.9, 11.9, 4.62, 6.15, -9.2)
sign("roof", -4.9, 4.9, 20.7, 23.64, -7.9)
for x in (-4.6, -1.6, 1.6, 4.6):
    box("leg", (x - .05, -7.78, 19.5), (x + .05, -7.68, 23.6), steel)
    box("brace", (x - .04, -7.7, 21.9), (x + .04, -6.2, 21.98), steel)
sign("banner-a", -1.95, -.5, 9.3, 16.55, -7.78, .03)
sign("banner-b", .5, 1.95, 9.3, 16.55, -7.78, .03)
bays = [(a + .35, b - .35) for a, b in zip(columns, columns[1:]) if b - a > 2]
for i, (a, b) in enumerate(bays[:4]):
    sign(f"shop-{i + 1}", a, b, 3.32, 4.02, -8.95)


# ---------- props ----------
ac = load("exterior_aircon_unit")
units = list(ac.values())
for x, y, z in ((-10.9, -6.5, 8.35), (-8.4, -6.5, 11.75), (10.6, -6.5, 8.35), (8.1, -6.5, 15.1), (10.9, -6.5, 11.75),
                (-3.35, -7.95, 8.35), (3.35, -7.95, 8.35), (-3.35, -7.95, 12), (3.35, -7.95, 15.2)):
    put(random.choice(units), (x, y, z), limit=430)
    box("bracket", (x - .42, y - .2, z - .05), (x + .42, y + .35, z), steel)
for z in (5.6, 8.9, 12.3, 15.6):
    for y in (-3, 3.5):
        put(random.choice(units), (-12.45, y, z), -math.pi / 2, limit=430)

shutter = load("rollershutter_door")
print("SHUTTER", {k: v[1].round(2) for k, v in shutter.items()}, flush=True)
worn = surface("shutter", "worn_shutter", (.55, .66, .75), 1.6, dirt=.7)
def rolling_shutter(x0, x1, y, z0, z1, face, material):
    """Rolled slats with a shallow seam and a projecting bottom rail."""
    count = round((z1 - z0) / .092)
    pitch = (z1 - z0) / count
    profile = [(z0, .028), (z0 + .038, .028)]
    for i in range(count):
        for fraction, depth in ((.45, .009), (.86, .009), (.96, -.004)):
            profile.append((z0 + (i + fraction) * pitch, depth))
    profile.append((z1, 0))
    verts = [(x, y + face * depth, z) for z, depth in profile for x in (x0, x1)]
    faces = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(profile) - 1)]
    mesh("shutter", verts, faces if face < 0 else [q[::-1] for q in faces], material)


for i in (1, 3):  # partially lowered shutters on the institute frontage
    if i < len(bays):
        a, b = bays[i]
        rolling_shutter(a - .2, b + .2, -7.75, .62 if i == 3 else 1.75, 3.4, -1, worn)

chair = next(iter(load("plastic_monobloc_chair_01").values()))
for x, y, r in ((3.2, -10.9, .4), (4.1, -11.1, -.5), (5, -10.8, 2.7)):
    put(chair, (x, y, .15), r, limit=1100)
bpy.context.view_layer.update()


def floor_at(x, y, top=2.0):
    """Height of whatever stands under this spot, so things rest on it."""
    hit, spot, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, top)), Vector((0, 0, -1)))
    return spot.z if hit else 0


shop_floor = floor_at(-9.35, -8.35)
print("SHOP FLOOR", round(shop_floor, 3), [round(floor_at(x, -8.3), 3) for x in (-7, 1, 3, 7)], flush=True)
carton = next(iter(load("cardboard_box_01").values()))
for x, y, z, r in ((-9.6, -8.42, 0, .2), (-9.1, -8.45, 0, -.4), (-9.4, -8.43, .33, .7)):
    put(carton, (x, y, shop_floor + z), r, limit=250)
power = load("power_box_01")
for i, x in enumerate((-12.05, 12.05)):
    put(next(iter(power.values())), (x, -9.3, 1.5), limit=430)

poles = load("modular_electricity_poles", {"pole_large", "connection_large_01", "fuse_02"})
POLES = [(-14.5, -12.6), (9.5, -12.6), (33, -12.6)]
for x, y in POLES:
    put(poles["pole_large"], (x, y, 0), scale=(1.4, 1.4, 1.15), limit=400)
    put(poles["connection_large_01"], (x, y, 7.2), math.pi / 2, 1.3, limit=1000)
    put(poles["fuse_02"], (x, y + .2, 5.6), limit=450)


runs = [((*a, z + d), (*b, z + d), random.uniform(.5, 1.1)) for a, b in zip(POLES, POLES[1:])
        for z in (7, 7.5, 8) for d in (-.12, 0, .1)]
runs += [((x, -12.6, random.uniform(6.6, 7.6)), (random.uniform(-11, 11), -9.1 if z < 8 else -7.8, z), random.uniform(.3, 1.2))
         for x in (-14.5, 9.5) for z in (4.3, 4.4, 4.4, 6.3, 6.4, 8, 8.1, 11.4)]
wires(runs, mat=black)
wires([((x, -7.8, 19.6), (x + random.uniform(-.6, .6), -7.8, z), 0) for x, z in ((-5.3, 8), (-5.35, 11), (5.3, 8.2), (5.4, 6.2))], mat=black)
for x in (-5.45, 5.55):
    box("pipe", (x - .055, -7.9, 6.2), (x + .055, -7.79, 19.4), surface("pvc", tint=(.42, .4, .35), dirt=.6))

# ---------- shop life ----------
tube = surface("tube", dirt=0)
light = next(n for n in tube.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
light.inputs["Emission Color"].default_value, light.inputs["Emission Strength"].default_value = (.85, .95, 1, 1), 14
for a, b in bays:
    box("tubelight", ((a + b) / 2 - .6, -8.3, 3.98), ((a + b) / 2 + .6, -8.24, 4.02), tube)
goods = [next(iter(load(n).values())) for n in ("plastic_crate_02", "wooden_crate_01")]
stool = next(iter(load("metal_stool_01").values()))
stock_sheet = sign_material("goods")
faded = next(n for n in stock_sheet.node_tree.nodes if n.type == "HUE_SAT")
faded.inputs["Saturation"].default_value, faded.inputs["Value"].default_value = .7, .66
timber = surface("timber", tint=(.24, .15, .085), dirt=.5)
bulb = surface("bulb", dirt=0)
glow = next(n for n in bulb.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
glow.inputs["Emission Color"].default_value, glow.inputs["Emission Strength"].default_value = (1, .72, .38, 1), 60
shop_tube = surface("shop-tube", dirt=0)
glow = next(n for n in shop_tube.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
glow.inputs["Emission Color"].default_value, glow.inputs["Emission Strength"].default_value = (.86, .95, 1, 1), 34


def packs(boxes, front):
    """Packets as one mesh. The label from the goods sheet faces the street, the plain edge of the label covers the rest."""
    verts, faces, uv = [], [], []
    for lo, hi, cell, *crop in boxes:
        k = len(verts)
        verts += [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        u, v = cell % 8 / 8, 1 - (cell // 8 + 1) / 8
        for i, f in enumerate(BOX):
            faces.append(tuple(k + j for j in f))
            corners = ((0, 0), (1, 0), (1, 1), (0, 1)) if i == 2 and front < 0 else ((1, 0), (1, 1), (0, 1), (0, 0)) if i == 3 and front > 0 else ((.03, .3), (.06, .3), (.06, .5), (.03, .5))
            if crop and front * (i - 2.5) > 0 and i in (2, 3):  # any stretch of the row of spines, either way round, or lying flat
                left, right, flat = crop[0]
                corners = [(left + (right - left) * (b if flat else a), a if flat else b) for a, b in corners]
            uv += [(u + (.004 + a * .992) / 8, v + (.004 + b * .992) / 8) for a, b in corners]
    o = mesh("goods", verts, faces, stock_sheet)
    o.data.uv_layers.new().uv.foreach_set("vector", [c for pair in uv for c in pair])
    return o


def stock(x0, x1, y, face, floor, top, kind, depth=1.2, counter=True):
    """The inside of a small shop: y is its back wall, face the way to the street, kind picks the goods."""
    f = lambda a, b: (min(y + face * a, y + face * b), max(y + face * a, y + face * b))
    levels = np.arange(floor + .5, top - .5, .46)
    boxes = []
    for z in (floor + .08, *levels):
        a, b = f(.01, .34)
        box("shelf", (x0 + .08, a, z - .03), (x1 - .08, b, z), timber)
        x = x0 + .12
        while x < x1 - .3:
            cell, same = kind * 16 + random.randrange(16), random.randint(1, 3)
            w, tall = random.uniform(.14, .3), random.uniform(.16, .36)
            if cell < 12:  # a run of book spines, or a pile lying down
                pile = random.random() < .28
                w, tall = (random.uniform(.19, .27), random.uniform(.12, .34)) if pile else (random.uniform(.12, .5), random.uniform(.2, .36))
                w = min(w, x1 - .12 - x)
                if w < .06:
                    break
                part_wide = min(1, (tall if pile else w) / .42)
                start = random.uniform(0, 1 - part_wide)
                ends = [start, start + part_wide][::random.choice((1, -1))]
                a, b = f(.06 + random.uniform(0, .05), random.uniform(.22, .31))
                boxes.append(((x, a, z), (x + w - .004, b, z + tall), cell, (*ends, pile)))
                x += w + random.choice((0, 0, 0, .01, .05, .16))
                continue
            elif kind == 0:
                w, same = random.uniform(.18, .24), 1
            for _ in range(same):
                if x + w > x1 - .12:
                    break
                a, b = f(.06, random.uniform(.24, .32))
                boxes.append(((x, a, z), (x + w - .008, b, z + tall), cell))
                x += w
            x += random.choice((.01, .02, .12, .3))
    for x in (x0 + .05, (x0 + x1) / 2, x1 - .05):
        a, b = f(0, .35)
        box("shelf", (x - .02, a, floor), (x + .02, b, top - .3), timber)
    if counter:
        xa, xb = x0 + .35, x1 - 1
        a, b = f(depth - .45, depth - .02)
        box("counter", (xa, a, floor), (xb, b, floor + .86), timber)
        a, b = f(depth - .48, depth + .01)
        box("counter", (xa - .03, a, floor + .86), (xb + .03, b, floor + .9), steel)
        x = xa + .1
        while x < xb - .3:
            w = random.uniform(.16, .28)
            a, b = f(depth - .34, depth - .1)
            boxes.append(((x, a, floor + .9), (x + w, b, floor + .9 + random.uniform(.08, .26)), kind * 16 + random.randrange(16)))
            x += w + random.uniform(.05, .5)
    packs(boxes, face)
    a, b = f(.42, .47)
    centre = (x0 + x1) / 2
    box("shop-light", (centre - .6, a, top - .16), (centre + .6, b, top - .11), shop_tube)
    if counter:
        light = bpy.data.lights.new("shop fluorescent", "AREA")
        light.shape, light.size, light.size_y = "RECTANGLE", 1.2, .05
        light.energy, light.color = 28, (.86, .95, 1)
        fixture = bpy.data.objects.new(light.name, light)
        fixture.location = (centre, (a + b) / 2, top - .17)
        scene.collection.objects.link(fixture)


stock(bays[0][0], bays[0][1], -7.8, -1, shop_floor, 3.3, 0, .95, counter=False)
if len(bays) > 2:
    stock(bays[2][0], bays[2][1], -7.8, -1, shop_floor, 3.3, 1, .95, counter=False)
    for x in (bays[2][0] + .7, bays[2][1] - .7):
        box("shop-bulb", (x - .035, -8.55, 3), (x + .035, -8.48, 3.09), bulb)
        box("shop-flex", (x - .006, -8.52, 3.09), (x + .006, -8.51, 3.4), black)
for i in range(9):
    put(random.choice(goods), (.9 + (i % 5) * .62, -8.35 + random.uniform(-.05, .05), shop_floor + .34 * (i // 5)), random.uniform(-.1, .1), limit=320)
for x, y in ((1.2, -10.9), (1.9, -11.2), (2.4, -10.7)):
    put(stool, (x, y, .15), random.uniform(0, 3), limit=520)

for name, x, y, yaw in (("xdggege", 2.6, -11.6, 0), ("xdhhdfp", -4.4, -10.9, .06), ("xfxibbe", 5.6, -9.9, .2), ("xf0kahv", -11.2, -10.2, 0)):
    piece = next(iter(load(name).values()))
    print("BAZAAR", name, piece[1].round(2), flush=True)
    put(piece, (x, y, .15), yaw, limit=1500)

# ---------- street ----------
car = detailed_vehicle("car", "road", "near")
put(car, (-8.2, -13.7, 0), math.pi / 2 if car[1][1] > car[1][0] else 0, limit=6500)


# ---------- vehicles ----------
rickshaw = detailed_vehicle("auto", "coaching", "near")
far_auto = detailed_vehicle("auto", "coaching-outer", "far")
bike = detailed_vehicle("motorcycle", "coaching", "near")
far_bike = detailed_vehicle("motorcycle", "coaching-outer", "far")
scooter = detailed_vehicle("scooter", "road-far", "far")
cycle = detailed_vehicle("bicycle", "coaching", "far")
# These placement limits keep the detailed meshes within the shared street and market budget.
for piece, x, y, yaw, limit in (
    (rickshaw, 6.6, -13.7, .04, None),
    (bike, -4.75, -13.35, 1.72, 10500),
    (scooter, -3.7, -13.3, 1.45, 3300),
    (cycle, -2.95, -13.25, 1.62, 1700),
    (cycle, 11.2, -12.75, .03, 1450),
    (far_auto, -13.5, -29.2, 3.1, 3500),
    (far_bike, 9.5, -29.4, 1.5, 3100),
):
    o = put(piece, (x, y, 0), yaw, limit=limit)
    o.name = "vehicle"


# Preserve the random sequence for the rest of the street after replacing the old market.
for _ in range(65):
    random.random()


def painted_ground():
    """The road and paving painted by coaching.py, laid over the world by position."""
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    t = m.node_tree
    add, link = (lambda kind: t.nodes.new("ShaderNode" + kind)), t.links.new
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    pos, at, data, bump = add("NewGeometry"), add("Mapping"), add("SeparateColor"), add("Bump")
    at.inputs["Scale"].default_value, at.inputs["Location"].default_value = (1 / 56, 1 / 26.4, 1), (.5, 33.4 / 26.4, 0)
    link(pos.outputs["Position"], at.inputs["Vector"])
    images = []
    for name in ("ground", "ground-data"):
        n = add("TexImage")
        n.image = bpy.data.images.load(str(SRC / "coaching-building" / "signs" / f"{name}.png"))
        link(at.outputs[0], n.inputs[0])
        images.append(n)
    images[1].image.colorspace_settings.name = "Non-Color"
    link(images[0].outputs[0], bsdf.inputs["Base Color"])
    link(images[1].outputs[0], data.inputs[0])
    link(data.outputs[0], bsdf.inputs["Roughness"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .8, .03
    link(data.outputs[1], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Emission Color"].default_value = (.098, .108, .116, 1)  # the bake looks straight down, so give water the sky it mirrors at eye level
    link(data.outputs[2], bsdf.inputs["Emission Strength"])
    return m


GROUND = painted_ground()
for x in range(-56, 56, 14):  # slabs, so the baked texture can give the ground its full resolution
    near = "ground" if -28 <= x < 28 else "rows"
    for y in (-30.2, -21.2):
        part(box("road", (x, y, -.2), (x + 14, y + 9, 0), GROUND), near)
    part(box("footpath", (x, -12.2, -.2), (x + 14, -7.9, .15), GROUND), near)
    part(box("footpath", (x, -33.4, -.2), (x + 14, -30.2, .15), GROUND), near)


def tilted(name, lo, hi, mat, lean):
    """A slab that has settled: a box, turned a little about its middle."""
    c = (Vector(lo) + Vector(hi)) / 2
    o = box(name, Vector(lo) - c, Vector(hi) - c, mat)
    o.location, o.rotation_euler = c, [random.gauss(0, k) for k in lean]
    return part(o, "ground")


KERB = [surface("kerb", "painted_plaster_wall", c, 1.1, dirt=.42, gain=g) for c, g in (((.9, .89, .85), 1.35), ((.075, .072, .07), 1))]
COVER = [surface("cover", "dirty_concrete", c, 1.7, dirt=.7) for c in ((.8, .76, .68), (.62, .59, .53), (.95, .9, .8))]
for i in range(93):
    x = -27.9 + i * .6
    tilted("kerb", (x + .006, -12.225 + random.uniform(-.012, .012), -.05), (x + .592, -12.02, .165 + random.uniform(-.012, .012)), KERB[i % 2], (.012, .012, .008))
for i in range(46):
    x = -27.9 + i * 1.2
    tilted("kerb", (x + .006, -30.38, -.05), (x + 1.19, -30.175, .165 + random.uniform(-.01, .01)), KERB[i % 2], (.01, .005, .004))
x = -27.9
while x < 27.2:  # the covered drain behind the kerb
    w, off = random.choice((.55, .62, .9)), random.random() < .16
    tilted("drain", (x + .012, -11.99, .08), (x + w - .012, -11.5, .158 + random.uniform(0, .008)), random.choice(COVER), (.03, .02, .03) if off else (.004, .004, .006))
    x += w
rubble = surface("rubble", "dirty_concrete", (.75, .68, .58), 1, dirt=.3)
verts, faces = [], []
for _ in range(120):  # loose stones round the broken tar
    cx, cy, a, b = random.choice(((-12.4, -18.6, 1.25, .75), (9.2, -24.2, 1.6, .7), (14.8, -15, .85, .5)))
    k, r, turn = random.uniform(0, 6.3), random.uniform(.012, .04), random.uniform(0, 6.3)
    d, n = random.uniform(.75, 1.7), len(verts)
    cx, cy = cx + a * d * math.cos(k), cy + b * d * math.sin(k)
    verts += [(cx + r * math.cos(turn + j * 1.57) * random.uniform(.7, 1.2), cy + r * math.sin(turn + j * 1.57) * random.uniform(.7, 1.2), 0) for j in range(4)] + [(cx, cy, r * random.uniform(.7, 1.2))]
    faces += [(n + j, n + (j + 1) % 4, n + 4) for j in range(4)]
part(mesh("rubble", verts, faces, rubble), "props")
WASTE = [surface("waste", tint=c, dirt=.3) for c in ((.62, .58, .5), (.45, .2, .12), (.2, .3, .42), (.55, .42, .2))]
for _ in range(22):  # crumpled wrappers and cups against the kerb
    x, y = random.uniform(-22, 22), random.choice((-12.32, -12.4, -12.55, -30.05, -9.3))
    r, z = random.uniform(.03, .06), .15 if y > -12 else 0
    points = [(x + r * random.uniform(.6, 1.1) * math.cos(a) * math.cos(b), y + r * random.uniform(.6, 1.1) * math.sin(a) * math.cos(b), z + r * .6 * (1 + math.sin(b))) for b in (-.6, .5) for a in np.arange(5) * 1.257]
    points.append((x, y, z + r * 1.2))
    part(mesh("waste", points, [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [(5 + i, 5 + (i + 1) % 5, 10) for i in range(5)], random.choice(WASTE)), "props")

signboards = [sign_material(f"side-{i}") for i in range(6)]
vijay_nagar_sign = sign_material("vijay-nagar")
adverts = [sign_material(f"wall-{i}", painted=True) for i in range(5)]
CLOTH = [surface("cloth", tint=c, rough=.95, dirt=.15) for c in ((.5, .09, .1), (.09, .17, .36), (.72, .68, .6), (.62, .4, .1), (.12, .3, .22), (.55, .3, .36), (.3, .32, .36))]
advert = 0  # which wall advert comes next


def washing(x0, x1, y, z, face):
    """Clothes over a balcony rail: soft folds, uneven hems."""
    x = x0
    while x < x1 - .5:
        w, h, wave = random.uniform(.45, .95), random.uniform(.55, 1.05), random.uniform(0, 6)
        w = min(w, x1 - x)
        n, k = 9, 5
        verts = [(x + w * (i / (n - 1)) + .03 * math.sin(j + wave), y + face * (.03 + (.015 + .05 * j / k) * math.sin(i * 1.5 + wave) + .03 * j / k),
                  z - h * j / (k - 1) * (1 + .05 * math.sin(i + wave))) for j in range(k) for i in range(n)]
        quads = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(k - 1) for i in range(n - 1)]
        o = mesh("cloth", verts, [q if face < 0 else q[::-1] for q in quads], random.choice(CLOTH))
        o.data.polygons.foreach_set("use_smooth", [True] * len(quads))
        x += w + random.uniform(.05, .35)


DOORS = [surface("door", tint=c, rough=.6, dirt=.7) for c in ((.05, .2, .19), (.3, .09, .06), (.08, .14, .28), (.25, .16, .07))]
TANKS = [black, surface("tank-blue", tint=(.05, .13, .3), rough=.5, dirt=.5), surface("tank-white", tint=(.6, .6, .56), rough=.5, dirt=.7)]
COOLER, DISH = model("cooler", .85, 420), model("dish", .95, 260)
curtain = [surface("curtain", tint=c, rough=.95, dirt=.4) for c in ((.3, .12, .1), (.16, .22, .3), (.42, .36, .25))]
lit = set()  # stock kinds already used, so shops side by side differ


def row(x0, x1, h, tint, y=-8, face=-1, detail=True):
    """One building: shops under an awning, flats above, a cluttered roof. face -1 looks down the street at us, 1 back at the coaching centre."""
    f = lambda d: y + face * d
    def slab(name, xa, xb, da, db, za, zb, mat):
        return box(name, (xa, min(f(da), f(db)), za), (xb, max(f(da), f(db)), zb), mat)
    def flat(name, xa, xb, d, za, zb, mat):
        quad = [(xa, f(d), za), (xb, f(d), za), (xb, f(d), zb), (xa, f(d), zb)]
        mesh(name, quad if face < 0 else [quad[1], quad[0], quad[3], quad[2]], [(0, 1, 2, 3)], mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    def bar(k, d, za, zb, mat):
        verts = [(x, f(e), z) for x, e in ((k - .012, d), (k, d + .024), (k + .012, d)) for z in (za, zb)]
        faces = [(0, 2, 3, 1), (2, 4, 5, 3)]
        mesh("grill", verts, faces if face < 0 else [q[::-1] for q in faces], mat)
    global advert
    side = surface("side", "painted_plaster_wall", tint, 3, dirt=.8, gain=1.2)
    scan, fade = random.choice(("painted_plaster_wall", "dirty_concrete")), [random.uniform(.6, 1.05) for _ in range(3)][0]
    base = surface("base", scan, [c * fade for c in tint], 2.5, dirt=.85, gain=1.1)
    slab("neighbour", x0, x1, -17, -.29, 2.85, h, side)
    start, end = ((x0, y), (x1, y)) if face < 0 else ((x1, y), (x0, y))
    elevation = Panel("Street facade", start, end, 2.85, h, "upper")
    finish = masonry(tuple(c * .96 for c in tint), scan="worn_plaster_wall", tile=1.65, weather=.36)
    brick = masonry((.7, .56, .46), scan="red_brick_03", tile=1.16, weather=.17)
    openings = []
    for xa, xb in ((x0, x0 + .065), (x1 - .065, x1)):
        slab("wall return", xa, xb, -.29, 0, 2.85, h, side)
    slab("neighbour", x0, x1, -17, -1.4, 0, 2.85, base)
    slab("floor", x0, x1, -1.4, .06, 0, .17, trim)
    slab("awning", x0 + random.uniform(0, .4), x1 - random.uniform(0, .4), 0, .9, 3.75, 3.87, trim)
    # roof: parapet, stair head, tanks, a dish, rods left for the floor that never came
    slab("parapet", x0 - .1, x1 + .1, -.12, .2, h - .15, h, trim)
    tall = random.choice((.5, .85, 1.05))
    slab("parapet", x0, x1, -.12, .03, h, h + tall, side)
    for x in (x0, x1 - .12):
        slab("parapet", x, x + .12, -17, 0, h, h + tall, side)
    roof = random.uniform(x0 + 1, x1 - 4)
    slab("stairs", roof, roof + 2.9, -5.6, -2.2, h, h + 2.5, side)
    slab("stairs", roof - .2, roof + 3.1, -5.8, -1.9, h + 2.5, h + 2.62, trim)
    tank(roof + 1.4, f(-3.6), h + 2.62, .6, 14, random.choice(TANKS))
    if detail:
        x = x0 + 1.2 if roof - x0 > (x1 - x0) / 2 else x1 - 1.6
        slab("stand", x - .75, x + .75, -2.1, -.7, h, h + 1.3, base)
        tank(x, f(-1.4), h + 1.3, .62, 14, random.choice(TANKS))
        put(DISH, (x + 1.5 if x < roof else x - 1.5, f(-.2), h + tall), random.uniform(-.6, .6) + (0 if face < 0 else math.pi))
        for x in np.arange(x0 + .3, x1, 3.9)[::2]:
            for a, b in ((0, 0), (.16, 0), (0, .16), (.16, .16)):
                slab("rods", x + a - .008, x + a + .008, -.3 - b, -.284 - b, h, h + random.uniform(1, 1.6), steel)
    wires([((x0 + .1, f(.08), z), (x1 - .1, f(.08), z + random.uniform(-.2, .2)), random.uniform(.06, .22)) for z in (4.25, 4.35, 4.42)], .012, black)
    pipe = random.uniform(x0 + .15, x0 + .5)
    slab("pipe", pipe, pipe + .1, .02, .12, .2, h, pvc)

    floors = np.arange(4.9, h - 1.8, 3.3)
    style = random.random()  # one builder per house: the same window all over, balconies as each family liked
    last = x0
    for x in np.arange(x0 + .5, x1 - 3.4, 3.9):
        slab("pier", last, x, -1.4, 0, 0, 2.85, base)
        if x - last > .28:
            slab("pier shoe", last + .02, x - .02, -.02, .043, .16, .46, trim)
            u = (last + x) / 2
            slab("meter box", u - .085, u + .085, -.012, .07, 1.47, 1.71, steel)
            slab("meter glass", u - .046, u + .046, .07, .074, 1.58, 1.65, glass)
            slab("electrical conduit", u - .012, u + .012, -.01, .032, 1.71, 2.71, pvc)
        last = x + 3.3
        near = detail and abs(x + 1.6) < 25
        use = random.random()
        if use < .62:
            # Give the bake a separate back face to sample for each opening.
            # On a long shared wall the samples can all land behind shelves or piers.
            slab("bay-back", x, x + 3.3, -1.4, -1.38, .16, 3.1, base)
            for edge in (x, x + 3.27):
                slab("bay-return", edge, edge + .03, -1.38, -.11, .16, 2.86, base)
        if use < .3 and detail:
            if near:
                kind = random.choice([k for k in (1, 1, 2, 3) if k not in lit] or [1])
                lit.clear()
                lit.add(kind)
                stock(x, x + 3.3, f(-1.36), face, .17, 2.82, kind, 1.36)
            else:
                stock(x, x + 3.3, f(-1.36), face, .17, 2.82, 1, 1.36, False)
        elif use < .62:
            z = random.choice((.17, .17, .17, .5))
            rolling_shutter(x, x + 3.3, f(-.08), z, 2.85, face, random.choice(SHUTTERS))
        else:
            slab("fill", x, x + 3.3, -1.4, 0, 0, 2.85, base)
            advert += 1
            if advert % 3:
                flat("wall-advert", x - .1, x + 3.2, .012, .35, 2.72, adverts[advert % 5])
            else:  # a front door with a step, a ventilator and a letter slot
                d = random.uniform(x + .3, x + 2)
                leaf = random.choice(DOORS)
                slab("door", d - .08, d + 1.1, .0, .05, .17, 2.4, frame)
                for k in (0, .52):
                    slab("door", d + k, d + k + .49, .05, .075, .2, 2.1, leaf)
                    for z in (.35, 1.2):
                        slab("door", d + k + .08, d + k + .41, .075, .09, z, z + .7, leaf)
                slab("door", d, d + 1.02, .05, .06, 2.14, 2.34, glass)
                slab("step", d - .2, d + 1.2, 0, .5, 0, .24, stone)
        if use < .62:
            board = signboards[advert_sign()]
            if face == -1 and y == -8 and abs(x + 28.8) < .01:
                board = vijay_nagar_sign
            flat("side-sign", x, x + 3.3, .95, 2.95, 3.65, board)
            slab("sign-back", x - .03, x + 3.33, .88, .945, 2.92, 3.68, steel)
        balcony = random.random() < .5
        for z in floors:
            wide = 1.6 if style < .6 else 1.15
            a = x + 1.6 - wide / 2
            left, right = (a - x0, a + wide - x0) if face < 0 else (x1 - a - wide, x1 - a)
            openings.append(Opening(left - .07, right + .07, z - 2.9, z + 1.55 - 2.85, .23))
            slab("pane", a - .07, a + wide + .07, -.28, -.23, z - .05, z + 1.55, glass)
            for k in (a - .06, a + wide / 2 - .03, a + wide):
                slab("frame", k, k + .06, -.23, -.19, z - .05, z + 1.55, frame)
            slab("sill", a - .12, a + wide + .12, -.21, .15, z - .12, z - .047, trim)
            if random.random() < .5:
                part_way = random.uniform(.3, .55) * wide
                slab("curtain", a + .02, a + part_way, -.215, -.20, z + .05, z + 1.45, random.choice(curtain))
            for k in np.arange(a, a + wide + .05, .23 if detail else .4):
                bar(k, .1, z - .05, z + 1.55, frame)
            slab("grill", a - .05, a + wide + .05, .1, .122, z + .72, z + .76, frame)
            slab("ledge", a - .25, a + wide + .25, 0, .55, z + 1.62, z + 1.7, trim)
            odd = random.random()
            if balcony and odd < .85:
                xa, xb, out = x + random.uniform(-.1, .4), x + random.uniform(2.7, 3.3), random.choice((.9, 1.05, 1.2))
                slab("ledge", xa, xb, 0, out, z - .55, z - .42, trim)
                if odd < .3:  # walled in
                    slab("ledge", xa, xb, out - .09, out, z - .42, z + .42, side)
                    for k in (xa, xb - .09):
                        slab("ledge", k, k + .09, 0, out, z - .42, z + .42, side)
                else:
                    slab("ledge", xa, xb, out - .06, out, z + .4, z + .45, steel)
                    for k in np.arange(xa, xb, .32):
                        bar(k + .012, out - .05, z - .42, z + .4, steel)
                if random.random() < .6:
                    washing(xa + .1, xb - .1, f(out + .02), z + .46, face)
            elif odd < .3 and detail:
                put(COOLER, (x + 1.6, f(.62), z - .3), 0 if face < 0 else math.pi)
                slab("bracket", x + 1.15, x + 2.05, .1, 1, z - .36, z - .3, steel)
            elif odd < .5:
                put(random.choice(units), (x + 3.05, f(.3), z - .2), 0 if face < 0 else math.pi, limit=320)
    slab("pier", last, x1, -1.4, 0, 0, 2.85, base)
    elevation.render(finish, openings=openings, brick=brick if detail else None,
                     detail="middle" if detail else "far")


def advert_sign(count=[0]):
    """Each shop sign in turn, so no two alike hang side by side."""
    count[0] += 1
    return count[0] * 5 % 6 if count[0] % 7 else count[0] % 6


pvc = surface("pvc", tint=(.42, .4, .35), dirt=.6)
SHUTTERS = [worn, surface("shutter", "worn_shutter", (.7, .5, .4), 1.6, dirt=.8), surface("shutter", "worn_shutter", (.45, .62, .5), 1.6, dirt=.8)]


def brick_house(x, y, face, turned, paint, plaster, scale=1.2):
    """The blue brick building by Fridqeir (CC BY), repainted. Our plaster takes the place of its graffiti; windows and doors stay."""
    data, _ = model("brick-building", 6.79 * scale)
    walls = [surface("brick", "red_brick_03", paint, 1.15, dirt=.36, gain=1.25),
             surface("band", "plastered_wall_04", plaster, 1.75, dirt=.82, gain=1.15), trim]
    first = len(data.materials)
    pictures = [next((n.image.name for n in m.node_tree.nodes if n.type == "TEX_IMAGE"), "") for m in data.materials]
    for m in walls:
        data.materials.append(m)
    uv = data.uv_layers.active.uv
    KEEP = {"0": ((.27, .05, .45, .37), (.575, .18, .72, .385), (.285, .56, .44, .785), (.57, .56, .725, .785)), "1": ((.285, .56, .435, .785), (.57, .56, .73, .785))}
    for p in data.polygons:
        picture = pictures[p.material_index].split(".")[0][-1:]
        u, v = np.mean([uv[i].vector[:] for i in p.loop_indices], 0)
        v = 1 - v
        if any(a < u < c and b < v < d for a, b, c, d in KEEP.get(picture, ())):
            continue
        z = p.center.z / scale
        p.material_index = first + (2 if picture not in KEEP or z > 5.95 or 2.95 < z < 3.3 else 0 if z > 3.2 else 1)
    yaw = (0 if face < 0 else math.pi) + (math.pi if turned else 0)
    out = 1 if turned == (face < 0) else -1  # which way along the model's y the street lies
    front = [(p.area, p.center.y * out) for p in data.polygons if p.normal.y * out > .9 and .5 < p.center.z < 3]
    depth = max(front)[1]
    put((data, None), (x, y - face * depth, 0), yaw)
    return (lambda d: y + face * d), walls[1]


junction = load("modular_electric_cables", {"cable_box_double"})["cable_box_double"]


def shopfronts(x0, f, face, items, plaster=None):
    """Shutters, adverts, signs and an awning fixed to a flat wall."""
    def flat(name, xa, xb, d, za, zb, mat):
        quad = [(xa, f(d), za), (xb, f(d), za), (xb, f(d), zb), (xa, f(d), zb)]
        mesh(name, quad if face < 0 else [quad[1], quad[0], quad[3], quad[2]], [(0, 1, 2, 3)], mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    def slab(name, xa, xb, da, db, za, zb, mat):
        box(name, (xa, min(f(da), f(db)), za), (xb, max(f(da), f(db)), zb), mat)
    if plaster:  # one continuous render coat over the hard-to-pack model slivers
        slab("render", x0 + .12, x0 + 9.1, -.02, .008, 0, 3.5, plaster)
        # A surface-mounted junction box and clipped conduits along the shop lintel.
        # All of this sits outside the walking area and above the existing signs.
        for offset, height in ((.22, 3.38), (4.55, 3.46)):
            x = x0 + offset
            slab("conduit", x, x0 + 8.97, .021, .046, height, height + .021, black)
            slab("conduit", x, x + .021, .021, .046, 2.75, height, black)
            put(junction, (x, f(.008 + junction[1][1] * .75), 2.72),
                0 if face < 0 else math.pi, 1.5, 440)
            for clip in np.arange(x + .35, x0 + 8.9, .9):
                slab("conduit-clip", clip, clip + .022, .015, .055, height - .012, height + .033, steel)
    for kind, at, wide, pick in items:
        x = x0 + at
        if kind == "advert":
            flat("wall-advert", x, x + wide, .015, .4, .4 + wide * .72, adverts[pick])
            continue
        slab("fill", x - .1, x + wide + .1, 0, .1, .15, 2.75, trim)
        rolling_shutter(x, x + wide, f(.13), .15, 2.65, face, SHUTTERS[pick % 3])
        for jamb in (x - .045, x + wide):
            slab("shutter-guide", jamb, jamb + .045, .10, .17, .15, 2.7, steel)
        centre = x + wide * .5
        slab("shutter-pull", centre - .065, centre + .065, .157, .187, .19, .225, steel)
        flat("side-sign", x, x + wide, .5, 2.8, 2.8 + wide * .211, signboards[pick])
        slab("sign-back", x - .03, x + wide + .03, .12, .49, 2.77, 2.83 + wide * .211, steel)


def rooftop(x, y, z, face, seed):
    """Tanks, a stair head and a dish for the brick houses."""
    box("stairs", (x - 3, y - 1.6, z), (x - .6, y + 1.6, z + 2.4), trim)
    tank(x + 1.4, y - face * -1.5, z, .62, 14, TANKS[seed % 3])
    tank(x + 2.8, y - face * -1.3, z, .55, 14, TANKS[(seed + 1) % 3])
    put(DISH, (x + .3, y + face * 3.4, z), .4 + (0 if face < 0 else math.pi))


def gable(x, y, way, z, wide, pick):
    """An advert painted on the bare side wall that shows over a lower neighbour. way is 1 when it faces +x."""
    a, b = (y - wide / 2, y + wide / 2) if way > 0 else (y + wide / 2, y - wide / 2)
    x += .02 * way
    mesh("wall-advert", [(x, a, z), (x, b, z), (x, b, z + wide * .72), (x, a, z + wide * .72)], [(0, 1, 2, 3)], adverts[pick], [(0, 0), (1, 0), (1, 1), (0, 1)])


gable(-9.3, -37.2, 1, 9.6, 5.6, 1)
gable(-22.7, -4.6, 1, 8.9, 4.2, 2)
had = set(scene.objects)
row(-41, -22.7, 12.5, (.75, .5, .42))
row(12.6, 24.6, 15.5, (.6, .72, .75))
row(34.9, 46, 10.6, (.84, .74, .5))
for x0, x1, h, tint in ((-41, -24, 11.8, (.85, .78, .5)), (-23.7, -9.3, 15.2, (.72, .74, .7)), (.9, 7, 11.9, (.8, .56, .44)),
                        (7.4, 24, 12.4, (.86, .66, .5)), (24.3, 41, 15.6, (.7, .6, .66))):
    row(x0, x1, h, tint, -33, 1)
f, plaster = brick_house(-17.6, -8, -1, True, (.95, .62, .5), (.86, .76, .55))
shopfronts(-22.2, f, -1, (("shutter", .35, 2.2, 3), ("advert", 2.9, 3.3, 1), ("shutter", 6.7, 2.2, 4)), plaster)
rooftop(-17.6, -3.4, 8.1, -1, 0)
f, _ = brick_house(29.7, -8, -1, False, (.36, 1.05, 1.9), (.8, .84, .78))
shopfronts(25.2, f, -1, (("shutter", 5.6, 2.8, 0),))
rooftop(29.7, -3.4, 8.1, -1, 1)
f, plaster = brick_house(-4.2, -33, 1, False, (1.15, 1.95, 1.9), (.62, .72, .62))
shopfronts(-8.8, f, 1, (("advert", .4, 3, 3), ("shutter", 3.7, 2.5, 1), ("shutter", 6.5, 2.4, 5)), plaster)
rooftop(-4.2, -37.6, 8.1, 1, 2)
gap = surface("gap", "dirty_concrete", (.5, .47, .42), 2.4, dirt=.9)
for x0, x1 in ((-23, -21.9), (-13.6, -11.9), (11.9, 12.9), (24.3, 25.9), (33.4, 35.2)):  # close the slits between houses, or the sky shows at ground level
    box("gap", (x0, -7.92, 0), (x1, -7.6, 7.4), gap)
for x0, x1 in ((-24.3, -23.4), (-9.6, -8), (-.4, 1.2), (6.7, 7.7), (23.7, 24.6)):
    box("gap", (x0, -33.6, 0), (x1, -33.38, 7.4), gap)
for x, turn, tint in ((-60, math.pi / 2, (.7, .74, .6)), (60, -math.pi / 2, (.8, .66, .52))):  # the road ends at a T junction
    old = set(scene.objects)
    row(-19, 19, 14.2 if x < 0 else 11.4, tint, detail=False)
    for o in set(scene.objects) - old:
        o.matrix_world = Matrix.Translation((x, -21, 0)) @ Matrix.Rotation(turn, 4, "Z") @ o.matrix_basis
# Close the sightline at the south-east junction behind the pavement.
# Leave a setback between the compound wall and the upper storeys.
corner_wall = surface("corner limewash", "plastered_wall_04", (.83, .75, .58), 2.2, dirt=.8)
corner_brick = surface("corner brick", "red_brick_03", (.72, .58, .47), 1.45, dirt=.55)
box("junction-tar", (56, -30.2, -.2), (60.1, -12.2, 0), GROUND)
box("junction-paving", (56, -33.4, -.2), (60.1, -30.2, .15), GROUND)
box("junction-paving", (56, -12.2, -.2), (60.1, -7.9, .15), GROUND)
box("compound-wall", (40.8, -34.4, -.2), (60.2, -33.1, 3.05), corner_wall)
box("compound-coping", (40.8, -34.5, 3.05), (60.2, -33, 3.2), trim)
for x in (43.1, 48.6, 54.5, 59.7):
    box("compound-pier", (x, -33.22, -.2), (x + .36, -32.94, 3.2), corner_wall)
box("corner-house", (43.0, -47, -.2), (59.6, -37, 8.7), corner_brick)
box("corner-parapet", (42.95, -37.24, 8.7), (59.65, -36.95, 9.3), corner_wall)
for x, z in ((45.1, 5.1), (49.3, 5.3), (55.4, 5.1)):
    box("corner-window-shade", (x - .21, -37.08, z + 1.4), (x + 1.51, -36.43, z + 1.52), trim)
    box("corner-window", (x, -37.04, z), (x + 1.3, -36.96, z + 1.31), dark)
    for bar_x in (x + .24, x + .51, x + .78, x + 1.05):
        box("corner-window-bar", (bar_x, -36.96, z), (bar_x + .025, -36.91, z + 1.31), steel)

for o in set(scene.objects) - had:
    if o.type in ("MESH", "CURVE") and o.name.split(".")[0] not in ("side-sign", "wall-advert"):
        part(o, "rows")
bpy.context.view_layer.update()


# Give the player-height fronts their own atlas. Deep floor slabs and the distant
# row volumes otherwise leave little room for the plaster pixels behind the stalls.
from coaching_export import exterior_group

for obj in tuple(scene.objects):
    if obj.type != "MESH":
        continue
    group = obj.get("place_part") or exterior_group(obj)
    if group not in {"rows", "shopfront"}:
        continue
    vertices = [obj.matrix_world @ Vector(point) for point in obj.bound_box]
    lo_x, lo_y, lo_z = map(min, zip(*vertices))
    hi_x, hi_y, hi_z = map(max, zip(*vertices))
    label = obj.name.split(".")[0]
    facing_lane = -9.55 <= lo_y <= -7.87 or -33.05 <= hi_y <= -31.52
    close_wall = (label != "gap" and lo_x >= -31 and hi_x <= 31 and facing_lane
                  and lo_z >= -.05 and hi_z - lo_z >= .25 and hi_z <= 3.6
                  and hi_y - lo_y <= 1.45)
    if close_wall or group == "shopfront":
        part(obj, "shopfront" if close_wall else "rows")


# ---------- skyline: light tower blocks by jungle_jim (CC BY), far behind the rows, in haze ----------
def skyline():
    credit(SRC / "skyline", "skyline")
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SRC / "skyline" / "skyline.glb"))
    new = [o for o in bpy.data.objects if o not in old]
    towers = {}
    for o in new:
        number = o.name.split(".")[0].rpartition("_")[2]
        if o.type == "MESH" and number.isdigit():
            key = next(k for k, last in enumerate((5, 8, 12, 15, 18, 22, 25, 28, 31)) if int(number) <= last)
            o.data.transform(o.matrix_world)
            towers.setdefault(key, []).append(o.data)
    for o in new:
        bpy.data.objects.remove(o)
    for m in {m for parts in towers.values() for me in parts for m in me.materials}:
        t = m.node_tree
        bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
        fade = t.nodes.new("ShaderNodeMix")
        fade.data_type = "RGBA"
        fade.inputs[7].default_value = (0, 0, 0, 1)
        where, high, haze = (t.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "SeparateXYZ", "MapRange"))  # thickest near the ground
        haze.inputs[1].default_value, haze.inputs[2].default_value, haze.inputs[3].default_value, haze.inputs[4].default_value = 12, 62, .84, .4
        t.links.new(where.outputs["Position"], high.inputs[0])
        t.links.new(high.outputs[2], haze.inputs[0])
        t.links.new(haze.outputs[0], fade.inputs[0])
        t.links.new(haze.outputs[0], bsdf.inputs["Emission Strength"])
        base = bsdf.inputs["Base Color"]
        if base.links:
            t.links.new(base.links[0].from_socket, fade.inputs[6])
        else:
            fade.inputs[6].default_value = base.default_value
        t.links.new(fade.outputs[2], base)
        for link in list(bsdf.inputs["Emission Color"].links):
            t.links.remove(link)
        bsdf.inputs["Emission Color"].default_value = (.56, .63, .72, 1)
        bsdf.inputs["Roughness"].default_value = 1
    for key, x, y, turn, size in ((0, -34, 105, .3, .8), (6, 6, 128, .1, .7), (1, 38, 118, -.2, .8), (4, 70, 140, 0, .75), (2, -78, 120, .2, .8), (3, 112, 95, -.5, .6),
                                  (4, -20, -150, 0, .8), (0, 22, -140, 2.8, .9), (2, -62, -142, 3.3, .8), (6, 48, -165, 3, .8), (1, -4, -170, 3.1, .9),
                                  (0, -150, -12, 1.4, .9), (6, -165, -48, 1.7, .8), (2, 150, -35, -1.5, .75), (4, 168, 2, 0, .8)):
        points = np.concatenate([[v.co[:] for v in me.vertices] for me in towers[key]])
        lo, hi = points.min(0), points.max(0)
        for me in towers[key]:
            o = bpy.data.objects.new("far", me)
            scene.collection.objects.link(o)
            o.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(size, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
            o.visible_shadow = o.visible_diffuse = False


skyline()

# ---------- footpath market ----------
from coaching import BAZAAR_SCAN_GROUPS
from coaching_export import BAZAAR_STALLS

FLOOR = .15
market_rng = random.Random(481)
scan_sizes = {key: density // 1024 for density, names in BAZAAR_SCAN_GROUPS.items() for key in names.split()}
scan_meshes, tinted_meshes = {}, {}
detail_scans = {"rlctbdhqx", "xdhhdfp", "xdwkber", "xdyibgr", "xfpkdhe"}
market_wood = surface("market worn timber", "wood_table_worn", (.73, .58, .43), .65, dirt=.7)
bamboo = surface("market bamboo", "wood_table_worn", (.84, .79, .45), .46, dirt=.42)
for material in (market_wood, bamboo):
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    bump = next(node for node in nodes if node.type == "BUMP")
    links.new(shader.inputs["Roughness"].links[0].from_socket, bump.inputs["Height"])
    bump.inputs["Distance"].default_value = .012
joint = surface("bamboo nodes", tint=(.27, .20, .092), rough=.76, dirt=.36)
jute = surface("tied jute", tint=(.24, .17, .09), rough=.85, dirt=.45)
stained_metal = surface("scale metal", tint=(.34, .31, .25), rough=.48, metal=.54, dirt=.54)


def scan(key, x, y, z, size, limit, yaw=0, tilt=(0, 0), tint=None, *, mesh_index=0):
    """Set measured dimensions in metres, with the lowest point at the display surface."""
    if key not in scan_meshes:
        scan_meshes[key] = list(load(key, maps=scan_sizes[key]).values())
        USED[key]["modifications"] = "Full PBR maps, resized, selectively retinted and reduced per instance, baked into Coaching Street"
    data, original = scan_meshes[key][mesh_index]
    if tint is not None:
        cache_key = key, mesh_index, tint
        if cache_key not in tinted_meshes:
            copy = data.copy()
            copy.materials[0] = data.materials[0].copy()
            copy.materials[0].node_tree.nodes["Scan tint"].inputs[2].default_value = (*tint, 1)
            tinted_meshes[cache_key] = copy
        data = tinted_meshes[cache_key]
    scale = tuple(w / d if w else 1 for w, d in zip(size, original))
    if key not in detail_scans and limit >= 120:
        limit = round(limit * .72)
    o = put((data, original), (x, y, z), yaw, scale, limit)
    o.name = "market-" + key
    if any(tilt):
        from mathutils import Euler
        o.rotation_euler = (*tilt, yaw)
        rotation = Euler((*tilt, yaw)).to_matrix() @ Matrix.Diagonal(scale)
        o.location.z -= min((rotation @ v.co).z for v in data.vertices)
    return o


def rod(name, start, end, radius, material, sides=7, rings=None):
    """Build a capped, tapered pole. Slightly wider rings describe the bamboo nodes."""
    start, end = Vector(start), Vector(end)
    axis = (end - start).normalized()
    u = axis.cross(Vector((0, 1, 0))).normalized()
    if u.length < .1:
        u = axis.cross(Vector((1, 0, 0))).normalized()
    v = axis.cross(u)
    rings = rings or [(0, 1), (1, .88)]
    vertices = [start.lerp(end, k) + (u * math.cos(a) + v * math.sin(a)) * radius * width
                for k, width in rings for a in (i * math.tau / sides for i in range(sides))]
    faces = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i)
             for j in range(len(rings) - 1) for i in range(sides)]
    faces += [tuple(reversed(range(sides))), tuple((len(rings) - 1) * sides + i for i in range(sides))]
    o = mesh(name, vertices, faces, material)
    if material == bamboo and len(rings) > 2:
        o.data.materials.append(joint)
        for i, polygon in enumerate(o.data.polygons[:-2]):
            polygon.material_index = int(i // sides % 3 == 1)
    return o


def pole(a, b, radius):
    count = max(1, int((Vector(b) - Vector(a)).length / .51))
    rings = [(0, 1)]
    for i in range(count):
        t = (i + .5) / count
        taper = 1 - .2 * t
        rings.extend(((t - .013, taper), (t, taper * 1.18), (t + .009, taper * 1.07)))
    rings.append((1, .77))
    return rod("bamboo tube", a, b, radius, bamboo, rings=rings)


def tarp_material(name, tint, rough=.63):
    m = surface(name, tint=tint, rough=rough, dirt=.69)
    t = m.node_tree
    shader = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Sheen Weight"].default_value = .15
    uv = t.nodes.new("ShaderNodeTexCoord")
    n = t.nodes.new("ShaderNodeTexNoise")
    t.links.new(uv.outputs["UV"], n.inputs["Vector"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 128, 3
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value, bump.inputs["Strength"].default_value = .018, .26
    t.links.new(n.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs[0], shader.inputs["Normal"])
    color = shader.inputs["Base Color"]
    mod = t.nodes.new("ShaderNodeMixRGB")
    mod.blend_type, mod.inputs[0].default_value = "MULTIPLY", .33
    t.links.new(color.links[0].from_socket, mod.inputs[1])
    t.links.new(n.outputs["Fac"], mod.inputs[2])
    t.links.new(mod.outputs[0], color)
    return m


def canopy(x, width, color, variation, front=2.22):
    """Bias-cut tarpaulin, side panel patches, rolled hems and lashings."""
    left, right = x - width * .48, x + width * .48
    y0, y1 = -10.67, -9.36
    palette = [tarp_material(f"awning {variation} {i}", tuple(k * f for k in color))
               for i, f in enumerate((1, .71, 1.14))]
    patch = tarp_material(f"repair {variation}", (.19, .17, .095) if variation % 2 else (.13, .15, .14))
    n, m = 24, 8

    def point(u, v):
        middle = math.sin(math.pi * u)
        pleat = (.012 * math.sin(u * 8 * math.pi + 2.3 * v + variation)
                 + .009 * math.sin(u * 15 * math.pi + v * 4.7)) * (.3 + .7 * (1 - v))
        return (left + (right - left) * u + .023 * math.sin(v * math.pi * 2 + u * 5),
                y0 + (y1 - y0) * v + .028 * middle * (1 - v) * math.cos(u * 20),
                front + v * (.37 + .05 * math.cos(u * math.pi + variation))
                - .12 * math.sin(v * math.pi * .82) * middle
                - .095 * middle * (1 - v) + pleat * (.25 + .75 * middle))

    def fabric(name, vertices, uv, rows, cols, material):
        quads = [(j * cols + i, j * cols + i + 1, (j + 1) * cols + i + 1, (j + 1) * cols + i)
                 for j in range(rows - 1) for i in range(cols - 1)]
        o = mesh(name, vertices, quads, material)
        layer = o.data.uv_layers.new()
        for loop in o.data.loops:
            layer.uv[loop.index].vector = uv[loop.vertex_index]
        for face in o.data.polygons:
            face.use_smooth = True
        shell = o.modifiers.new("Cloth thickness and rim", "SOLIDIFY")
        shell.thickness, shell.offset = .007, 0
        return o

    uv = [(i / n, j / m) for j in range(m + 1) for i in range(n + 1)]
    o = fabric("sagged awning", [point(*q) for q in uv], uv, m + 1, n + 1, palette[0])
    for mat in palette[1:] if variation == 2 else palette[1:2]:
        o.data.materials.append(mat)
    for p in o.data.polygons:
        col = p.index % n
        p.material_index = 1 if col in (0, 1, n - 2, n - 1) else 2 if variation == 2 and 8 <= col <= 12 else 0

    # A hanging folded hem has thickness, a changing drop and daylight around each tie.
    uv = [(i / n, k) for k in (0, 1) for i in range(n + 1)]
    hem = [(a, b - .012 * k, c - k * (.064 + .014 * math.sin(u * 13 + variation)))
           for u, k in uv for a, b, c in (point(u, 0),)]
    fabric("awning valance", hem, uv, 2, n + 1, palette[1])
    left_col = 4 + variation
    uv = [(i / n, j / m) for j in range(1, 4) for i in range(left_col, left_col + 6)]
    for offset in (-.009, .009):
        cloth = [(a, b, z + offset) for a, b, z in (point(*q) for q in uv)]
        repair = fabric("stitched tarp repair", cloth, uv, 3, 6, patch)
        repair.modifiers[0].thickness = .003
        repair.data.materials.append(palette[2])
        for face in repair.data.polygons:
            if face.index % 5 in (0, 4):
                face.material_index = 1

    corners = [Vector(point(u, v)) for u, v in ((0, 0), (1, 0), (0, 1), (1, 1))]
    for i, tip in enumerate(corners):
        tip.z += .02
        foot = tip.copy()
        foot.x += .039 if i % 2 == 0 else -.029
        foot.y += .04 if i < 2 else -.04
        foot.z = FLOOR
        pole(foot, tip + Vector((.012, .01, .08)), .026 if i < 2 else .031)
        for z in (.016, .029, .043):
            rod("rope around pole", tip + Vector((0, 0, z)), tip + Vector((0, 0, z + .007)), .031, jute)
    for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)):
        pole(corners[a] - Vector((0, 0, .057)), corners[b] - Vector((0, 0, .057)), .021)
    wires([(corners[2], corners[3], .05)], .006, jute)


def slate(key, x, y, z, width=.34, turn=0):
    q = Vector((x, y, z))
    matrix = Matrix.Rotation(turn, 3, "Z")
    h = width * 240 / 440
    def board(name, recess, scale, material):
        return mesh(name, [q + matrix @ Vector((u * width * scale, v + recess, h * j))
                           for u, v, j in ((-.5, 0, 0), (.5, 0, 0), (.5, .07, 1), (-.5, .07, 1))],
                    [(0, 1, 2, 3)], material, [(0, 0), (1, 0), (1, 1), (0, 1)])
    board("slate backing", .014, 1.06, market_wood).modifiers.new("Slate thickness", "SOLIDIFY").thickness = .018
    board(key, -.006, 1, sign_material(key))


def masala(x):
    canopy(x, 3.38, (.17, .33, .45), 0)
    scan("xdhhdfp", x - .24, -9.92, FLOOR, (2.28, .69, .63), 2900, -.018)
    scan("xdghefg", x + 1.13, -9.87, FLOOR, (.70, .65, .72), 2200, .045)
    # A platform balance with a shallow steel pan and two iron weights.
    box("balance base", (x + .98, -10.11, .87), (x + 1.32, -9.75, .943), stained_metal)
    rod("balance pillar", (x + 1.15, -9.97, .93), (x + 1.15, -9.97, 1.07), .045, stained_metal)
    scan("vlrjcdc", x + 1.04, -9.96, 1.03, (.34, .27, .065), 700, -.11, tint=(.76, .75, .66))
    rod("balance weights", (x + 1.36, -9.95, .873), (x + 1.36, -9.95, .953), .041, stained_metal)
    rod("balance weights", (x + 1.46, -9.94, .873), (x + 1.46, -9.94, .923), .028, stained_metal)
    dishes = (
        (-1.18, -10.02, "ukqpfhsaw", "xemmcdc", .35, .124, (1.18, .60, .52)),
        (-.71, -10.17, "xemnbiu", "xesjeay", .44, .19, (1.12, .97, .70)),
        (-.24, -10.04, "vlrjcdc", "xiihday", .38, .13, (.84, 1.02, .77)),
        (.22, -10.13, "xemnbiu", "xihlde1", .43, .16, (1.13, .83, .75)),
        (.64, -10.00, "xd0pbbt", "xetodbs", .31, .089, (1, .91, .77)),
        (-.94, -9.73, "xemnbiu", "xetncfm", .31, .079, (1, 1, .93)),
        (-.48, -9.73, "xelvejo", "xfpkdhe", .36, .095, (1, 1, .92)),
        (.06, -9.73, "ukqpfhsaw", "xemmcdc", .35, .145, (1.16, .79, .44)),
    )
    for i, (dx, y, cup, fill, d, h, tint) in enumerate(dishes):
        turn = market_rng.uniform(-.65, .65)
        scan(cup, x + dx, y, .777, (d, d * .86, .085 + .009 * (i % 3)), 880, turn)
        # The bowl and contents share a bearing point, but retain their distinct shapes.
        width = .63 if cup == "xd0pbbt" else .74
        scan(fill, x + dx, y, .831, (d * width, d * width * .86, h),
             1950 if fill == "xfpkdhe" else 570, turn + .26, tint=tint)
    scan("xemmcdz", x + 1.43, -9.80, .872, (.18, .17, .041), 550, .42)
    for i, (key, dx, y, w, h) in enumerate((
        ("xdjmdc1", -1.38, -10.49, .43, .43), ("xdjlfbl", -.89, -10.52, .44, .35),
        ("xdjkbcy", -.38, -10.48, .48, .50), ("xdjlfcw", 1.31, -10.49, .44, .40),
    )):
        scan(key, x + dx, y, FLOOR, (w, .39, h), 1450, i * .47 - .63)
    scan("xdhlccu", x - 1.32, -9.47, FLOOR, (.44, .31, .80), 1200, .52)
    scan("xdhlbde", x + .60, -9.41, FLOOR, (.46, .26, .96), 1200, -.51)
    scan("xfxibbe", x - .04, -9.47, FLOOR, (.72, .34, .64), 900, .15)
    scan("riiveayqx", x + .37, -10.19, .79, (.24, .09, .044), 520, -.29, (0, .05))
    scan("riiveayqx", x - .37, -10.5, .64, (.24, .09, .04), 430, -.75, tint=(.77, .72, .64))
    scan("xetodbs", x - 1.37, -10.485, .555, (.27, .25, .025), 320, -.32)
    scan("xfpkdhe", x - .88, -10.535, .461, (.28, .25, .038), 950, -.17)
    spill_rng = random.Random(175)
    for i in range(15):
        dx, y = spill_rng.uniform(-1.11, -.75), spill_rng.uniform(-10.73, -10.61)
        size = spill_rng.uniform(.019, .047)
        scan("xetodbs" if i % 4 else "xetncfm", x + dx, y, .151,
             (size, size * .63, .002 + size * .12), 24, i * .83)
    slate("market-masala", x + .78, -10.27, .79, .39, -.085)
    slate("market-dal", x - .65, -10.67, .22, .31, .13)


def baskets(x):
    canopy(x, 3.21, (.54, .31, .14), 1, 2.17)
    scan("xdhhdfp", x + .14, -9.80, FLOOR, (2.5, .61, .53), 2100, .021)
    for key, dx, y, z, size, turn, lod in (
        ("ueihbhefa", -1.25, -10.48, FLOOR, (.43, .39, .62), .4, 3100),
        ("xhllfcq", -.79, -10.44, FLOOR, (.36, .34, .47), -.19, 2100),
        ("xhllfjb", 1.18, -10.44, FLOOR, (.42, .35, .43), .55, 1800),
        ("xhtobeb", -.39, -9.76, .69, (.35, .36, .47), .37, 1550),
        ("xhllfjb", -.85, -9.76, .68, (.31, .29, .39), 2.1, 1200),
        ("xelvejo", .30, -9.83, .68, (.52, .46, .24), -.17, 1950),
        ("xelvejo", .31, -9.85, .78, (.45, .40, .19), .68, 850),
        ("ukqpfhsaw", .36, -9.88, .84, (.37, .34, .13), 1.0, 750),
        ("xftjbbv", 1.08, -9.78, .68, (.55, .39, .14), -1.2, 1700),
        ("vhnmbdcs", .88, -10.40, FLOOR, (.32, .32, .22), -.25, 900),
        ("yccqdcq", -.25, -10.46, FLOOR, (.48, .39, .24), -.10, 880),
        ("xdwkbin", -.24, -10.42, .31, (.38, .3, .14), .14, 1150),
    ):
        scan(key, x + dx, y, z, size, lod, turn)
    for key, dx, z, size, tilt, yaw, top in (
        ("xftjbbv", -.97, 1.24, (.60, .54, .09), (1.31, .05), -.21, 1.77),
        ("xd0pbbt", .05, 1.42, (.55, .51, .12), (1.48, -.08), .16, 1.92),
        ("xelvejo", .86, 1.34, (.43, .39, .20), (1.1, .15), .23, 1.75),
    ):
        scan(key, x + dx, -9.62, z, size, 1450, yaw, tilt)
        wires([((x + dx - .075, -9.60, top), (x + dx, -9.38, 2.42), .016)], .005, jute)
    slate("market-baskets", x + .88, -10.19, .70, .34, .11)


def cloth_stall(x):
    canopy(x, 3.32, (.27, .38, .24), 2, 2.27)
    scan("rlctbdhqx", x - .02, -9.62, FLOOR, (2.81, .62, 2.19), 3850, .031)
    scan("tgmsdc0fa", x + 1.45, -9.46, FLOOR, (.069, .064, 1.94), 370, .09, (0, -.06))
    scan("xdhhdfp", x + .10, -10.04, FLOOR, (2.55, .78, .46), 2050, -.02)
    for key, dx, y, bottom, size, yaw, tilt, limit in (
        ("xdwkber", .92, -9.47, .85, (1.12, 1.37, .025), -.08, (1.46, -.038), 1600),
        ("xdyibgr", -.15, -9.43, .73, (.94, 1.54, .026), .045, (1.51, .04), 1740),
    ):
        rug = scan(key, x + dx, y, bottom, size, limit, yaw, tilt)
        rug["market_rug_front"] = True
        top = bottom + size[1] * math.sin(tilt[0])
        for side in (-.32, .32):
            at = x + dx + side * size[0]
            wires([((at, y + .09, top - .045), (at - .016, -9.48, 2.30), .011)], .005, jute)
    scan("xj0kbig", x - 1.12, -9.58, .86, (.48, .27, 1.11), 1700, .17, tint=(1.12, .86, .61))
    scan("xj1iehq", x + 1.04, -9.94, FLOOR, (.59, .43, .19), 1020, -.07, tint=(1.39, .86, .61))
    scan("xdwkber", x + .19, -10.09, .611, (1.50, .58, .016), 1250, -.03)
    for i, (key, width, depth, tint) in enumerate((
        ("xdyibgr", .54, .41, (1, .87, .80)),
        ("xdwkber", .46, .37, (.80, 1, .90)),
        ("xdyibgr", .39, .31, (.76, .88, 1.17)),
    )):
        scan(key, x + .94 + .025 * i, -10.15 + .021 * i, .617 + .033 * i,
             (width, depth, .038), 620, -.13 + .13 * i, tint=tint)
    for i, (dx, y, z, k, width, tint) in enumerate((
        (-.70, -10.24, .634, "xdwlcar", 1.04, (.93, .83, .77)),
        (-.61, -10.03, .66, "xdyjaex", 1.24, (1, .84, .76)),
        (-.61, -9.86, .75, "xdwlcar", .98, (.83, .92, .78)),
    )):
        scan(k, x + dx, y, z, (width, .12 + i * .013, .13), 1000, -.12 + i * .08, tint=tint)
    for i, (dx, y, z, tint) in enumerate(((.44, -10.19, .62, (1, 1, 1)), (.54, -9.87, .68, (.82, .93, 1.08)),
                                                   (1.13, -10.48, FLOOR, (1.16, .78, .61)))):
        scan("xfthfgf", x + dx, y, z, (.43 + i * .02, .37, .13), 1400, .17 - i * .20,
             (.15 * i, -.1 * i), tint)
    for i, tint in enumerate(((.62, .75, 1.24), (.75, .98, .85), (1.23, .79, .62))):
        scan("xj1iehq", x - 1.27 + i * .035, -10.14, FLOOR + i * .09,
             (.38 - i * .045, .35, .13), 660, -.12 + i * .14, tint=tint)
    slate("market-cloth", x + .09, -10.44, .635, .34, -.12)


def pile(x, y, z, items, rows, extent, limit):
    """Stagger the bottom layer, then cover it with a looser, narrower second layer."""
    width, depth = extent
    for j, count in enumerate(rows):
        for i in range(count):
            key, w, d, h, tint = items[(i + 2 * j) % len(items)]
            size = market_rng.uniform(.84, 1.17)
            dx = width * ((i + .5 + .12 * (j % 2)) / count - .5)
            dy = depth * ((j + .5) / len(rows) - .5)
            turn = market_rng.uniform(-math.pi, math.pi)
            scan(key, x + dx + market_rng.uniform(-.027, .027), y + dy + market_rng.uniform(-.022, .022),
                 z + market_rng.uniform(0, .022), (w * size, d * size, h * size), limit, turn,
                 (market_rng.uniform(-.16, .16), market_rng.uniform(-.23, .23)), tint)
    for i in range(max(rows) - 1):
        key, w, d, h, tint = items[(i + 1) % len(items)]
        scan(key, x + width * (i / max(1, max(rows) - 2) - .5) * .69,
             y + market_rng.uniform(-.085, .085), z + h * .60,
             (w, d, h), limit, market_rng.uniform(-3, 3), (.27, -.15), tint)


def sabzi(x):
    canopy(x, 3.22, (.55, .48, .34), 3, 2.14)
    scan("xdhhdfp", x -.11, -9.97, FLOOR, (2.48, .77, .48), 2300, .017)
    for key, dx, y, z, size, yaw in (
        ("yexjfhk", -.83, -10.05, .63, (.79, .57, .18), -.14),
        ("yccqdcq", .07, -9.98, .63, (.80, .56, .24), .11),
        ("xelvejo", .91, -10.02, .63, (.68, .52, .24), -.24),
        ("yexjfhk", 1.10, -10.52, FLOOR, (.73, .43, .19), -.11),
        ("yccqdcq", -.72, -9.49, FLOOR, (.67, .36, .25), .11),
        ("ukqpfhsaw", -.03, -10.51, FLOOR, (.49, .38, .17), .45),
    ):
        scan(key, x + dx, y, z, size, 1300, yaw)
    garlic = (("tlwlachjw", .096, .087, .085, (1.07, .98, .84)),
              ("tlwlachjw", .096, .092, .09, (1, 1, .98)),
              ("tlzleaihw", .069, .048, .042, (1.0, .88, .78)))
    greens = (("vd4kbcljw", .24, .065, .067, (1.05, 1.2, .95)),
              ("vdsicd0jw", .28, .083, .079, (1.06, 1.08, .88)))
    fruit = tuple(("vewlad1iw", .103, .101, .103, t) for t in ((1.11, 1.01, .78), (.90, 1.13, .73), (1.12, .97, .84)))
    roots = (("veujfawjw", .20, .059, .054, (1.0, .90, .82)), *greens)
    pile(x - .83, -10.06, .755, garlic, (6, 5, 6), (.64, .37), 230)
    pile(x + .08, -9.97, .792, greens, (4, 4, 4), (.59, .37), 280)
    pile(x + .92, -10.01, .760, fruit, (5, 6, 5), (.48, .32), 250)
    pile(x + 1.10, -10.53, .275, roots, (4, 4), (.55, .24), 230)
    pile(x - .03, -10.50, .25, garlic, (4, 3), (.33, .23), 210)
    slate("market-sabzi", x - .52, -10.41, .66, .36, -.15)
    slate("market-fruit", x + .99, -10.45, .55, .34, .11)


for (name, x, width), dress in zip(BAZAAR_STALLS, (masala, baskets, cloth_stall, sabzi), strict=True):
    before_market = set(scene.objects)
    dress(x)
    if name == "masala":
        jerrycan = next(iter(load("plastic_jerrycan").values()))
        put(jerrycan, (x + .35, -9.50, FLOOR), .30, .29 / jerrycan[1][2], 750)
    for o in set(scene.objects) - before_market:
        part(o, "bazaar-west" if x < 0 else "bazaar-east")

bpy.context.view_layer.update()
for group in ("bazaar-west", "bazaar-east"):
    dg = bpy.context.evaluated_depsgraph_get()
    count = 0
    for o in (obj for obj in scene.objects if obj.get("place_part") == group):
        evaluated = o.evaluated_get(dg)
        data = evaluated.to_mesh()
        count += sum(len(p.vertices) - 2 for p in data.polygons)
        evaluated.to_mesh_clear()
    print("BAZAAR GEOMETRY", group, count, flush=True)

bpy.context.view_layer.update()
for scan in ("asphalt_01", "tarred_gravel", "gravel_floor_02", "sandy_gravel", "concrete_pavement",
             "concrete_pavers_02", "patterned_concrete_pavers", "concrete_floor_worn_001", "cracked_concrete"):
    credit(SRC / "polyhaven" / scan, scan)
    USED[scan]["modifications"] = "Retinted, layered and baked into the street surface"
scene["place_sources"] = json.dumps(list(USED.values()))
scene["place"] = json.dumps(dict(
    spawn=[-9, 1.6, -21, .42], walk=WALK, obstacles=OBSTACLES, entrance=[-1.4, -10.9],
    sky=dict(top=[.5, .62, .84], horizon=[.86, .87, .86]),
    detail=dict(ground=dict(metres=.5, strength=.5, fade=9))))  # close-up grain added by src/street.js
scenery = {"far", "road", "footpath"}
dg = bpy.context.evaluated_depsgraph_get()
total = 0
for o in scene.objects:
    if o.type in ("MESH", "CURVE") and o.name.split(".")[0] not in scenery:
        e = o.evaluated_get(dg)
        total += sum(len(p.vertices) - 2 for p in e.to_mesh().polygons)
        e.to_mesh_clear()
print("DRESSED", total, "tris", flush=True)

# ---------- light and camera ----------
world = scene.world = bpy.data.worlds.new("sky")
world.use_nodes = True
back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
back.inputs[0].default_value, back.inputs[1].default_value = (.7, .76, .82, 1), 1.15
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.color, sun.data.angle = 4.2, (1, .82, .6), .012
sun.rotation_euler = Vector((.62, .62, -.55)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
scene.render.engine = "CYCLES"
scene.render.film_transparent = False
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
scene.cycles.device, scene.cycles.use_denoising = "GPU", True
scene.cycles.samples = 160 if MODE == "full" else 8 if requested_views else 16
scene.render.resolution_x, scene.render.resolution_y = (1920, 1080) if MODE == "full" else (960, 540)
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", .55
camera = scene.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(camera)
blend_file = Path(os.environ.get("KARM_EXTERIOR_BLEND", SRC / "coaching-building" / "coaching.blend"))
blend_file.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(blend_file), compress=True)
if MODE == "scene":
    raise SystemExit
VIEWS = (("street", (-17, -25.5, 1.65), (0, -8, 9.2), 20), ("gate", (6.5, -18.5, 1.65), (-2.5, -8, 4.6), 24),
         ("across", (3, -14, 1.65), (-8, -33, 5), 24), ("house-base", (23, -13, 1.65), (28.7, -8, 1.25), 25), ("left", (4, -21, 1.65), (-24, -13, 4.5), 22),
         ("south-east", (21.7, -21, 1.65), (51, -37, 2.0), 26), ("right", (-4, -20, 1.65), (22, -14, 4.5), 22), ("shops", (-6.5, -13, 1.65), (-8, -8, 2), 26), ("masala-wall", (-12.5, -13.6, 1.65), (-17.9, -8, 1.55), 24))
if MODE == "bazaar":
    # Look renders run on the shared 6 GB GPU. The saved scene above retains the full maps.
    bpy.data.orphans_purge(do_recursive=True)
    scene.render.use_simplify = True
    scene.cycles.texture_limit_render = "2048"
    scene.cycles.max_bounces = 4
    scene.render.use_persistent_data = True
    VIEWS = tuple((name, (x + offset, -12.63, 1.64), (x, -10.34, 1.11), 20)
                  for (name, x, _), offset in zip(BAZAAR_STALLS, (-.43, -.56, .51, .50)))
    VIEWS += (("along", (-21.1, -13.22, 1.75), (-10.3, -9.95, 1.47), 23),
              ("texture", (-18.87, -11.11, 1.60), (-18.52, -10.07, .83), 42))
    unknown = set(requested_views) - {name for name, *_ in VIEWS}
    if unknown:
        raise ValueError(f"Unknown bazaar views: {', '.join(sorted(unknown))}")
    if requested_views:
        VIEWS = tuple(view for view in VIEWS if view[0] in requested_views)

for name, at, look, lens in VIEWS:
    camera.location, camera.data.lens = at, lens
    camera.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / (name if MODE == "bazaar" else f"street-{name}"))
    bpy.ops.render.render(write_still=True)
