"""Dress, groom, bake and export one named character per call (run by studio_cast.py).

Builds on people_blender.py: same MakeHuman bodies, same rig, same bake, same exporter.
What is added here: a full-detail head, a shell-plus-cards haircut, layered clothes and
the packed .babylon + .bin output that src/people.js expects for its studio cast.
"""
import math
from pathlib import Path
import random
import sys
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Quaternion, Vector
from mathutils.kdtree import KDTree
import numpy as np

import people_blender as base
from people_blender import HumanService, TargetService, paint, points, smooth, surface, tree_of, triangles, write

FOLDERS = ("system", "shirts01", "shirts02", "pants02", "shoes02", "glasses01", "skins02")
plain_find = base.find
base.find = lambda pattern, *folders: plain_find(pattern, *(folders or FOLDERS))

# Each garment: asset stem, triangle limit, roughness, fold depth, colouring.
CAST = {
    "manu": dict(
        macro=dict(gender=1., age=.50, weight=.80, muscle=.34, height=.34),
        race=dict(caucasian=.52, asian=.18, african=.30),
        face={"head-round": .55, "head-fat-incr": .30, "cheek-volume-incr": .45, "nose-scale-horiz-incr": .30,
              "nose-point-width-incr": .30, "nose-hump-incr": .12, "mouth-angles-up": .50, "eyebrows-angle-up": .60,
              "eyebrows-trans-up": .65, "mouth-corner-puller": .14,
              "mouth-lowerlip-volume-incr": .30, "mouth-upperlip-volume-incr": .15, "chin-width-incr": .15,
              "eye-scale-incr": .22, "eye-bag-incr": .18, "stomach-pregnant-incr": .22,
              "upperarm-shoulder-muscle-decr": .55, "upperarm-muscle-decr": .40, "measure-shoulder-dist-decr": .30},
        skins=(("young_lightskinned_male_diffuse3", .50), ("young_darkskinned_male_diffuse", .50)),
        skin_gain=(1.10, 1.06, 1.04), warmth=.80, stubble=.38, scalp=.80, head_triangles=5400, limb_triangles=2500,
        hair=("short02", 1200, (.185, .150, .125)), brows=("eyebrow012", (.10, .082, .068)),
        cards=dict(count=690, width=(.007, .013), length=(.026, .058), lift=.010, seed=11),
        wear=(("elvs_male_shirt_untucked_bd1", 4700, .88, 1., "plaid"),
              ("toigo_basic_tucked_t-shirt", 1500, .90, .5, (.21, .21, .22)),
              ("elvs_jeans_straight_leg", 3900, .86, .7, "worn-denim"),
              ("punkduck_running_shoes_01", 1700, .70, 0, "dusty"),
              ("spamrakuen_tbm_glasses_frames_01", 560, .30, 0, (.045, .035, .032))),
        clips=dict(walk="Walk_Loop"), gait=(.78, 32, 1.)),
}


# Colour ------------------------------------------------------------------------------------

def cloth(pixels, colouring):
    rgb = pixels[..., :3]
    light = rgb @ np.array([.3, .59, .11], dtype=np.float32)
    rows, columns = np.mgrid[0:light.shape[0], 0:light.shape[1]] / light.shape[0]
    result = pixels.copy()
    if colouring == "plaid":
        band = lambda axis, step, at, width: (np.abs(np.mod(axis * step, 1) - at) < width / 2).astype(np.float32)
        green, cream, rust = (np.array(c, dtype=np.float32) for c in ((.45, .49, .45), (.76, .73, .65), (.62, .45, .36)))
        dark = np.array((.25, .31, .33), dtype=np.float32)
        weave = np.broadcast_to(green, rgb.shape).copy()
        # Yarns cross half and half, as woven cloth does.
        for axis in (columns, rows):
            weave += (dark - weave) * (.50 * band(axis, 23, .30, .34))[..., None]
            weave += (cream - weave) * (.42 * band(axis, 23, .72, .07))[..., None]
            weave += (rust - weave) * (.50 * band(axis, 23, .92, .045))[..., None]
        thread = .95 + .05 * np.sign(np.sin(columns * 2600) * np.sin(rows * 2600))
        result[..., :3] = weave * thread[..., None]
    elif colouring == "worn-denim":
        shade = light / max(float(np.median(light)), .02)
        blue = np.array((.262, .292, .335), dtype=np.float32) * np.clip(.55 + .45 * shade, .4, 1.7)[..., None]
        result[..., :3] = blue
    elif colouring == "dusty":
        # Mute the sports colours and lay street dust over them.
        grey = light[..., None]
        result[..., :3] = (grey + (rgb - grey) * .30) * np.array((.80, .78, .73)) + np.array((.045, .042, .036))
    else:
        return base.cloth_pixels(pixels, colouring)
    result[..., 3] = 1
    return result


