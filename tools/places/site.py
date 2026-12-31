"""Three storeys of an unfinished apartment block used as the goons' den."""
from functools import lru_cache
import hashlib
import math
from math import pi
import os
from pathlib import Path
from random import Random
import sys


def render_signs():
    """python tools/places/site.py --signs draws the builder's notes once, white on black, in the browser."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import coaching

    look = "<div class='s' style='background:#000'><div class='s v' style='color:#fff;transform:rotate({}deg);{}'>{}</div></div>"
    coaching.SIGNS = {
        "column": (400, 560, look.format(-3, "", "<b style='font-size:150px'>C-४</b><span style='font-size:66px'>ढलाई हुई</span><span style='font-size:66px'>१२ दिसं॰</span>")),
        "level": (420, 420, look.format(2, "", "<b style='font-size:86px'>लेवल</b><div style='width:92%;height:9px;background:#fff'></div><b style='font-size:88px'>+१.०० मी॰</b>")),
        "count": (860, 620, look.format(-2, "align-items:flex-start;padding:20px 40px", "<span style='font-size:92px'>ईंट — ५००</span><span style='font-size:92px'>सीमेंट — १२ बोरी</span><span style='font-size:92px'>रेत — २ ट्रॉली</span><span style='font-size:92px'>बाकी कल</span>")),
        "cast": (420, 600, look.format(3, "", "<b style='font-size:120px'>C-७</b><span style='font-size:62px'>सरिया चेक</span><span style='font-size:110px'>✓</span>")),
        "edge": (1260, 300, look.format(0, "", "<b style='font-size:170px'>सावधान! किनारा खुला है</b>".replace("170", "112"))),
        "helmet": (760, 540, "<div class='s' style='background:#d9a514;color:#15120c;border:22px solid #15120c;box-sizing:border-box;padding:16px 26px'><b style='font-size:108px;line-height:1.15'>हेलमेट पहनकर ही अंदर आएँ</b><span style='font-size:44px'>टी-ब्रेक में भी</span></div>"),
        "plan": (1000, 700, "<div style='width:1000px;height:700px;background:#d8d2c0'><svg viewBox='0 0 1000 700' width='1000' height='700' fill='none' stroke='#28406b' stroke-width='9'>"
                 "<path d='M60 60H940V520H640V470M560 470V520H60ZM60 300H250M330 300H430V60M430 300V380M430 460V520M640 60V200M640 280V350H940M640 350V400M780 350V440'/>"
                 "<g stroke-width='3'><path d='M250 300A80 80 0 0 1 330 220M430 460A80 80 0 0 0 350 380M640 200A80 80 0 0 1 720 280'/><path d='M60 570H940M60 555V585M430 555V585M640 555V585M940 555V585'/>"
                 "<rect x='90' y='90' width='150' height='120'/><rect x='690' y='90' width='190' height='110'/><rect x='800' y='380' width='110' height='50'/><path d='M460 90h90v50h-90z'/></g>"
                 "<g fill='#28406b' stroke='none' font-family='sans-serif' font-size='34'><text x='150' y='262'>BED 1</text><text x='485' y='250'>HALL</text><text x='740' y='262'>BED 2</text><text x='180' y='430'>KITCHEN</text><text x='690' y='430'>WC</text><text x='225' y='622'>3.6</text><text x='520' y='622'>2.1</text><text x='770' y='622'>3.0</text></g>"
                 "<path stroke='#b03a22' stroke-width='7' d='M690 455c60-46 180-50 220 0s-140 74-220 26'/><text x='60' y='676' fill='#b03a22' stroke='none' font-family='sans-serif' font-size='40'>यह दीवार रह गई?</text></svg></div>"),
    }
    coaching.signs(Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets")) / "places" / "site-signs")


if sys.argv[1:] == ["--signs"]:
    render_signs()
    raise SystemExit

import bpy
from mathutils import Matrix, Vector, noise

from place_kit import SRC, USED, blend, box, calc, dome, finish, load, marked_floor, mesh, model, part, put, surface, thick, wires
from facades import night_skyline
from interior_detail import marked, painted_surface, separate_height

VIEWS = (
    ("arrival", (5.8, -7.3, 1.65), (1.15, 2.4, 1.55), 23),
    ("exit", (4.7, -5.85, 1.65), (6.1, -17, .82), 24),
    ("meeting", (1.1, -.8, 1.6), (-1.5, 3.6, 1.12), 30),
    ("tea", (.45, 2.3, 1.6), (-1.6, 4.95, .7), 27),
    ("mixer", (-1.75, -3.6, 1.6), (-6.8, .1, 1.1), 21),
    ("cement", (5.4, -5.6, 1.6), (8.7, -1.2, 1.2), 21),
    ("stair", (-3.9, 3.3, 1.6), (-7.7, 6.2, 1.0), 23),
    ("den-ground", (5.04, -7.22, 1.67), (6.74, -3.72, .92), 24),
    ("den-middle", (2.55, .20, 5.30), (-3.10, 4.62, 4.47), 24),
    ("den-top", (4.10, -.18, 8.37), (-3.55, 5.00, 6.88), 23),
    ("den-bag", (5.12, 5.98, 7.80), (-.8, 5.02, 6.68), 27),
    ("den-first-climb", (3.40, 3.05, 1.80), (1.24, .53, 2.40), 21),
)

MIDDLE, TOP = 3.62, 6.42
# Rectangles in Blender plan coordinates, also the game's [x, z].
MIDDLE_OPENING = (.30, 2.75, .55, 4.55)
TOP_OPENING = (4.32, 6.74, 1.70, 4.0)

rng = Random(908)
scene = bpy.context.scene
concrete = surface("Board-marked concrete", "dirty_concrete", (.76, .77, .75), 2.4, dirt=.59, gain=1.2)
floor = surface("Dusty concrete screed", "dirty_concrete", (.80, .74, .65), 3.1, dirt=.47)
brick = surface("Exposed infill", "red_brick_03", (1.03, .84, .72), 1, dirt=.47)
rust = surface("Oxidised reinforcement", "rusty_metal_02", (.63, .42, .30), .28, rough=.88, dirt=.7, metal=.3)
wood = surface("Mud-stained shuttering", "plywood", (.40, .285, .19), .9, dirt=.7)
sack = surface("Grey cement sack", tint=(.38, .35, .28), dirt=.53)
white = surface("Work filament", dirt=0)
for scanned in (concrete, floor, brick, rust, wood):
    separate_height(scanned)


def emission(material, color, strength):
    node = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    node.inputs["Emission Color"].default_value = (*color, 1)
    node.inputs["Emission Strength"].default_value = strength


emission(white, (1, .54, .21), 7)


def solid(name, lo, hi, material, group="structure", bevel=0):
    obj = part(box(name, lo, hi, material), group)
    if bevel:
        edge = obj.modifiers.new("Chipped corners", "BEVEL")
        edge.width = bevel
        edge.segments = 1
    return obj


def prism(name, outline, bottom, top, material):
    count = len(outline)
    vertices = [(x, y, z) for z in (bottom, top) for x, y in outline]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    faces.extend((i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count))
    return part(mesh(name, vertices, faces, material), "structure")


def deck(name, top, opening):
    """A suspended slab with a true opening and four exposed cut faces."""
    x0, x1, z0, z1 = opening
    outer = [(-10, -8), (10, -8), (10, 7.9), (-10, 7.9)]
    inner = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    bottom = top - .31
    vertices = [(x, z, h) for h in (bottom, top) for x, z in outer + inner]
    structure, screed = [], []
    for i in range(4):
        j = (i + 1) % 4
        structure.extend(((i, j, j + 8, i + 8), (j + 4, i + 4, i + 12, j + 12), (j, i, i + 4, j + 4)))
        screed.append((i + 8, j + 8, j + 12, i + 12))
    part(mesh(name, vertices, structure, concrete), "structure")
    part(mesh(f"{name} dusty trowelled face", vertices, screed, floor), "structure")


@lru_cache
def asset(name, maps=None):
    return max(load(name, maps=maps).values(), key=lambda item: item[1].prod())


def prop(name, at, angle=0, size=1, budget=1000, group="stock"):
    return part(put(asset(name), at, angle, size, budget), group)


def rod(name, start, end, radius, material=rust, sides=6, group="fittings"):
    a, b = Vector(start), Vector(end)
    turn = (b - a).to_track_quat("Z", "Y")
    ring = [turn @ Vector((radius * math.cos(math.tau * i / sides), radius * math.sin(math.tau * i / sides), 0)) for i in range(sides)]
    faces = [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)]
    faces += [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    return part(mesh(name, [tuple(end + p) for end in (a, b) for p in ring], faces, material), group)


def light(name, type_, position, color, energy, direction=None, size=0):
    data = bpy.data.lights.new(name, type_)
    data.color, data.energy = color, energy
    if type_ == "POINT":
        data.shadow_soft_size = size
    elif type_ == "SUN":
        data.angle = size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    if direction:
        obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()


marked_floor(
    floor, (-10, 10, -8, 8), dust_tint=(.62, .60, .57), pixels=48, seed=11, water_color=(.10, .10, .115),
    worn=[[[5.9, -7.6], [4.7, -4.4], [2.2, -.6], [-.4, 2.6]], [[2.2, -.6], [2.6, 3.4], [.8, 6.6]], [[2.4, -4.6], [-2.6, -4.6], [-3, -2.2], [-1.6, 1.6]]],
    ruts=[([[5.9, -7.4], [4.8, -4.4], [2.6, -.4], [2.3, 5]], .03), ([[2.4, -4.8], [-1.4, -3.0], [-4, -1.9]], .03)],
    oil=((-5, -2.3, 1.2, .6), (-4.2, .4, .7, .7), (6.2, -5.6, .8, .5), (1.5, 2.3, 1.1, .7), (-.6, -1.4, 1, .5)),
    water=((1.55, 1.3, 1.25, .62), (-2.2, -2.55, 1.1, .5), (5.1, 5.6, 1.3, .7), (4.6, -4.7, .7, .45), (-.2, 6.6, 1.1, .35), (-6.6, .3, .8, .4)))


laid = Random(41)
JOINTS = ((.188, .393, .576, .775, .977), (.092, .295, .504, .680, .889))  # where the scan's own mortar falls, course by course


def weathered(material, color, scale, low, high, amount, below=None):
    """Lay an uneven film over a wall: mortar smears, lime bloom, or dust that fades out above a height."""
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    stretch = tree.nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = scale
    tree.links.new(position, stretch.inputs["Vector"])
    grain = tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value, grain.inputs["Distortion"].default_value = 1, 7, .6
    tree.links.new(stretch.outputs[0], grain.inputs["Vector"])
    cover = calc(tree, "MULTIPLY", calc(tree, "SUBTRACT", grain.outputs[0], low), 1 / (high - low))
    if below:
        split = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(position, split.inputs[0])
        cover = calc(tree, "MULTIPLY", calc(tree, "ADD", cover, .35), calc(tree, "SUBTRACT", 1, calc(tree, "DIVIDE", split.outputs[2], below)))
    base = shader.inputs["Base Color"].links[0].from_socket
    tree.links.new(blend(tree, calc(tree, "MULTIPLY", cover, amount), base, color), shader.inputs["Base Color"])


weathered(brick, (.055, .034, .026), (1.1, 1.1, 1.6), .50, .68, .6)
weathered(brick, (.30, .28, .25), (3.4, 3.4, 9), .55, .72, .6)
weathered(brick, (.36, .34, .31), (13, 13, 17), .62, .70, .5)
weathered(brick, (.27, .24, .20), (2.5, 2.5, 3), .3, .7, .85, below=.55)
weathered(concrete, (.14, .116, .089), (1.7, 1.7, 2.2), .46, .67, .46)
weathered(concrete, (.073, .061, .048), (12, 12, .72), .54, .70, .72)
weathered(concrete, (.38, .36, .31), (3.4, 3.4, 24), .54, .72, .63)
weathered(concrete, (.21, .172, .131), (6, 6, 3), .35, .69, .74, below=.72)
socket = surface("Inside a brick socket", "dirty_concrete", (.30, .25, .21), 1.2, dirt=.9)
separate_height(socket)

# Existing cast faces carry the struck panel lines and rust rain streaks in their shader.
prepared_columns = ((-3.25, -.25), (3.25, -.25), (-3.25, 7.65), (3.25, 7.65), (9.65, -.25))
cast = concrete.copy()
cast.name = "Streaked cast columns"
column_wear = []
for index, (x, y) in enumerate(prepared_columns):
    face = y - .24
    for z, shade in ((.49, .017), (1.52, .008), (2.46, .014)):
        column_wear.append(((x + (.043 if index % 2 else -.018), face, z+index*.023), (.205, .012, shade)))
    column_wear += [((x+.052, face, .27+index*.18), (.13, .023, .24)),
                    ((x-.070, face, 1.78-index*.087), (.030, .012, .38))]
marked(cast, column_wear, (.30, .20, .145), .9)


def brickwork(axis, start, stop, near, far, height, holes=.013, proud=.05, elevation=0):
    """A real half-laid wall: whole courses, with bricks missing, standing proud, and toothed open ends."""
    verts, faces, slots = [], [], []

    def quad(points, out, slot=0):
        a, b, d = Vector(points[0]), Vector(points[1]), Vector(points[3])
        if (b - a).cross(d - a).dot(Vector(out)) < 0:
            points = points[::-1]
        base = len(verts)
        verts.extend(points)
        faces.append((base, base + 1, base + 2, base + 3))
        slots.append(slot)

    at = (lambda s, t, z: (s, t, z)) if axis == "x" else (lambda s, t, z: (t, s, z))
    along = Vector(at(1, 0, 0))
    levels = [0, *[.0605 + k * .0714 for k in range(200) if .0605 + k * .0714 < height - .02], height]
    ends = [(laid.choice((0, .035)) + (.055 if k % 2 else 0), laid.choice((0, .035)) + (.055 if k % 2 else 0)) for k in range(len(levels))]
    for t, sign in ((near, -1), (far, 1)):
        out = Vector(at(0, sign, 0))
        mirrored = sign > 0 if axis == "x" else sign < 0
        for k, (z0, z1) in enumerate(zip(levels, levels[1:])):
            a, b = start + ends[k][0], stop - ends[k][1]
            cuts = [n + (1 - j if mirrored else j) for n in range(math.floor(a) - 1, math.ceil(b) + 1) for j in JOINTS[k % 2]]
            cuts = [a, *sorted(c for c in cuts if a + .03 < c < b - .03), b]
            run = a
            for c0, c1 in zip(cuts, cuts[1:]):
                odds = laid.random()
                if k == 0 or odds > holes + proud:
                    continue
                if c0 > run:
                    quad([at(run, t, z0), at(c0, t, z0), at(c0, t, z1), at(run, t, z1)], out)
                run = c1
                inner = t + (-sign * .095 if odds < holes else sign * laid.uniform(.007, .02))
                way, slot = (-1, 1) if odds < holes else (1, 0)
                quad([at(c0, inner, z0), at(c1, inner, z0), at(c1, inner, z1), at(c0, inner, z1)], out, slot)
                for s, face in ((c0, -1), (c1, 1)):
                    quad([at(s, t, z0), at(s, inner, z0), at(s, inner, z1), at(s, t, z1)], along * face * way, slot)
                for z, face in ((z0, -1), (z1, 1)):
                    quad([at(c0, t, z), at(c1, t, z), at(c1, inner, z), at(c0, inner, z)], (0, 0, face * way), slot)
            if run < b:
                quad([at(run, t, z0), at(b, t, z0), at(b, t, z1), at(run, t, z1)], out)
    for k, (z0, z1) in enumerate(zip(levels, levels[1:])):
        for s, face in ((start + ends[k][0], -1), (stop - ends[k][1], 1)):
            quad([at(s, near, z0), at(s, far, z0), at(s, far, z1), at(s, near, z1)], along * face)
            if k + 1 < len(levels) - 1:
                nxt = start + ends[k + 1][0] if face < 0 else stop - ends[k + 1][1]
                quad([at(s, near, z1), at(nxt, near, z1), at(nxt, far, z1), at(s, far, z1)], (0, 0, 1 if (nxt - s) * face < 0 else -1))
    quad([at(start, near, height), at(stop, near, height), at(stop, far, height), at(start, far, height)], (0, 0, 1))
    obj = mesh("Half-laid brick infill", verts, faces, brick)
    obj.location.z = elevation
    obj.data.materials.append(socket)
    obj.data.polygons.foreach_set("material_index", slots)
    part(obj, "infill")
    # Mortar dropped along the foot of the wall.
    for i in range(int((stop - start) * 3.2)):
        size, s = laid.uniform(.015, .05), laid.uniform(start + .1, stop - .1)
        t = near - laid.uniform(.01, .16) if laid.random() < .6 else far + laid.uniform(.01, .16)
        x, y, _ = at(s, t, 0)
        part(box("Mortar dropping", (x - size, y - size * .8, elevation - .004),
                 (x + size, y + size * .7, elevation + size * .45), concrete), "infill")
    return obj


def infill(x0, x1, y, height, tooth):
    wall = brickwork("x", x0, x1, y, y + .23, height)
    for i in range(int((x1 - x0) / .25)):
        if (i + tooth) % 7 in (4, 5):
            continue
        x = x0 + i * .25 + .006
        solid("Loose top course", (x, y - rng.uniform(0, .011), height),
              (x + .232, y + .225, height + .08 + rng.uniform(-.006, .012)), brick, "infill", .006)
    return wall


# The playable concrete is flat. The surrounding slab and its broken edges have depth.
prism("Suspended floor slab", [(-10, -8), (10, -8), (10, 8), (8.7, 8.05), (5.4, 8),
                              (2.25, 8.06), (-2, 8), (-5.6, 8.02), (-10, 8)], -.35, -.004, concrete)
part(mesh("Trowelled floor", [(-10, -8, 0), (10, -8, 0), (10, 8, 0), (-10, 8, 0)],
          [(0, 1, 2, 3)], floor), "ground")
deck("Middle concrete slab", MIDDLE, MIDDLE_OPENING)
deck("Roof concrete slab", TOP, TOP_OPENING)
for x in (-9.7, -3.25, 3.25, 9.7):
    solid("Longitudinal drop beam", (x - .19, -8, 2.95), (x + .19, 8, 3.34), concrete, bevel=.015)
for y in (-7.7, -.25, 7.7):
    solid("Cross beam", (-10, y - .2, 2.97), (10, y + .2, 3.34), concrete, bevel=.02)
for x in (-9.65, -3.25, 3.25, 9.65):
    for y in (-7.65, -.25, 7.65):
        material = cast if (x, y) in prepared_columns else concrete
        atlas = "fittings" if (x, y) in ((-3.25, -.25), (3.25, -.25)) else "structure"
        solid("Square cast column", (x - .23, y - .24, 0), (x + .23, y + .24, 3.34), material, atlas, bevel=.027)
for x in (-8.3, -7.95, -7.6, -3.25, -2.97, 3.11, 3.38, 8.1, 8.42, 8.68):
    rod("Starter bar at slab edge", (x, 7.74, 3.22), (x + rng.uniform(-.13, .13), 8.34, 3.31 + rng.random() * .12), .012)
for x in (-7.6, -7.28, -6.96, -6.64, -6.32, -6):
    rod("Exposed lintel reinforcement", (x, 2.55, 2.07), (x + .055, 2.44, 2.6 + rng.random() * .17), .012)

infill(-9.8, -3.45, 2.55, 2.09, 1)
meeting_infill = infill(-3.04, .25, 5.22, 1.88, 4)
infill(-9.8, -3.5, 7.5, 1.54, 2)
infill(-3.0, 3.0, 7.5, .88, 0)
infill(3.49, 9.8, 7.5, .94, 3)
infill(-9.8, 4.7, -7.75, 2.94, 2)
infill(7.22, 9.8, -7.75, 2.94, 3)
solid("Doorway lintel", (4.55, -7.8, 2.25), (7.38, -7.47, 2.98), concrete, bevel=.01)
brickwork("y", -7.75, 3.1, 9.61, 9.9, 2.60)
brickwork("y", -7.75, 7.54, -9.94, -9.68, 2.67)

# ---------- half-finished work, grouped so the path from the doorway to the lamp stays open ----------
bamboo = surface("Weathered bamboo", tint=(.31, .22, .115), dirt=.65)
ply = surface("Cement-stained plywood", "plywood", (.46, .38, .30), 1.8, dirt=.85)
separate_height(ply)
sand = surface("River sand", "damp_sand", (.95, .86, .72), 1.3, dirt=.12)
gravel = surface("Crushed stone", "gravel_floor", (.62, .62, .64), .8, dirt=.2)
yellow = surface("Chipped yellow machine paint", "rusty_metal_02", (.60, .33, .06), 1.1, dirt=.8)
separate_height(yellow)
white_paper = surface("Cigarette paper", tint=(.55, .5, .42), dirt=.2)
iron = surface("Black worked iron", tint=(.055, .05, .046), rough=.55, dirt=.6, metal=.5)
rubber = surface("Site rubber", tint=(.03, .029, .027), dirt=.6)
clay = [surface(f"Fired brick {i}", "dirty_concrete", tint, .8, dirt=.5) for i, tint in enumerate(((.88, .32, .18), (.70, .235, .14), (1.0, .44, .25)))]
sheeting = surface("Dusty builder's plastic", tint=(.50, .55, .57), rough=.35, dirt=.45)
plastic = sheeting.node_tree
through, both = plastic.nodes.new("ShaderNodeBsdfTranslucent"), plastic.nodes.new("ShaderNodeMixShader")
solid_side = next(n for n in plastic.nodes if n.type == "BSDF_PRINCIPLED")
plastic.links.new(solid_side.inputs["Base Color"].links[0].from_socket, through.inputs["Color"])
both.inputs[0].default_value = .55
plastic.links.new(solid_side.outputs[0], both.inputs[1])
plastic.links.new(through.outputs[0], both.inputs[2])
plastic.links.new(both.outputs[0], next(n for n in plastic.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
blue_sheet = painted_surface("Blue woven tarpaulin", "cotton_jersey", (.11, .25, .49), .28, rough=.57, dirt=.35)
weathered(blue_sheet, (.22, .19, .15), (3.2, 3.2, 3), .48, .65, .65)
rope = painted_surface("Dirt-soaked delivery twine", "cotton_jersey", (.36, .26, .16), .12, rough=.86)
hem = painted_surface("Darkened doubled tarp hem", "cotton_jersey", (.073, .147, .29), .18, rough=.65)
bare_metal = painted_surface("Worn zinc edges on mixer panels", "rusty_metal_02", (.63, .58, .44), .20, rough=.61)

for index, (x, y) in enumerate(prepared_columns):
    face = y - .2415
    for row, z in enumerate((.58, 1.46, 2.38)):
        px = x + (-.085 if (row + index) % 2 else .074)
        radius = .018 + .003 * ((index + row) % 3)
        profile = [(px + radius*math.cos(i*math.tau/12), face, z+radius*math.sin(i*math.tau/12)) for i in range(12)]
        material = socket if (row + index) % 3 else cast
        part(mesh("Form tie pocket", profile, [tuple(range(12))], material), "fittings")

for x, y, flip in ((-3.25, -.25, 1), (3.25, -.25, -1)):
    face = x + flip*.2315
    for row, z in enumerate((.44, 1.06, 1.81, 2.64)):
        cy = y + (-.09 if row % 2 else .075)
        radius = .025 + (.004 if row % 2 else 0)
        verts = [(face, cy + radius*math.cos(i*math.tau/14), z + radius*math.sin(i*math.tau/14)) for i in range(14)]
        faces = tuple(range(14)) if flip == 1 else tuple(reversed(range(14)))
        part(mesh("Exposed tie pocket on pier return", verts, [faces], socket), "fittings")

solid("Temporary socket box on cast column", (3.14, -.543, 1.15), (3.264, -.487, 1.293), iron, "fittings", .009)
solid("Dusty socket face", (3.153, -.55, 1.169), (3.25, -.538, 1.278), ply, "fittings", .009)
for x, z in ((3.182, 1.202), (3.217, 1.202), (3.199, 1.241)):
    solid("Recess in socket", (x-.005, -.552, z-.007), (x+.005, -.546, z+.007), rubber, "fittings", .001)
for z in (1.42, 2.12, 2.66):
    solid("Surface conduit strap", (3.18, -.512, z-.012), (3.230, -.485, z+.012), rust, "fittings", .003)
rod("Temporary socket supply", (3.201, -.505, 1.286), (3.201, -.505, 2.997), .011, rubber, sides=12)


def block(x, y, w, d):
    obstacles.append((round(x, 3), round(y, 3), w, d))


def placed(name, x, y, z=0, angle=0, limit=900, height=None):
    if (name, limit) not in models:
        models[name, limit] = model(name, height=height, limit=limit)
    return part(put(models[name, limit], (x, y, z), angle), "stock")


models = {}


def turned(objects, x, y, z=0, angle=0, tilt=0, group="fittings"):
    where = Matrix.Translation((x, y, z)) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
    for obj in objects:
        obj.matrix_world = where @ obj.matrix_basis
        part(obj, group)


def mound(name, x, y, width, depth, height, material, seed):
    """A tipped heap with a crest, a slipped side and a feathered edge."""
    nx, ny = 26, 22
    verts = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx * 2 - 1, j / ny * 2 - 1
            r = math.hypot(u, v) * (1 + .22 * noise.noise(Vector((u * 1.3, v * 1.3, seed))))
            z = height * max(0, 1 - r) ** .9 * (1 + .25 * noise.noise(Vector((u * 2, v * 2, seed + 4))))
            z += .035 * noise.noise(Vector((u * 7, v * 7, seed))) * min(1, 5 * max(0, 1 - r))
            verts.append((x + u * width / 2, y + v * depth / 2, z - .012))
    faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)
             if max(verts[k][2] for k in (j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)) > -.011]
    obj = part(mesh(name, verts, faces, material), "stock")
    obj.data.polygons.foreach_set("use_smooth", [True] * len(faces))


def worn(obj, width=.006):
    """Knock the sharp edges off a hand-moulded thing."""
    edge = obj.modifiers.new("Worn edges", "BEVEL")
    edge.width, edge.segments = width, 1
    return obj


def bricks(x, y, angle, long, deep, high):
    """A dry-stacked cube of bricks, every one a little out of line and a few missing on top."""
    made = []
    for k in range(high):
        across = k % 2
        n, m = (long, deep) if not across else (long * 2, deep // 2)
        for i in range(n):
            for j in range(m):
                edge = i in (0, n - 1) or j in (0, m - 1) or k == high - 1
                if not edge or k == high - 1 and rng.random() < .3:
                    continue
                w, d = (.23, .11) if not across else (.11, .23)
                px, py = i * (w + .005) + rng.uniform(-.006, .006), j * (d + .005) + rng.uniform(-.006, .006)
                made.append(worn(box("Loose brick", (px, py, k * .076), (px + w, py + d, k * .076 + .072), rng.choice(clay))))
    turned(made, x, y, 0, angle, group="stock")


def cloth(name, corners, material, folds, seed, sag=0., tears=()):
    """A hanging or draped sheet between four corners: (top left, top right, bottom right, bottom left)."""
    a, b, c, d = (Vector(p) for p in corners)
    out = (b - a).cross(d - a).normalized()
    nx, ny = 30, 9
    verts = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            p = a.lerp(b, u).lerp(d.lerp(c, u), v)
            p += out * (.075 * math.sin(u * folds * math.tau + 1.3 * noise.noise(Vector((u * 3, v * 2, seed)))) * (.35 + .65 * v)
                        + .12 * noise.noise(Vector((u * 2.2, v * 2.2, seed + 9))))
            p.z -= sag * math.sin(math.pi * u) * (1 - v) + .10 * max(0, noise.noise(Vector((u * 5, 0, seed)))) * v
            verts.append(tuple(p))
    faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
             for j in range(ny) for i in range(nx) if (i, j) not in tears]
    sheet = thick(part(mesh(name, verts, faces, material), "stock"))
    sheet.data.polygons.foreach_set("use_smooth", [True] * len(faces))


def drape(name, x0, x1, y0, y1, top, reach, material, seed):
    """A loose sheet thrown over a stack: lumpy on top, folding down the sides, its spare length lying on the floor."""
    nx, ny = 46, 46
    verts = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = x0 - reach + (x1 - x0 + 2 * reach) * i / nx, y0 - reach + (y1 - y0 + 2 * reach) * j / ny
            px, py = min(max(u, x0), x1), min(max(v, y0), y1)
            over = math.hypot(u - px, v - py)
            way = Vector((u - px, v - py)) / over if over else Vector((0, 0))
            fold = noise.noise(Vector((px * 4.5 + way.x * 1.6, py * 4.5 + way.y * 1.6, seed)))
            lump = noise.noise(Vector((u * 2.6, v * 2.6, seed + 3)))
            level = top + .07 * lump * (1 - .5 * min(1, over * 3))
            drop = over * (1 + .12 * fold)
            out = .03 + .13 * min(1, over * 2.2) * (fold + .35) + max(0, drop - level)
            verts.append((px + way.x * out, py + way.y * out, max(.008 + .02 * abs(fold), level - drop)))
    faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    sheet = part(mesh(name, verts, faces, material), "stock")
    sheet.data.polygons.foreach_set("use_smooth", [True] * len(faces))
    sheet.data.materials.append(hem)
    for face in sheet.data.polygons:
        row, col = divmod(face.index, nx)
        if row in (0, ny-1) or col in (0, nx-1):
            face.material_index = 1


def stair(x0=-8.15, x1=-6.45, y0=3.98, steps=11, rise=.166, tread=.275):
    """A bare flight up to a half landing: sharp cast steps, a sloping soffit, bars waiting for the next flight."""
    cut = Random(66)
    top, end = steps * rise, 7.47
    under = lambda y: max(0, rise * (y - y0) / tread - .175)
    verts, faces = [], []

    def quad(*points):
        base = len(verts)
        verts.extend(points)
        faces.append((base, base + 1, base + 2, base + 3))

    levels = [0, *[(i + 1) * rise + cut.uniform(-.006, .006) for i in range(steps)], top]
    edges = [y0 + i * tread + cut.uniform(-.006, .006) for i in range(steps)] + [y0 + steps * tread, end]
    for i in range(steps + 1):
        a, b, z = edges[i], edges[i + 1], levels[i + 1]
        low = [under(a), under(b)] if i < steps else [top - .175, top - .175]
        quad((x0, a, levels[i]), (x1, a, levels[i]), (x1, a, z), (x0, a, z))
        for k in range(4):  # treads in strips, so their worn middle is a little lower than the ends
            xa, xb = x0 + (x1 - x0) * k / 4, x0 + (x1 - x0) * (k + 1) / 4
            quad((xa, a, z), (xb, a, z), (xb, b, z), (xa, b, z))
        quad((x1, a, low[0]), (x1, b, low[1]), (x1, b, z), (x1, a, z))
        quad((x0, b, low[1]), (x0, a, low[0]), (x0, a, z), (x0, b, z))
        quad((x0, b, low[1]), (x1, b, low[1]), (x1, a, low[0]), (x0, a, low[0]))
    part(mesh("Cast stair", verts, faces, concrete), "structure")
    for i in range(6, steps):  # the last steps are still in their boards
        a = edges[i]
        solid("Riser board", (x0 + .02, a - .024, levels[i] + .012), (x1 + .06, a - .002, levels[i + 1] - .008), wood if i % 2 else ply, "fittings")
    slope = math.atan2(rise, tread)
    side = box("Stair side board", (0, 0, -.19), (tread * 6 / math.cos(slope), .022, .13), ply)
    side.matrix_world = Matrix.Translation((x1 + .024, y0 + 5.4 * tread, 5.4 * rise)) @ Matrix.Rotation(pi / 2, 4, "Z") @ Matrix.Rotation(-slope, 4, "Y")
    part(side, "fittings")
    for x, y, z in ((x1 - .12, 7.15, top - .18), (x0 + .15, 7.15, top - .18), (x1 - .1, 6.25, under(6.25)), (x1 - .85, 6.6, under(6.6))):
        rod("Stair prop", (x + cut.uniform(-.05, .05), y, 0), (x, y, z), .038, bamboo, group="fittings")
    solid("Landing bearer", (x0 - .08, 7.08, top - .27), (x1 + .12, 7.2, top - .175), wood, "fittings")
    for i in range(9):
        x = x0 + .12 + i * (x1 - x0 - .24) / 8
        rod("Next flight bar", (x, 7.2, top - .06), (x + cut.uniform(-.02, .02), 7.22, top + .34), .0085)
        rod("Next flight bar", (x, 7.22, top + .34), (x + cut.uniform(-.05, .05), 6.72 + cut.uniform(-.08, .08), top + .72), .0085)
    for x in (x0 + .16, x1 - .16):
        rod("Next flight tie", (x0 + .1, 7.0 + (x - x0) * .02, top + .5), (x1 - .1, 6.98, top + .52), .006)
    post = [(x1 - .06, edges[i] + .14, levels[i + 1]) for i in (0, 4, 8)]
    for x, y, z in post:
        rod("Rail post", (x, y, z - .02), (x + cut.uniform(-.03, .03), y, z + .98), .03, bamboo, group="fittings")
    rod("Rail", (post[0][0] - .03, post[0][1] - .2, post[0][2] + .76), (post[2][0] - .03, post[2][1] + .25, post[2][2] + 1.03), .028, bamboo, group="fittings")
    for i in (1, 2, 4, 5, 7):
        for _ in range(3):
            size, x = cut.uniform(.012, .04), cut.uniform(x0 + .1, x1 - .15)
            part(box("Mortar dropping", (x - size, edges[i] + .06, levels[i + 1] - .002), (x + size, edges[i] + .06 + size * 1.7, levels[i + 1] + size * .5), concrete), "structure")


obstacles = []
# Bamboo and steel props carry timber bearers under the slab that is still curing.
for x0, x1, rows in ((5.0, 9.3, (-1.75, -.35, 1.05)), (-6.1, -3.7, (-6.55, -5.15, -3.75))):
    for y in rows:
        solid("Timber bearer", (x0 - .25, y - .05, 3.2), (x1 + .25, y + .05, 3.31), wood, "fittings")
        for i in range(round((x1 - x0) / 1.4) + 1):
            x = x0 + i * 1.4
            lean = rng.uniform(-.09, .09)
            if (i + round(y)) % 3:
                rod("Bamboo prop", (x + lean, y, .03), (x, y, 3.21), rng.uniform(.036, .046), bamboo)
                for z in (.62, 1.31, 1.94, 2.6):
                    k = z / 3.2
                    rod("Bamboo knuckle", (x + lean * (1 - k), y, z), (x + lean * (1 - k), y, z + .02), .05, bamboo)
                solid("Prop wedge", (x + lean - .11, y - .06, 0), (x + lean + .11, y + .06, .035), wood, "fittings")
            else:
                rod("Steel prop", (x, y, .03), (x, y, 1.75), .036)
                rod("Inner prop tube", (x, y, 1.7), (x, y, 3.2), .026)
                rod("Prop collar", (x, y, 1.66), (x, y, 1.78), .052)
                rod("Prop handle", (x - .13, y, 1.7), (x + .13, y, 1.7), .011)
                solid("Prop end plate", (x - .08, y - .08, 0), (x + .08, y + .08, .012), rust, "fittings")
            block(x + lean / 2, y, .18, .18)
for x, tilt in ((-8.25, -.15), (-6.55, .18)):
    rod("Crossed barrier plank", (x, 3.68, .32), (x + tilt * 8, 3.7, 1.02), .039, wood)
stair()
prop("wdkkaar", (-7.35, 3.63, .02), .12, 1, 1000, "fittings")
block(-7.25, 5.5, 2.45, 3.2)
block(-7.35, 3.64, 2.25, .82)

# One column is still a cage: the lower half is boxed in shuttering, the bars above wait for concrete.
cx, cy = .35, -3.9
for i in range(8):
    a = i * math.tau / 8 + pi / 8
    x, y = cx + max(-.17, min(.17, .24 * math.cos(a))), cy + max(-.17, min(.17, .24 * math.sin(a)))
    rod("Column bar", (x, y, .9), (x + rng.uniform(-.015, .015), y, 3.31), .0105)
for i in range(13):
    z = 1.16 + i * .165
    ring = [(cx - .185, cy - .185), (cx + .185, cy - .185), (cx + .185, cy + .185), (cx - .185, cy + .185)]
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        rod("Column tie", (ax, ay, z), (bx, by, z + rng.uniform(-.012, .012)), .006)
solid("Fresh concrete", (cx - .23, cy - .23, 0), (cx + .23, cy + .23, 1.05), concrete)
for lo, hi in (((-.27, -.29), (.27, -.24)), ((-.27, .24), (.27, .29)), ((-.29, -.24), (-.24, .24)), ((.24, -.24), (.29, .24))):
    solid("Column shutter", (cx + lo[0], cy + lo[1], .02), (cx + hi[0], cy + hi[1], 1.17), ply, "fittings")
for z in (.25, .62, .98):
    for y in (-.33, .33):
        solid("Shutter clamp", (cx - .43, cy + y - .035, z), (cx + .43, cy + y + .035, z + .07), wood, "fittings")
    for x in (-.33, .33):
        solid("Shutter clamp", (cx + x - .035, cy - .43, z + .075), (cx + x + .035, cy + .43, z + .145), wood, "fittings")
for a, b in (((cx + 1.15, cy + .1, .02), (cx + .3, cy + .02, .95)), ((cx - .1, cy - 1.1, .02), (cx - .02, cy - .3, .95))):
    rod("Raking strut", a, b, .035, bamboo)
block(cx, cy, .86, .86)
block(cx + .85, cy + .08, .7, .2)
block(cx - .08, cy - .85, .2, .6)

# Bars left sticking out of finished columns for the walls to tie into.
for x, y, sx, sy in ((-3.25, -.25, 1, 0), (-3.25, -.25, 0, -1), (3.25, -.25, -1, 0), (3.25, -.25, 0, 1), (9.65, -.25, -1, 0), (-9.65, -.25, 1, 0),
                     (3.25, 7.65, 0, -1), (-3.25, 7.65, 0, -1)):
    for i in range(5):
        z = .55 + i * .5
        for off in (-.12, .12):
            a = (x + sx * .22 + sy * off, y + sy * .22 + sx * off, z)
            rod("Wall tie bar", a, (a[0] + sx * rng.uniform(.22, .4), a[1] + sy * rng.uniform(.22, .4), z + rng.uniform(-.13, .05)), .006)
for i in range(13):
    x = -9.1 + i * .06
    rod("Bundled bar", (x, 6.9 - i % 3 * .06, .02 + i % 3 * .022), (x + .7, 3.0 + i % 4 * .1, .02 + i % 3 * .022), .009)

# Sand, stone and the mixer make one working corner.
mound("Sand heap", 3.05, -6.15, 2.7, 2.2, 1.02, sand, 2)
block(3.05, -6.2, 2.1, 1.8)
mound("Gravel heap", -1.55, -6.25, 2.6, 2.1, .84, gravel, 7)
block(-1.55, -6.3, 2.1, 1.7)
for i in range(46):
    a, r = rng.uniform(0, math.tau), rng.uniform(.8, 1.75)
    x, y = -1.55 + r * 1.2 * math.cos(a), max(-7.4, -6.25 + r * math.sin(a))
    prop(rng.choice(("uc1iccejw", "uc1jagbjw", "uc1jagnjw")), (x, y, -.008), a, rng.uniform(.25, .55), 26)


def revolve(name, profile, material, sides=18):
    verts = [(r * math.cos(math.tau * i / sides), r * math.sin(math.tau * i / sides), z) for z, r in profile for i in range(sides)]
    faces = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i)
             for j in range(len(profile) - 1) for i in range(sides)]
    obj = mesh(name, verts, faces, material)
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    return thick(obj)


drum = [revolve("Mixer drum", ((-.42, .02), (-.41, .27), (-.3, .39), (.05, .45), (.12, .45), (.52, .25)), yellow, 48),
        revolve("Mixer ring gear", ((.03, .455), (.03, .495), (.09, .495), (.09, .455)), iron, 84),
        rod("Mixer paddle", (-.3, 0, -.2), (.2, .05, .25), .02, iron),
        revolve("Cement polish on the rolled mixer lip", ((.52, .25), (.535, .263), (.55, .269),
                (.559, .263), (.556, .249), (.538, .238), (.497, .24)), bare_metal, 48)]
for v in drum[1].data.vertices:
    if v.index % 4 < 2:
        v.co.x, v.co.y = v.co.x * .94, v.co.y * .94
turned(drum, -5.2, -1.2, 1.12, .7, 1.05)
frame = [rod("Mixer frame", a, b, .03, yellow) for a, b in (
    ((-.55, -.5, .3), (.55, -.5, .3)), ((-.55, .5, .3), (.55, .5, .3)), ((-.55, -.5, .3), (-.55, .5, .3)), ((.55, -.5, .3), (.55, .5, .3)),
    ((-.55, -.05, .3), (-.52, 0, 1.12)), ((.55, -.05, .3), (.52, 0, 1.12)), ((-.55, .5, .3), (-.52, 0, 1.12)), ((.55, .5, .3), (.52, 0, 1.12)),
    ((-.5, .55, .3), (-.5, .6, 0)), ((.5, .55, .3), (.5, .6, 0)), ((0, -.5, .32), (0, -1.15, .42)))]
for x in (-.62, .62):
    frame += [rod("Mixer wheel", (x - .05, -.42, .27), (x + .05, -.42, .27), .27, rubber, 32), rod("Mixer hub", (x - .06, -.42, .27), (x + .06, -.42, .27), .12, yellow, 20)]
frame += [box("Mixer engine cover", (.6, -.2, .42), (.95, .3, .95), yellow), box("Engine vent", (.95, -.1, .5), (.957, .2, .8), iron),
          rod("Tipping wheel", (-.68, 0, 1.12), (-.65, 0, 1.12), .28, iron, 16)]
for z in (.53, .573, .624, .675, .727, .765):
    frame.append(solid("Mixer cooling louvre", (.956, -.084, z), (.973, .185, z+.017), bare_metal, "fittings", .004))
frame.append(solid("Mixer cover latch", (.953, .212, .814), (.979, .257, .882), iron, "fittings", .005))
turned(frame, -5.2, -1.2, 0, .7)
block(-5.2, -1.2, 1.75, 1.6)

tray = [thick(mesh("Barrow tray", [(-.36, -.24, .36), (.3, -.2, .32), (.3, .2, .32), (-.36, .24, .36), (-.5, -.33, .66), (.52, -.3, .6), (.52, .3, .6), (-.5, .33, .66)],
                   [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], yellow)),
        rod("Barrow wheel", (.62, -.045, .19), (.62, .045, .19), .19, rubber, 18), rod("Barrow hub", (.62, -.055, .19), (.62, .055, .19), .08, iron, 10)]
for y in (-.24, .24):
    tray += [rod("Barrow handle", (.62, y * .35, .19), (-1.0, y * 1.15, .62), .019, iron), rod("Barrow leg", (-.3, y, .38), (-.36, y * 1.1, 0), .017, iron)]
turned(tray, 2.2, 5.6, 0, 2.6)
block(2.3, 5.55, 1.6, 1.0)
heaped = mesh("Sand in the barrow", [(-.4, -.27, .56), (.4, -.24, .53), (.4, .24, .53), (-.4, .27, .56), (0, 0, .72)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], sand)
turned([heaped], 2.2, 5.6, 0, 2.6)

# Cement, bricks and blocks near the east wall.
def dusty_sack(asset, name, color, dust):
    data, dimensions = asset
    data = data.copy()
    for index, original in enumerate(data.materials):
        material = original.copy()
        material.name = name
        tree = material.node_tree
        shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
        base = shader.inputs["Base Color"].links[0].from_socket
        tree.links.new(blend(tree, dust, base, color), shader.inputs["Base Color"])
        data.materials[index] = material
    return data, dimensions


bag = asset("cement_bag")
bag_variants = (dusty_sack(bag, "Faded cement sack print", (.36, .30, .235), .44),
                dusty_sack(bag, "Cement powder on the lower sacks", (.35, .32, .27), .68),
                dusty_sack(bag, "Unbleached sack with worn print", (.40, .36, .285), .83))
sack_rng = Random(418)  # Leave subsequent authored prop placement deterministic.
prop("vh1jegi", (8.55, -4.45, .0), pi / 2, 1.1, 700)
prop("vh1jegi", (8.55, -3.5, .0), pi / 2 + .05, 1.1, 700)
for z in range(6):
    for i in range(4 if z < 4 else 3 if z == 4 else 2):
        x, y = 8.27 + .56 * (i % 2) + rng.uniform(-.03, .03), -4.35 + .78 * (i // 2) + rng.uniform(-.03, .03)
        bag_variant = bag_variants[(2*z+i) % len(bag_variants)]
        tilt = rng.uniform(-.07, .07) + (pi if rng.random() < .5 else 0)
        size = (sack_rng.uniform(1.03, 1.13), sack_rng.uniform(1.04, 1.1), sack_rng.uniform(.85, .93))
        part(put(bag_variant, (x, y, .14 + z * .125), tilt, size, 620), "stock")
for x, y, a in ((7.55, -4.7, .9), (7.4, -3.6, 2.2)):
    part(put(bag_variants[1], (x, y, 0), a, 1, 620), "stock")
block(8.45, -3.95, 1.6, 2.0)
drape("Cement cover", 8.42, 9.3, -4.98, -2.98, .95, .52, blue_sheet, 5)
for x, top, low in ((8.25, .919, .143), (8.84, .919, .141)):
    cable = [(x-.012, -4.43, top+.008), (x, -4.676, top-.026),
             (x+.01, -4.735, top-.093), (x+.022, -4.738, .37), (x+.004, -4.716, low)]
    part(wires([(a, b, .008) for a, b in zip(cable, cable[1:])], .008, rope), "fittings").name = "Cement pallet binding rope"
bricks(7.25, 2.0, .06, 7, 6, 11)
bricks(-2.9, 4.62, .03, 3, 4, 6)
block(-2.55, 4.85, .85, .55)
bricks(6.9, 3.6, -.05, 5, 6, 7)
block(8.1, 2.35, 1.9, 1.05)
block(7.5, 3.95, 1.5, 1.0)
for i in range(26):
    x, y = rng.choice(((6.4, 2.3), (6.1, 4.2), (-2.6, 4.55), (-8.4, 1.9), (3.9, 6.3)))
    obj = worn(box("Fallen brick", (-.115, -.055, 0), (.115, .055, .072), rng.choice(clay)))
    turned([obj], x + rng.gauss(0, .33), y + rng.gauss(0, .3), 0, rng.uniform(0, pi), group="stock")

# Short hooked offcuts sit on the existing stack footprint.
for i in range(14):
    x, z = -8.64 + i * .065, .442 + i % 3 * .014
    a = (x, .33, z)
    b = (x + .14, 1.69 + i % 4 * .07, z + .013)
    c = (x + .19, b[1] + .13, z + .023)
    d = (x + .32, c[1] + .09, z + .032)
    for start, end in ((a, b), (b, c), (c, d)):
        rod("Bent shuttering tie", start, end, .009, sides=5)
for i in range(11):
    prop("vk2sdis", (7.5 + .42 * (i % 4), 6.52 + .21 * (i // 4 % 2), .0 + .2 * (i // 8)), .04 * (i % 3), .98, 300)
block(8.15, 6.62, 2.0, .62)
prop("tfxteboda", (-7.65, -2.5, -.018), .26, (.79, .69, .83), 3400)
block(-7.65, -2.5, 2.65, 2.75)

# Boards: a flat stack, a row leaning on the brickwork, and the ones thrown down as a gangway.
for i in range(9):
    x = -8.75 + rng.uniform(-.05, .05)
    solid("Stacked formwork", (x, .2 + rng.uniform(-.08, .08), .03 + i * .045), (x + 1.2, 2.25 + rng.uniform(-.08, .08), .068 + i * .045), ply if i % 3 else wood, "stock", .004)
block(-8.15, 1.25, 1.4, 2.25)
for i in range(7):
    x, top = -6.4 + i * .36, rng.uniform(1.75, 2.35)
    board = box("Leaning shutter board", (-.15, -.017, 0), (.15, .017, top), wood if i % 2 else ply)
    turned([board], x, 2.0 + rng.uniform(-.06, .06), 0, rng.uniform(-.04, .04), -.2, "stock")
block(-5.3, 2.2, 2.7, .55)
for x, y, a, w in ((3.9, .95, .5, 2.7), (4.25, 1.2, .56, 2.4), (-.8, 6.4, .06, 2.8)):
    turned([box("Gangway plank", (-w / 2, -.14, .004), (w / 2, .14, .042), wood)], x, y, 0, a, group="stock")
prop("rjgmQ", (-3.9, 1.35, -.02), .35, (.75, .75, .28), 420)
prop("rjgmQ", (8.9, 5.1, -.02), 2.5, (1.2, 1.2, .5), 420)
prop("rjgmQ", (-1.5, 4.7, -.02), 1.7, (.58, .58, .2), 420)

ladder = model("Ladder_Timber_Lashed_3m", limit=1500)
leaning = part(put(ladder, (3.72, -.95, 0), .12), "stock")
leaning.rotation_euler.x = -.2
block(3.72, -.75, .62, .65)
placed("Bucket_Turquoise", -4.2, -2.35, 0, .4, 500)
placed("Bucket_White_Lidded", 1.45, 6.6, 0, 2, 500)
placed("Bags_Cement_Stack", -3.9, -2.9, 0, .3, 900)
block(-4.0, -2.75, .9, .7)
placed("Sandals_Pair", -2.75, 5.0, 0, .7, 260)
placed("Mug_Enamel", -1.34, 3.58, .825, 1, 400)
prop("teraccgda", (-4.35, .35, 0), 1, 1, 700)
block(-4.35, .35, .6, .6)
revolved = [revolve("Iron pan", ((.012, .02), (.012, .13), (.06, .2), (.1, .235)), iron, 14)]
turned(revolved, 1.3, -5.2, 0, 0)
turned([revolve("Iron pan", ((.012, .02), (.012, .13), (.06, .2), (.1, .235)), iron, 14)], -4.1, -.55, 0, 0)
prop("wdqqeae", (-4.75, 1.0, .0), .4, 1.5, 420)
prop("wdqqeae", (.05, 4.75, .0), 1.4, 1.3, 420)

# A trestle bench, and the grit, offcuts and chips a floor collects between sweepings.
trestle = [box("Trestle top", (-.85, -.3 + i * .205, .74), (.85, -.11 + i * .205, .785), wood if i else ply) for i in range(3)]
for x in (-.62, .62):
    trestle += [rod("Trestle leg", (x, side * .12, .74), (x + .05, side * .36, 0), .026, wood) for side in (-1, 1)]
    trestle.append(rod("Trestle brace", (x + .03, -.25, .34), (x + .03, .25, .34), .018, wood))
trestle.append(box("Offcut", (.4, -.15, .785), (.7, -.06, .83), wood))
turned(trestle, -1.15, -.75, 0, .35, group="stock")
prop("trowel_01", (-1.27, -.75, .786), -.22, .93, 360)
prop("garden_gloves_01", (-1.58, -.85, .786), -.45, .87, 640, "fittings").name = "Worker gloves on trestle"
prop("measuring_tape_01", (-.51, -.57, .786), .69, 1, 420, "fittings").name = "Trestle tape measure"
block(-1.15, -.75, 1.8, 1.15)
for x, y, a, w, d, mat in ((1.5, 3.3, .3, 1.22, 1.9, ply), (4.3, -2.6, 1.3, .9, 1.5, ply), (-3.6, 3.7, .1, .7, 1.1, ply)):
    turned([box("Plywood sheet on the floor", (-w / 2, -d / 2, .004), (w / 2, d / 2, .018), mat)], x, y, 0, a, group="stock")
for i in range(150):
    x, y = rng.uniform(-9, 9), rng.uniform(-7.3, 7)
    if any(abs(x - a) < w / 2 and abs(y - b) < d / 2 for a, b, w, d in obstacles):
        continue
    if i % 3 == 0:
        size = rng.uniform(.015, .045)
        turned([box("Brick chip", (-size, -size * .7, -.004), (size, size * .7, size * .8), rng.choice(clay))], x, y, 0, rng.uniform(0, pi), group="stock")
    elif i % 3 == 1:
        prop(rng.choice(("uc1iccejw", "uc1jagbjw")), (x, y, -.008), x, rng.uniform(.2, .6), 24)
    else:
        turned([box("Timber offcut", (-rng.uniform(.05, .22), -.02, .002), (.08, .02, .022), wood)], x, y, 0, rng.uniform(0, pi), group="stock")
for x, y in ((-1.75, 3.2), (-1.0, 3.05), (-.75, 3.3), (-1.5, 3.05), (-2.4, 3.2), (-.9, 4.3)):
    turned([rod("Cigarette end", (0, 0, .005), (.028, 0, .005), .004, white_paper, 5)], x, y, 0, x * 7, group="stock")

# Plastic hung over the open side, and a torn strip by the stair.
cloth("Hung plastic", ((4.6, 7.35, 2.96), (7.6, 7.38, 2.95), (7.3, 7.15, .98), (4.9, 7.1, 1.35)), sheeting, 11, 1, .10)
cloth("Torn plastic", ((-9.45, 1.0, 2.95), (-9.45, -1.9, 2.95), (-9.3, -1.6, 1.0), (-9.3, .7, .7)), sheeting, 6, 3, .12)

# Builder's notes in chalk and red oxide, straight on the concrete and brick.
notes = SRC / "places" / "site-signs"


def chalk(name, base, centre, width, height, facing, color=(.72, .70, .64), wall=None):
    """Lettering only: the wall's own material shows wherever the picture is dark."""
    material = base.copy()
    material.name = name
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    writing = tree.nodes.new("ShaderNodeTexImage")
    writing.image = bpy.data.images.load(str(notes / f"{name}.png"))
    writing.extension = "CLIP"
    writing.image.colorspace_settings.name = "Non-Color"
    grain = tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 60
    tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"], grain.inputs["Vector"])
    amount = calc(tree, "MULTIPLY", writing.outputs[0], calc(tree, "ADD", grain.outputs[0], .32))
    tree.links.new(blend(tree, amount, shader.inputs["Base Color"].links[0].from_socket, color), shader.inputs["Base Color"])
    out = Vector(facing)
    right = Vector((0, 0, 1)).cross(out)
    if wall is not None:
        origin = Vector(centre) - right * width / 2 - Vector((0, 0, height / 2))
        data = wall.data
        data.update(calc_edges=True)
        layer = data.uv_layers.new(name="UVMap")
        layer.active_render = True
        slot = len(data.materials)
        data.materials.append(material)
        for face in data.polygons:
            if face.material_index != 0 or face.normal.dot(out) < .99:
                continue
            face.material_index = slot
            for index in face.loop_indices:
                local = data.vertices[data.loops[index].vertex_index].co - origin
                layer.uv[index].vector = local.dot(right) / width, local.z / height
        part(wall, "fittings")
        return
    c, up = Vector(centre) + out * .004, Vector((0, 0, height / 2))
    corners = [c - right * width / 2 - up, c + right * width / 2 - up, c + right * width / 2 + up, c - right * width / 2 + up]
    part(mesh(name, [tuple(p) for p in corners], [(0, 1, 2, 3)], material, [(0, 0), (1, 0), (1, 1), (0, 1)]), "signs")


