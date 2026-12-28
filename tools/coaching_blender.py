"""Runs inside Blender; called by coaching.py. Slims the building, swaps in our materials, dresses the street."""
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

SRC, OUT, MODE = (lambda a: (Path(a[0]), Path(a[1]), a[2]))(sys.argv[sys.argv.index("--") + 1:])
sys.path.insert(0, str(Path(__file__).resolve().parent))
from coaching_export import OBSTACLES, WALK
from place_kit import BOX, box, islands, load, mesh, model, part, put, shade, sign_material, surface, tris, vehicle, wires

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
    """Black rooftop water tank. Own model: the one free match needs a login."""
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
for x in (-9.8, -8.4, -7.2):
    tank(x + random.uniform(-.05, .05), -6.2, 21, .58)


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
for i in (1, 3):  # two shops closed, one half open
    if i < len(bays):
        a, b = bays[i]
        z0 = .62 if i == 3 else 1.75
        n = int((3.4 - z0) / .09)
        verts = [(x, -7.75 - (.025 if k % 2 else 0), z0 + k * (3.4 - z0) / n) for k in range(n + 1) for x in (a - .2, b + .2)]
        mesh("shutter", verts, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)], worn)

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
    box("shop-light", ((x0 + x1) / 2 - .6, a, top - .16), ((x0 + x1) / 2 + .6, b, top - .11), shop_tube)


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
car = next(iter(load("covered_car").values()))
print("CAR", car[1].round(2), flush=True)
for m in car[0].materials:  # years of dust on the cover, thick on top, caught in tight folds
    t = m.node_tree
    add, link = (lambda kind: t.nodes.new("ShaderNode" + kind)), t.links.new
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    base = bsdf.inputs["Base Color"]
    geometry, split, folds, stretch, blotch, much, rise, dust, bump = (add(k) for k in ("NewGeometry", "SeparateXYZ", "TexNoise", "Mapping", "TexNoise", "Math", "MapRange", "Mix", "Bump"))
    link(geometry.outputs["Position"], stretch.inputs[0])
    stretch.inputs["Scale"].default_value = (5.5, 2.2, 1.3)
    link(stretch.outputs[0], folds.inputs["Vector"])
    folds.inputs["Scale"].default_value, folds.inputs["Detail"].default_value, folds.inputs["Distortion"].default_value = 1.6, 5, 1.4
    link(geometry.outputs["Position"], blotch.inputs["Vector"])
    blotch.inputs["Scale"].default_value, blotch.inputs["Detail"].default_value = 3.5, 8
    link(geometry.outputs["Normal"], split.inputs[0])
    much.operation = "MULTIPLY_ADD"
    link(split.outputs[2], much.inputs[0])
    much.inputs[1].default_value = .45
    link(blotch.outputs[0], much.inputs[2])
    rise.inputs[1].default_value, rise.inputs[2].default_value, rise.inputs[3].default_value, rise.inputs[4].default_value = .3, 1.05, .12, .8
    link(much.outputs[0], rise.inputs[0])
    dust.data_type = "RGBA"
    link(rise.outputs[0], dust.inputs[0])
    if base.links:
        link(base.links[0].from_socket, dust.inputs[6])
    dust.inputs[7].default_value = (.36, .3, .22, 1)
    link(dust.outputs[2], base)
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .9, .06
    link(folds.outputs[0], bump.inputs["Height"])
    if bsdf.inputs["Normal"].links:
        link(bsdf.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
put(car, (-8.2, -13.7, 0), math.pi / 2 if car[1][1] > car[1][0] else 0, limit=6000)


# ---------- vehicles ----------
RUBBER, CHROME = surface("rubber", tint=(.03, .03, .03), dirt=.25), surface("chrome", tint=(.5, .5, .48), rough=.35, metal=.8, dirt=.3)


rickshaw = vehicle("auto-simple", 2.6)
bike = vehicle("motorcycle", 1.95, cover=((.488, .225, .525, .28), (.014, .285, .056, .318), (.92, .455, .97, .49)))
scooter = vehicle("scooter-green", 1.75)
cycle = vehicle("cycle", 1.8, wheels=("Bicycle-Back-Tire", "Bicycle-Front-Tire"), wheel_materials=(RUBBER, CHROME))
for piece, x, y, yaw, limit in ((rickshaw, 6.6, -13.7, .04, 6500), (bike, -4.75, -13.35, 1.72, 5500), (scooter, -3.7, -13.3, 1.45, 6000),
                               (cycle, -2.95, -13.25, 1.62, None), (cycle, 11.2, -12.75, .03, None),
                               (rickshaw, -13.5, -29.2, 3.1, 2400), (bike, 9.5, -29.4, 1.5, 1800)):
    o = put(piece, (x, y, 0), yaw, limit=limit)
    o.name = "vehicle"


# ---------- footpath market (Quixel Bazaar pieces) ----------
ITEMS = {n: next(iter(load(n).values())) for n in (
    "xdhhdfp", "ukqpfhsaw", "xemmcdc", "xesjeay", "xetncfm", "xetodbs", "xihlde1", "xfpkdfc", "xfpkdhe", "xdjlfcw", "xdjmdc1", "xdjkbcy", "xcxoed3",
    "xdhlccu", "xdhlbde", "rlctbdhqx", "xj0kbig", "ueihbhefa", "xhllfcq", "xhllfjb", "xelvejo", "yccqdcq", "tltvai3fa", "xftjbbv")}
bamboo = surface("bamboo", tint=(.42, .3, .16), dirt=.4)


def lay(name, x, y, z=.15, size=1, limit=500):
    return put(ITEMS[name], (x, y, z), random.uniform(-.25, .25), size, limit)


# masala and grain
shade(-19.4, -15.9, -11.35, -9.1, 2.35, (.05, .16, .42), poles=bamboo)
put(ITEMS["xdhhdfp"], (-18.4, -10.1, .15), 0, (1.05, 1.1, 1), 700)
put(ITEMS["xdhhdfp"], (-16.6, -10.1, .15), 0, (.75, 1.1, 1), 700)
for i in range(16):
    x, y = -19.15 + (i % 8) * .42, -10.42 + (i // 8) * .5
    lay("ukqpfhsaw", x, y, .63, 1.25, 180)
    lay(("xemmcdc", "xesjeay", "xetncfm", "xetodbs", "xihlde1", "xfpkdfc", "xfpkdhe")[i * 3 % 7], x, y, .7, 1.25 if i * 3 % 7 not in (2, 6) else .9, 190)
for i, name in enumerate(("xdjmdc1", "xdjlfcw", "xdjkbcy", "xdjmdc1", "xcxoed3", "xdjlfcw", "xdjkbcy")):
    lay(name, -19.2 + i * .52, -11 + .04 * (i % 2), size=1.05, limit=340)
for i, name in enumerate(("xdhlccu", "xdhlbde", "xdhlccu", "xdhlbde", "xdhlccu")):
    lay(name, -19 + i * .66, -9.3, limit=380)
# clay pots and cloth
shade(14.6, 18.2, -11.3, -9.1, 2.4, (.5, .3, .05), poles=bamboo)
put(ITEMS["rlctbdhqx"], (17, -9.7, .15), 0, .95, 900)
for i in range(4):
    put(ITEMS["xj0kbig"], (16.2 + i * .52, -9.72, .52), random.uniform(-.1, .1), 1, 500)
for i in range(12):
    lay("ueihbhefa" if i % 3 else "xhllfjb", 14.9 + (i % 4) * .43, -10.85 + (i // 4) * .42, size=(.85, 1, .7)[i // 4] if i % 3 else 1.9, limit=380)
for x, y, name, size in ((16.9, -10.8, "xelvejo", 1.3), (17.4, -10.85, "xftjbbv", 1), (17.9, -10.6, "yccqdcq", .9), (14.75, -9.45, "tltvai3fa", 1), (15.4, -9.4, "yccqdcq", 1)):
    lay(name, x, y, size=size, limit=450)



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
    slab("neighbour", x0, x1, -17, 0, 2.85, h, side)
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
        last = x + 3.3
        near = detail and abs(x + 1.6) < 25
        use = random.random()
        if use < .3 and detail:
            if near:
                kind = random.choice([k for k in (1, 1, 2, 3) if k not in lit] or [1])
                lit.clear()
                lit.add(kind)
                stock(x, x + 3.3, f(-1.36), face, .17, 2.82, kind, 1.36)
            else:
                stock(x, x + 3.3, f(-1.36), face, .17, 2.82, 1, 1.36, False)
        elif use < .62:
            n = 14  # rolling shutter, some not quite down
            z = random.choice((.17, .17, .17, .5))
            verts = [(a, f(-.08 - (.022 if k % 2 else 0)), z + k * (2.85 - z) / n) for k in range(n + 1) for a in (x, x + 3.3)]
            mesh("shutter", verts, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) if face < 0 else (2 * k + 1, 2 * k, 2 * k + 2, 2 * k + 3) for k in range(n)], random.choice(SHUTTERS))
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
            flat("side-sign", x, x + 3.3, .95, 2.95, 3.65, signboards[advert_sign()])
            slab("sign-back", x - .03, x + 3.33, .88, .945, 2.92, 3.68, steel)
        balcony = random.random() < .5
        for z in floors:
            wide = 1.6 if style < .6 else 1.15
            a = x + 1.6 - wide / 2
            slab("pane", a, a + wide, 0, .03, z, z + 1.5, glass)
            for k in (a - .06, a + wide / 2 - .03, a + wide):
                slab("frame", k, k + .06, .03, .06, z - .05, z + 1.55, frame)
            if random.random() < .5:
                part_way = random.uniform(.3, .55) * wide
                slab("curtain", a + .02, a + part_way, .03, .04, z + .05, z + 1.45, random.choice(curtain))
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
             surface("band", "painted_plaster_wall", plaster, 2.1, dirt=.45, gain=1.2), trim]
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


def shopfronts(x0, f, face, items, plaster=None):
    """Shutters, adverts, signs and an awning fixed to a flat wall."""
    def flat(name, xa, xb, d, za, zb, mat):
        quad = [(xa, f(d), za), (xb, f(d), za), (xb, f(d), zb), (xa, f(d), zb)]
        mesh(name, quad if face < 0 else [quad[1], quad[0], quad[3], quad[2]], [(0, 1, 2, 3)], mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    def slab(name, xa, xb, da, db, za, zb, mat):
        box(name, (xa, min(f(da), f(db)), za), (xb, max(f(da), f(db)), zb), mat)
    if plaster:  # one clean sheet over the model's many slivers, which the bake cannot all tell from hidden ones
        slab("render", x0 + .12, x0 + 9.1, -.02, .008, 0, 3.5, plaster)
    for kind, at, wide, pick in items:
        x = x0 + at
        if kind == "advert":
            flat("wall-advert", x, x + wide, .015, .4, .4 + wide * .72, adverts[pick])
            continue
        slab("fill", x - .1, x + wide + .1, 0, .1, .15, 2.75, trim)
        n = 14
        verts = [(a, f(.12 + (.022 if k % 2 else 0)), .15 + k * 2.5 / n) for k in range(n + 1) for a in (x, x + wide)]
        mesh("shutter", verts, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) if face < 0 else (2 * k + 1, 2 * k, 2 * k + 2, 2 * k + 3) for k in range(n)], SHUTTERS[pick % 3])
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
for o in set(scene.objects) - had:
    if o.name.split(".")[0] not in ("side-sign", "wall-advert"):
        part(o, "rows")