def even_face(pixels):
    """Lift the painted hair and shine out of the face photo, so the forehead matches the cheeks."""
    size = pixels.shape[0]
    rows, columns = slice(int(.14 * size), int(.87 * size)), slice(int(.637 * size), size)
    face = pixels[rows, columns, :3]
    light = face @ np.array([.3, .59, .11], dtype=np.float32)
    reach = size // 40
    low = light
    for axis in (0, 1, 0, 1):
        padded = np.pad(low, [(reach + 1, reach) if a == axis else (0, 0) for a in (0, 1)], mode="edge")
        total = np.cumsum(padded, axis=axis, dtype=np.float64)
        ahead, behind = [slice(None)] * 2, [slice(None)] * 2
        ahead[axis], behind[axis] = slice(2 * reach + 1, None), slice(None, -2 * reach - 1)
        low = (total[tuple(ahead)] - total[tuple(behind)]) / (2 * reach + 1)
    middle = low[int(.40 * low.shape[0]):int(.60 * low.shape[0]), int(.55 * low.shape[1]):int(.85 * low.shape[1])]
    gain = np.clip(np.median(middle) / np.maximum(low, .02), .5, 2.5) ** .75
    pixels[rows, columns, :3] = np.clip(face * gain[..., None], 0, 1)
    return pixels


def streaky(pixels):
    """Deepen the strand lines of the hair photo; flat hair reads as a plastic cap."""
    light = pixels[..., :3].mean(-1)
    solid = pixels[..., 3] > .4
    shade = light / max(float(light[solid].mean()), 1e-4)
    pixels[..., :3] *= np.clip(shade, .2, 2.6)[..., None] ** 1.5 * .66
    return pixels


def dark_eyes(pixels):
    """The library's brown iris is close to red; most people here have dark brown eyes."""
    rgb = pixels[..., :3]
    grey = rgb @ np.array([.3, .59, .11], dtype=np.float32)
    iris = np.clip((rgb[..., 0] - rgb[..., 2]) / np.maximum(rgb[..., 0], .02) * 2.4 - .55, 0, 1)[..., None]
    brown = np.clip(grey, 0, 1)[..., None] * np.array((1.25, .86, .58), dtype=np.float32) * .85
    pixels[..., :3] = rgb * (1 - iris) * np.array((.93, .91, .89)) + brown * iris
    return pixels


def pores(material):
    """Fine relief and uneven tone, the two things that separate skin from plastic."""
    tree, _, passes, _ = base.PASSES[material.name]
    nodes, link = tree.nodes, tree.links.new
    for node in nodes:
        if node.type == "NORMAL_MAP":  # The scan is of an older, scarred face; keep only a hint of it.
            node.inputs["Strength"].default_value = .10
    where = nodes.new("ShaderNodeTexCoord").outputs["Object"]

    def texture(kind, scale, detail=None):
        node = nodes.new(kind)
        node.inputs["Scale"].default_value = scale
        if detail is not None:
            node.inputs["Detail"].default_value = detail
        link(where, node.inputs["Vector"])
        return node.outputs[0]

    def maths(operation, a, b, c=0.):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, (a, b, c)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                link(value, socket)
        return node.outputs[0]

    bump = next(n for n in nodes if n.type == "BUMP")
    pits = maths("MINIMUM", maths("MULTIPLY", texture("ShaderNodeTexVoronoi", 520), 2.2), 1)
    link(maths("ADD", maths("MULTIPLY", pits, .55), maths("MULTIPLY", texture("ShaderNodeTexNoise", 260, 3), .75)), bump.inputs["Height"])
    bump.inputs["Strength"].default_value = .42
    bump.inputs["Distance"].default_value = .0011
    emit = passes["colour"].node
    source = emit.inputs[0].links[0].from_socket
    blotch = maths("MULTIPLY_ADD", texture("ShaderNodeTexNoise", 38, 4), .34, .83)
    speck = maths("MULTIPLY_ADD", maths("GREATER_THAN", texture("ShaderNodeTexNoise", 240, 1), .735), -.16, 1)
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    link(source, scale.inputs[0])
    link(maths("MULTIPLY", maths("MULTIPLY", blotch, speck), maths("MULTIPLY_ADD", pits, .10, .93)), scale.inputs["Scale"])
    link(scale.outputs[0], emit.inputs[0])


TILES = 4