chalk("column", concrete, (3.25, -.49, 1.72), .40, .56, (0, -1, 0))
chalk("level", concrete, (-3.02, -.25, 1.35), .42, .42, (1, 0, 0), (.45, .06, .035))
chalk("count", brick, (-.36, 5.22, 1.23), .90, .65, (0, -1, 0), (.78, .73, .65), wall=meeting_infill)
chalk("cast", concrete, (9.42, -.25, 1.62), .42, .6, (-1, 0, 0))
chalk("edge", brick, (1.6, 7.5, .5), 2.1, .5, (0, -1, 0))

# The lamp, table and two seats are the focal point in both chapters.
prop("uizhacnga", (-1.22, 3.69, .018), -.37, .96, 1900, "fittings")
chair = asset("plastic_monobloc_chair_01")
part(put(chair, (-2.19, 3.77, .02), 1.62, .83 / chair[1][2], 900), "fittings")
prop("vifpceyaw", (-.37, 4.04, .02), -2.53, 1.28, 1600, "fittings")
mat = surface("Dust in the reed mat", tint=(.27, .177, .09), rough=.93, dirt=.48)
tree = mat.node_tree
shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
weave = tree.nodes.new("ShaderNodeTexWave")
weave.bands_direction = "X"
weave.inputs["Scale"].default_value = 20
weave.inputs["Distortion"].default_value = .71
tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"], weave.inputs["Vector"])
base = shader.inputs["Base Color"].links[0].from_socket
tree.links.new(blend(tree, weave.outputs[0], base, (.14, .093, .048)), shader.inputs["Base Color"])
weathered(mat, (.24, .185, .116), (4.2, 4.2, 5), .37, .63, .7)
mat_points = []
for y in (-.59, -.37, .16, .59):
    for i in range(13):
        x = -1.17 + i * 2.3 / 12
        edge = math.sin(i * 5 + y * 19)
        curl = .025 * max(0, (i - 9) / 3) ** 2 if y < -.5 else 0
        mat_points.append((x, y + .017 * edge, .013 + curl))
