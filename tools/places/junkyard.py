"""Build the scrap yard and its three-room derelict den in Blender."""
import json
import math
import os
from pathlib import Path
import random
import sys



def render_signs():
    """python tools/places/junkyard.py --signs draws the painted boards once, in the browser."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import coaching

    days = "".join(f"<span style='width:13%;font-size:27px'>{str(d).translate(str.maketrans('0123456789', '०१२३४५६७८९'))}</span>" for d in range(1, 32))
    coaching.SIGNS = {
        "dealer": (1400, 368, "<div class='s v' style='background:#e0b21c;color:#8e1408;border:16px solid #17406e;padding:6px 20px'>"
                   "<b style='font-size:150px;line-height:1.05'>बजरंगी कबाड़ी</b>"
                   "<span style='font-size:52px;color:#17406e'>लोहा · टीन · प्लास्टिक · रद्दी · पुरानी गाड़ी</span></div>"),
        "keepout": (600, 416, "<div class='s v' style='background:#cfc9b4;color:#a01a10;padding:10px'>"
                    "<b style='font-size:118px;line-height:1.1'>अंदर आना<br>मना है</b></div>"),
        "calendar": (500, 700, "<div class='s v' style='background:#ece2c8;color:#7a1d12;padding:0;justify-content:flex-start'>"
                     "<div style='background:#b8371c;color:#ffe9a8;width:100%;height:330px;display:flex;flex-direction:column;justify-content:center'>"
                     "<b style='font-size:74px'>शिवा टायर</b><span style='font-size:34px'>नया · पुराना · पंचर</span></div>"
                     "<b style='font-size:44px'>दिसंबर</b><div style='display:flex;flex-wrap:wrap;padding:4px 26px;width:448px'>" + days + "</div></div>"),
    }
    coaching.signs(Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets")) / "places" / "junkyard-signs")


if sys.argv[1:] == ["--signs"]:
    render_signs()
    raise SystemExit

import bpy
from mathutils import Matrix, Vector, geometry, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import place_kit
from place_kit import SRC, box, credit, detailed_vehicle, dome, finish, load, marked_floor, mesh, model, part, put, shade, sign_material, surface, vehicle, wires
from facades import Panel, masonry

SIGNS = SRC / "places" / "junkyard-signs"
place_kit.SIGNS = SIGNS

VIEWS = (
    ("gate", (0, -12.25, 1.8), (-5.6, -2.2, 1.45), 19),
    ("lanes", (-2.5, -4.9, 1.65), (7, -4.8, 1.3), 22),
    ("den-entry", (-5.1, 2.05, 1.62), (-5.4, 5.5, 1.27), 22),
    ("den", (-4.5, 2.55, 1.67), (-4.8, 7.3, 1.42), 19),
    ("bag-room", (2.65, 8.45, 1.58), (0, 10.54, .43), 23),
    ("store-wall", (.95, 8.25, 1.6), (-2.18, 11.76, 1.46), 19),
    ("wide", (20, -26, 18), (0, 1.3, 0), 33),
)
WALK = [-14.8, 14.8, -11.8, 11.8]
LEVEL = json.loads(Path(__file__).with_name("junkyard-level.json").read_text(encoding="utf-8"))
rng = random.Random(1936)
obstacles = []
scene = bpy.context.scene
for obj in list(scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

dirt = surface("Oily packed yard", "brown_mud_03", (1.25, 1.02, .8), 2.6, dirt=.35)
concrete = surface("Stained concrete", "dirty_concrete", (.79, .76, .67), 3, dirt=.88)
white = surface("Chalky plaster", "worn_plaster_wall", (.8, .82, .77), 1.42, dirt=.82)
green = surface("Institutional green", "painted_plaster_wall", (.24, .38, .27), 1.3, dirt=.85)
exposed = surface("Exposed render", "dirty_concrete", (.66, .61, .5), 1.6, dirt=.85)
steel = surface("Rusting steel", tint=(.14, .1, .065), rough=.68, dirt=.88)
wood = surface("Discarded timber", "plywood", (.44, .32, .22), 1.25, dirt=.82)
rubber = surface("Worn rubber", tint=(.035, .032, .028), dirt=.7)
wet = surface("Standing water", tint=(.06, .061, .052), rough=.11, dirt=.58)
glass = surface("Weathered window glass", tint=(.17, .22, .23), rough=.24, dirt=.55)
glass_shader = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
glass_shader.inputs["Transmission Weight"].default_value = .55
glass_shader.inputs["Alpha"].default_value = .42
bulb_mat = surface("Warm bulb", tint=(.9, .69, .44), rough=.32, dirt=0)
bulb_shader = next(n for n in bulb_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bulb_shader.inputs["Emission Color"].default_value = (1, .65, .32, 1)
bulb_shader.inputs["Emission Strength"].default_value = 3


def flaking_paint(material, tint, scale, start, end):
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    base = shader.inputs["Base Color"].links[0].from_socket
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    stretch = tree.nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = scale
    tree.links.new(position, stretch.inputs[0])
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1
    noise.inputs["Detail"].default_value = 6
    tree.links.new(stretch.outputs[0], noise.inputs["Vector"])
    threshold = tree.nodes.new("ShaderNodeMapRange")
    threshold.inputs["From Min"].default_value = start
    threshold.inputs["From Max"].default_value = end
    tree.links.new(noise.outputs["Fac"], threshold.inputs["Value"])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(threshold.outputs[0], mix.inputs[0])
    tree.links.new(base, mix.inputs[1])
    mix.inputs[2].default_value = (*tint, 1)
    tree.links.new(mix.outputs[0], shader.inputs["Base Color"])


flaking_paint(green, (.17, .145, .11), (7, 7, 6), .63, .69)
flaking_paint(white, (.18, .16, .135), (7, 7, .8), .65, .75)
flaking_paint(green, (.09, .078, .051), (4.5, 4.5, .85), .54, .71)
flaking_paint(white, (.23, .196, .142), (2.8, 2.8, .58), .45, .67)


def weather(material, heap=False):
    """Age a downloaded model's own texture: less colour, less light, rust in patches."""
    tree = material.node_tree
    shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if shader is None:
        return
    socket = shader.inputs["Base Color"]
    if not socket.is_linked:
        value = tree.nodes.new("ShaderNodeRGB")
        value.outputs[0].default_value = socket.default_value
        tree.links.new(value.outputs[0], socket)
    fade = tree.nodes.new("ShaderNodeHueSaturation")
    fade.inputs["Saturation"].default_value, fade.inputs["Value"].default_value = (.76, .71) if heap else (.62, .55)
    tree.links.new(socket.links[0].from_socket, fade.inputs["Color"])
    tree.links.new(fade.outputs[0], socket)
    for name, value in (("Metallic", 0), ("Roughness", .85)):
        finish_input = shader.inputs[name]
        for link in list(finish_input.links):
            tree.links.remove(link)
        finish_input.default_value = value
    flaking_paint(material, (.11, .047, .021), (6.2, 6.2, 4.1), .53 if heap else .48, .66 if heap else .61)
    flaking_paint(material, (.043, .034, .025), (23, 23, 16), .52, .68)


def solid(name, lo, hi, mat, atlas="den"):
    return part(box(name, lo, hi, mat), atlas)


def quad(name, x0, x1, y0, y1, z, mat):
    return part(mesh(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
                     [(0, 1, 2, 3)], mat), "ground")


def block(x, y, w, d):
    obstacles.append([round(v, 3) for v in (x, y, w, d)])