def strand_sheet(colour, seed, size=1024, tiles=TILES):
    """Clumps of tapering hairs, roots at the bottom row."""
    rng = np.random.default_rng(seed)
    alpha = np.zeros((size, size), dtype=np.float32)
    tone = np.zeros((size, size), dtype=np.float32)
    rows = np.arange(size)
    v = rows / size
    width = size // tiles
    for tile in range(tiles):
        clump = rng.uniform(-.12, .12)
        for _ in range(44):
            start = rng.uniform(.10, .90)
            reach = rng.uniform(.62, .99)
            # Hairs lean together toward the clump tip, with a few strays.
            pull = rng.uniform(.25, .75) if rng.random() < .85 else -.1
            x = start + (.5 + clump - start) * pull * v ** 1.6 + .02 * np.sin(v * rng.uniform(3, 8) + rng.uniform(0, 6))
            centre = (tile + np.clip(x, .04, .96)) * width
            thick = rng.uniform(1.5, 3.2) * np.clip((reach - v) / reach, 0, 1) ** .45
            shade = rng.uniform(.4, 1.25)
            for step in range(-4, 5):
                column = np.floor(centre).astype(int) + step
                cover = np.clip(thick + .5 - np.abs(column + .5 - centre), 0, 1) * (v < reach)
                keep = (column >= tile * width) & (column < (tile + 1) * width)
                r, c, a = rows[keep], column[keep], cover[keep]
                wins = a > alpha[r, c]
                alpha[r[wins], c[wins]] = a[wins]
                tone[r[wins], c[wins]] = shade
    pixels = np.zeros((size, size, 4), dtype=np.float32)
    # Colour spreads past the hairs, so mipmaps never pull in black.
    tone = np.where(tone > 0, tone, .8) * (.74 + .34 * v[:, None])
    pixels[..., :3] = np.array(colour, dtype=np.float32) * tone[..., None]
    pixels[..., 3] = alpha
    return pixels


# Body --------------------------------------------------------------------------------------

def bare_body(body, rig, material, head_limit, limb_limit):
    """Drop the skin that clothes hide, then spend the triangles on face, hands and ankles."""
    import bmesh
    neck = base.bone_head(rig, "neck_01")
    base.activate(body)
    bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    # The garments' own masks cut the neck just above the T-shirt and leave a see-through gap.
    keep = [i for i, p in enumerate(points(body)) if p.z > neck.z - .12 and abs(p.x) < .11]
    for group in body.vertex_groups:
        if group.name.startswith("Delete."):
            group.remove(keep)
    base.prepare(body, material, 0)
    floor = min(p.z for p in points(body))
    arms = [(base.bone_head(rig, f"lowerarm_{s}"), base.bone_head(rig, f"hand_{s}")) for s in "lr"]

    def region(p):
        if p.z > neck.z - .15 and abs(p.x) < .125:
            return "head"
        for elbow, wrist in arms:
            along = (p - elbow).dot(wrist - elbow) / (wrist - elbow).length_squared
            if p.x * wrist.x > 0 and along > .74 and (p - wrist).length < .30:
                return "limbs"
        return "limbs" if p.z < floor + .15 else None

    grid = bmesh.new()
    grid.from_mesh(body.data)
    world = body.matrix_world
    bmesh.ops.delete(grid, geom=[f for f in grid.faces if not region(world @ f.calc_center_median())], context="FACES")
    grid.to_mesh(body.data)
    grid.free()
    for part, limit in (("limbs", limb_limit), ("head", head_limit)):
        group = body.vertex_groups.new(name="chosen")
        chosen = {i for i, p in enumerate(points(body)) if region(p) == part}
        group.add(list(chosen), 1, "REPLACE")
        count = sum(len(p.vertices) - 2 for p in body.data.polygons if all(i in chosen for i in p.vertices))
        if count > limit:
            total = triangles(body)
            reducer = body.modifiers.new("reduce", "DECIMATE")
            reducer.vertex_group = "chosen"
            reducer.ratio = (total - count + limit) / total
            reducer.use_symmetry = True
            base.activate(body)
            bpy.ops.object.modifier_move_to_index(modifier="reduce", index=0)
            bpy.ops.object.modifier_apply(modifier="reduce")
            print(f"  {part}: {count} -> {triangles(body) - total + count}", flush=True)
        body.vertex_groups.remove(body.vertex_groups["chosen"])


def layer(obj, skin, least=None, most=None, where=lambda p: 1.):
    """Hold a garment between two distances from the skin, so layers never cross."""
    inverse = obj.matrix_world.inverted()
    for vertex, p in zip(obj.data.vertices, points(obj)):
        share = where(p)
        near, normal, _, _ = skin.find_nearest(p)
        if share <= 0 or near is None:
            continue
        gap = (p - near).dot(normal)
        wanted = max(gap, least) if least is not None else gap
        wanted = min(wanted, most) if most is not None else wanted
        if wanted != gap:
            vertex.co = inverse @ p.lerp(near + normal * wanted, share)