mat_faces = [(j * 13 + i, j * 13 + i + 1, (j + 1) * 13 + i + 1, (j + 1) * 13 + i)
             for j in range(3) for i in range(12)]
turned([mesh("Worn reed meeting mat", mat_points, mat_faces, mat)], -1.27, 3.75, 0, -.09, group="stock")
prop("modified_thermos", (-1.45, 3.79, .825), .7, .86, 520, "fittings")
turned([revolve("Steel saucer", ((.001, .005), (.001, .083), (.012, .104), (.016, .105)), iron, 16)],
       -1.11, 3.61, .847, 0, group="fittings")
for x, y, drop in ((-3.25, -.25, .41), (3.25, -.25, .53), (-5.5, 2.68, .36)):
    part(wires([((x + .25, y, 3.19), (x + .42, y + .07, 3.18 - drop), .07),
                ((x + .42, y + .07, 3.18 - drop), (x + .54, y + .11, 3.21 - drop), .035)], .006), "fittings")
prop("vgyide1aw", (-1.2, 3.68, 2.59), pi / 7, .51, 1100, "fittings")
part(wires([((-3.25, -.25, 3.06), (-1.2, 3.68, 3.21), .14),
            ((-1.2, 3.68, 3.21), (-1.2, 3.68, 2.74), 0)], .009), "fittings")
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.048, location=(-1.2, 3.68, 2.57))
bulb = bpy.context.object
bulb.name = "Warm work bulb"
bulb.data.materials.append(white)
part(bulb, "fittings")
light("Work bulb", "POINT", (-1.2, 3.68, 2.47), (1, .60, .29), 420, size=.14)
# A bare tube on the beam lets the men work the mixer corner. It stays weaker and colder than the lamp.
tube = surface("Work tube", dirt=0)
emission(tube, (.72, .9, 1), 3.2)
rod("Fluorescent tube", (3.25, -4.9, 2.86), (3.25, -3.75, 2.86), .019, tube, 10)
solid("Tube batten", (3.21, -4.98, 2.885), (3.29, -3.67, 2.95), iron, "fittings")
part(wires([((3.25, -3.7, 2.92), (3.25, -.45, 2.93), .06)], .008), "fittings")
data = bpy.data.lights.new("Work tube", "AREA")
data.shape, data.size, data.size_y, data.energy, data.color = "RECTANGLE", .05, 1.15, 62, (.70, .88, 1)
glow = bpy.data.objects.new("Work tube", data)
glow.location = (3.25, -4.32, 2.83)
scene.collection.objects.link(glow)
light("Moon through north opening", "SUN", (4, 15, 7), (.44, .62, 1), .58,
      direction=(-.17, -1, -.35), size=.075)