def rod(name, a, b, radius, mat, atlas="den", sides=8):
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    u = axis.cross(Vector((0, 1, 0)))
    if u.length < .001:
        u = axis.cross(Vector((1, 0, 0)))
    u.normalize()
    v = axis.cross(u)
    points = [tuple(end + radius * (math.cos(i * math.tau / sides) * u +
                                    math.sin(i * math.tau / sides) * v))
              for end in (a, b) for i in range(sides)]
    faces = [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides)
             for i in range(sides)]
    faces += [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    return part(mesh(name, points, faces, mat), atlas)


def sheet_mesh(name, points, faces, material, *, match_diagonal=False):
    """Bake thin material with a separate, offset back surface."""
    front = [Vector(point) for point in points]
    normals = [Vector((0, 0, 0)) for _ in front]
    for face in faces:
        normal = geometry.normal([front[i] for i in face])
        for i in face:
            normals[i] += normal
    offset = len(front)
    back = [point - normal.normalized() * .002 for point, normal in zip(front, normals)]
    if match_diagonal:
        # Keep corner zero when reversing the winding. Otherwise Blender splits the
        # two skins across opposite diagonals and dents push the back through the paint.
        back_faces = [(a + offset, d + offset, c + offset, b + offset) for a, b, c, d in faces]
    else:
        back_faces = [tuple(offset + i for i in reversed(face)) for face in faces]
    return mesh(name, front + back, faces + back_faces, material)


def patch(name, x, y, z, rx, ry, mat, atlas, vertical=False):
    points = []
    for i in range(14):
        a = i * math.tau / 14
        r = rng.uniform(.64, 1.03)
        dx, dy = rx * r * math.cos(a), ry * r * math.sin(a)
        points.append((x + dx, y, z + dy) if vertical else (x + dx, y + dy, z))
    face = tuple(range(len(points)))
    obj = sheet_mesh(name, points, [face], mat) if vertical else mesh(name, points, [face], mat)
    return part(obj, atlas)


def bulb(x, y, z, top, power, atlas):
    rod("Pendant flex", (x, y, z + .05), (x, y, top), .012, rubber, atlas)
    rod("Bulb holder", (x, y, z), (x, y, z + .085), .036, steel, atlas)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.059,
                                        location=(x, y, z - .038))
    glow = bpy.context.object
    glow.name = "Exposed bulb"
    glow.data.materials.append(bulb_mat)
    part(glow, atlas)
    light = bpy.data.lights.new("Pendant bulb", "POINT")
    light.color, light.energy, light.shadow_soft_size = (1, .65, .39), power, .16
    point = bpy.data.objects.new("Pendant bulb", light)
    point.location = (x, y, z - .105)
    scene.collection.objects.link(point)


def fence_panel(a, b, index):
    a, b = Vector(a), Vector(b)
    direction = (b - a).normalized()
    normal = Vector((-direction.y, direction.x))
    width = (b - a).length
    panel = []
    segments = round(width / .043)
    top = rng.uniform(2.08, 2.43)
    for i in range(segments + 1):
        fraction = i / segments
        location = a.lerp(b, fraction) + .025 * math.cos(i * math.pi / 2) * normal
        panel.extend(((*location, -.018), (*location, top + .028 * math.sin(i * .8))))
    faces = [(i, i + 2, i + 3, i + 1) for i in range(0, len(panel) - 2, 2)]
    return part(sheet_mesh("Corrugated fence sheet", panel, faces,
                     fence_mats[index % len(fence_mats)]), "fence")


quad("Packed dirt", -15, 15, -12.5, 1.6, 0, dirt)
quad("West dirt lane", -15, -8, 1.6, 12, 0, dirt)
quad("East dirt lane", 8, 15, 1.6, 12, 0, dirt)
quad("Den floor", -8, 8, 1.6, 11.8, .004, concrete)
quad("Road beyond entry", -22, 22, -19, -12.5, 0, concrete)
fence_mats = [
    surface("Weathered galvanised metal", "rusty_metal_02", tint, 2.2, dirt=.9)
    for tint in ((.50, .46, .42), (.34, .23, .17), (.33, .38, .40), (.42, .36, .29))
]
for start, end in (((-15, -12), (-1.6, -12)), ((1.6, -12), (15, -12)),
                   ((-15, -12), (-15, 12)), ((15, -12), (15, 12)),
                   ((-15, 12), (-8, 12)), ((8, 12), (15, 12))):
    a, b = Vector(start), Vector(end)
    count = math.ceil((b - a).length / 1.85)
    for i in range(count):
        left = a.lerp(b, i / count)
        right = a.lerp(b, (i + 1) / count)
        fence_panel(left, right, i + rng.randrange(4))
        x, y = left
        solid("Fence post", (x - .052, y - .052, 0), (x + .052, y + .052, 2.48),
              steel, "fence")
        if i % 2 == 0:
            solid("Folded fence post cap", (x - .063, y - .063, 2.477), (x + .063, y + .063, 2.514),
                  fence_mats[(i + 1) % len(fence_mats)], "fence")
    for z in (.42, 1.69):
        rod("Fence rail", (*a, z), (*b, z), .038, steel, "fence")
for x in (-1.6, 1.6):
    solid("Gate jamb", (x - .08, -12.1, 0), (x + .08, -11.9, 2.8), steel, "fence")
rod("Gate lintel", (-1.7, -12, 2.75), (1.7, -12, 2.75), .065, steel, "fence")

for index, (paint, amount) in enumerate((((.23, .24, .23), .5), ((.17, .10, .065), .52), ((.09, .16, .19), .5), ((.26, .25, .21), .47))):
    flaking_paint(fence_mats[index], paint, (1.9, 1.9, .5), amount + .1, amount - .05)

# Wear, wheel ruts, oil and standing water are drawn into the packed mud.
marked_floor(
    dirt, (-15, 15, -12.5, 12),
    worn=[*LEVEL["routes"], [[0, -12.5], [-3, -10.9], [-7.9, -7.8], [-11, -7.8]], [[-2, -1], [3, .5], [8.5, .5]],
          [[-2, -4.9], [8, -4.9]], [[-10.5, -4.9], [-13, 0], [-14, 6]]],
    ruts=[([[.2, -12.5], [1.2, -10], [5.5, -9], [8.4, -8], [8.7, -2], [9.6, 1], [10.6, 3], [11, 11]], .72),
          ([[-.3, -12.5], [-1.4, -9.6], [-2.4, -5.8], [-1.9, 0], [3, .6], [8.6, .1]], .5),
          ([[.3, -12.5], [-.8, -11.2], [-4.8, -10.8], [-8.2, -8.4]], .5)],
    oil=((-1.6, -5.1, 1.3, .7), (3.5, -4.9, 1.9, .5), (7.3, -7.9, 1, .8), (9.1, -3.1, .8, 1.5), (-3.4, .5, 1.2, .6),
         (-9.2, -5, 1, .5), (-10.6, -7.9, 1.6, 1), (1.4, -9.8, 1.1, .6), (10.5, 2.8, .9, .8), (-11.8, .5, 1.1, 1.3)),
    water=((-2.75, -6.3, .95, .5), (1.3, .75, 1.15, .38), (7.9, -9.7, 1.1, .55), (9.4, -1.4, .55, 1), (-1.1, -11, .8, .42),
           (-3.6, -2.9, .55, 1), (8.9, 8.9, .7, 1.2), (-12.6, 1, 1, .5), (6.4, -8.4, .7, .3)))

for x, y, rx, ry in ((-6.8, 8.1, .9, .56), (1.7, 4.25, 1.6, .58), (4.6, 9.8, 1.1, .7),
                      (-.4, 8.1, .64, .38), (-1.8, 10.9, .67, .31)):
    patch("Rainwater on the floor", x, y, .011, rx, ry, wet, "fixtures")

models = {}


def scanned(asset, limit):
    """One simplified copy of a scan, shared by everything that uses it at this detail."""
    if (asset, limit) not in models:
        found = models.get(asset) or next(iter(load(asset).values()))
        models[asset] = found
        obj = put(found, (0, 0, 0), limit=limit)
        slim = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(obj)
        models[asset, limit] = slim, found[1]
    return models[asset, limit]


def prop(asset, x, y, z=0, yaw=0, scale=1, limit=600, atlas="yard", lean=(0, 0)):
    obj = put(scanned(asset, limit), (x, y, z), yaw, scale)
    obj.name = asset
    obj.rotation_euler.x, obj.rotation_euler.y = lean
    if any(lean):
        matrix = obj.rotation_euler.to_matrix()
        obj.location.z -= min((matrix @ (v.co * scale)).z for v in obj.data.vertices)
    return part(obj, atlas)


def placed(name, x, y, z=0, yaw=0, height=None, limit=600, atlas="fixtures"):
    if (name, limit) not in models:
        models[name, limit] = model(name, height=height, limit=limit)
    obj = put(models[name, limit], (x, y, z), yaw)
    obj.name = name
    return part(obj, atlas)


def rusted(name, paint, start=.42, end=.56, tint=(.62, .5, .42)):
    """Rust scan showing through worn paint."""
    material = surface(name, "rusty_metal_02", tint, 1.6, dirt=.7)
    flaking_paint(material, paint, (2.6, 2.6, 2.1), end, start)
    return material


rust = surface("Bare rust", "rusty_metal_02", (.36, .24, .17), 1.4, dirt=.8)
sheets = [rust, rusted("Old zinc", (.27, .27, .25)), rusted("Blue tin", (.07, .15, .21)),
          rusted("Green tin", (.10, .19, .14)), rusted("Cream tin", (.40, .35, .24), .46, .6)]