def fuller(pixels, gain):
    pixels[..., 3] = np.clip(pixels[..., 3] * gain, 0, 1)
    return pixels


def near_cloud(spots):
    spots = list(spots)
    cloud = KDTree(len(spots))
    for index, spot in enumerate(spots):
        cloud.insert(spot, index)
    cloud.balance()
    return cloud


def shell_cover(shell, pixels):
    """Opacity of the hair texture at each vertex; the shell's outer rim is clear."""
    height, width = pixels.shape[:2]
    cover = np.zeros(len(shell.data.vertices))
    for loop, uv in zip(shell.data.loops, shell.data.uv_layers[0].data):
        cover[loop.vertex_index] = pixels[int(uv.uv.y % 1 * (height - 1)), int(uv.uv.x % 1 * (width - 1)), 3]
    return cover


def blush(body, lip, head):
    """Blood under the skin: nose, ears, lips, cheeks and knuckles run redder than the rest."""
    values = []
    for p in points(body):
        nose = math.exp(-((p.x / .017) ** 2 + ((p.z - lip.z - .020) / .020) ** 2)) * (p.y < lip.y + .012)
        mouth = math.exp(-((p.x / .024) ** 2 + ((p.z - lip.z + .016) / .009) ** 2)) * (p.y < lip.y + .022)
        cheek = math.exp(-(((abs(p.x) - .040) / .018) ** 2 + ((p.z - lip.z - .030) / .022) ** 2)) * (p.y < lip.y + .06)
        ear = float(abs(p.x) > .068 and lip.z - .01 < p.z < lip.z + .09 and p.y > lip.y + .06)
        values.append(min(1, .95 * nose + .8 * mouth + .55 * cheek + .75 * ear + (.35 if p.z < head.z - .45 else 0)))
    return values


# Hair --------------------------------------------------------------------------------------