# ---------- the city, in three layers that sink into lamp-lit haze ----------
HAZE = (.105, .088, .092)


def far_material(name, haze, wide, storey, lit, seed=0, tint=(1, 1, 1), windows=True):
    """Dark blocks with a few occupied windows. The further the layer, the more of it is haze."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    where = tree.nodes.new("ShaderNodeNewGeometry")
    p, n = tree.nodes.new("ShaderNodeSeparateXYZ"), tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(where.outputs["Position"], p.inputs[0])
    tree.links.new(where.outputs["Normal"], n.inputs[0])
    m = lambda op, *v: calc(tree, op, *v, clamp=False)
    across = m("DIVIDE", m("ADD", p.outputs[0], m("MULTIPLY", p.outputs[1], .83)), wide)
    up = m("DIVIDE", m("ADD", p.outputs[2], 40), storey)
    cell = tree.nodes.new("ShaderNodeCombineXYZ")
    tree.links.new(m("FLOOR", across), cell.inputs[0])
    tree.links.new(m("FLOOR", up), cell.inputs[1])
    cell.inputs[2].default_value = seed
    chance = tree.nodes.new("ShaderNodeTexWhiteNoise")
    chance.noise_dimensions = "3D"
    tree.links.new(cell.outputs[0], chance.inputs["Vector"])
    fx, fz = m("FRACT", across), m("FRACT", up)
    tone = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(chance.outputs["Color"], tone.inputs[0])
    red, green, blue = tone.outputs
    # No two windows quite alike: width, sill, blind and lamp all come from the cell's own random numbers.
    half = m("ADD", .11, m("MULTIPLY", green, .2))
    window = m("MULTIPLY", m("LESS_THAN", m("ABSOLUTE", m("SUBTRACT", fx, .5)), half),
               m("MULTIPLY", m("GREATER_THAN", fz, m("ADD", .2, m("MULTIPLY", blue, .2))), m("LESS_THAN", fz, m("ADD", .68, m("MULTIPLY", red, .16)))))
    window = m("MULTIPLY", window, m("LESS_THAN", m("ABSOLUTE", n.outputs[2]), .4))
    window = m("MULTIPLY", window, m("LESS_THAN", red, .86)) if windows else 0.
    on = m("MULTIPLY", window, m("LESS_THAN", chance.outputs["Value"], lit))
    lamp = blend(tree, m("GREATER_THAN", red, .28), (1.0, .50, .17), (.95, .70, .40))
    lamp = blend(tree, m("GREATER_THAN", red, .5), lamp, (.62, .82, .85))
    lamp = blend(tree, m("GREATER_THAN", red, .76), lamp, (.22, .32, .75))
    dim = m("ADD", .16, m("MULTIPLY", m("POWER", blue, 2.2), .85))
    blind = m("SUBTRACT", 1, m("MULTIPLY", m("GREATER_THAN", m("ADD", fx, m("MULTIPLY", green, .5)), .78), .62))
    lamp = blend(tree, 1, lamp, blend(tree, m("MULTIPLY", dim, blind), (0, 0, 0), (1, 1, 1)), "MULTIPLY")
    # Each side of a block takes the night differently: moon on the roofs, dark flanks, street glow from below.
    stain = tree.nodes.new("ShaderNodeTexNoise")
    stain.inputs["Scale"].default_value, stain.inputs["Detail"].default_value = .7, 5
    tree.links.new(where.outputs["Position"], stain.inputs["Vector"])
    wall = blend(tree, calc(tree, "MULTIPLY", stain.outputs[0], 1.1), (.009, .011, .017), (.026, .028, .038))
    wall = blend(tree, 1, wall, tint, "MULTIPLY")
    wall = blend(tree, m("GREATER_THAN", m("ABSOLUTE", n.outputs[0]), .5), wall, blend(tree, 1, wall, (.36, .40, .52), "MULTIPLY"))
    wall = blend(tree, m("GREATER_THAN", n.outputs[2], .5), wall, (.036, .046, .072))
    wall = blend(tree, m("LESS_THAN", n.outputs[2], -.5), wall, (.004, .004, .005))
    wall = blend(tree, calc(tree, "MULTIPLY", calc(tree, "MULTIPLY", m("SUBTRACT", -1, p.outputs[2]), .11), .55), wall, (.085, .052, .028))
    wall = blend(tree, calc(tree, "MULTIPLY", window, .7), wall, (.003, .004, .007))
    low = calc(tree, "ADD", haze, m("MULTIPLY", m("SUBTRACT", 4, p.outputs[2]), .028))
    color = blend(tree, low, wall, HAZE)
    color = blend(tree, calc(tree, "MULTIPLY", on, 1 - haze * .5), color, lamp)
    glow = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(color, glow.inputs["Color"])
    tree.links.new(glow.outputs[0], next(x for x in tree.nodes if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    return material


far_rng = Random(77)


for x, y, w, d, top in ((-33, 25, 6.8, 6, 3.4), (-24.8, 21.5, 5.2, 5, -.6), (-18.6, 27, 6.4, 6, 6.6), (-11.2, 20, 4.6, 5, .9), (-5.6, 25.5, 5.2, 5, 4.1),
                        (.7, 19.5, 4.4, 5, -1.3), (5.6, 24, 5.4, 6, 2.5), (11.6, 28, 6.2, 5, 8.3), (17.2, 21, 5.6, 5, .5), (24.4, 26, 6.6, 6, 5.1), (32, 22, 6, 5, 1.7)):
    night_skyline(x, y, w, d, top, detail=top >= 4.0)
for i in range(15):
    x = -47 + i * 6.7 + far_rng.uniform(-1.5, 1.5)
    y = far_rng.uniform(33, 43)
    width, top = far_rng.uniform(4, 7.5), far_rng.uniform(-1, 9.5)
    night_skyline(x, y, width, 5, top, detail=False)
for x, y, w, d, top in ((-19, 27, 5.8, 6, .7), (-12.4, 23, 5.1, 5, 4.4),
                        (-6.1, 20, 5.1, 6, .6), (.5, 23, 6.1, 6, 3.2),
                        (8.1, 26, 6.9, 6, 6.7), (16.8, 20, 6.7, 5, 1.4)):
    night_skyline(-x - w, -y - d, w, d, top, detail=False)
near = far_material("Crane steel", .3, 1, 1, 0, 0, (1, 1, 1), windows=False)

city, size = model("skyline")
for distance, tall, haze, shift, turn, lit in ((55, 24, .60, -6, 0, .26), (74, 30, .80, 9, pi, .26),
                                               (-50, 21, .62, 5, pi, .26), (-67, 25, .78, -8, 0, .26)):
    copy = city.copy()
    copy.materials.clear()
    copy.materials.append(far_material(f"Towers at {distance} m", haze, 1.05 if abs(distance) < 60 else 1.3, 1.1 if abs(distance) < 60 else 1.35, lit, distance))
    for face in copy.polygons:
        face.material_index = 0
    part(put((copy, size), (shift, distance, -10), turn, (tall / size[2] * 1.15, tall / size[2] * .6, tall / size[2]), limit=1300), "skyline")
# A tower crane, because every such view has one.
rod("Crane mast", (-9.6, 39, -12), (-9.6, 39, 12.5), .16, near, group="skyline", sides=4)
rod("Crane jib", (-13.5, 39, 11.6), (-1.2, 39, 11.9), .11, near, group="skyline", sides=4)
for a, b in (((-9.6, 39, 13.3), (-2.5, 39, 11.95)), ((-9.6, 39, 13.3), (-13.2, 39, 11.7)), ((-3.4, 39, 11.8), (-3.4, 39, 7.6))):
    rod("Crane rope", a, b, .035, near, group="skyline", sides=4)
beacon = bpy.data.materials.new("Crane beacon")
beacon.use_nodes = True
emission(beacon, (1, .06, .03), 2)
part(box("Crane beacon", (-9.72, 38.8, 13.2), (-9.48, 39, 13.45), beacon), "skyline")

night = bpy.data.materials.new("Night sky over a lit city")
night.use_nodes = True
tree = night.node_tree
spot = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
unit = tree.nodes.new("ShaderNodeVectorMath")
unit.operation = "NORMALIZE"
tree.links.new(spot, unit.inputs[0])
height = tree.nodes.new("ShaderNodeSeparateXYZ")
tree.links.new(unit.outputs[0], height.inputs[0])
squash = tree.nodes.new("ShaderNodeMapping")
squash.inputs["Scale"].default_value = (2.1, 2.1, 9)
tree.links.new(unit.outputs[0], squash.inputs["Vector"])
cloud = tree.nodes.new("ShaderNodeTexNoise")
cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value, cloud.inputs["Distortion"].default_value = 1.1, 7, .5
tree.links.new(squash.outputs[0], cloud.inputs["Vector"])
rise = calc(tree, "POWER", calc(tree, "MULTIPLY", height.outputs[2], 2.1), .55)
color = blend(tree, rise, HAZE, (.012, .021, .05))
bank = calc(tree, "MULTIPLY", calc(tree, "SUBTRACT", cloud.outputs[0], .47), 4.2)
color = blend(tree, calc(tree, "MULTIPLY", bank, .5), color, blend(tree, rise, (.15, .115, .105), (.034, .042, .072)))
glow = tree.nodes.new("ShaderNodeEmission")
tree.links.new(color, glow.inputs["Color"])
tree.links.new(glow.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
dome(night, 95, -47)
for obj in scene.objects:
    if obj.get("place_part") == "skyline":
        obj.visible_diffuse = obj.visible_glossy = obj.visible_shadow = False

world = scene.world = bpy.data.worlds.new("Cloudy navy sky")
world.use_nodes = True
background = world.node_tree.nodes.get("Background")
background.inputs["Color"].default_value = (.095, .15, .30, 1)
background.inputs["Strength"].default_value = .85
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = .86

walk = [-9.28, 9.28, -7.58, 7.12]
obstacles += [
    (-3.25, -.25, .55, .57), (3.25, -.25, .55, .57),
    (-6.63, 2.67, 6.35, .3), (-1.4, 5.34, 3.3, .32),
    (-1.22, 3.69, .65, .65), (-2.19, 3.77, .57, .57), (-.37, 4.04, .57, .57),
]
middle_blocks, roof_blocks = [], []
boards = []


def scan(name, x, z, y, dims, limit, yaw=0, group="stock"):
    """Place a Bazaar scan at a measured size using its albedo, normal and roughness."""
    item = asset(name, maps=2)
    if "sourceSha256" not in USED[name]:
        source = SRC / "bazaar" / name / f"{name}.fbx"
        USED[name]["sourceSha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    return part(put(item, (x, z, y), yaw, tuple(dims / item[1]), limit), group)


def reused_movable(name, at, yaw):
    """Use the project's existing authored prop as a baked stand-in for the story worker."""
    path = Path(__file__).resolve().parents[2] / "public" / f"junkyard-{name}.glb"
    USED[f"site-{name}"] = dict(name=f"Project Margin {name}", author="Project Margin",
                                license="project-original", url=f"public/{path.name}",
                                modifications="Repositioned and baked into the construction site",
                                sourceSha256=hashlib.sha256(path.read_bytes()).hexdigest())
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = set(bpy.data.objects) - before
    placement = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, "Z")
    for obj in imported:
        if obj.type == "MESH":
            baked = bpy.data.objects.new(f"Den {name}", obj.data)
            scene.collection.objects.link(baked)
            baked.matrix_world = placement @ obj.matrix_world
            part(baked, "stock")
    for obj in imported:
        bpy.data.objects.remove(obj)