def car_paint(name, paint):
    """Faded car paint with rust stains, runs and hard chips, thickest where carcass() marks "wear"."""
    material = surface(name, "rusty_metal_02", (.34, .14, .055), 1.1, dirt=.5)
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    scan = shader.inputs["Base Color"].links[0].from_socket
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    wear = tree.nodes.new("ShaderNodeAttribute")
    wear.attribute_name = "wear"

    def layer(under, over, scale, start, end, edge):
        stretch = tree.nodes.new("ShaderNodeVectorMath")
        stretch.operation = "MULTIPLY"
        stretch.inputs[1].default_value = scale
        tree.links.new(position, stretch.inputs[0])
        grain = tree.nodes.new("ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 1, 7
        tree.links.new(stretch.outputs[0], grain.inputs["Vector"])
        push = tree.nodes.new("ShaderNodeMath")
        push.operation = "MULTIPLY_ADD"
        push.inputs[1].default_value = edge
        tree.links.new(wear.outputs["Fac"], push.inputs[0])
        tree.links.new(grain.outputs["Fac"], push.inputs[2])
        mask = tree.nodes.new("ShaderNodeMapRange")
        mask.inputs["From Min"].default_value, mask.inputs["From Max"].default_value = start, end
        tree.links.new(push.outputs[0], mask.inputs["Value"])
        mix = tree.nodes.new("ShaderNodeMixRGB")
        tree.links.new(mask.outputs[0], mix.inputs[0])
        for socket, value in zip(mix.inputs[1:], (under, over)):
            if isinstance(value, tuple):
                socket.default_value = (*value, 1)
            else:
                tree.links.new(value, socket)
        return mix.outputs[0]

    color = layer(paint, tuple(c * .65 + .06 for c in paint), (2.2, 2.2, 2.2), .46, .62, 0)  # sun fade
    color = layer(color, (.25, .085, .018), (2.4, 2.4, 2.4), .53, .66, .17)  # orange stain
    color = layer(color, (.17, .055, .013), (17, 17, 1.6), .57, .65, .13)  # runs down the panels
    color = layer(color, scan, (3.3, 3.3, 3.3), .565, .59, .2)  # broken-through patches
    color = layer(color, (.052, .02, .01), (13, 13, 13), .625, .645, .22)  # chips down to dark oxide
    tree.links.new(color, shader.inputs["Base Color"])
    return material


paints = [car_paint("White car paint", (.42, .41, .37)), car_paint("Maroon car paint", (.17, .035, .028)),
          car_paint("Blue car paint", (.05, .10, .20)), car_paint("Yellow car paint", (.42, .26, .05))]
hollow = surface("Greasy inside", tint=(.028, .024, .02), dirt=.5)
heart = surface("Packed scrap", "rusty_metal_02", (.13, .085, .06), .7, dirt=.9)
flaking_paint(heart, (.02, .018, .016), (5.5, 5.5, 5.5), .44, .56)
enamel = surface("Remnants of green enamel", "green_metal_rust", (.67, .69, .65), .62, dirt=.73)
zinc = surface("Discarded rusted corrugation", "rusty_corrugated_iron", (.69, .62, .57), .95, dirt=.7)


def tin(width, length, material, seed):
    """A bent corrugated sheet, seen from both sides, centred on its middle."""
    columns, rows = round(width / .06), 4
    verts = []
    dent_u = .31 * math.sin(seed * 5.4)
    dent_v = .27 * math.cos(seed * 3.9)
    for j in range(rows + 1):
        for i in range(columns + 1):
            u, v = i / columns - .5, j / rows - .5
            bend = .22 * noise.noise(Vector((u * 1.4, v * 1.7, seed * 3.1)))
            buckle = .13 * math.exp(-((u - dent_u) / .22) ** 2 - ((v - dent_v) / .24) ** 2)
            turn = .05 * math.sin(v * 9 + seed) * abs(2 * u) ** 4
            verts.append((u * width, v * length + turn, .017 * (-1) ** i + bend - buckle))
    faces = [(j * (columns + 1) + i, j * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i)
             for j in range(rows) for i in range(columns)]
    obj = sheet_mesh("Bent tin sheet", verts, faces, material)
    data = obj.data
    bpy.data.objects.remove(obj)
    return data


tins = [tin(rng.uniform(.75, 1.05), rng.uniform(1.5, 2.5), zinc if i % 3 == 0 else sheets[i % len(sheets)], i)
        for i in range(10)]

BIG = (("teraccgda", 300), ("tewscfuda", 300), ("teufceuda", 300), ("wdklears", 420), ("xf3pbgi", 520), ("wdkkaar", 380),
       ("wdlkaces", 380), ("wdlifhrs", 620), ("wcvodee", 360))
MIDDLE = (("uiujbcxva", 260), ("xkzlae1", 120), ("xkzlae1", 120), ("vgyiciqaw", 260), ("vgyieacaw", 110), ("wdlmaco", 280), ("wdlmdexbw", 280), ("wcvocea", 70),
          ("vj2meecs_lod2", 220), ("vj2meecs_lod2", 220), ("wcvodih", 130), ("wcvodhd", 120), ("wcvoahp", 64), ("wcvoagh", 80),
          ("wcvoaje", 60), ("wcvoadt", 170), ("wcljdev", 100), ("wcvodcw", 190), ("vktifj1ga", 100), ("xf3pbjy", 140),
          ("tl1rbitfa", 360), ("vizqehw", 180), ("wcvoaas", 80))
BEAMS = (("wdkmabe", 40), ("wdktaj0aw_lod2", 40), ("wdljebz", 60), ("wdlmfbbaw", 50), ("wdljaaqbw", 60))


scrap_meshes = {}
scrap_materials = {}


def heap_scan(name, limit):
    if (name, limit) not in scrap_meshes:
        source, size = scanned(name, limit)
        data = source.copy()
        for i, material in enumerate(data.materials):
            if material is None:
                continue
            if material not in scrap_materials:
                aged = material.copy()
                weather(aged, heap=True)
                scrap_materials[material] = aged
            data.materials[i] = scrap_materials[material]
        scrap_meshes[name, limit] = data, size
    return scrap_meshes[name, limit]


def heap(x, y, width, depth, height, count, seed, collision=True):
    """A solid mound clothed in scrap: big shapes first, then beams and tin, then small parts."""
    if collision:
        block(x, y, width, depth)
    nx, ny = 19, 16

    def top(u, v):
        r = (abs(u) ** 2.4 + abs(v) ** 2.4) ** (1 / 2.4)
        lump = 1 + .6 * noise.noise(Vector((u * 1.8, v * 1.8, seed)))
        crumbs = .16 * noise.noise(Vector((u * width * 2.3, v * depth * 2.3, seed)))
        return max(0, height * .8 * max(0, 1 - r ** 1.25) ** .95 * lump + crumbs * min(1, 4 * max(0, 1 - r)))

    def at(u, v):
        return Vector((x + u * width / 2, y + v * depth / 2, top(u, v)))

    verts = [tuple(at(i / nx * 2 - 1, j / ny * 2 - 1)) for j in range(ny + 1) for i in range(nx + 1)]
    faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
             for j in range(ny) for i in range(nx)]
    part(mesh("Heart of the heap", verts, faces, heart), "scrap")

    taken = []

    def spot(reach):
        """The emptiest of several random places, so the sides are clothed as well as the top."""
        tries = []
        while len(tries) < 9:
            u, v = rng.uniform(-reach, reach), rng.uniform(-reach, reach)
            if (abs(u) ** 2.4 + abs(v) ** 2.4) ** (1 / 2.4) < reach:
                here = at(u, v)
                tries.append((min(((here - t).length for t in taken[-90:]), default=9), u, v))
        _, u, v = max(tries)
        taken.append(at(u, v))
        here, e = at(u, v), .06
        normal = (at(u + e, v) - at(u - e, v)).cross(at(u, v + e) - at(u, v - e)).normalized()
        return here, normal

    def settle(data, size, reach, sink, tilt, scale=1):
        here, normal = spot(reach)
        normal = (normal + Vector((rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), 0))).normalized()
        turn = normal.to_track_quat("Z", "Y") @ Matrix.Rotation(rng.uniform(-math.pi, math.pi), 3, "Z").to_quaternion()
        obj = put((data, size), here - normal * sink * size[2] * scale, 0, scale)
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = turn
        low = min((turn @ (Vector(c) * scale)).z for c in obj.bound_box) + obj.location.z
        if low < 0 and here.z < .25:
            obj.location.z -= low
        obj.name = "Heaped scrap"
        part(obj, "scrap")

    for i in range(max(3, count // 11)):
        name, limit = rng.choice(BIG)
        data, size = heap_scan(name, limit * 4)
        settle(data, size, .74, .35, .6, min(.78, 1.65 / max(size)))
    for i in range(count // 8):
        data = rng.choice(tins)
        settle(data, Vector((1, 2, .05)), .74, -1.2, .3, rng.uniform(.6, .9))
    for i in range(count // 6):
        name, limit = rng.choice(BEAMS)
        data, size = scanned(name, limit)
        settle(data, size, .5, .1, .5, rng.uniform(.55, .85))
    for i in range(count):
        name, limit = rng.choice(MIDDLE)
        scan = "metal_jerrycan" if name == "xkzlae1" and i % 2 == 0 else name
        data, size = heap_scan(scan, limit * 3)
        scale = rng.uniform(1, 1.7) if size[2] < .4 else rng.uniform(.85, 1.1)
        settle(data, size, .95, .2, .8, min(scale, .94 / max(size)))

    # Keep the random stream for the rest of the yard independent of this dressing.
    litter = random.Random(seed * 613)
    for i in range(count // 3):
        a = litter.uniform(0, math.tau)
        r = litter.uniform(.49, .90)
        here = at(r * math.cos(a), r * math.sin(a))
        along = Vector((math.cos(a), math.sin(a), 0))
        across = Vector((-along.y, along.x, 0))
        half = litter.uniform(.08, .25)
        foot = here - along * half + Vector((0, 0, .035))
        fold = here + across * .042 + Vector((0, 0, .13))
        tip = here + along * half + Vector((0, 0, .12))
        points = [tuple(p + across * offset) for p in (foot, fold, tip) for offset in (-.024, .024)]
        faces = [(0, 1, 3, 2), (2, 3, 5, 4)]
        material = (sheets[0], sheets[1], enamel)[i % 3]
        part(sheet_mesh("Creased strip metal", points, faces, material), "scrap")


def carcass(at, yaw, paint, seed, squash=1., lean=(0, 0), door=True):
    """A stripped hatchback shell: no glass, wheels or bonnet, dented; squash flattens it for stacking."""
    half, columns = 1.75, 28
    pieces = []

    def low(px):
        for centre in (1.1, -1.12):
            if abs(px - centre) < .33:
                return .27 + math.sqrt(.33 ** 2 - (px - centre) ** 2)
        return .2

    def belt(px):
        return .74 + .06 * (half - px) if px > .8 else .9 if px < -1.4 else .93

    def side_y(px, t):
        return (.74 - .1 * abs(px / half) ** 5) * (1 - .1 * (2 * t - .9) ** 2)

    for side in (-1, 1):
        verts = [(px := half * (2 * i / columns - 1), side * side_y(px, t), low(px) + (belt(px) - low(px)) * t)
                 for t in (0, .3, .62, 1) for i in range(columns + 1)]
        faces = []
        for j in range(3):
            for i in range(columns):
                px = half * (2 * (i + .5) / columns - 1)
                if side == 1 and door and -.42 < px < .62:
                    continue
                k = columns + 1
                face = (j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i)
                faces.append(face)
        pieces.append(sheet_mesh("Car side", verts, faces, paint, match_diagonal=True))

    def panel(points, across, material):
        """A skin over the car's width: points run along the length as (x, z, half width)."""
        verts = [(px, w * (2 * j / across - 1), z + .03 * (1 - (2 * j / across - 1) ** 2))
                 for px, z, w in points for j in range(across + 1)]
        k = across + 1
        faces = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j)
                 for i in range(len(points) - 1) for j in range(across)]
        pieces.append(sheet_mesh("Car panel", verts, faces, material, match_diagonal=True))

    panel([(-1.35, 1.36, .5), (-1.0, 1.42, .55), (-.4, 1.44, .57), (.1, 1.42, .56), (.38, 1.36, .52)], 5, paint)
    panel([(half, .3, .62), (half + .03, .5, .66), (half - .02, .73, .64), (half - .12, .77, .64)], 5, paint)
    panel([(-half, .28, .62), (-half - .04, .5, .66), (-half, .88, .64), (-1.42, .93, .62)], 5, paint)
    panel([(-1.7, .3, .66), (-.6, .27, .68), (.7, .27, .68), (1.7, .33, .62)], 2, hollow)
    panel([(.74, .28, .68), (.76, .92, .68)], 2, hollow)
    panel([(-1.05, .3, .6), (-1.0, .56, .6), (-.62, .55, .6), (-.6, .3, .6)], 2, hollow)
    for side in (-1, 1):
        for a, b in (((.8, .68, .9), (.36, .53, 1.37)), ((-.42, .7, .92), (-.45, .56, 1.42)), ((-1.5, .66, .9), (-1.3, .5, 1.36))):
            pieces.append(rod("Car pillar", (a[0], side * a[1], a[2]), (b[0], side * b[1], b[2]), .037, paint, sides=5))
        for px in (1.1, -1.12):
            pieces.append(rod("Bare hub", (px, side * .56, .3), (px, side * .68, .3), .13, rust, sides=10))
    spot = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(lean[0], 4, "X") @ Matrix.Rotation(lean[1], 4, "Y")
    amount = .035 if squash > .9 else .13
    for obj in pieces:
        # Open edges (arches, sills, door gap, panel rims) lose their paint first.
        uses = {}
        for face in obj.data.polygons:
            for key in face.edge_keys:
                uses[key] = uses.get(key, 0) + 1
        rim = {index for key, count in uses.items() if count == 1 for index in key}
        wear = obj.data.attributes.new("wear", "FLOAT", "POINT")
        wear.data.foreach_set("value", [float(i in rim) for i in range(len(obj.data.vertices))])
        for vertex in obj.data.vertices:
            dent = noise.noise_vector(vertex.co * 2.1 + Vector((seed * 7, 0, 0)))
            vertex.co += Vector((dent.x * amount, dent.y * amount * .7, dent.z * amount))
            vertex.co.z = max(.02, (vertex.co.z - .2) * squash + (.2 if squash > .9 else .03))
        obj.matrix_world = spot
        part(obj, "fixtures")  # the packed "yard" atlas leaves cars ~27 px/m; this one keeps the chips sharp


for i, settings in enumerate(((-7.2, -2.4, 5.4, 3.6, 3.1, 90), (2.2, -2.6, 6.2, 3.4, 3.3, 102), (-5.2, -8.35, 3.8, 2.8, 2.4, 64),
                              (2.9, -6.7, 4.2, 2.2, 2.0, 56), (12.2, -5.6, 4.2, 4.4, 3.3, 66), (13.2, -.6, 2.8, 3.4, 2.4, 32),
                              (-11.3, 4.6, 4.4, 5, 2.8, 36))):
    heap(*settings, i * 5.3 + 1)

# Vehicle bodies: one stripped shell in the east lane, two crushed stacks by the fence, one on the ridge.
carcass((6.85, -5.7, .0), 1.52, paints[0], 1)
block(6.85, -5.7, 1.7, 3.7)
for x, y, order in ((11.4, -10.35, (1, 2, 3)), (-12.2, -.6, (3, 1))):
    for level, paint in enumerate(order):
        carcass((x + rng.uniform(-.12, .12), y + rng.uniform(-.1, .1), level * .58), (0 if y < -5 else 1.5) + rng.uniform(-.09, .09),
                paints[paint], 3 + level + x, squash=.5, door=False)
block(11.4, -10.35, 3.9, 1.8)
block(-12.2, -.6, 1.8, 3.9)
carcass((2.5, -2.5, 1.95), .5, paints[2], 9, lean=(.2, -.23))

rickshaw, size = detailed_vehicle("auto", "wreck", "far")
for material in rickshaw.materials:
    weather(material, heap=True)
body = put((rickshaw, size), (-8.6, .55, .62), .3)
body.rotation_euler.x = 1.42
part(body, "yard")
block(-8.7, .6, 2.7, 1.5)

lorry = model("truck", height=2.95, limit=6500)
for material in lorry[0].materials:
    weather(material)
part(put(lorry, (13.1, 6.4, -.12), .03), "yard")
block(13.1, 6.4, 2.5, 7.4)

# Tyres, drums and cylinders stand in the stacks a dealer sorts them into.
for x, y, n in ((-6.2, -3.95, 6), (-6.95, -4, 4), (-5.05, -3.95, 5), (4.2, -7.85, 4), (3.5, -7.9, 6), (10.6, -3.1, 5), (-3.2, -9.9, 3)):
    for i in range(n):
        prop("vj2meecs_lod2", x + rng.uniform(-.04, .04), y + rng.uniform(-.04, .04), i * .205,
             rng.uniform(-math.pi, math.pi), 1.08, 260)
    block(x, y, .7, .7)
for i in range(5):
    prop(rng.choice(("teraccgda", "tewscfuda", "teufceuda", "ui1maewga")), 3.1 + i * .68, -11.35, yaw=rng.uniform(-3, 3), limit=420)
    if i < 4:
        prop(rng.choice(("teraccgda", "tewscfuda", "teufceuda", "uiujbcxva")), 3.44 + i * .68, -11.35, .885, rng.uniform(-3, 3), limit=420)
    if i < 3:
        prop(rng.choice(("teraccgda", "tewscfuda")), 3.78 + i * .68, -11.35, 1.77, rng.uniform(-3, 3), limit=420)
block(4.46, -11.35, 3.5, .75)
for x, y in ((-8.95, -10.9), (-8.4, -11), (-7.85, -10.85), (-8.62, -11.4), (-8.1, -11.45)):
    prop(rng.choice(("tl1rbitfa", "udmkdejqx")), x, y, yaw=rng.uniform(-3, 3), limit=600)
block(-8.4, -11.15, 1.7, 1.1)

# Pressed cardboard bales.
card = [surface(f"Damp cardboard {i}", tint=tint, dirt=.75) for i, tint in enumerate(((.33, .23, .14), (.40, .30, .19), (.25, .17, .105)))]


def bale(x, y, z, yaw):
    pieces = [box("Pressed cardboard", (-.55 + rng.uniform(-.05, .03), -.38 + rng.uniform(-.05, .03), h * .062),
                  (.55 + rng.uniform(-.03, .05), .38 + rng.uniform(-.03, .05), h * .062 + .056), rng.choice(card)) for h in range(11)]
    for px in (-.3, .3):
        pieces.append(box("Bale strap", (px - .012, -.45, -.002), (px + .012, .45, .69), rubber))
    for obj in pieces:
        obj.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z")
        part(obj, "yard")


for x, y, z, yaw in ((5.5, 1.02, 0, .04), (6.7, 1.05, 0, -.05), (6.05, 1.05, .69, .07), (-13.7, -11, 0, .03), (-12.5, -11.05, 0, -.06),
                     (-13.1, -11, .69, .1), (-11.3, -11.1, 0, .05)):
    bale(x, y, z, yaw)
block(6.1, 1.05, 2.5, .95)
block(-12.5, -11.05, 3.7, 1)

# Trodden-in metal bits, rubbish and weeds along everything that nobody moves.
BITS = ("wclidiw", "wclifak", "wclifde", "wcliffv", "wclifiq", "wcljbdb_lod2", "wcljcaa", "wcvoef3", "wcvoeht", "wcliegz", "wcvocfe", "wdlnah1aw_lod2")
edges = [(x, y, w, d) for x, y, w, d in obstacles if w > 1.4 or d > 1.4]


def beside(margin):
    x, y, w, d = rng.choice(edges)
    if rng.random() < .5:
        return x + rng.uniform(-w, w) / 2, y + rng.choice((-1, 1)) * (d / 2 + margin)
    return x + rng.choice((-1, 1)) * (w / 2 + margin), y + rng.uniform(-d, d) / 2


for i in range(190):
    x, y = beside(rng.uniform(0, .75) ** 1.3 if i % 3 else rng.uniform(0, 1.6)) if i % 4 else (rng.uniform(-14, 14), rng.uniform(-11.5, 1))
    if abs(x) < 14.6 and -11.8 < y < 1.4:
        prop(rng.choice(BITS), x, y, -.008, rng.uniform(-3, 3), rng.uniform(.8, 1.7), 44)
for i in range(74):
    if i % 3:
        side = rng.randrange(3)
        x, y = ((rng.uniform(-14.8, 14.8), -11.86) if side == 0 else (-14.85, rng.uniform(-11.8, 11.5)) if side == 1
                else (14.85, rng.uniform(-11.8, 11.5)))
        if abs(x) < 1.8:
            continue
    else:
        x, y = beside(.02)
        if not (abs(x) < 14.8 and -11.8 < y < 1.3):
            continue
    placed(rng.choice(("Grass_Tuft_A", "Grass_Tuft_B", "Grass_Tuft_A", "Weed_Broadleaf")), x, y, -.01, rng.uniform(-3, 3), limit=100, atlas="yard")
for x, y in ((-3.3, 1.25), (-2.7, 1.3), (7.6, 1.2), (-9.6, -10.6)):
    prop("trashbag", x, y, yaw=rng.uniform(-3, 3), limit=500)
block(-3, 1.3, 1.2, .55)

for i, (x, y, yaw) in enumerate(((-3.0, -11.1, .3), (-9.6, -4.75, 1.4), (5.9, -9.0, 1.9), (9.6, -8.6, .8), (-.55, -4.9, 1.5), (-13.3, 1.2, .2))):
    part(put((tins[i], None), (x, y, .07), yaw, .75), "yard")

# The dealer's tin shed, his painted board, and the weighing scale under a tarpaulin.
for a, b in (((-14.75, -10), (-14.75, -6.2)), ((-14.75, -6.2), (-12.6, -6.2)), ((-12.6, -10), (-14.75, -10))):
    a, b = Vector(a), Vector(b)
    for i in range(2):
        obj = fence_panel(a.lerp(b, i / 2), a.lerp(b, (i + 1) / 2), i + 2)
        part(obj, "shelter")
for i in range(4):
    sheet = put((tins[i], None), (-13.6, -9.55 + i * .97, 2.5 + .02 * (i % 2)), math.pi / 2)
    part(sheet, "shelter")
for x, y in ((-12.6, -10), (-12.6, -6.2), (-14.7, -10), (-14.7, -6.2)):
    rod("Shed pole", (x, y, 0), (x, y, 2.5), .045, wood, "shelter")
solid("Shed counter", (-12.85, -9.2, .82), (-12.35, -7, .88), wood, "shelter")
solid("Counter front", (-12.62, -9.15, 0), (-12.56, -7.05, .82), sheets[2], "shelter")
solid("Shed shelf", (-14.7, -9.7, 1.35), (-14.4, -6.5, 1.39), wood, "shelter")
for i in range(9):
    prop(rng.choice(("vizqehw", "vktifj1ga", "wcvoadt", "wcvodba", "ukwteiiaw")), -14.53, -9.5 + i * .35, 1.39, rng.uniform(-3, 3), .7, 180, "shelter")
prop("ujyqaelga", -13.6, -9.4, 0, .5, 1, 500, "shelter")
prop("tdgecegda", -12.6, -8.75, .88, 1.4, .8, 350, "shelter")
bulb(-13.3, -8.1, 2.02, 2.46, 70, "shelter")
block(-13.65, -8.1, 2.4, 4)

before = set(scene.objects)
shade(-12.2, -8.5, -9.7, -6.1, 2.15, (.05, .15, .19))
for obj in set(scene.objects) - before:
    part(obj, "shelter")
    if len(obj.data.vertices) == 8:
        for vertex in obj.data.vertices:
            if vertex.co.z < .16:
                vertex.co.z = 0
solid("Scale deck", (-11.26, -8.45, .03), (-10, -7.35, .16), rust, "shelter")
solid("Weighing plate", (-11.2, -8.4, .16), (-10.06, -7.4, .2), sheets[1], "shelter")
rod("Scale upright", (-11.2, -7.9, .16), (-11.2, -7.9, 1.18), .045, sheets[3], "shelter")
rod("Mechanical scale dial", (-11.14, -7.9, 1.36), (-11.27, -7.9, 1.36), .22, sheets[3], "shelter", 20)
rod("Dial face", (-11.12, -7.9, 1.36), (-11.14, -7.9, 1.36), .19, white, "shelter", 20)
rod("Dial needle", (-11.11, -7.9, 1.36), (-11.11, -7.83, 1.49), .008, rubber, "shelter", 5)
prop("wcvodih", -10.7, -8, .2, .4, 1.1, 500, "shelter")
prop("wcvoadt", -10.4, -7.7, .2, 1, 1, 500, "shelter")
block(-10.65, -7.9, 1.35, 1.2)
bulb(-10.3, -7.3, 1.95, 2.35, 74, "shelter")
part(wires([((-14.7, -6.2, 2.6), (-13.3, -8.1, 2.46), .06), ((-13.3, -8.1, 2.46), (-10.3, -7.3, 2.35), .09),
            ((-14.7, -6.2, 2.7), (-3.05, -5.3, 3.9), .5), ((-3.05, -5.3, 3.9), (-5.1, 1.5, 3.3), .35),
            ((-3.05, -5.35, 3.9), (8.7, 1.4, 3.6), .8)], mat=rubber), "shelter")
rod("Lamp pole", (-3.05, -5.3, 0), (-3.05, -5.3, 4), .05, wood, "shelter")
rod("Lamp arm", (-3.05, -5.3, 3.35), (-2.55, -5.3, 3.35), .025, steel, "shelter")
block(-3.05, -5.3, .16, .16)
bulb(-2.55, -5.3, 3.1, 3.35, 190, "shelter")
bulb(-3.95, 1.25, 2.55, 2.85, 85, "shelter")
rod("Lamp bracket", (-3.95, 1.6, 2.87), (-3.95, 1.22, 2.87), .02, steel, "shelter")

centre, yaw = Vector((-8.35, -8.1, 0)), -.42
along, out = Vector((math.sin(-yaw), math.cos(yaw), 0)), Vector((math.cos(yaw), math.sin(yaw), 0))
corners = [centre + along * s * 1.75 + Vector((0, 0, z)) for s, z in ((-1, 2.5), (1, 2.5), (1, 3.42), (-1, 3.42))]
part(mesh("dealer", [tuple(c + out * .03) for c in corners], [(0, 1, 2, 3)], sign_material("dealer"), [(0, 0), (1, 0), (1, 1), (0, 1)]), "signs")
part(mesh("Board back", [tuple(c) for c in corners], [(3, 2, 1, 0)], rust), "shelter")
for s in (-1, 1):
    foot = centre + along * s * 1.6 - out * .05
    rod("Board post", tuple(foot), tuple(foot + Vector((0, 0, 3.45))), .04, steel, "shelter")
    block(foot.x, foot.y, .12, .12)
part(mesh("keepout", [(-3.7, 1.594, 1.5), (-2.95, 1.594, 1.5), (-2.95, 1.594, 2.02), (-3.7, 1.594, 2.02)], [(0, 1, 2, 3)],
          sign_material("keepout", painted=True), [(0, 0), (1, 0), (1, 1), (0, 1)]), "signs")

prop("xiwcfassc", 6.05, -.6, 0, -.12, 1.05, 1500, "shelter")
block(6.05, -.6, 1.65, 1.05)
cycle = detailed_vehicle("bicycle", "yard", "near")
for at, angle in (((-14.25, 1.9, 0), 1.52), ((-9.35, -5.45, 0), .12)):
    part(put(cycle, at, angle, limit=2900), "shelter")
    block(*at[:2], *((.72, 1.9) if at[0] < -10 else (1.9, .6)))

# The room boundaries leave two separate entrances and two ways into the store.
def wall(x0, x1, y0, y1, low=0, high=3.22, collision=True):
    # Pack the interior partitions on the metric shelf atlas. The rear paint source stays in den.
    interior = -7.76 <= x0 and x1 <= 7.76 and 1.6 <= y0 and y1 <= 8
    atlas = "signs" if interior else "den"
    if low < 1.21:
        solid("Green dado", (x0, y0, low), (x1, y1, min(1.21, high)), green, atlas)
    if high > 1.21:
        solid("Peeling white plaster", (x0, y0, max(low, 1.21)), (x1, y1, high), white, atlas)
    if collision:
        block((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)


def doorway(x0, x1, y):
    wall(x0, x1, y - .12, y + .12, 2.22, collision=False)
    for x in (x0, x1):
        solid("Door jamb", (x - .034, y - .17, 0), (x + .034, y + .17, 2.25), steel)
    solid("Door head", (x0 - .035, y - .17, 2.18), (x1 + .035, y + .17, 2.26), steel)


def window(x0, x1, y, broken):
    wall(x0, x1, y - .12, y + .12, high=1.32)
    wall(x0, x1, y - .12, y + .12, low=2.66, collision=False)
    for x in (x0 + .025, (x0 + x1) / 2, x1 - .025):
        solid("Louvre frame", (x - .029, y - .07, 1.31), (x + .029, y + .07, 2.68), steel)
    mid = (x0 + x1) / 2
    for side, (a, b) in enumerate(((x0, mid), (mid, x1))):
        for i in range(8):
            if (side, i) in broken:
                continue
            h = 1.38 + i * .157
            front = ((a+.025, y-.09, h), (b-.025, y-.09, h),
                     (b-.025, y+.035, h+.105), (a+.025, y+.035, h+.105))
            part(sheet_mesh("Dusty louvre", front, [(0, 1, 2, 3)], glass), "fixtures")
    solid("Concrete sill", (x0 - .07, y - .22, 1.27), (x1 + .07, y + .22, 1.34), exposed)


for x0, x1 in ((-8, -5.95), (-4.25, -2.85), (-.1, 1.15), (3.9, 8)):
    wall(x0, x1, 1.6, 1.84)
doorway(-5.95, -4.25, 1.72)
window(-2.85, -.1, 1.72, {(0, 2), (0, 3), (1, 4), (1, 5), (1, 6)})
window(1.15, 3.9, 1.72, {(0, 1), (0, 2), (0, 6), (1, 3), (1, 4)})
wall(-8, -7.76, 1.84, 11.77)
wall(-8, 8, 11.77, 12)
wall(7.76, 8, 1.84, 3.2)
wall(7.76, 8, 4.8, 11.77)
wall(7.76, 8, 3.2, 4.8, low=2.23, collision=False)
for y in (3.2, 4.8):
    solid("Side door jamb", (7.7, y - .03, 0), (8.06, y + .03, 2.28), steel)
wall(-.15, .15, 1.84, 3.1)
wall(-.15, .15, 4.7, 7.8)
wall(-.15, .15, 3.1, 4.7, low=2.2, collision=False)

for x0, x1 in ((-7.76, -3.25), (-1.75, 1.75), (3.25, 7.76)):
    wall(x0, x1, 7.68, 7.92)
doorway(-3.25, -1.75, 7.8)
doorway(1.75, 3.25, 7.8)
solid("Leaking roof slab", (-8.28, 1.3, 3.22), (8.28, 12, 3.46), concrete)
for x0, x1 in ((-8.2, -1.1), (1.7, 8.2)):
    solid("Broken parapet", (x0, 1.37, 3.46), (x1, 1.56, 3.77), exposed)
for x in (-7.55, -.28, 7.54):
    solid("Concrete pillar", (x-.17, 1.46, 0), (x+.17, 1.8, 3.22), exposed)
    block(x, 1.63, .34, .34)

# The original den wall and fence faces supply paint to adjacent places.
cast_trim = masonry((.64, .59, .5), scan="dirty_concrete", tile=1.15, weather=.23)
apron = Panel("Shed facade", (-8.2, 1.3), (8.2, 1.3), 0, 3.8, "shelter")
for a, b in ((.16, 4.95), (5.0, 10.8), (10.85, 16.24)):
    apron.solid("cast eaves edge", a, b, 3.26, 3.36, -.025, .08, cast_trim)
    apron.solid("eaves drip", a + .03, b - .03, 3.238, 3.264, .035, .068, cast_trim)
for x, z in ((-7.72, 1.21), (7.23, 1.15)):
    u = x + 8.2
    apron.solid("junction box", u - .09, u + .09, z, z + .23, -.18, -.095, steel)
    apron.tube("clipped conduit", [(u, z + .23, -.12), (u, 2.67, -.152),
                                   (u + .16, 2.86, -.15), (u + .16, 3.19, -.15)], .017, steel, 6)
rear = Panel("Den facade", (-8, 11.77), (8, 11.77), 0, 3.22, "fixtures")
for a, b in ((.22, 4.47), (4.5, 9.93), (9.96, 15.76)):
    rear.solid("reinforced dado edge", a, b, 1.195, 1.243, -.015, .037, cast_trim)
for u in (2.39, 7.61, 13.06):
    rear.solid("old cable bracket", u - .045, u + .045, 2.62, 2.72, -.012, .12, steel)
rear.tube("old cable", [(.19, 2.72, .1), (2.39, 2.66, .1), (5.02, 2.62, .1),
                        (7.61, 2.67, .1), (10.48, 2.61, .1), (13.06, 2.66, .1),
                        (15.73, 2.73, .1)], .019, steel, 6)
for y, surface_lo, surface_hi in ((1.59, -7.4, -6.15), (1.85, -4.1, -3),
                                   (7.67, -7.1, -3.7), (7.93, -1.55, 1.55),
                                   (11.768, -6.8, 6.8)):
    for i in range(18):
        rx, rz = rng.uniform(.06, .3), rng.uniform(.045, .17)
        patch("Flaked paint", rng.uniform(surface_lo + rx, surface_hi - rx), y,
              rng.uniform(.23, 1.13), rx, rz, exposed, "den", vertical=True)

for x, z, radius in ((-7.43, 2.91, .073), (-7.19, 2.99, .032), (.44, 2.92, .06)):
    rod("Ceiling pipe", (x, 1.95, z), (x, 11.52, z), radius, steel)
    rod("Pipe drop", (x, 11.52, .51), (x, 11.52, z), radius, steel)
    for y in (2.6, 4.8, 7.1, 9.6):
        rod("Pipe bracket", (x, y, z), (x, y, 3.23), .021, steel)
        rod("Pipe coupling", (x, y - .045, z), (x, y + .045, z), radius * 1.23, steel)

bulb(-3.69, 5.28, 2.49, 3.22, 165, "fixtures")
bulb(.23, 10.3, 2.48, 3.22, 165, "fixtures")
bulb(-5.75, 3.18, 2.48, 3.22, 48, "fixtures")
fixtures = "fixtures"
card_x, card_y = -4.2, 4.7
solid("Card table", (card_x-.65, card_y-.43, .71), (card_x+.65, card_y+.43, .79), wood, fixtures)
for x in (card_x-.54, card_x+.54):
    for y in (card_y-.32, card_y+.32):
        solid("Card table leg", (x-.045, y-.045, 0), (x+.045, y+.045, .71), wood, fixtures)
for x, y, turn in ((-4.15, 3.88, .25), (-3.36, 4.88, -.9), (-4.47, 5.56, 2.75)):
    prop("plastic_monobloc_chair_01", x, y, .005, turn, limit=950, atlas=fixtures)
block(-4.03, 4.72, 2.15, 2.25)
paper = surface("Grubby playing cards", tint=(.68, .6, .44), dirt=.25)
for x, y in ((-4.63, 4.55), (-4.4, 4.64), (-4.31, 4.59), (-4.13, 4.7), (-3.9, 4.89)):
    solid("Playing card", (x, y, .79), (x+.058, y+.085, .793), paper, fixtures)
charpai = model("charpai", height=.46, limit=3600)
part(put(charpai, (6.4, 6.65, .005), 0), fixtures)
block(6.55, 6.56, 2.14, 1.18)

for x, y, w, d in ((7, 2.45, .8, .61), (9.7, 5.66, 1.35, .8),
                   (10.7, 5.6, 1.2, .79), (4.65, 9.7, 1, .87)):
    if x > 8:
        for dx in (-.28, .28):
            prop("xdjlfcw", x + dx, y, yaw=rng.uniform(-.5, .5), scale=1.12, limit=740)
            prop("xdhlccu", x + dx * .72, y + .27, yaw=rng.uniform(-.5, .5), limit=660)
    else:
        prop("wooden_crate_01", x, y, .005, limit=1850, atlas=fixtures)
    block(x, y, w, d)

# What the men leave lying about: bedding, bottles, tea, cable and a wall calendar.
part(put(charpai, (-6.85, 5.35, .005), math.pi / 2), fixtures)
block(-6.85, 5.35, 1.15, 2.1)
prop("ujyqaelga", -7.15, 3.2, .005, .3, 1, 600, fixtures)
block(-7.15, 3.2, .7, .5)
bottles = load("wine_bottles_01")
for i, (x, y, z) in enumerate(((-4.62, 4.95, .79), (-3.72, 4.42, .79), (-3.62, 4.52, .79), (-5.2, 5.75, .005), (-5.05, 5.9, .005),
                              (-6.1, 4.2, .005), (-7.4, 6.9, .005), (-2.95, 3.3, .005), (5.3, 6.9, .005), (5.2, 6.75, .005))):
    part(put(bottles[sorted(bottles)[i % 3]], (x, y, z), i * 1.3, 1, 260), fixtures)
placed("Mug_Enamel", -4.05, 5.0, .79, .4, limit=240)
placed("Mug_Enamel", -4.75, 4.42, .79, 2, limit=240)
placed("Kettle_Enamel_Blue", -4.45, 4.94, .79, 1, limit=500)
placed("Sandals_Pair", -6.1, 6.55, .005, .7, limit=300)
placed("Crate_Bottles_Red", -.65, 6.9, .005, .2, limit=900)
placed("Crate_Bottles_Red", -.68, 6.88, .27, .32, limit=900)
block(-.66, 6.9, .5, .45)
placed("Blankets_Folded", -6.85, 6.1, .44, 1.6, limit=700)
for x, y, z, yaw in ((-6.2, 7.35, 0, .1), (-6.15, 7.38, .21, -.15), (-5.55, 7.4, 0, .3)):
    prop("tkwmdexva", x, y, .005 + z, yaw, 1.15, 260, fixtures)
block(-5.95, 7.38, 1.2, .5)
placed("Mattress_Pallet_Bedding", 6.6, 9.1, .005, 1.57, limit=2200)
block(6.6, 9.1, 1.1, 2)
placed("Bottle_Gas_13kg", -.6, 2.4, .005, .3, limit=500)
block(-.6, 2.4, .5, .5)
for x, y in ((-2.6, 2.3), (-7.2, 7.25), (7.2, 7.2)):
    prop("trashbag", x, y, .005, x, .85, 420, fixtures)
def notice(name, points):
    part(mesh(name, points, [(0, 1, 2, 3)], sign_material(name), [(0, 0), (1, 0), (1, 1), (0, 1)]), "signs")


notice("calendar", [(-5.35, 7.672, 1.42), (-4.85, 7.672, 1.42), (-4.85, 7.672, 2.12), (-5.35, 7.672, 2.12)])
solid("Switch board", (-3.75, 7.62, 1.45), (-3.47, 7.68, 1.75), wood, fixtures)
for i in range(3):
    solid("Switch", (-3.71 + i * .08, 7.6, 1.6), (-3.66 + i * .08, 7.62, 1.68), paper, fixtures)
part(wires([((-3.6, 7.64, 1.75), (-3.62, 7.64, 3.18), .0), ((-3.62, 7.64, 3.18), (-3.69, 5.28, 3.2), .1),
            ((-3.69, 5.28, 3.20), (-5.75, 3.18, 3.20), .065),
            ((-3.5, 7.63, 3.1), (-7.7, 7.63, 2.72), .13), ((-7.7, 7.63, 2.72), (-7.72, 2, 2.5), .22),
            ((-7.7, 7.6, 2.66), (-7.72, 2, 2.6), .4), ((-.2, 2, 2.95), (-.2, 7.6, 2.6), .28),
            ((-7.7, 11.7, 2.8), (.23, 10.3, 3.19), .3), ((.23, 10.3, 3.19), (7.7, 11.7, 2.7), .35),
            ((-7.7, 11.72, 2.6), (1.4, 11.74, 2.45), .3), ((1.4, 11.74, 2.45), (7.7, 11.74, 2.9), .2)], .009, rubber), fixtures)

# The store keeps to the walls, so the bag lies alone in the light.
for z in (.12, .78, 1.42, 2.02):
    solid("Store shelf", (-7.7, 8.5, z), (-7.15, 11.4, z + .035), wood, fixtures)
    for i in range(5):
        name, limit = rng.choice((("tkwmdexva", 200), ("tlbjdbova", 200), ("ukwteiiaw", 220), ("vicifcy", 120), ("vktifj1ga", 200), ("vizqehw", 220)))
        if rng.random() < .8:
            prop(name, -7.42, 8.8 + i * .56, z + .035, rng.uniform(-.4, .4), 1, limit, fixtures)
for y in (8.52, 9.95, 11.38):
    for x in (-7.68, -7.17):
        rod("Shelf upright", (x, y, 0), (x, y, 2.3), .022, rust, fixtures)
block(-7.42, 9.95, .62, 3)
prop("plastic_monobloc_chair_01", -2.45, 10.05, .005, 1.9, limit=800, atlas=fixtures)
block(-2.45, 10.05, .6, .6)
placed("Mug_Enamel", -2.0, 9.75, .005, 1, limit=240)
part(put(bottles[sorted(bottles)[1]], (-2.05, 10.45, .005), 1, 1, 260), fixtures)
for name, x, y, z, yaw, limit in (("uiujbcxva", -3.1, 11.35, 0, 0, 600), ("ui1maewga", -3.8, 11.3, 0, 1, 600), ("virqcfw", 2.6, 11.45, 0, 3.1, 900),
                                  ("vgyidauaw", -5.2, 11.2, 0, 0, 500), ("vifpcfpaw", -2.35, 11.45, 0, .3, 600),
                                  ("vgyiea1aw", 1.75, 11.35, 0, .4, 420), ("wdqqeae", -1.55, 11.5, .02, .4, 260), ("vh1jegi", 3.9, 11.55, 0, 0, 700)):
    prop(name, x, y, z + .005, yaw, 1, limit, fixtures)
block(-3.9, 11.3, 4, .75)
block(2.6, 11.45, .75, .55)

# The back wall's fittings sit over the storage footprint, clear of the bag.
notice("calendar", [(-1.37, 11.758, 1.47), (-.94, 11.758, 1.44),
                    (-.94, 11.766, 2.03), (-1.37, 11.766, 2.03)])
solid("Reused shelf board", (-4.18, 11.53, 1.41), (-2.37, 11.765, 1.45), wood, fixtures)
for x in (-3.94, -2.63):
    rod("Shelf bracket", (x, 11.75, 1.21), (x, 11.56, 1.41), .015, rust, fixtures, sides=5)
for x in (-3.72, -3.18, -2.77):
    solid("Hook backplate", (x - .032, 11.744, 1.67), (x + .032, 11.769, 1.78), steel, fixtures)
    rod("Bent wall hook", (x, 11.744, 1.69), (x, 11.65, 1.66), .009, rust, fixtures, sides=5)
    rod("Hook tip", (x, 11.65, 1.66), (x, 11.64, 1.706), .009, rust, fixtures, sides=5)
hand_oil = surface("Smeared hand grime", "painted_plaster_wall", (.48, .40, .29), .42, dirt=.72)
patch("Palm smear", -.72, 11.767, 1.31, .038, .043, hand_oil, "den", vertical=True)
for dx, dz in ((-.032, .034), (-.014, .053), (.004, .068), (.024, .049)):
    patch("Finger smear", -.72 + dx, 11.767, 1.31 + dz, .007, .021, hand_oil, "den", vertical=True)
patch("Old scuff", -1.61, 11.767, 1.25, .075, .028, hand_oil, "den", vertical=True)
prop("can_rusted", -3.44, 11.65, 1.45, 1.2, .72, 170, fixtures)

world = scene.world = bpy.data.worlds.new("Dusk after a hot day")
world.use_nodes = True


def evening(tree, output, strength):
    """The same photographed sky lights the yard and is painted on the dome."""
    path = SRC / "polyhaven" / "belfast_sunset_puresky" / "belfast_sunset_puresky.hdr"
    where = tree.nodes.new("ShaderNodeNewGeometry")
    turn = tree.nodes.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, math.radians(SKY_TURN))
    if tree is world.node_tree:
        tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"], turn.inputs["Vector"])
    else:
        tree.links.new(where.outputs["Position"], turn.inputs["Vector"])
    photo = tree.nodes.new("ShaderNodeTexEnvironment")
    photo.image = bpy.data.images.load(str(path), check_existing=True)
    tree.links.new(turn.outputs[0], photo.inputs[0])
    glow = tree.nodes.new("ShaderNodeEmission" if output.type == "SHADER" and tree is not world.node_tree else "ShaderNodeBackground")
    glow.inputs["Strength"].default_value = strength
    tree.links.new(photo.outputs[0], glow.inputs["Color"])
    tree.links.new(glow.outputs[0], output)


SKY_LIGHT = .5
SKY_TURN = 157  # puts the last sunlight behind the west fence
credit(SRC / "polyhaven" / "belfast_sunset_puresky", "belfast_sunset_puresky")
evening(world.node_tree, world.node_tree.nodes["World Output"].inputs["Surface"], SKY_LIGHT)
sky_material = bpy.data.materials.new("Photographed dusk")
sky_material.use_nodes = True
evening(sky_material.node_tree, next(n for n in sky_material.node_tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"], SKY_LIGHT)
dome(sky_material)
sun = bpy.data.lights.new("Last light over the west fence", "SUN")
sun.energy, sun.color, sun.angle = 10, (1, .50, .22), .05
sun_obj = bpy.data.objects.new(sun.name, sun)
sun_obj.rotation_euler = Vector((.90, .46, -.27)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun_obj)
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = .35

spawn = LEVEL["spawn"]


def export_movable(name, pieces, at, yaw=0):
    """Export a ground-centred prop and return its placed preview instance."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in pieces:
        obj.select_set(True)
        for slot in obj.material_slots:
            mat = slot.material
            shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            if shader.inputs["Base Color"].is_linked:
                # The editable props use Principled materials that GLB can carry.
                raise ValueError(f"{name}: {mat.name} needs a portable base color")
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = obj.data.name = name
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    target = Path(os.environ.get("KARM_JUNKYARD_PROPS", Path(__file__).parent)) / f"junkyard-{name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", use_selection=True,
                              export_apply=True)
    obj.location, obj.rotation_euler.z = at, yaw
    scene.collection.objects.unlink(obj)
    return obj


def duffel():
    canvas = surface("Graphite canvas", tint=(.045, .048, .041), rough=.94, dirt=0)
    seams = surface("Charcoal webbing", tint=(.016, .019, .018), rough=.88, dirt=0)
    nickel = surface("Dulled zipper metal", tint=(.22, .24, .22), rough=.46, dirt=0, metal=.75)
    verts, faces = [], []
    count = 24
    sections = ((-.75, .61), (-.72, .84), (-.62, .98), (-.49, .97),
                (-.29, 1), (-.08, .98), (.13, .99), (.34, .96),
                (.54, .98), (.67, .93), (.72, .81), (.75, .58))
    for i, (x, scale) in enumerate(sections):
        for j in range(count):
            angle = math.tau * j / count
            c, s = math.cos(angle), math.sin(angle)
            ripple = 1 + .022 * math.sin(i * 1.52 + j * 1.85)
            y = math.copysign(abs(c) ** .63, c) * .3 * scale * ripple
            z = .245 + math.copysign(abs(s) ** .68, s) * .24 * scale * ripple
            verts.append((x, y, max(.002, z)))
    for i in range(len(sections) - 1):
        for j in range(count):
            a, b = i * count + j, i * count + (j + 1) % count
            faces.append((a, b, b + count, a + count))
    faces += [tuple(reversed(range(count))), tuple(range(len(verts)-count, len(verts)))]
    shell = mesh("Stretched canvas", verts, faces, canvas)
    for face in shell.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    pieces = [shell]
    for index in (2, 9):
        ring = verts[index * count:(index + 1) * count]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            pieces.append(rod("Piped end seam", a, b, .009, seams, sides=6))
    for y in (-.013, .013):
        zipper = [(-.68, y, .469), (-.53, y, .488), (.47, y, .488), (.66, y, .474)]
        for a, b in zip(zipper, zipper[1:]):
            pieces.append(rod("Zipper tape", a, b, .009, seams, sides=6))
    for i in range(53):
        x = -.51 + i * .019
        pieces.append(box("Interlocked zipper tooth", (x, -.006, .487),
                          (x+.011, .006, .496), nickel))
    pieces.append(box("Closed zipper pull", (.51, -.017, .486), (.57, .012, .503), nickel))
    for side in (-1, 1):
        offset = side * .14
        webbing = [(-.36, offset, .472), (-.25, offset, .499),
                   (.20, offset * 1.22, .507), (.34, offset, .473)]
        for a, b in zip(webbing, webbing[1:]):
            pieces.append(rod("Folded carry loop", a, b, .014, seams, sides=6))
    return export_movable("bag", pieces, (0, 10.48, .006), -.08)


def handcart():
    asset = detailed_vehicle("handcart", "yard", "near")
    source = SRC / "vehicles" / "handcart" / "yard" / "preview.glb"
    target = Path(os.environ.get("KARM_JUNKYARD_PROPS", Path(__file__).parent)) / "junkyard-handcart.glb"
    target.write_bytes(source.read_bytes())
    cart = put(asset, (8.95, 2.31, .002), -.78)
    cart.name = "handcart"
    scene.collection.objects.unlink(cart)
    return cart


movables = [duffel(), handcart()]
finish("junkyard", WALK, obstacles, [spawn[0], 1.6, spawn[1], spawn[2]], [0, -11.25],
       {"top": [.24, .31, .46], "horizon": [.63, .57, .53]})
for obj in movables:
    scene.collection.objects.link(obj)
