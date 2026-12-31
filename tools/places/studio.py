"""Build the fictional Darpan Samachar studio with the shared place pipeline."""

import hashlib
import json
import math
import os
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
ART = ASSETS / "places" / "studio-graphics"
QA = ROOT / "qa" / "studio"
WALK = [-8, 8, -16.8, 7.8]
SPAWN = [0, 1.6, -14.25, 0]
EXIT = [0, -15.8]
VIEWS = {
    "set": ((.35, -3.4, 1.82), (-2.7, 5.4, 1.9), 23),
    "production": ((-6.85, 3.3, 1.78), (-1, -.7, 1.6), 22),
    "newsroom": ((3.8, -4.95, 1.72), (5.3, 4.1, 1.45), 22),
    "corridor": ((.05, -12.9, 1.67), (0, -7, 1.6), 23),
    "entrance": ((-4.7, -16.85, 1.71), (.7, -12.9, 1.8), 23),
}


def graphics():
    """Make fictional broadcast and wayfinding artwork with shaped Hindi text."""
    from PIL import Image, ImageDraw, ImageFont

    ART.mkdir(parents=True, exist_ok=True)
    nirmala = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "Nirmala.ttc"

    def font(size, bold=False):
        return ImageFont.truetype(str(nirmala), size, index=int(bold), layout_engine=ImageFont.Layout.RAQM)

    def save(key, mode, size, background, paint):
        image = Image.new(mode, size, background)
        paint(ImageDraw.Draw(image))
        image.save(ART / f"{key}.png")

    def screen(draw):
        for y in range(480):
            draw.line((0, y, 1440, y), fill=(12 + y//62, 29 + y//24, 48 + y//14))
        for i in range(24):
            x = i * 71 - 250
            draw.line((x, 420, x+430, 20), fill=(28, 66, 92), width=2)
        rng = random.Random(18)
        for y in range(32, 378, 12):
            for x in range(756, 1400, 12):
                u, v = (x-1068)/300, (y-205)/161
                if u*u+v*v < 1 and rng.random() < .82 - .32*abs(u):
                    draw.ellipse((x, y, x+4, y+4), fill=(41, 114+rng.randrange(44), 155+rng.randrange(29)))
        draw.rectangle((64, 82, 256, 131), fill="#a03642")
        draw.text((86, 82), "समाचार", font=font(31, True), fill="white")
        draw.text((64, 128), "दर्पण समाचार", font=font(97, True), fill="#e7eff0")
        draw.text((70, 266), "शहर की आवाज़", font=font(44), fill="#a8d4dd")
        draw.rectangle((0, 398, 1440, 480), fill="#d9e2e7")
        draw.rectangle((0, 398, 296, 480), fill="#a03642")
        draw.text((62, 411), "शहर आज", font=font(39, True), fill="white")
        draw.text((334, 410), "स्थानीय खबरें    /    मौसम    /    यातायात", font=font(38), fill="#182936")

    save("broadcast", "RGB", (1440, 480), "#122536", screen)
    save("desk", "RGB", (800, 240), "#172c41", lambda d: (
        d.rectangle((35, 42, 52, 196), fill="#b8525c"),
        d.text((86, 36), "दर्पण समाचार", font=font(76, True), fill="#edf1f2"),
        d.text((93, 150), "DARPAN   SAMACHAR", font=font(31), fill="#a1cbd8"),
    ))
    for key, hindi, latin in (
        ("front", "दर्पण समाचार", "DARPAN SAMACHAR  /  STUDIO 02"),
        ("studio", "प्रसारण कक्ष", "STUDIO 02"),
        ("newsroom", "समाचार कक्ष", "NEWSROOM"),
        ("exit", "निकास", "EXIT  /  SERVICE ROAD"),
        ("air", "प्रसारण जारी", "ON AIR"),
    ):
        background = "#941f30" if key == "air" else "#253648"
        save(key, "RGB", (640, 192), background, lambda d: (
            d.rectangle((0, 0, 14, 191), fill="#bc7375"),
            d.text((38, 12), hindi, font=font(68, True), fill="#f0eee7"),
            d.text((41, 114), latin, font=font(32), fill="#d8e3e5"),
        ))

    def feed(d, variant):
        d.rectangle((0, 0, 639, 48), fill="#365573")
        d.text((16, 8), ("संपादन", "पूर्वावलोकन", "कार्यक्रम")[variant], font=font(24, True), fill="#e8f1f5")
        d.rectangle((18, 65, 411, 267), fill="#264050")
        d.rectangle((51, 88, 384, 222), outline="#779baa", width=1)
        rng = random.Random(14+variant)
        if variant == 0:
            for x in range(55, 381, 4):
                peak = (16+math.sin(x*.055)**2*42)*rng.uniform(.25, 1)
                d.line((x, 152-peak, x, 152+peak), fill="#70a6a7", width=2)
        elif variant == 1:
            for left in range(53, 382, 12):
                height = rng.randrange(24, 105)
                d.rectangle((left, 211-height, left+10, 211), fill="#52768c")
                for level in range(216-height, 208, 10):
                    d.rectangle((left+3, level, left+6, level+2), fill="#b6aa7e")
        else:
            d.rectangle((53, 94, 378, 213), fill="#182c40")
            d.text((70, 105), "शहर आज", font=font(47, True), fill="#e2eaf0")
            d.rectangle((72, 178, 172, 200), fill="#a34350")
            d.text((81, 176), "समाचार", font=font(16, True), fill="white")
        d.rectangle((18, 228, 411, 253), fill="#95424c")
        d.text((27, 227), "दर्पण समाचार", font=font(17, True), fill="white")
        for row in range(10):
            d.rectangle((434, 65+row*20, 610-row%4*18, 71+row*20), fill="#5f7485")
        for row in range(3):
            for i in range(17):
                x, y = 18+i*35, 287+row*18
                d.rectangle((x, y, x+32, y+11), fill=("#456d7b", "#7e505c", "#425269")[(i//4+row+variant)%3])

    for index in range(3):
        save(f"feed-{index}", "RGB", (640, 360), "#172631", lambda d: feed(d, index))


def build():
    import bpy
    from mathutils import Matrix, Vector

    import place_kit as kit
    from interior_detail import marked, painted_surface, separate_height
    from studio_detail import ART as DETAIL_ART, fit_out

    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene["fit_light"] = True
    scene.world = bpy.data.worlds.new("Hazy daylight")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (.77, .82, .92, 1)
    sky.inputs["Strength"].default_value = .55
    scene.cycles.max_bounces = 6

    obstacles = []
    groups = {}

    def register(obj, group):
        if group not in groups:
            groups[group] = bpy.data.collections.new(group)
            scene.collection.children.link(groups[group])
        collection = groups[group]
        collection.objects.link(obj)
        for linked in list(obj.users_collection):
            if linked != collection:
                linked.objects.unlink(obj)
        return kit.part(obj, group)

    def block(name, at, size, material, group="walls", bevel=0, solid=False, turn=0):
        lo = tuple(-d/2 for d in size)
        hi = tuple(d/2 for d in size)
        obj = register(kit.box(name, lo, hi, material), group)
        obj.location, obj.rotation_euler.z = at, turn
        if bevel:
            edge = obj.modifiers.new("Rounded edges", "BEVEL")
            edge.width, edge.segments = bevel, 2
        if solid:
            if turn:
                raise ValueError("Collision blocks require axis-aligned geometry")
            obstacles.append((at[0], at[1], size[0], size[1]))
        return obj

    def sign(key, at, size, group="signs", strength=.18, yaw=0):
        name = f"{key} graphic {strength}"
        material = bpy.data.materials.get(name)
        if material is None:
            material = kit.surface(name, rough=.58, dirt=0)
            tree = material.node_tree
            shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
            texture = tree.nodes.new("ShaderNodeTexImage")
            path = (DETAIL_ART if key in {"bulletin", "call-sheet", "notes"} else ART) / f"{key}.png"
            texture.image = bpy.data.images.load(str(path), check_existing=True)
            if strength < .6:
                tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
            else:
                shader.inputs["Base Color"].default_value = (.012, .016, .020, 1)
            tree.links.new(texture.outputs["Color"], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = strength
        w, h = size
        obj = kit.mesh(key, [(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)],
                       [(0, 1, 2, 3)], material, ((0, 0), (1, 0), (1, 1), (0, 1)))
        obj.location, obj.rotation_euler.z = at, yaw
        return register(obj, group)

    def light(name, at, aim, energy, size, color):
        data = bpy.data.lights.new(name, "AREA")
        data.shape, data.size, data.size_y = "RECTANGLE", *size
        data.energy, data.color = energy, color
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = at
        obj.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        register(obj, "Lighting")
        del obj["place_part"]

    def cable(name, points, material, radius=.014):
        form = bpy.data.curves.new(name, "CURVE")
        form.dimensions, form.bevel_depth, form.bevel_resolution = "3D", radius, 1
        spline = form.splines.new("BEZIER")
        spline.bezier_points.add(len(points)-1)
        for point, at in zip(spline.bezier_points, points):
            point.co = at
            point.handle_left_type = point.handle_right_type = "AUTO"
        form.materials.append(material)
        return register(bpy.data.objects.new(name, form), "gear")

    def prop(name, asset, at, size=None, yaw=0, limit=None, group="gear"):
        scale = tuple(w/s for w, s in zip(size, asset[1])) if size else 1
        obj = kit.put(asset, at, yaw=yaw, scale=scale, limit=limit)
        obj.name = name
        return register(obj, group)

    def assembled_model(key, path, mesh_name=None):
        """Flatten a selected model while preserving the position of each component."""
        kit.credit(path.parent, key)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        imported = set(bpy.data.objects) - before
        meshes = sorted((obj for obj in imported if obj.type == "MESH" and
                         (mesh_name is None or obj.name.split(".")[0] == mesh_name)), key=lambda obj: obj.name)
        if not meshes:
            raise ValueError(f"No matching mesh in {path}")
        transforms = [(obj, obj.matrix_world.copy()) for obj in meshes]
        bpy.ops.object.select_all(action="DESELECT")
        for obj, transform in transforms:
            obj.data = obj.data.copy()
            obj.data.transform(transform)
            if transform.determinant() < 0:
                obj.data.flip_normals()
            obj.parent = None
            obj.matrix_world = Matrix.Identity(4)
            obj.select_set(True)
        active = meshes[0]
        bpy.context.view_layer.objects.active = active
        if len(meshes) > 1:
            bpy.ops.object.join()
        mesh = active.data
        low = [min(vertex.co[i] for vertex in mesh.vertices) for i in range(3)]
        high = [max(vertex.co[i] for vertex in mesh.vertices) for i in range(3)]
        mesh.transform(Matrix.Translation((-(low[0]+high[0])/2, -(low[1]+high[1])/2, -low[2])))
        for obj in imported.intersection(set(bpy.data.objects)):
            bpy.data.objects.remove(obj)
        return mesh, [end-start for start, end in zip(low, high)]

    plaster = kit.surface("Paint on skim-coated concrete", "concrete_wall_003",
                          tint=(.61, .69, .73), tile=2.7, dirt=.14)
    separate_height(plaster)
    tree = plaster.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    scan_color = shader.inputs["Base Color"].links[0].from_socket
    tree.links.new(kit.blend(tree, .19, (.31, .35, .35), scan_color), shader.inputs["Base Color"])
    next(node for node in tree.nodes if node.type == "BUMP").inputs["Strength"].default_value = .095
    marked(plaster, (((-1.43, -8.50, 1.15), (.15, .27, .26)),
                     ((1.43, -10.17, .38), (.15, .93, .34)),
                     ((8.0, .14, 1.02), (.15, 2.26, .38)),
                     ((8.0, 3.96, 1.05), (.15, .91, .22))), (.41, .34, .26), .83)
    concrete = kit.surface("Worn terrazzo screed", "concrete_floor_worn_001", tint=(.78, .81, .81), tile=2.2, dirt=.34)
    separate_height(concrete)
    asphalt = kit.surface("Patched service road", "asphalt_02", tile=4.4, dirt=.34)
    paint = kit.surface("Faded road marking", tint=(.67, .53, .22), dirt=.72)
    roadside = kit.surface("Weathered service concrete", "concrete_pavement", tint=(.77, .71, .66), dirt=.55)
    floor = kit.surface("Matte graphite studio vinyl", "concrete_floor_worn_001", tint=(.24, .27, .32), tile=2.7, dirt=.21)
    separate_height(floor)
    acoustic = painted_surface("Charcoal acoustic fabric", "cotton_jersey", (.125, .179, .246), .29, rough=.89)
    wool = [painted_surface(f"Indigo acoustic panel fabric {index+1}", "cotton_jersey", tint, tile, rough=.87)
            for index, (tint, tile) in enumerate((((.155, .263, .393), .32), ((.14, .226, .336), .39),
                                                 ((.187, .269, .37), .30)))]
    iron = kit.surface("Black steel", tint=(.027, .034, .039), rough=.48, dirt=.09, metal=.35)
    rubber = kit.surface("Black rubber", tint=(.013, .014, .015), rough=.69, dirt=.17)
    red = kit.surface("Oxide-red powder coat", tint=(.32, .052, .07), rough=.42, dirt=.16)
    teal = kit.surface("Teal aluminium", tint=(.036, .133, .175), rough=.46, dirt=.11, metal=.2)
    wood = kit.surface("Timber veneer", "wood_table_worn", tint=(.51, .33, .22), tile=1.5, dirt=.12)
    separate_height(wood)
    cream = kit.surface("Off-white enamel", tint=(.56, .58, .54), rough=.46, dirt=.13)
    paper = kit.surface("News copy", tint=(.62, .65, .66), rough=.84, dirt=.07)
    led = kit.surface("Frosted diffuser", tint=(.8, .82, .85), dirt=0)
    diffuser = next(node for node in led.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    diffuser.inputs["Emission Color"].default_value = (.82, .90, 1, 1)
    diffuser.inputs["Emission Strength"].default_value = 1.8

    block("Studio vinyl", (-2.9, 0, -.09), (10.6, 16, .18), floor, "ground")
    block("Newsroom floor", (5.24, 0, -.09), (5.68, 16, .18), concrete, "ground")
    block("Service corridor floor", (0, -10.45, -.09), (3.3, 4.9, .18), concrete, "ground")
    block("Threshold landing", (0, -13.65, -.09), (16.4, 1.5, .18), concrete, "ground")
    block("Service road", (0, -17, -.115), (24, 5.2, .18), asphalt, "ground")
    block("Road beyond playable apron", (0, -22.2, -.116), (44, 5.2, .18), asphalt, "exterior")
    for side in (-1, 1):
        block("Road continuation", (side*17, -17, -.116), (10, 5.2, .18), asphalt, "exterior")
        block("Sidewalk continuation", (side*15.1, -13.72, -.091), (13.8, 1.64, .18), roadside, "exterior")
        block("Adjoining utility block", (side*13.25, -11.77, 1.63), (9.9, 2.76, 3.26), roadside, "exterior")
        for offset in (-3.2, 0, 3.2):
            block("Adjoining shutter", (side*13.25+offset, -13.19, 1.12),
                  (2.24, .11, 2.12), teal, "exterior", .018)
    block("Opposite concrete shoulder", (0, -24.8, -.09), (44, 1.55, .18), roadside, "exterior")
    block("Opposite boundary wall", (0, -25.1, 1.24), (44, .3, 2.48), roadside, "exterior")
    for x in (-6.7, -3.5, 3.5, 6.7):
        block("Faded loading-bay stripe", (x, -14.58, -.022), (2.45, .05, .004), paint, "ground")
    for x in (-6.5, 4.4):
        block("Asphalt utility patch", (x, -15.7, -.022), (2.25, 1.1, .004), floor, "ground", turn=.03)
    for x in (-6.9, -4.65, -2.4, 2.4, 4.65, 6.9):
        block("Concrete gutter lip", (x, -14.36, .034), (2.2, .16, .128), roadside, "exterior", .014)
    for x in (-3.5, 3.5):
        block("Recessed storm drain", (x, -14.6, -.014), (.61, .36, .02), rubber, "exterior", .01)
        for index in range(8):
            block("Drain grate rib", (x-.25+index*.072, -14.6, 0), (.028, .34, .021), iron, "exterior")

    def wall(name, box, height, material=plaster, group="walls", solid=True):
        x0, x1, y0, y1 = box
        return block(name, ((x0+x1)/2, (y0+y1)/2, height/2), (x1-x0, y1-y0, height), material, group, solid=solid)

    wall("West acoustic wall", (-8.2, -8, -8, 8), 4.8, acoustic)
    wall("East exterior wall", (8, 8.2, -8, 8), 4.8)
    wall("North exterior wall", (-8.2, 8.2, 7.8, 8), 4.8, acoustic)
    wall("South studio wall", (-8.2, -1.29, -8.2, -8), 4.8)
    wall("South newsroom facade", (1.29, 8.2, -8.2, -8), 4.8)
    wall("West corridor wall", (-1.65, -1.43, -13.1, -8), 3.15, group="interior-detail")
    wall("East corridor wall", (1.43, 1.65, -13.1, -8), 3.15, group="interior-detail")
    wall("West apron barrier", (-8.4, -1.65, -13.18, -12.91), 2.6, plaster, "exterior")
    wall("East apron barrier", (1.65, 8.4, -13.18, -12.91), 2.6, plaster, "exterior")
    wall("West yard return", (-8.4, -8.05, -12.95, -8.16), 2.6, plaster, "exterior")
    wall("East yard return", (8.05, 8.4, -12.95, -8.16), 2.6, plaster, "exterior")
    # Stop walking into the unbuilt strips on both sides of the service passage.
    obstacles.extend(((-4.84, -10.52, 6.7, 4.6), (4.84, -10.52, 6.7, 4.6)))
    for y0, y1 in ((-8, -6.15), (-3.78, 4.62), (6.76, 7.8)):
        wall("Newsroom partition", (2.18, 2.40, y0, y1), 4.8, plaster)
    block("Studio roof", (-2.9, -.06, 4.85), (10.6, 16.2, .18), acoustic)
    block("Newsroom ceiling", (5.3, -.05, 3.62), (5.8, 16.2, .18), cream)
    block("Corridor roof", (0, -10.65, 3.16), (3.36, 5.2, .18), concrete)
    block("Door header", (0, -8.1, 3.73), (2.58, .2, 2.15), plaster)
    block("Canopy", (0, -13.36, 2.91), (4.0, 1.1, .16), iron, "exterior", .018)
    block("Street sign backing", (0, -13.31, 2.66), (2.78, .09, .62), teal, "exterior", .02)
    sign("front", (0, -13.357, 2.66), (2.64, .56), strength=.05)
    for x in (-5.1, 5.1):
        block("Rear building facade", (x, -11.6, 2.7), (6.84, .29, 5.4), roadside, "exterior")
        block("Off-white facade band", (x, -11.776, 3.07), (6.86, .09, .24), cream, "exterior")
        for off in (-2.3, -.8, .8, 2.3):
            block("Ventilation recess", (x+off, -11.76, 4.12), (1.13, .076, .77), iron, "exterior", .018)
            for slat in range(6):
                block("Weather louvre", (x+off, -11.812, 3.85+slat*.104), (1.03, .039, .044), teal, "exterior")
    block("Central facade upper bay", (0, -11.6, 4.28), (3.37, .29, 2.24), roadside, "exterior")
    block("Central facade crown", (0, -11.62, 5.39), (16.98, .48, .13), cream, "exterior", .011)
    for x in (-7.8, -2.08, 2.08, 7.8):
        block("Front concrete pilaster", (x, -13.2, 1.19), (.31, .28, 2.38), roadside, "exterior", .022)
    block("Painted service shutter", (5.04, -13.192, 1.17), (2.78, .065, 2.23), teal, "exterior", .015)
    for row in range(22):
        block("Rolled shutter rib", (5.04, -13.236, .145+row*.096), (2.69, .031, .039), iron, "exterior", .006)
    for x in (3.61, 6.47):
        block("Shutter channel", (x, -13.237, 1.18), (.085, .097, 2.24), cream, "exterior", .011)
    block("Shutter bottom rail", (5.04, -13.253, .112), (2.87, .093, .112), iron, "exterior", .009)

    for y in (-13.04, -8.08):
        for x in (-1.31, 1.31):
            block("Painted steel jamb", (x, y, 1.25), (.11, .17, 2.5), iron, bevel=.012)
        block("Steel head", (0, y, 2.55), (2.73, .19, .11), iron, bevel=.012)
        block("Threshold strip", (0, y, .013), (2.504, .26, .025), rubber, "ground", .008)
    for y, key in ((-4.97, "newsroom"), (5.69, "newsroom")):
        opening = 2.37 if y < 0 else 2.14
        block("Cross-door lintel", (2.29, y, 3.765), (.22, opening, 2.07), plaster)
        for side in (-1, 1):
            block("Newsroom steel jamb", (2.29, y + side*(opening/2-.03), 1.385),
                  (.27, .06, 2.77), iron, bevel=.008)
        sign(key, (2.164, y, 2.91), (1.1, .33), yaw=-math.pi/2)
    sign("studio", (0, -8.211, 2.83), (1.48, .44))
    sign("air", (-1.69, -8.207, 2.18), (.65, .21), strength=1)
    sign("exit", (0, -12.94, 2.72), (1.13, .34), yaw=math.pi)
    for side in (-1, 1):
        block("Corridor skirting", (side*1.411, -10.53, .065), (.048, 4.77, .13), iron)
        block("Corridor wall guard", (side*1.398, -10.53, .88), (.063, 4.77, .17), teal, bevel=.014)
    for y in (-11.72, -9.3):
        block("Strip light enclosure", (0, y, 3.02), (1.25, .21, .12), iron, bevel=.012)
        block("Frosted corridor light", (0, y, 2.95), (1.16, .135, .028), led, "gear", .008)
        light("Corridor strip", (0, y, 2.91), (0, y, 0), 105, (1.16, .15), (.81, .90, 1))
    block("Service breaker cabinet", (-1.33, -10.77, 1.74), (.20, .58, .65), cream, "gear", .025)
    block("Breaker cabinet latch", (-1.221, -10.98, 1.72), (.058, .061, .13), iron, "gear", .011)
    for y in (-10.95, -10.62):
        cable("Surface conduit", [(-1.34, y, 2.05), (-1.34, y, 2.55), (-1.34, y+.12, 2.73),
                                 (-1.34, -8.45, 2.73)], iron, .022)

    # Scenic wall: vertical baffles, aluminum seams and a six-panel LED display.
    for index in range(21):
        x = -7.8 + index*.471
        block("Timber scenic batten", (x, 7.69, 2.42), (.114, .16, 3.69), wood, "set", .015)
    for index, y in enumerate((-5.4, -3.5, -1.6, .3, 2.2, 4.1, 6)):
        block("West broadband absorber", (-7.89, y, 2.35), (.23, 1.73, 3.55), wool[index % len(wool)], "interior-detail", .045)
        block("Absorber recess trim", (-7.756, y, 2.35), (.036, 1.56, .018), iron, "set", .003)
    for y in (-2.93, -1.23, .47, 2.17, 3.87):
        block("East acoustic absorber", (2.07, y, 2.34), (.22, 1.5, 3.49), acoustic, "set", .041)
        block("East absorber timber batten", (1.937, y, 2.34), (.043, 1.31, .033), wood, "set", .01)
    block("Video-wall carrier", (-2.83, 7.37, 2.53), (8.7, .39, 2.98), iron, "set", .037)
    sign("broadcast", (-2.83, 7.165, 2.54), (8.48, 2.79), strength=.94)
    for x in (-5.66, -2.83, 0):
        block("LED panel seam", (x, 7.157, 2.54), (.012, .009, 2.79), iron, "set")
    block("LED horizontal seam", (-2.83, 7.157, 2.53), (8.47, .009, .009), iron, "set")
    block("Scenic base", (-2.83, 6.99, .17), (9.1, .42, .34), teal, "set", .027, True)
    for x in (-7.23, 1.52):
        block("Scenic side pillar", (x, 7.21, 2.41), (.24, .26, 3.83), teal, "set", .025)
        block("Vertical practical", (x, 7.067, 2.45), (.042, .027, 3.36), led, "set", .008)
    for x in (-5.55, -.05):
        light("Video wall bounce", (x, 6.95, 2.3), (x, 1.3, .7), 72, (2.8, 1.7), (.46, .73, 1))

    desk = assembled_model("news-desk", ASSETS / "news-desk" / "news-desk.glb", "Object_2")
    # The saved model contains six alternatives spaced apart, so use one straight module.
    kit_materials = desk[0].materials
    kit_materials.clear()
    for material in (teal, wood, iron):
        kit_materials.append(material)
    for face in desk[0].polygons:
        if face.normal.z > .8 and face.center.z > desk[1][2]*.8:
            face.material_index = 1
        elif face.center.z < desk[1][2]*.13:
            face.material_index = 2
    prop("Anchor desk", desk, (-2.9, 3.89, 0), (3.22, 1.04, 1.09), group="set")
    obstacles.append((-2.9, 3.89, 3.25, 1.14))
    block("Anchor desk logo panel", (-2.90, 3.354, .54), (1.66, .064, .49), iron, "set", .019)
    sign("desk", (-2.9, 3.317, .54), (1.58, .447), strength=.38)
    for x in (-3.88, -1.95):
        block("Anchor copy stack", (x, 3.80, 1.105), (.24, .30, .016), paper, "set", .004, turn=.12)
        cable("Gooseneck microphone", [(x+.24, 4.04, 1.09), (x+.24, 4.02, 1.29),
                                     (x+.24, 3.92, 1.34)], iron, .012)
        block("Microphone capsule", (x+.24, 3.9, 1.34), (.04, .09, .036), rubber, "set", .011)

    camera = kit.model("studio-camera", limit=13500)
    for index, (x, y, angle, end) in enumerate(((-3.8, .35, -.16, -5.2), (-.12, -.76, .49, -3.84))):
        prop(f"Broadcast camera {index+1}", camera, (x, y, 0), (.86, 1.07, 1.67), angle)
        obstacles.append((x, y, 1.04, 1.19))
        block("Red camera tally", (x, y-.22, 1.54), (.10, .046, .044), red, "gear", .008)
        cable("Camera multicore", [(x, y-.31, 1.26), (x-.22, y-.59, .48), (x-.29, y-.64, .045),
                                  (x-.56, y-.99, .021), (-5.66, y-1, .021), (-7.53, end, .021)], rubber)
        for t in range(2):
            cable("Cable coil", [(-7.25+(.3+t*.05)*math.cos(i*.45), end+.27*math.sin(i*.45), .023)
                                 for i in range(15)], rubber)

    # Visible pipe grid and six practical luminaires aimed at the desk and backing.
    for y in (-3.2, -.1, 2.9, 5.8):
        block("Overhead box rail", (-2.9, y, 4.36), (9.34, .10, .16), iron, "gear", .012)
        for x in (-7.51, -2.9, 1.71):
            block("Grid hanger", (x, y, 4.59), (.056, .056, .43), iron, "gear", .006)
    for y, x, target, power in ((-.1, -5.3, (-3.4, 3.8, 1.2), 440),
                                (-.1, -.4, (-2.2, 3.8, 1.3), 490),
                                (5.8, -2.88, (-2.85, 3.6, 1.55), 310),
                                (2.9, -6.7, (-5.4, 6.9, 2.6), 190),
                                (2.9, .87, (-.6, 6.9, 2.45), 220),
                                (-3.2, -3.6, (-3.15, -.9, .5), 145)):
        at = (x, y, 3.96)
        aim = (Vector(target)-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        body = block("LED Fresnel body", at, (.57, .33, .27), iron, "gear", .024)
        body.rotation_euler = aim
        hot = Vector(at) + aim.to_matrix() @ Vector((0, 0, -.149))
        lens = block("Fresnel diffuser", hot, (.47, .255, .02), led, "gear", .011)
        lens.rotation_euler = aim
        block("Fixture stirrup", (x, y, 4.19), (.35, .046, .23), iron, "gear", .01)
        light("Studio key or wash", hot + aim.to_matrix() @ Vector((0, 0, -.02)), target,
              power, (.45, .28), (1, .92, .81) if y > 5 else (.84, .93, 1))

    metal_desk = assembled_model("metal_office_desk", kit.PH / "metal_office_desk" / "metal_office_desk.gltf")
    chair = next(iter(kit.load("painted_wooden_chair_01").values()))
    rack = next(iter(kit.load("worn_metal_rack").values()))
    for x in (-3.76, -2.03):
        prop("Anchor chair", chair, (x, 4.82, 0), (.46, .51, .91), math.pi, 1800)
        obstacles.append((x, 4.82, .49, .55))

    def workstation(x, y, yaw, feed):
        prop("Editing desk", metal_desk, (x, y, 0), (1.62, .77, .75), yaw, 2400)
        forward = 1 if yaw == 0 else -1
        cy = y - forward*.81
        prop("Newsroom chair", chair, (x+.15, cy, 0), (.47, .51, .91), yaw, 1600)
        obstacles.extend(((x, y, 1.65, .8), (x+.15, cy, .50, .52)))
        for index, offset in enumerate((-.35, .35)):
            mx, my = x+offset, y+forward*.17
            block("Monitor foot", (mx, my, .774), (.28, .24, .038), iron, "gear", .01)
            block("Monitor riser", (mx, my+forward*.008, .88), (.075, .066, .20), iron, "gear", .009)
            block("Editing monitor", (mx, my, 1.08), (.59, .063, .34), iron, "gear", .014)
            sign(f"feed-{(feed+index)%3}", (mx, my-forward*.033, 1.08), (.548, .302), "interior-detail", .85, yaw)
        block("Keyboard", (x+.07, y-forward*.25, .773), (.44, .14, .032), rubber, "gear", .009)
        for row in range(4):
            for col in range(12):
                block("Keyboard key", (x-.119+col*.031, y-forward*.291+row*.027, .792),
                      (.024, .019, .009), iron, "gear")
        script_angle = .087 * (feed % 5 - 2)
        where = (x-.51, y-forward*.23)
        block("Marked-up script", (*where, .756), (.21, .27, .012), paper, "gear", turn=script_angle)
        sheet = sign(("notes", "bulletin", "call-sheet")[feed % 3], (*where, .763), (.198, .256),
                     "interior-detail", .015, script_angle)
        sheet.rotation_euler.x = -math.pi/2

    for y, yaw in ((-2.83, 0), (.95, math.pi), (3.78, 0)):
        for i, x in enumerate((3.65, 6.68)):
            workstation(x, y, yaw, i+int(y))
    workstation(-6.65, -5.58, math.pi, 0)
    for x, y, turn in ((7.27, 6.53, math.pi/2), (-7.31, -.81, -math.pi/2)):
        prop("Open equipment rack", rack, (x, y, 0), (1.04, .56, 1.88), turn, 2200)
        obstacles.append((x, y, .63, 1.14))
    for x, y, count in ((-7.3, -2.55, 2), (-7.36, -3.51, 1)):
        for level in range(count):
            z = .245 + level*.444
            block("Road case shell", (x, y, z), (.66, .74, .423), iron, "gear", .037)
            block("Road case lid edge", (x, y, z+.151), (.674, .754, .037), cream, "gear", .014)
            block("Recessed road case handle", (x+.342, y, z+.034), (.033, .174, .074), rubber, "gear", .013)
        obstacles.append((x, y, .71, .78))
    for y in (-3.8, -.5, 2.7, 5.8):
        block("Newsroom exterior-side dado", (7.955, y, .48), (.09, 3.14, .96), teal, "set", .01)
        block("Newsroom service cable raceway", (7.908, y, .937), (.081, 3.14, .067), cream, "gear", .008)
    for y in (-5.35, -1.78, 1.8, 5.38):
        for x in (3.7, 6.62):
            block("Newsroom ceiling luminaire", (x, y, 3.51), (1.35, .25, .07), led, "gear", .012)
            light("Newsroom strip", (x, y, 3.455), (x, y, .1), 160, (1.33, .23), (.85, .92, 1))
    for x in (3.64, 5.18, 6.72):
        block("Bulletin panel", (x, 7.70, 1.88), (1.32, .12, .79), iron, "set", .021)
        sign("feed-0", (x, 7.634, 1.88), (1.24, .69), strength=.67)
    block("Facade security light", (2.31, -13.29, 2.46), (.44, .14, .22), iron, "exterior", .016)
    block("Facade diffuser", (2.31, -13.37, 2.46), (.38, .038, .15), led, "exterior", .014)
    light("Doorway daylight", (.3, -14.5, 3.15), (0, -10.5, .4), 290, (3.3, 2), (.99, .89, .74))
    light("Studio entry spill", (0, -7, 3.2), (0, -5.7, .5), 94, (1.5, .38), (.77, .85, 1))

    pads = ("office_notepads_yellow_pad", "office_notepads_note_stack", "office_notepads_a4_stack", "office_notepads_sticky_stack")
    stationery = kit.load("office_notepads", pick=pads)
    stationery = [stationery[name] for name in pads]
    fit_out(block, cable, sign, prop, stationery, (iron, rubber, wood, cream, red))
    kit.USED["office_notepads"]["modifications"] = "Selected individual pads, resized, turned and baked into editing desks"
    kit.USED["cotton_jersey"]["modifications"] = "Scaled and retinted as acoustic upholstery and gaffer tape, baked"
    kit.USED["green_metal_rust"]["modifications"] = "Retinted as aged powder-coated rack equipment and baked"
    kit.USED["plywood"]["modifications"] = "Retinted and cropped to small scale for the editorial pinboard and baked"
    kit.USED["news-desk"]["modifications"] = "Selected one straight module, replaced original WPU branding and finishes, resized and baked"
    kit.USED["studio-camera"]["modifications"] = "Resized, simplified, duplicated and baked"
    for key, entry in kit.USED.items():
        folder = ASSETS / ("polyhaven" if (ASSETS / "polyhaven" / key).is_dir() else "") / key
        files = sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix in (".glb", ".gltf", ".bin", ".jpg", ".png"))
        entry["sourceSha256"] = {str(p.relative_to(folder)).replace(os.sep, "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    bpy.ops.file.pack_all()
    bpy.context.view_layer.update()
    print("ASSET DIMENSIONS", desk[1], camera[1], flush=True)
    kit.finish("studio", WALK, obstacles, SPAWN, EXIT, {"top": [.55, .68, .83], "horizon": [.79, .82, .84]}, chapter="08")


def load_baked_preview(scene):
    """Reconstruct shipped geometry with unlit WebP atlases and their linear scales."""
    import struct

    import bpy

    public = ROOT / "public"
    metadata = json.loads((public / "studio.json").read_text(encoding="utf-8"))
    binary = (public / "studio.bin").read_bytes()
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for part in metadata["parts"]:
        name = part["name"]
        count = part["vertices"]
        xyz = struct.unpack_from(f"<{count*3}f", binary, part["positionsOffset"])
        uvs = struct.unpack_from(f"<{count*2}f", binary, part["uvsOffset"])
        indices = struct.unpack_from(f"<{part['indices']}I", binary, part["indicesOffset"])
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(list(zip(xyz[::3], xyz[2::3], xyz[1::3])), [],
                         list(zip(indices[::3], indices[1::3], indices[2::3])))
        layer = mesh.uv_layers.new()
        for loop in mesh.loops:
            offset = loop.vertex_index * 2
            layer.data[loop.index].uv = uvs[offset:offset+2]
        material = bpy.data.materials.new(f"Game lightmap {name}")
        material.use_nodes = True
        tree = material.node_tree
        image = tree.nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(public / part["texture"]))
        image.extension = "EXTEND"
        emission = tree.nodes.new("ShaderNodeEmission")
        emission.inputs["Strength"].default_value = part["scale"]
        tree.links.new(image.outputs["Color"], emission.inputs["Color"])
        tree.links.new(emission.outputs[0], tree.nodes.get("Material Output").inputs["Surface"])
        mesh.materials.append(material)
        scene.collection.objects.link(bpy.data.objects.new(name, mesh))


def render(baked=False):
    """Review the packed source or shipped bake without changing either."""
    import bpy
    from mathutils import Vector
    sys.path.insert(0, str(ROOT / "tools"))
    from coaching_export import configure_cycles

    scene = bpy.context.scene
    QA.mkdir(parents=True, exist_ok=True)
    if baked:
        load_baked_preview(scene)
    configure_cycles(scene, 8 if baked else 28)
    scene.cycles.max_bounces = 6
    scene.render.resolution_x, scene.render.resolution_y = 1200, 675
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    data = bpy.data.cameras.new("Review camera")
    camera = bpy.data.objects.new("Review camera", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    for name, (at, target, lens) in VIEWS.items():
        camera.location, data.lens = at, lens
        camera.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(QA / (f"baked-{name}.jpg" if baked else f"{name}.jpg"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--graphics" in sys.argv:
        graphics()
    elif "--review-baked" in sys.argv:
        render(baked=True)
    elif "--review" in sys.argv:
        render()
    else:
        build()