def shelf(name, x, z, y, w, d, blocks=None):
    for a in (x - w/2 + .035, x + w/2 - .035):
        for b in (z - d/2 + .035, z + d/2 - .035):
            solid(f"{name} leg", (a-.03, b-.03, y), (a+.03, b+.03, y+.87), wood, "stock", .008)
    for h in (.19, .51, .88):
        for j in range(3):
            b = z - d/2 + j*d/3
            solid(name, (x-w/2, b, y+h-.055), (x+w/2, b+d/3-.008, y+h), ply, "stock", .008)
    if blocks is not None:
        blocks.append((x, z, w, d))


def rail_run(a, b, y, blocks):
    """Set the rail and its blocking strip from the same two endpoints."""
    x0, z0 = a
    x1, z1 = b
    distance = math.dist(a, b)
    count = max(1, math.ceil(distance/2.3))
    for i in range(count + 1):
        x, z = (x0 + (x1-x0)*i/count, z0 + (z1-z0)*i/count)
        rod("Scaffold rail post", (x, z, y), (x+.015, z, y+1.08), .032, bamboo, 8)
        for h in (.46, .94):
            rod("Lashing around rail joint", (x, z, y+h-.025), (x, z, y+h+.025), .046, rope, 8)
    for h in (.46, .94):
        rod("Bamboo perimeter rail", (x0, z0, y+h), (x1, z1, y+h+.008), .029, bamboo, 8)
    blocks.append(((x0+x1)/2, (z0+z1)/2, abs(x1-x0)+.075, abs(z1-z0)+.075))