def card_sheet(colour, spec, spot):
    """One flat square that carries the strand texture through the shared bake."""
    size = .85
    corners = [spot + Vector((x * size, 0, z * size)) for x, z in ((0, 0), (1, 0), (1, 1), (0, 1))]
    mesh = bpy.data.meshes.new("cards")
    mesh.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)])
    obj = bpy.data.objects.new("cards", mesh)
    bpy.context.scene.collection.objects.link(obj)
    layer = mesh.uv_layers.new(name="src")
    for loop, uv in zip(mesh.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        layer.data[loop.index].uv = uv
    base.finish(obj, surface("cards", write("cards", strand_sheet(colour, spec["seed"])), .74, cut=True))
    return obj


def comb(point, normal, crown, front):
    """Which way hair lies here: out from the crown, swept forward and to one side on top."""
    away = point - crown
    away.z = min(away.z, 0) - .02
    top = max(0., normal.z)
    flow = away.normalized() + Vector((.55, -.75, .10)) * top
    if point.y < front + .06:
        flow += Vector((.5, -.2, .25)) * top
    flow -= normal * flow.dot(normal)
    return flow.normalized() if flow.length > 1e-5 else Vector((0, -1, 0))


def grow_cards(shell, cover, spec, corners, lip):
    """Clumps rooted in the hair shell, so the outline breaks into strands instead of a helmet."""
    rng = random.Random(spec["seed"])
    tree = tree_of(shell)
    where = points(shell)
    top, back = max(p.z for p in where), max(p.y for p in where)
    front = min(p.y for p in where)
    crown = Vector((.012, back - .055, top - .012))
    centre = Vector((0, (front + back) / 2, top - .10))
    faces = []
    for polygon in shell.data.polygons:
        spots = [where[i] for i in polygon.vertices]
        normal = (spots[1] - spots[0]).cross(spots[2] - spots[0])
        area = normal.length
        if area < 1e-9 or min(cover[i] for i in polygon.vertices) < .5:
            continue
        normal.normalize()
        middle = sum(spots, Vector()) / len(spots)
        if normal.dot(middle - centre) < 0:
            normal.negate()
        # Longer, denser hair on top; short sides.
        faces.append((spots, normal, area * (1.5 if normal.z > .35 else .8) * (2.8 if middle.y < front + .06 else 1)))
    clear = [min(cover[i] for i in polygon.vertices) < .5 for polygon in shell.data.polygons]
    vertices, normals, uvs, polygons, dropped = [], [], [], [], 0
    for spots, normal, _ in rng.choices(faces, [f[2] for f in faces], k=spec["count"]):
        a, b = sorted((rng.random(), rng.random()))
        root = spots[0] * a + spots[1] * (b - a) + spots[2] * (1 - b)
        up = max(0., min(1., (normal.z + .15) / .9))
        low, high = spec["length"]
        length = (low + (high - low) * up) * rng.uniform(.75, 1.2)
        half = rng.uniform(*spec["width"]) / 2
        flow = Quaternion(normal, rng.gauss(0, .42)) @ comb(root, normal, crown, front)
        lift = spec["lift"] * (.25 + up) * rng.uniform(.4, 1.5)
        curl = rng.uniform(-.9, .9) * up
        tilt = Vector([rng.gauss(0, .16) for _ in range(3)])
        tile, flip = rng.randrange(TILES), rng.random() < .5
        spine, facing, point, heading = [], [], root - normal * .003, flow
        steps = 3
        for step in range(steps + 1):
            t = step / steps
            near, skin, at, _ = tree.find_nearest(point)
            if near is None or (step > 1 and clear[at] and root.y > front + .05 and rng.random() < .7):
                break
            if skin.dot(near - centre) < 0:
                skin = -skin
            rise = .0008 * (step > 0) - .001 * (step == 0) + lift * math.sin(min(1, t * 1.25) * math.pi * .62)
            spine.append(near + skin * rise)
            facing.append(skin)
            heading = Quaternion(skin, curl / steps) @ heading
            heading = (heading - skin * heading.dot(skin) + Vector((0, 0, -.10))).normalized()
            point = near + heading * (length / steps)
        if len(spine) <= steps:
            dropped += 1
            continue
        # Nothing may hang over the eyes.
        if any(p.z < lip.z + .076 and p.y < lip.y + .055 for p in spine):
            dropped += 1
            continue
        first = len(vertices)
        for step, (spot, skin) in enumerate(zip(spine, facing)):
            t = step / steps
            ahead = spine[min(step + 1, steps)] - spine[max(step - 1, 0)]
            side = ahead.cross(skin).normalized() * half * (1 - .35 * t)
            for edge in (0, 1):
                vertices.append(spot + side * (1 if edge else -1))
                normals.append(((spot - centre).normalized() * .4 + skin * .5 + tilt).normalized())
                u = (tile + (.03 + .94 * (edge ^ flip))) / TILES
                low_edge = corners[0].lerp(corners[1], u)
                high_edge = corners[3].lerp(corners[2], u)
                uvs.append(low_edge.lerp(high_edge, .01 + .97 * t))
        for step in range(steps):
            i = first + step * 2
            quad = (i, i + 1, i + 3, i + 2)
            way = (vertices[quad[1]] - vertices[quad[0]]).cross(vertices[quad[2]] - vertices[quad[0]])
            polygons.append(quad if way.dot(normals[i]) > 0 else quad[::-1])
    print(f"  hair cards: {len(vertices) // 8} kept, {dropped} dropped", flush=True)
    return vertices, normals, uvs, polygons


def add_cards(mesh, cards):
    """Join the finished cards to the baked body; they borrow the sheet's texels."""
    vertices, normals, uvs, polygons = cards
    data = bpy.data.meshes.new("hair cards")
    data.from_pydata([tuple(v) for v in vertices], [], polygons)
    layer = data.uv_layers.new(name="atlas")
    for loop in data.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    for polygon in data.polygons:
        polygon.use_smooth = True
        polygon.material_index = 0
    data.materials.append(mesh.data.materials[1])
    data.normals_split_custom_set_from_vertices([tuple(n) for n in normals])
    obj = bpy.data.objects.new("hair cards", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.vertex_groups.new(name="head").add(range(len(vertices)), 1, "REPLACE")
    return obj


# Motion ------------------------------------------------------------------------------------

def habit(name, puppet, now, t):
    """Manu: a sheepish scratch at the back of his head, then the arm drops again."""
    up, side = Vector((0, 0, 1)), Vector((1, 0, 0))
    raised = float(smooth(.04, .20, t) * (1 - smooth(.74, .92, t)))
    if raised <= 0:
        return
    itch = math.sin(math.tau * 14 * t) * float(smooth(.20, .26, t) * (1 - smooth(.66, .74, t)))
    puppet.turn(now, "spine_03", Quaternion((0, 1, 0), math.radians(-2.5 * raised)))
    puppet.turn(now, "neck_01", Quaternion(side, math.radians(7 * raised)))
    puppet.turn(now, "head", Quaternion((0, 1, 0), math.radians(5 * raised)))
    puppet.turn(now, "head", Quaternion(up, math.radians(-9 * raised)))
    rest = {n: m.copy() for n, m in now.items()}
    head = now["head"].translation
    goal = head + Vector((-.105, .115, .060 + .010 * itch))
    puppet.turn(now, "clavicle_r", Quaternion((0, 1, 0), math.radians(14 * raised)))
    hanging = rest["hand_r"].translation
    # Up past the front of the shoulder with the elbow low, then over and behind the head.
    between = math.sin(math.pi * raised)
    arc = Vector((-.10, -.24, -.02)) * between
    scratch = puppet.hand("r", Vector((.80, .12, .45)), Vector((.35, -.90, -.1)))
    turned = rest["hand_r"].to_quaternion().slerp(scratch.to_quaternion(), raised).to_matrix()
    pole = Vector((-.3, 1, 0)).lerp(Vector((-1, -.15, .25)), raised) + Vector((-.2, .3, -1.6)) * between
    puppet.reach(now, "upperarm_r", "lowerarm_r", "hand_r", hanging.lerp(goal, raised) + arc, pole, turned)


# Build -------------------------------------------------------------------------------------

def build(name):
    spec = CAST[name]
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    base.PASSES.clear()
    bpy.context.scene.render.fps = base.FPS
    rest, motion = base.read_source(spec["clips"])

    detail = TargetService.get_default_macro_info_dict()
    detail.update(spec["macro"], race=spec["race"])
    body = HumanService.create_human(macro_detail_dict=detail)
    for target, weight in spec["face"].items():
        found = [p for p in (base.SOURCE / "mpfb/src/mpfb/data/targets").rglob("*.target.gz")
                 if p.name[:-10] in (target, "l-" + target, "r-" + target)]
        if not found:
            raise FileNotFoundError(target)
        for path in found:
            TargetService.load_target(body, str(path), weight=weight)
    lip, shape = base.philtrum(body)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    head = base.bone_head(rig, "head")
    stem, hair_limit, colour = spec["hair"]
    brows, brow_colour = spec["brows"]
    plan = [(item, "Clothes") for item, *_ in spec["wear"]] + [
        (stem, "Hair"), ("low-poly", "Eyes"), (brows, "Eyebrows"), ("eyelashes01", "Eyelashes")]
    parts = {item: base.wear(body, item, kind) for item, kind in plan}

    skin = surface("skin", write("skin", even_face(base.skin_pixels(spec))), .60, base.find("Aksel_Skin_NRM.png"),
                   skin=True, skin_detail=True)
    pores(skin)
    bare_body(body, rig, skin, spec["head_triangles"], spec["limb_triangles"])
    for item, count, roughness, folds, colouring in spec["wear"]:
        path = base.find(f"{item}.mhclo")
        pixels = cloth(base.read(base.diffuse_of(path)), colouring)
        base.prepare(parts[item], surface(item, write(item, pixels), roughness, base.material_maps(path), folds=folds), count)
        if "shirt" in item:
            for _ in range(2):  # Still full after one pass.
                base.tighten(parts[item], shape)
    hair_file = base.find(f"{stem}.mhclo")
    hair_map = base.hair_pixels(base.read(base.diffuse_of(hair_file)), colour)
    base.prepare(parts[stem], surface("hair", write("hair", streaky(hair_map)), .80, base.material_maps(hair_file), cut=True), hair_limit)
    for part, tint, limit in ((brows, brow_colour, 0), ("eyelashes01", (.03, .026, .024), 0)):
        base.prepare(parts[part], surface(part, write(part, fuller(base.hair_pixels(
            base.read(base.diffuse_of(base.find(f"{part}.mhclo"))), tint), 1.35)), .6, cut=True), limit)
    base.PASSES["brows"] = base.PASSES[brows]
    parts[brows].data.materials[0].name = "brows"
    base.PASSES["lashes"] = base.PASSES["eyelashes01"]
    parts["eyelashes01"].data.materials[0].name = "lashes"
    base.prepare(parts["low-poly"], surface("eyes", write("eyes", dark_eyes(base.read(base.find("brown_eye.png")))), .10), 0)
    bpy.context.view_layer.update()

    # Shaved jaw and scalp shadow, then blood under the skin.
    skin_points = points(body)
    cover = shell_cover(parts[stem], hair_map)
    cloud, browline = near_cloud(p for p, c in zip(points(parts[stem]), cover) if c > .5), near_cloud(points(parts[brows]))
    marks = []
    for p in skin_points:
        scalp = 1 - smooth(.002, .010, cloud.find(p)[2]) if p.z > lip.z + .05 else 0
        jaw = smooth(lip.z + .012 + max(0, p.y - lip.y) * .35, lip.z - .012 + max(0, p.y - lip.y) * .35, p.z)
        jaw *= smooth(lip.z - .105, lip.z - .075, p.z) * smooth(lip.y + .135, lip.y + .10, p.y)
        jaw *= smooth(.9, 1.35, math.hypot(p.x / .027, (p.z - lip.z + .020) / .011))
        brow = 1 - smooth(.001, .006, browline.find(p)[2])
        marks.append(max(scalp * spec["scalp"], jaw * spec["stubble"], brow * .30))
    paint(body, 0, marks)
    paint(body, 2, blush(body, lip, head))
    paint(parts[stem], 1, base.hairline(parts[stem], .016))
    inward = body.matrix_world.inverted().to_3x3()
    turn = body.matrix_world.to_3x3()
    for vertex, normal, p in zip(body.data.vertices, [v.normal.copy() for v in body.data.vertices], skin_points):
        if p.z > lip.z + .06:
            vertex.co -= inward @ (turn @ normal).normalized() * .008 * (1 - smooth(.004, .017, cloud.find(p)[2]))

    bends = [base.bone_head(rig, f"{b}_{s}") for b in ("lowerarm", "calf", "upperarm", "thigh") for s in "lr"]
    for item, _, _, folds, _ in spec["wear"]:
        if folds:
            paint(parts[item], 2, [max(1 - smooth(.04, .15, (p - b).length) for b in bends) for p in points(parts[item])])
    shirt, tee, jeans = (parts[k] for k in ("elvs_male_shirt_untucked_bd1", "toigo_basic_tucked_t-shirt", "elvs_jeans_straight_leg"))
    hem = min(p.z for p in points(shirt))
    under(tee, base.bone_head(rig, "neck_01"))
    layer(tee, shape, least=.0015, most=.003)
    layer(shirt, shape, least=.010)
    unbutton(shirt, base.bone_head(rig, "neck_01"))
    line(shirt, base.bone_head(rig, "neck_01"), [base.bone_head(rig, f"hand_{s}") for s in "lr"])
    base.trim(jeans, hem + .13)
    layer(jeans, shape, least=.004)
    layer(jeans, shape, most=.005, where=lambda p: float(smooth(hem - .01, hem + .03, p.z)))
    frames = parts["spamrakuen_tbm_glasses_frames_01"]
    middle = sum(points(frames), Vector()) / len(frames.data.vertices)
    unplace = frames.matrix_world.inverted()
    for vertex, p in zip(frames.data.vertices, points(frames)):
        vertex.co = unplace @ (middle + Vector(((p.x - middle.x) * .935, p.y - middle.y, (p.z - middle.z) * .91 - .0005)))
    hips = base.bone_head(rig, "thigh_l").z
    base.ARM_ROOM = max(abs(p.x) for item in (shirt, jeans) for p in points(item)
                        if abs(p.z - hips) < .07 and abs(p.x) < .32) + .03

    sheet = card_sheet(colour, spec["cards"], Vector((1.5, 0, 1.0)))
    everything = [body, *parts.values(), sheet]
    floor = min(p.z for obj in everything for p in points(obj))
    for obj in everything:
        print(f"  {obj.name}: {triangles(obj)}", flush=True)
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = world
        base.activate(obj)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    base.activate(rig)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    shell = parts[stem].copy()
    shell.data = parts[stem].data.copy()
    base.activate(*everything)
    bpy.ops.object.join()
    mesh = bpy.context.view_layer.objects.active
    mesh.name = name
    base.bake(name, mesh, head.z - .03, ao_samples=SAMPLES)

    corners = lift_sheet(mesh)
    cards = add_cards(mesh, grow_cards(shell, cover, spec["cards"], corners, lip))
    base.activate(mesh)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="MATERIAL")
    bpy.ops.object.mode_set(mode="OBJECT")
    pieces = {o.data.materials[o.data.polygons[0].material_index].name.split(".")[0]: o for o in bpy.context.selected_objects}
    for obj in pieces.values():
        obj.data.name = obj.name
    base.activate(pieces["strands"], cards)
    bpy.ops.object.join()
    for obj in (*pieces.values(), rig):
        obj.location.z -= floor
    bpy.context.view_layer.update()
    base.habit = habit
    _, poses, speed, _ = base.animate(name, rig, rest, motion, spec["clips"], spec["gait"])
    solid, strands = pieces["solid"], pieces["strands"]
    print(f"{name}: solid {triangles(solid)}, strands {triangles(strands)}, "
          f"{max(p.z for p in points(strands)):.3f} m tall, walks {speed:.3f} m/s", flush=True)
    base.export_person(name, rig, dict(solid=solid, strands=strands), poses, speed)


def line(shirt, neck, wrists):
    """Give the collar, open front and cuffs an inside; the engine does not draw the back of a face."""
    import bmesh
    grid = bmesh.new()
    grid.from_mesh(shirt.data)
    world = shirt.matrix_world
    seen = lambda p: p.z > neck.z - .055 and abs(p.x) < .13 or (
        p.z > neck.z - .15 and abs(p.x) < .085 and p.y < neck.y - .02) or any((p - w).length < .10 for w in wrists)
    faces = [f for f in grid.faces if seen(world @ f.calc_center_median())]
    copied = bmesh.ops.duplicate(grid, geom=faces)["geom"]
    inside = [g for g in copied if isinstance(g, bmesh.types.BMFace)]
    grid.normal_update()
    for vertex in {v for f in inside for v in f.verts}:
        vertex.co -= vertex.normal * .0012
    bmesh.ops.reverse_faces(grid, faces=inside)
    print(f"  shirt lining: {sum(len(f.verts) - 2 for f in inside)}", flush=True)
    grid.to_mesh(shirt.data)
    grid.free()


def unbutton(shirt, neck):
    """Leave the top buttons open: cut a V below the collar, so the T-shirt shows."""
    import bmesh
    grid = bmesh.new()
    grid.from_mesh(shirt.data)
    inverse, turn = shirt.matrix_world.inverted(), shirt.matrix_world.to_3x3().transposed()
    world = shirt.matrix_world
    tip, spread = Vector((0, 0, neck.z - .135)), .50
    # Cuts keep this mark, so the collar leaves stay whole.
    tag = grid.faces.layers.int.new("panel")
    uv = grid.loops.layers.uv["src"]
    panel = max(base.bmesh_linked_uv_islands(grid, uv), key=len)
    for face in panel:
        face[tag] = 1
    inside = lambda f, p: f[tag] and p.y < neck.y - .02 and p.z > tip.z and abs(p.x) < (p.z - tip.z) * spread
    loose, seen = [], set()
    for start in grid.faces:
        if start in seen:
            continue
        piece, stack = [], [start]
        seen.add(start)
        while stack:
            face = stack.pop()
            piece.append(face)
            for other in {o for v in face.verts for o in v.link_faces} - seen:
                seen.add(other)
                stack.append(other)
        spots = [world @ v.co for f in piece for v in f.verts]
        size = max(max(p[i] for p in spots) - min(p[i] for p in spots) for i in range(3))
        if size < .022 and min(p.z for p in spots) > tip.z - .004:  # A button above the opening.
            loose += piece
    bmesh.ops.delete(grid, geom=loose, context="FACES")
    for side in (-1, 1):
        near = [f for f in grid.faces if f[tag] and (p := world @ f.calc_center_median()).y < neck.y - .02
                and p.z > tip.z - .03 and abs(p.x) < .10]
        geom = list({g for f in near for g in (*f.verts, *f.edges)}) + near
        bmesh.ops.bisect_plane(grid, geom=geom, plane_co=inverse @ tip, plane_no=turn @ Vector((side, 0, -spread)))
    bmesh.ops.delete(grid, geom=[f for f in grid.faces if inside(f, world @ f.calc_center_median())], context="FACES")
    grid.faces.layers.int.remove(tag)
    grid.to_mesh(shirt.data)
    grid.free()


def under(tee, neck):
    """Keep only the part of the T-shirt that shows in the open collar."""
    import bmesh
    grid = bmesh.new()
    grid.from_mesh(tee.data)
    world = tee.matrix_world
    hidden = [f for f in grid.faces if max((world @ v.co).z for v in f.verts) < neck.z - .18
              or max(abs((world @ v.co).x) for v in f.verts) > .085]
    bmesh.ops.delete(grid, geom=hidden, context="FACES")
    grid.to_mesh(tee.data)
    grid.free()


def lift_sheet(mesh):
    """Find where the packer put the strand sheet, then remove its square from the model."""
    import bmesh
    layer = mesh.data.uv_layers["atlas"].data
    square = next(p for p in mesh.data.polygons if all(mesh.data.vertices[i].co.x > 1.4 for i in p.vertices))
    spots = {}
    for loop in square.loop_indices:
        p = mesh.data.vertices[mesh.data.loops[loop].vertex_index].co
        spots[(p.x > 1.6, p.z > 1.1)] = layer[loop].uv.copy()
    corners = [spots[k] for k in ((False, False), (True, False), (True, True), (False, True))]
    print(f"  strand sheet spans {(corners[1] - corners[0]).length * base.SIZE:.0f} px", flush=True)
    grid = bmesh.new()
    grid.from_mesh(mesh.data)
    bmesh.ops.delete(grid, geom=[v for v in grid.verts if v.co.x > 1.4], context="VERTS")
    grid.to_mesh(mesh.data)
    grid.free()
    return corners


SAMPLES = 24
if __name__ == "__main__":
    names = base.names
    if "--draft" in names:
        names.remove("--draft")
        base.SIZE, SAMPLES = 1024, 8
    try:
        for name in names:
            build(name)
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