bpy.context.view_layer.update()


# ---------- skyline: light tower blocks by jungle_jim (CC BY), far behind the rows, in haze ----------
def skyline():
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
bpy.context.view_layer.update()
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
scene.cycles.samples = 160 if MODE == "full" else 32
scene.render.resolution_x, scene.render.resolution_y = (1920, 1080) if MODE == "full" else (960, 540)
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", .55
camera = scene.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(camera)
bpy.ops.wm.save_as_mainfile(filepath=str(SRC / "coaching-building" / "coaching.blend"), compress=True)
if MODE == "scene":
    raise SystemExit
VIEWS = (("street", (-17, -25.5, 1.65), (0, -8, 9.2), 20), ("gate", (6.5, -18.5, 1.65), (-2.5, -8, 4.6), 24),
         ("across", (3, -14, 1.65), (-8, -33, 5), 24), ("road", (-15.5, -20.5, 1.65), (-9.5, -17.6, 0), 24), ("left", (4, -21, 1.65), (-24, -13, 4.5), 22),
         ("right", (-4, -20, 1.65), (22, -14, 4.5), 22), ("shops", (-6.5, -13, 1.65), (-8, -8, 2), 26), ("kerb", (3.5, -15, 1.65), (-1, -11.8, 0), 26))
for name, at, look, lens in VIEWS:
    camera.location, camera.data.lens = at, lens
    camera.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)