def strap_light(x, z, height, support, energy):
    part(wires([((x, z, support), (x, z, height+.045), .04)], .008, iron), "fittings")
    rod("Pendant bulb holder", (x, z, height+.05), (x, z, height+.13), .039, iron, 12)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.048, location=(x, z, height+.028))
    bulb = bpy.context.object
    bulb.name = "Bare incandescent bulb"
    bulb.data.materials.append(white)
    part(bulb, "fittings")
    light("Amber work light", "POINT", (x, z, height-.062), (1, .58, .28), energy, size=.065)


def landing_boards(name, x0, x1, z0, z1, y):
    """Publish the exact elevated walking surface as a site board."""
    solid(name, (x0, z0, y-.07), (x1, z1, y), ply, "fittings", .008)
    boards.append(((x0+x1)/2, (z0+z1)/2, x1-x0, z1-z0, 0, y))


def work_stair(name, x0, x1, z0, z1, height, count, axis):
    """Low-rise scaffold access, with one height record per physical tread."""
    if axis == "x":
        start, run = x1, (x1-x0)/count
        for step in range(count):
            end = start - run
            landing_boards(name, end, start, z0, z1, height*(step+1)/count)
            start = end
        supports = [((x0, z, height-.072), (x1, z, height/count-.072)) for z in (z0+.07, z1-.07)]
    else:
        start, run = z1, (z1-z0)/count
        for step in range(count):
            end = start - run
            landing_boards(name, x0, x1, end, start, height*(step+1)/count)
            start = end
        supports = [((x, z0, height-.072), (x, z1, height/count-.072)) for x in (x0+.07, x1-.07)]
    for a, b in supports:
        rod("Stair stringer", a, b, .043, wood, 8)
        rod("Stair bearer post", (a[0], a[1], 0), a, .035, bamboo, 8)


for y, blocks in ((MIDDLE, middle_blocks), (TOP, roof_blocks)):
    for start, end in (((-9.48,-7.32), (9.48,-7.32)), ((9.48,-7.32), (9.48,7.30)),
                       ((9.48,7.30), (-9.48,7.30)), ((-9.48,7.30), (-9.48,-7.32))):
        rail_run(start, end, y, blocks)
    for x in (-9.65, -3.25, 3.25, 9.65):
        for z in (-7.65, -.25, 7.65):
            height = TOP-MIDDLE-.31 if y == MIDDLE else (1.22 if x in (-3.25, 3.25) else .64)
            solid("Upper cast column", (x-.23, z-.23, y), (x+.23, z+.23, y+height), concrete, bevel=.023)
            if -9 < x < 9 and -7 < z < 7:
                blocks.append((x, z, .46, .46))
            if y == TOP:
                for dx, dz in ((-.15,-.15), (-.15,.15), (.15,-.15), (.15,.15)):
                    rod("Column starter bar", (x+dx, z+dz, y+height-.035),
                        (x+dx+.025, z+dz-.018, y+height+.50+abs(dx+dz)*.37), .012)
    for x in (-8.6, -7.2, -5.45, -2.96, -1.4, 1.9, 3.5, 5.15, 6.85, 8.6):
        rod("Bare reinforcement at slab edge", (x, 7.69, y-.19), (x+.035, 8.34, y-.14), .010)

for x in (-9.65,-3.25,3.25,9.65):
    solid("Roof longitudinal bearer beam", (x-.18,-8,TOP-.51), (x+.18,7.89,TOP-.31), concrete, bevel=.012)
for x in (-8.55, -5.25):
    rod("Laced upper scaffold upright", (x, 7.98, MIDDLE-.42), (x-.08, 7.94, TOP+1.62), .044, bamboo, 10)
for y in (MIDDLE+.33, MIDDLE+1.77, TOP+.42, TOP+1.45):
    rod("Upper scaffold ledger", (-8.65, 8.00, y), (-5.15, 8.00, y+.024), .042, bamboo, 10)
    for x in (-8.56,-5.28):
        rod("Scaffold ledger lashing", (x, 7.98, y-.05), (x, 7.98, y+.055), .058, rope, 9)
rod("Scaffold diagonal", (-8.53,7.92,MIDDLE+.12), (-5.34,7.92,TOP+1.43), .037, bamboo, 8)

# Ground staging beneath the first opening. The two decks share the same shaft.
work_stair("Climb approach tread", 1.92, 3.63, .70, 1.61, 1.12, 7, "x")
landing_boards("Lower climb deck", .66, 1.92, .64, 1.61, 1.12)
for x in (.72, 1.85):
    for z in (.73, 1.54):
        rod("Climb deck support", (x,z,0), (x,z,1.06), .048, wood, 8)
work_stair("Return staircase tread", .41, 1.47, 3.90, 6.78, 2.12, 12, "z")
landing_boards("Short drop landing", .41, 1.47, 2.99, 3.90, 2.12)
for x in (.47, 1.40):
    rod("Short drop landing support", (x,3.07,0), (x,3.07,2.05), .05, wood, 8)
    rod("Short landing diagonal brace", (x,3.12,.36), (x,3.84,2.065), .033, wood)

rail_run((.30,.55), (.30,4.55), MIDDLE, middle_blocks)
rail_run((2.75,.55), (2.75,4.55), MIDDLE, middle_blocks)
rail_run((.30,.55), (.90,.55), MIDDLE, middle_blocks)
rail_run((1.78,.55), (2.75,.55), MIDDLE, middle_blocks)
rail_run((1.58,4.55), (2.75,4.55), MIDDLE, middle_blocks)
rail_run((4.32,1.70), (4.32,4.00), TOP, roof_blocks)
rail_run((6.74,1.70), (6.74,4.00), TOP, roof_blocks)
rail_run((4.32,1.70), (4.95,1.70), TOP, roof_blocks)
rail_run((6.08,1.70), (6.74,1.70), TOP, roof_blocks)
rail_run((4.32,4.00), (5.03,4.00), TOP, roof_blocks)
rail_run((6.02,4.00), (6.74,4.00), TOP, roof_blocks)

for x, z, y, direction in ((1.34,.55,MIDDLE,-1), (5.52,4.00,TOP,1)):
    for dx in (-.21,.21):
        face = z + .009*-direction
        rod("Chalk chevron", (x+dx,face,y-.225), (x,face,y-.085), .012, white_paper, 6)
    rope_x = x + .44
    hook = [(rope_x,z+direction*.32,y+.015), (rope_x,z,y+.023),
            (rope_x,z-direction*.065,y-.045), (rope_x+.08,z-direction*.09,y-.64),
            (rope_x+.04,z-direction*.10,y-1.12)]
    part(wires([(a,b,.025) for a,b in zip(hook, hook[1:])], .017, rope), "fittings")
strap_light(2.78,.12,2.68,3.30,290)
strap_light(6.34,4.31,5.32,TOP-.31,330)

# Sentry and scrap along the entry bay, with a clear lane through the old doorway.
reused_movable("handcart", (5.99,-3.27,.006), -pi/2)
part(put(chair, (7.43,-6.28,.005), -.77, .80/chair[1][2], 900), "stock")
shelf("Sentry scrap shelf", 8.36,-6.63,0,1.19,.64)
scan("xdhlccu", 8.99,-6.20,0,(.42,.39,.83),650,.52)
scan("xelvejo", 8.32,-6.64,.883,(.42,.35,.14),480,.10)
for i in range(5):
    solid("Discarded steel strip", (8.03+i*.105,-6.86,.886), (8.11+i*.105,-6.40,.898+i*.006), rust, "stock", .003)
strap_light(7.19,-5.65,2.58,3.31,205)

# The middle floor: three seats around a worn carrom board and a patched tarp wall.
brickwork("x", -9.42, -2.1, 6.92, 7.14, .98, elevation=MIDDLE)
brickwork("y", .85, 6.70, -8.26, -8.04, 1.52, elevation=MIDDLE)
middle_blocks.extend(((-5.76,7.03,7.32,.25), (-8.15,3.77,.28,5.85)))
cloth("Punctured den tarp", ((-7.96,5.94,5.91),(-1.37,5.94,5.91),
      (-1.45,5.82,3.83),(-7.94,5.86,3.68)), blue_sheet, 8, 31, .22,
      tears={(3,7),(4,7),(4,8),(18,5),(19,5),(19,6),(26,8)})
rail_run((-7.98,5.96), (-1.40,5.96), MIDDLE, middle_blocks)
rod("Den tarp top line", (-8.0,5.94,5.94), (-1.34,5.94,5.94), .018, rope, 10)
part(put(model("charpai", height=.48, limit=2300), (-5.30,4.58,MIDDLE+.006), pi/2), "stock")
scan("xj1iehq", -5.29,4.93,MIDDLE+.455,(.60,.68,.12),630,-.21)
part(put(model("cooler", height=.93, limit=1500), (-5.95,5.40,MIDDLE+.006), pi), "stock")
for x,z,angle in ((-2.75,3.22,-.62), (-4.35,5.21,pi)):
    part(put(chair, (x,z,MIDDLE+.006), angle, .80/chair[1][2], 650), "stock")
middle_blocks.extend(((-5.30,4.58,1.31,2.02), (-5.95,5.40,.70,.55),
                      (-2.75,3.22,.59,.59), (-4.35,5.21,.59,.59), (-3.98,3.93,.96,.94)))
scan("xdhhdfp", -3.96,3.94,MIDDLE,(.97,.94,.57),1400,.02)
board_y = MIDDLE+.57
solid("Carrom playing bed", (-4.39,3.52,board_y), (-3.54,4.36,board_y+.048), ply, "stock", .012)
for x in (-4.40,-3.60):
    solid("Carrom side rail", (x,3.51,board_y+.034), (x+.067,4.37,board_y+.083), wood, "stock", .008)
for z in (3.51,4.30):
    solid("Carrom end rail", (-4.333,z,board_y+.034), (-3.60,z+.067,board_y+.083), wood, "stock", .008)
for x,z in ((-4.30,3.61),(-3.65,3.61),(-4.30,4.27),(-3.65,4.27)):
    rod("Carrom corner pocket", (x,z,board_y+.048), (x,z,board_y+.051), .036, iron, 16, "stock")
for i in range(11):
    x,z = -3.97+.16*math.cos(i*2.39), 3.94+.17*math.sin(i*2.39)
    rod("Carrom counter", (x,z,board_y+.049), (x,z,board_y+.061), .016, (clay[0],iron,white_paper)[i%3], 12, "stock")
for x in (-4.245,-3.697):
    rod("Carrom baseline", (x,3.67,board_y+.050), (x,4.20,board_y+.050), .003, iron, 5, "stock")
for z in (3.67,4.20):
    rod("Carrom baseline", (-4.245,z,board_y+.050), (-3.697,z,board_y+.050), .003, iron, 5, "stock")

def chai(x,z,y):
    for dx,dz in ((-.12,.06),(.02,-.035),(.15,.075)):
        cup = revolve("Fluted chai glass", ((0,.024),(.018,.025),(.081,.035),(.09,.035),(.089,.031),(.069,.029)), tea_glass, 14)
        turned([cup], x+dx,z+dz,y,0,group="stock")
        rod("Tea in the glass", (x+dx,z+dz,y+.070), (x+dx,z+dz,y+.073), .029, sand, 14, "stock")


shelf("Salvaged TV stand", -2.18,5.39,MIDDLE,1.16,.60,middle_blocks)
tv_y = MIDDLE+.88
tv = part(put(asset("Television_01"), (-2.18,5.39,tv_y), 0, 1.23), "fittings")
tv.name = "Salvaged CRT with weak signal"
screen = tv.data.materials[0].copy()
tv.data.materials[0] = screen
tree = screen.node_tree
shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
snow = tree.nodes.new("ShaderNodeTexNoise")
snow.inputs["Scale"].default_value, snow.inputs["Detail"].default_value = 148, 2
position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
tree.links.new(position, snow.inputs["Vector"])
components = tree.nodes.new("ShaderNodeSeparateXYZ")
tree.links.new(position, components.inputs[0])
x,z,y = components.outputs
sync_bar = tree.nodes.new("ShaderNodeTexWave")
sync_bar.bands_direction = "Z"
sync_bar.inputs["Scale"].default_value = 2.8
tree.links.new(position, sync_bar.inputs["Vector"])
signal = calc(tree,"MULTIPLY",snow.outputs[0],calc(tree,"ADD",.36,sync_bar.outputs[0]))
glass = calc(tree,"MULTIPLY",calc(tree,"GREATER_THAN",x,-2.476),calc(tree,"LESS_THAN",x,-2.049))
glass = calc(tree,"MULTIPLY",glass,calc(tree,"GREATER_THAN",y,tv_y+.153))
glass = calc(tree,"MULTIPLY",glass,calc(tree,"LESS_THAN",y,tv_y+.466))
glass = calc(tree,"MULTIPLY",glass,calc(tree,"LESS_THAN",z,5.235))
tree.links.new(blend(tree,signal,(.008,.025,.043),(.29,.49,.62)),shader.inputs["Emission Color"])
tree.links.new(calc(tree,"MULTIPLY",glass,2.2,clamp=False), shader.inputs["Emission Strength"])
for end in ((-2.50,5.42,tv_y+.91),(-1.99,5.45,tv_y+.92)):
    rod("Bent aerial", (-2.22,5.42,tv_y+.54), end, .008, bare_metal, 8)
tea_glass = painted_surface("Dusty amber chai glass", "dirty_concrete", (.39,.204,.074), .11, rough=.28, dirt=.12)
chai(-1.71,5.35,tv_y)
strap_light(-3.75,3.84,5.53,TOP-.31,315)
light("TV spill", "POINT", (-2.34,4.95,tv_y+.29), (.37,.65,1), 12, size=.18)
part(put(asset("barrel_03"), (-7.34,5.27,MIDDLE), .45, 1, 900), "stock")
middle_blocks.append((-7.34,5.27,.62,.62))
scan("xdhlbde", -6.87,4.69,MIDDLE,(.38,.43,.80),680,-.13)
shelf("Shuttering stock shelf", -1.55,-3.2,MIDDLE,2.04,.72,middle_blocks)
scan("xelvejo", -1.10,-3.20,MIDDLE+.884,(.48,.40,.19),480)
for i in range(3):
    solid("Split shutter board offcut", (-2.30,-3.37+i*.11,MIDDLE+.883),
          (-1.50+i*.045,-3.29+i*.11,MIDDLE+.944), wood, "stock", .008)

# Flat sandbag pitch under the long drop. The center sack has the surveyed landing height.
for z in (2.07,2.40,2.73):
    for x in (4.99,5.52,6.05):
        item = bag_variants[2]
        part(put(item,(x,z,MIDDLE), .012, tuple((.53,.33,.115)/item[1]), 310), "stock")
for i in range(3):
    x = 5.08 + i*.295
    solid("Climb step scaffold board", (x,3.30,MIDDLE+.043), (x+.285,3.89,MIDDLE+.115), wood, "fittings", .006)
for z in (3.35,3.84):
    solid("Climb step wood bearer", (5.075,z-.026,MIDDLE),(5.955,z+.026,MIDDLE+.044), wood,"fittings",.005)
middle_boards = [(5.52,2.40,1.58,.985,0,MIDDLE+.115), (5.52,3.595,.885,.59,0,MIDDLE+.115)]

# Roof: a hidden duffel and warm tea table above the blue town.
brickwork("x", 1.25, 4.57, 5.18, 5.72, 1.02, proud=.13, elevation=TOP)
brickwork("y", 5.73, 6.70, 1.25, 1.76, .94, proud=.10, elevation=TOP)
brickwork("x", -8.65, -4.21, 6.86, 7.12, .94, elevation=TOP)
brickwork("y", -.46, 2.03, -6.70, -6.48, .93, elevation=TOP)
roof_blocks.extend(((2.91,5.45,3.32,.57), (1.50,6.215,.55,.99),
                    (-6.43,6.98,4.44,.30), (-6.59,.79,.26,2.49)))
reused_movable("bag", (2.53,6.27,TOP+.003), .13)
scan("xdhlbde", 3.47,6.33,TOP,(.43,.37,.84),670,.28)
scan("xelvejo", 4.37,5.42,TOP+1.023,(.34,.29,.17),440)
scan("xdhhdfp", -4.97,5.76,TOP,(1.26,.62,.68),1300,.08)
roof_blocks.append((-4.97,5.76,1.29,.72))
chai(-4.67,5.72,TOP+.685)
prop("modified_thermos",(-5.24,5.79,TOP+.682),.3,.96,520)
scan("xelvejo", -4.09,6.17,TOP,(.52,.45,.22),440,-.21)
part(put(chair, (-5.09,4.91,TOP), .42, .8/chair[1][2], 650), "stock")
roof_blocks.append((-5.09,4.91,.59,.59))
for x in (-6.28,-3.91):
    rod("Tea shelter post",(x,6.55,TOP),(x,6.55,TOP+2.38),.045,bamboo,9)
rod("Tea shelter ridge",(-6.32,6.55,TOP+2.38),(-3.86,6.55,TOP+2.38),.047,bamboo,9)
cloth("Torn tea shelter",((-6.24,6.55,TOP+2.40),(-3.93,6.55,TOP+2.40),
      (-3.72,5.41,TOP+2.05),(-6.37,5.41,TOP+2.09)), blue_sheet, 6, 22, .06,
      tears={(8,6),(8,7),(9,7),(20,8),(21,8)})
for x in (-6.31,-3.80):
    rod("Tarp shelter rafter",(x,6.55,TOP+2.38),(x,5.40,TOP+2.01),.031,bamboo,8)
rod("Tea lamp arm",(-6.21,6.55,TOP+2.34),(-5.18,5.86,TOP+2.21),.025,bamboo)
strap_light(-5.18,5.86,TOP+1.84,TOP+2.21,248)
rod("Stash lamp post", (3.94,5.73,TOP), (3.94,5.73,TOP+1.71), .027, bamboo, 8)
rod("Stash lamp arm", (3.94,5.73,TOP+1.71), (3.63,6.14,TOP+1.69), .021, bamboo, 8)
strap_light(3.63,6.14,TOP+1.42,TOP+1.69,122)

cameras = [
    {"at": [7.20,2.49,-7.40], "yaw": -.46},
    {"at": [3.51,2.69,-.35], "yaw": 2.52},
    {"at": [-2.81,5.59,-.28], "yaw": -.73},
    {"at": [4.22,7.14,5.01], "yaw": 2.71},
]
camera_backs = [(7.27,-7.57,2.58), (3.44,-.32,2.78), (-3.08,-.27,5.68), (4.22,5.18,7.22)]
for camera, back in zip(cameras, camera_backs):
    x,y,z = camera["at"]
    rod("Turning camera arm", back, (x,z,y), .025, iron, 10)
    rod("Camera pivot collar", (x,z,y-.046), (x,z,y+.035), .047, bare_metal, 12)
    solid("Camera mounting plate", (back[0]-.079,back[1]-.058,back[2]-.085),
          (back[0]+.079,back[1]+.058,back[2]+.085), iron, "fittings", .008)

floors = [
    {"y":0, "walk":walk, "obstacles":obstacles, "holes":[]},
    {"y":MIDDLE, "walk":walk, "obstacles":middle_blocks, "holes":[[1.525,2.55,2.45,4.0]]},
    {"y":TOP, "walk":walk, "obstacles":roof_blocks, "holes":[[5.53,2.85,2.42,2.30]]},
]
climbs = [
    {"from":0, "to":1, "foot":[1.34,.96], "top":[1.34,.13], "yaw":pi},
    {"from":1, "to":2, "foot":[5.52,3.62], "top":[5.52,4.43], "yaw":0},
]
drops = [
    {"from":2, "to":1, "edge":[5.52,1.69], "land":[5.52,2.40]},
    {"from":1, "to":0, "edge":[.99,4.56], "land":[.99,3.49]},
]
for key, file in {
    "charpai":"charpai/charpai.glb", "cooler":"cooler/cooler.glb", "barrel_03":"polyhaven/barrel_03/barrel_03.gltf",
    "Television_01":"polyhaven/Television_01/Television_01.gltf",
}.items():
    USED[key]["sourceSha256"] = hashlib.sha256((SRC / file).read_bytes()).hexdigest()
USED["Television_01"]["modifications"] = "Scaled, added weak reception to the glass and baked into night lighting"
finish("site", walk, obstacles, [5.8, 1.6, -6.78, -.4], [5.96, -7.36],
       {"top": [.012, .021, .05], "horizon": [.105, .088, .092]}, chapter="03,05",
       metadata={"floors":floors, "climbs":climbs, "drops":drops, "cameras":cameras,
                 "siteBoards":{0:boards, 1:middle_boards}})
