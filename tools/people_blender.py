"""Dress, bake, retarget and export one fictional adult per call (run by people.py).

Bodies and garments are ready-made MakeHuman community models, the actions are Quaternius
clips. Everything lands on one 2K atlas: colour, tangent normal and occlusion/roughness/skin.
Blender axes: the character faces -Y, right hand on -X.
"""
import gzip
import json
import math
from pathlib import Path
import sys
import traceback

import bpy
from bpy_extras.bmesh_utils import bmesh_linked_uv_islands
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np

SOURCE, OUT, LABELS, *names = sys.argv[sys.argv.index("--") + 1:]
SOURCE, OUT, LABELS = Path(SOURCE), Path(OUT), Path(LABELS)
SIZE = 2048
sys.path.insert(0, str(SOURCE / "mpfb" / "src"))
import mpfb
bpy.context.preferences.addons.new().module = "mpfb"
extension_path_user = bpy.utils.extension_path_user
try:
    bpy.utils.extension_path_user = (
        lambda package, *args, **kwargs: str(SOURCE / "mpfb-cache")
        if package == "mpfb" else extension_path_user(package, *args, **kwargs))
    mpfb.register()
finally:
    bpy.utils.extension_path_user = extension_path_user
from mpfb.services.humanservice import HumanService
from mpfb.services.targetservice import TargetService

# Each garment: asset stem, triangle limit, roughness, fold depth, colouring.
CAST = {
    "guard": dict(
        macro=dict(gender=1., age=.64, weight=.58, muscle=.55, height=.52),
        race=dict(caucasian=.5, asian=.2, african=.3),
        face={"nose-scale-horiz-incr": .35, "nose-hump-incr": .35, "head-square": .35,
              "cheek-volume-decr": .3, "chin-width-incr": .3, "eye-bag-incr": .5},
        skins=(("middleage_lightskinned_male_diffuse2", .42), ("skin_male_african_middleage", .58)),
        skin_gain=(.97, .97, .97), stubble=.45, scalp=.75,
        hair=("short04", 1500, (.050, .043, .040)), brows="eyebrow006", moustache=((.035, .03, .028), .031),
        wear=(("elvs_male_shirt_tie_tucked1", 3000, .82, 1., "uniform"),
              ("elvs_male_trouser", 1700, .85, 1., (.075, .090, .135)),
              ("mindfront_shoes_oxford_male", 900, .32, 0, (.030, .029, .030)),
              ("mindfront_patrol_cap", 420, .85, .25, (.070, .085, .130))),
        clips=dict(walk="Walk_Loop"), gait=(.84, 34, .55)),
    "shopkeeper": dict(
        macro=dict(gender=1., age=.78, weight=.82, muscle=.36, height=.40),
        race=dict(caucasian=.6, asian=.15, african=.25),
        face={"head-round": .5, "nose-scale-horiz-incr": .6, "nose-point-down": .4, "neck-double-incr": .6,
              "cheek-volume-incr": .5, "eye-bag-incr": .7, "stomach-pregnant-incr": .25},
        skins=(("old_lightskinned_male_diffuse2", .6), ("old_darkskinned_male_diffuse", .4)),
        skin_gain=(1.04, 1.04, 1.04), warmth=.60, stubble=.25, scalp=.6,
        hair=("short02", 1700, (.26, .25, .245)), soft_edge=.022, brows="eyebrow009", moustache=((.27, .26, .255), .025),
        wear=(("elvs_male_shirt_untucked_bd1", 3000, .85, 1., "check"),
              ("mindfront_male_trousers_2", 1800, .85, .6, (.27, .235, .19)),
              ("elvs_male_flip_flop_sandals1", 900, .7, 0, (.20, .11, .065))),
        clips=dict(walk="Walk_Loop"), gait=(.72, 32, 1.)),
    "student-phone": dict(
        macro=dict(gender=0., age=.50, weight=.46, muscle=.42, height=.44),
        race=dict(caucasian=.6, asian=.25, african=.15),
        face={"head-oval": .5, "nose-scale-horiz-decr": .2, "eye-scale-incr": .35, "mouth-lowerlip-volume-incr": .3},
        skins=(("indian_skin3e", .5), ("young_lightskinned_female_diffuse3", .5)),
        skin_gain=(.93, .90, .87), stubble=0, scalp=.8,
        hair=("elvs_lara_hair", 3300, (.055, .042, .036)), clear_face=True, brows="eyebrow001", moustache=None,
        wear=(("wdg_mycenaean_tunic", 2200, .8, 1., "kurti"),
              ("punkduck_female_tight_jeans", 1500, .8, .5, (.86, .84, .78)),
              ("elvs_flatshoe_plain1", 700, .6, 0, (.42, .25, .13))),
        clips=dict(walk="Walk_Loop"), gait=(.72, 32, 1.)),
    "student-strap": dict(
        macro=dict(gender=1., age=.50, weight=.36, muscle=.48, height=.60),
        race=dict(caucasian=.45, asian=.3, african=.25),
        face={"head-rectangular": .5, "nose-scale-vert-incr": .3, "chin-height-incr": .3, "cheek-bones-incr": .4},
        skins=(("young_lightskinned_male_diffuse3", .55), ("young_darkskinned_male_diffuse", .45)),
        skin_gain=(1., .98, .96), stubble=.3, scalp=.8,
        hair=("short01", 2200, (.045, .038, .035)), brows="eyebrow002", moustache=None,
        wear=(("namuhekam_male_polo_shirt", 1900, .85, 1., (.33, .085, .095)),
              ("punkduck_male_classic_jeans", 1800, .82, .4, "denim"),
              ("punkduck_tennis_shoes", 1000, .6, 0, None)),
        clips=dict(walk="Walk_Loop"), gait=(.72, 32, 1.)),
}
BODY_TRIANGLES = 5200


def find(pattern, *folders):
    for folder in folders or ("system", "shirts01", "shirts02", "pants02", "hats03", "shoes02",
                              "dress01", "hair02", "skins01", "skins02"):
        found = sorted((SOURCE / folder).rglob(pattern))
        if found:
            return found[0]
    raise FileNotFoundError(pattern)


def activate(*objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def triangles(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def smooth(low, high, value):
    x = np.clip((value - low) / (high - low), 0, 1)
    return x * x * (3 - 2 * x)


# Colour ------------------------------------------------------------------------------------

def read(path):
    image = bpy.data.images.load(str(path))
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(height, width, 4)


def write(name, pixels):
    image = bpy.data.images.new(name, pixels.shape[1], pixels.shape[0], alpha=True)
    image.pixels.foreach_set(np.clip(pixels, 0, 1).astype(np.float32).ravel())
    image.update()
    return image


def skin_pixels(spec):
    total = sum(read(find(f"{stem}.png")) * share for stem, share in spec["skins"])
    total[..., :3] *= np.array(spec["skin_gain"], dtype=np.float32)
    grey = total[..., :3] @ np.array([.3, .59, .11], dtype=np.float32)
    total[..., :3] = grey[..., None] + (total[..., :3] - grey[..., None]) * spec.get("warmth", .74)
    total[..., 3] = 1
    return total


def cloth_pixels(pixels, colouring):
    rgb, light = pixels[..., :3], pixels[..., :3] @ np.array([.3, .59, .11], dtype=np.float32)
    rows, columns = np.mgrid[0:light.shape[0], 0:light.shape[1]] / light.shape[0]
    result = pixels.copy()
    if colouring == "uniform":
        result[..., :3] = np.array((.56, .64, .73))
        result[light > .5, :3] = (.80, .82, .84)
        tie = (rows > .74) & (columns > .5)
        stripe = (np.mod((rows + columns) * 60, 1) < .22)[..., None]
        result[..., :3] = np.where(tie[..., None], np.where(stripe, (.30, .07, .08), (.055, .070, .115)), result[..., :3])
    elif colouring == "check":
        lines = lambda axis, step, width: (np.mod(axis * step, 1) < width)[..., None]
        cloth = np.full_like(rgb, 1) * np.array((.78, .74, .65))
        cloth = np.where(lines(columns, 56, .16) | lines(rows, 56, .16), cloth * (.62, .70, .80), cloth)
        cloth = np.where(lines(columns + .004, 28, .05) | lines(rows + .004, 28, .05), cloth * (.75, .45, .40), cloth)
        result[..., :3] = cloth
        result[light > .5, :3] = (.80, .78, .72)
    elif colouring == "kurti":
        border = light < .45
        cloth = np.full_like(rgb, 1) * np.array((.085, .26, .29))
        grid = 58
        dx, dy = np.mod(columns * grid + .5 * (np.floor(rows * grid) % 2), 1) - .5, np.mod(rows * grid, 1) - .5
        petal = np.hypot(dx, dy) + .07 * np.cos(5 * np.arctan2(dy, dx))
        cloth[petal < .19] = (.72, .60, .36)
        cloth[np.hypot(dx, dy) < .055] = (.55, .13, .12)
        cloth[border] = (.70, .54, .27)
        result[..., :3] = cloth
    elif colouring == "denim":
        result[..., :3] = rgb * np.array((.85, .95, 1.12))
    elif colouring is not None:
        opaque = pixels[..., 3] > .5
        shade = light / max(float(np.median(light[opaque])), .02)
        result[..., :3] = np.clip(.72 + .28 * shade, .5, 1.35)[..., None] * np.array(colouring)
    result[..., 3] = 1
    return result


def hair_pixels(pixels, colour):
    light = pixels[..., :3].mean(-1)
    opaque = pixels[..., 3] > .4
    shade = light / max(float(light[opaque].mean()), .01)
    pixels[..., :3] = np.array(colour, dtype=np.float32) * (.45 + .55 * np.clip(shade, 0, 3))[..., None]
    return pixels


def material_maps(path):
    """The normal map a MakeHuman material names, if it has one."""
    folder = path.parent
    for mhmat in folder.glob("*.mhmat"):
        for line in mhmat.read_text(encoding="utf-8", errors="replace").splitlines():
            words = line.split()
            if len(words) > 1 and words[0] == "normalmapTexture" and (folder / words[1]).exists():
                return folder / words[1]
    return None


def diffuse_of(path):
    for mhmat in path.parent.glob("*.mhmat"):
        for line in mhmat.read_text(encoding="utf-8", errors="replace").splitlines():
            words = line.split(maxsplit=1)
            if len(words) > 1 and words[0] == "diffuseTexture" and (path.parent / words[1].strip()).exists():
                return path.parent / words[1].strip()
    raise FileNotFoundError(f"diffuse for {path}")


def surface(name, colour, roughness, normal=None, cut=False, folds=0, skin=False, skin_detail=False):
    """One source material with switchable outputs for the four bakes."""
    material = bpy.data.materials.new(name)
    material["cut"] = cut
    tree = material.node_tree
    nodes, link = tree.nodes, tree.links.new
    nodes.clear()
    add = lambda kind, **values: _node(nodes, kind, values)
    output = add("ShaderNodeOutputMaterial")
    uv = add("ShaderNodeUVMap", uv_map="src")
    alpha = None
    if isinstance(colour, bpy.types.Image):
        texture = add("ShaderNodeTexImage", image=colour)
        link(uv.outputs[0], texture.inputs[0])
        base, alpha = texture.outputs["Color"], texture.outputs["Alpha"]
    else:
        plain = add("ShaderNodeRGB")
        # Colours are written as sRGB everywhere in this file.
        plain.outputs[0].default_value = [((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92
                                          for c in colour] + [1]
        base = plain.outputs[0]
    where = add("ShaderNodeTexCoord").outputs["Object"]
    marks = add("ShaderNodeVertexColor", layer_name="marks").outputs["Color"]
    split = add("ShaderNodeSeparateColor")
    link(marks, split.inputs[0])

    def noise(scale, stretch=(1, 1, 1), detail=3.):
        mapping = add("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = stretch
        link(where, mapping.inputs[0])
        texture = add("ShaderNodeTexNoise")
        texture.inputs["Scale"].default_value = scale
        texture.inputs["Detail"].default_value = detail
        link(mapping.outputs[0], texture.inputs["Vector"])
        return texture.outputs[0]

    def maths(kind, a, b):
        node = add("ShaderNodeMath", operation=kind)
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                link(value, socket)
        return node.outputs[0]

    def shaded(colour_socket, factor):
        node = add("ShaderNodeVectorMath", operation="SCALE")
        link(colour_socket, node.inputs[0])
        link(factor, node.inputs["Scale"])
        return node.outputs[0]

    if cut and alpha:
        # Fine strand streaks, and a rim that thins out into single hairs.
        streak = noise(260, (1, 1, .10), 2)
        base = shaded(base, maths("ADD", maths("MULTIPLY", streak, 1.1), .45))
        worn = maths("MULTIPLY", maths("SUBTRACT", maths("ADD", maths("MULTIPLY", split.outputs[1], 1.25), noise(420, (1, 1, .12), 2)), .85), 4)
        worn = maths("MINIMUM", maths("MAXIMUM", worn, 0), 1)
        alpha = maths("MULTIPLY", alpha, maths("SUBTRACT", 1, worn))
    rough = roughness
    height = None
    if folds:
        # Soft cloth folds: long ones everywhere, tight cross folds where a joint bends.
        ridge = lambda value: maths("SUBTRACT", 1, maths("MULTIPLY", maths("ABSOLUTE", maths("SUBTRACT", value, .5), 0), 3.2))
        long = ridge(noise(7, (1, 1, .38), 2))
        tight = ridge(noise(11, (.7, .7, 2.3), 2))
        height = maths("ADD", maths("MULTIPLY", long, .35),
                       maths("MULTIPLY", maths("MULTIPLY", tight, split.outputs[2]), 1.0))
        height = maths("MULTIPLY", height, folds)
        base = shaded(base, maths("ADD", maths("MULTIPLY", height, .30), .80))
        base = shaded(base, maths("ADD", maths("MULTIPLY", noise(60, (1, 1, 1), 2), .14), .93))
    if skin:
        speck = noise(900, (1, 1, .5), 1)
        dots = maths("MULTIPLY", split.outputs[0], maths("ADD", maths("MULTIPLY", speck, .9), .35))
        cover = maths("SUBTRACT", 1, maths("MINIMUM", dots, .86))
        base = shaded(base, cover)
        rough = maths("ADD", maths("MULTIPLY", noise(35), .16), roughness - .08)
        height = maths("MULTIPLY", noise(420, detail=2), .12)
        if skin_detail:
            variation = maths("ADD", maths("MULTIPLY", noise(82, detail=2), .12), .93)
            base = shaded(base, variation)
            warmth = add("ShaderNodeMixRGB", blend_type="MULTIPLY")
            link(maths("MULTIPLY", split.outputs[2], .64), warmth.inputs[0])
            link(base, warmth.inputs[1])
            warmth.inputs[2].default_value = (1.08, .86, .82, 1.)
            base = warmth.outputs[0]
    bsdf = add("ShaderNodeBsdfPrincipled")
    last = None
    if normal:
        image = bpy.data.images.load(str(normal))
        image.colorspace_settings.name = "Non-Color"
        texture = add("ShaderNodeTexImage", image=image)
        link(uv.outputs[0], texture.inputs[0])
        tangent = add("ShaderNodeNormalMap", uv_map="src")
        link(texture.outputs[0], tangent.inputs["Color"])
        last = tangent.outputs[0]
    if height is not None:
        bump = add("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 1. if folds else .35
        bump.inputs["Distance"].default_value = .022 if folds else .001
        link(height, bump.inputs["Height"])
        if last:
            link(last, bump.inputs["Normal"])
        last = bump.outputs[0]
    if last:
        link(last, bsdf.inputs["Normal"])
    if cut and alpha:
        link(alpha, bsdf.inputs["Alpha"])
    passes = {}
    cover = add("ShaderNodeCombineColor")
    cover.inputs[1].default_value = float(cut)
    cover.inputs[2].default_value = float(skin)
    if skin and skin_detail:
        link(maths("ADD", .46, maths("MULTIPLY", split.outputs[2], .54)), cover.inputs[2])
    if cut and alpha:
        link(alpha, cover.inputs[0])
    else:
        cover.inputs[0].default_value = 1
    for key, value in (("colour", base), ("alpha", cover.outputs[0]), ("rough", rough)):
        emit = add("ShaderNodeEmission")
        if isinstance(value, (int, float)):
            emit.inputs[0].default_value = (value, value, value, 1)
        else:
            link(value, emit.inputs[0])
        passes[key] = emit.outputs[0]
    passes["surface"] = bsdf.outputs[0]
    target = add("ShaderNodeTexImage")
    nodes.active = target
    PASSES[material.name] = (tree, output, passes, target)
    return material


def _node(nodes, kind, values):
    node = nodes.new(kind)
    for key, value in values.items():
        setattr(node, key, value)
    return node


PASSES = {}


# Body and clothes --------------------------------------------------------------------------

def wear(body, stem, kind):
    return HumanService.add_mhclo_asset(str(find(f"{stem}.mhclo")), body, asset_type=kind,
                                        subdiv_levels=0, material_type="GAMEENGINE")


def prepare(obj, material, limit):
    activate(obj)
    if obj.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for modifier in list(obj.modifiers):
        if modifier.type == "MASK":
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        elif modifier.type == "SUBSURF":
            obj.modifiers.remove(modifier)
    if limit and triangles(obj) > limit:
        reducer = obj.modifiers.new("reduce", "DECIMATE")
        reducer.ratio = limit / triangles(obj)
        reducer.use_symmetry = True
        bpy.ops.object.modifier_move_to_index(modifier="reduce", index=0)
        bpy.ops.object.modifier_apply(modifier="reduce")
    finish(obj, material)


def finish(obj, material):
    mesh = obj.data
    for layer in list(mesh.uv_layers)[1:]:
        mesh.uv_layers.remove(layer)
    mesh.uv_layers[0].name = "src"
    mesh.materials.clear()
    mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.material_index = 0
        polygon.use_smooth = True
    for attribute in list(mesh.color_attributes):
        mesh.color_attributes.remove(attribute)
    marks = mesh.color_attributes.new("marks", "FLOAT_COLOR", "POINT")
    # Blender starts these white; here a mark means "do something", so start from none.
    marks.data.foreach_set("color", np.tile(np.array((0, 0, 0, 1), dtype=np.float32), len(mesh.vertices)))


def clear_face(hair, lip, brow):
    """Remove loose strands that cross the face or hang in front of the cheeks."""
    import bmesh
    mesh = bmesh.new()
    mesh.from_mesh(hair.data)
    world = hair.matrix_world
    stray = []
    for face in mesh.faces:
        centre = world @ face.calc_center_median()
        lowest = min((world @ v.co).z for v in face.verts)
        if lowest < brow + .022 and centre.y < lip.y + .088 and centre.z > lip.z - .30:
            stray.append(face)
    bmesh.ops.delete(mesh, geom=stray, context="FACES")
    mesh.to_mesh(hair.data)
    mesh.free()


def hairline(hair, width):
    """How close each hair vertex is to the open rim of a one-piece hair shell, 1 on the rim."""
    uses = {}
    for polygon in hair.data.polygons:
        for key in polygon.edge_keys:
            uses[key] = uses.get(key, 0) + 1
    spots = points(hair)
    rim = sorted({v for key, count in uses.items() if count == 1 for v in key})
    cloud = KDTree(len(rim))
    for index in rim:
        cloud.insert(spots[index], index)
    cloud.balance()
    return [1 - min(1, cloud.find(p)[2] / width) for p in spots]


def tighten(obj, skin):
    """Bring shoulders and sleeves in to the arm; the community shirts are cut very full there."""
    pull = {g.index: {"upperarm": 1., "clavicle": .8, "lowerarm": .55}[g.name[:-2]] for g in obj.vertex_groups
            if g.name[:-2] in ("upperarm", "clavicle", "lowerarm")}
    inverse = obj.matrix_world.inverted()
    for vertex in obj.data.vertices:
        share = min(1, sum(pull.get(g.group, 0) * g.weight for g in vertex.groups))
        if share < .02:
            continue
        point = obj.matrix_world @ vertex.co
        near = skin.find_nearest(point)[0]
        gap = (point - near).length
        if gap > .006:
            close = near + (point - near) * ((.006 + (gap - .006) * .30) / gap)
            vertex.co = inverse @ point.lerp(close, share)


def philtrum(body):
    """Centre of the skin between nose and lip, from the target that shapes it."""
    lines = gzip.decompress((SOURCE / "mpfb/src/mpfb/data/targets/mouth/mouth-philtrum-volume-incr.target.gz").read_bytes())
    mixed = body.shape_key_add(name="mixed", from_mix=True)
    total, weight = Vector(), 0
    for line in lines.decode().splitlines():
        words = line.split()
        if len(words) == 4 and words[0].isdigit():
            pull = Vector(map(float, words[1:])).length
            total += (body.matrix_world @ mixed.data[int(words[0])].co) * pull
            weight += pull
    shape = BVHTree.FromPolygons([body.matrix_world @ p.co for p in mixed.data],
                                 [tuple(p.vertices) for p in body.data.polygons if max(p.vertices) < 13380])
    body.shape_key_remove(mixed)
    centre = total / weight
    print(f"philtrum {tuple(round(c, 4) for c in centre)}", flush=True)
    return Vector((0, centre.y, centre.z)), shape


def trim(obj, height):
    """Drop the hidden top of a garment, which would poke through the one over it."""
    import bmesh
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    world = obj.matrix_world
    hidden = [f for f in mesh.faces if min((world @ v.co).z for v in f.verts) > height]
    bmesh.ops.delete(mesh, geom=hidden, context="FACES")
    mesh.to_mesh(obj.data)
    mesh.free()


def points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def tree_of(obj):
    return BVHTree.FromPolygons(points(obj), [tuple(p.vertices) for p in obj.data.polygons])


def paint(obj, channel, values):
    layer = obj.data.color_attributes["marks"].data
    for item, value in zip(layer, values):
        colour = list(item.color)
        colour[channel] = float(value)
        item.color = colour


def made(name, vertices, faces, uvs, material, donor, rig, bone=None):
    """A small fitted part that moves with the garment (or bone) it sits on."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    layer = mesh.uv_layers.new(name="src")
    for loop in mesh.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    mesh.validate()
    finish(obj, material)
    if bone:
        obj.vertex_groups.new(name=bone).add(range(len(vertices)), 1, "REPLACE")
    else:
        copy_weights(obj, donor)
    obj.modifiers.new("rig", "ARMATURE").object = rig
    return obj


def copy_weights(obj, donor):
    cloud = KDTree(len(donor.data.vertices))
    for index, point in enumerate(points(donor)):
        cloud.insert(point, index)
    cloud.balance()
    for index, point in enumerate(points(obj)):
        nearest = cloud.find(point)[1]
        for entry in donor.data.vertices[nearest].groups:
            name = donor.vertex_groups[entry.group].name
            group = obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
            group.add([index], entry.weight, "REPLACE")


def ribbon(name, line, normals, width, depth, material, donor, rig, closed=False):
    """A strap with real thickness along points already lying on a surface."""
    vertices, uvs, faces = [], [], []
    count = len(line)
    for i, (point, normal) in enumerate(zip(line, normals)):
        ahead = line[(i + 1) % count] if closed or i + 1 < count else point
        behind = line[i - 1] if closed or i else point
        side = (ahead - behind).cross(normal).normalized() * width / 2
        outer = point + normal * depth
        inner = point - normal * .002
        vertices += [inner - side, outer - side * .92, outer + side * .92, inner + side]
        uvs += [(i / count, u) for u in (0, .1, .9, 1)]
    for i in range(count if closed else count - 1):
        a, b = i * 4, (i + 1) % count * 4
        faces += [(a + j, b + j, b + j + 1, a + j + 1) for j in range(3)]
    obj = made(name, vertices, faces, uvs, material, donor, rig)
    # Point every face away from the wearer.
    outward = sum(p.normal.dot(normals[min(p.index // 3, count - 1)]) for p in obj.data.polygons)
    if outward < 0:
        obj.data.flip_normals()
    return obj


def plate(name, tree, origin, direction, right, width, height, depth, material, donor, rig, grid=(6, 4), bone=None, shape=None):
    """A thin rectangle pressed onto a surface: badge, name plate or moustache."""
    up = right.cross(direction).normalized()
    vertices, uvs = [], []
    columns, rows = grid
    for row in range(rows + 1):
        for column in range(columns + 1):
            u, v = column / columns, row / rows
            across, along = (u - .5) * width, (v - .5) * height
            if shape:
                along += shape(u - .5)
            start = origin + right * across + up * along
            hit, normal, _, _ = tree.ray_cast(start, direction)
            if hit is None:
                hit = start + direction * .1
            vertices.append(hit - direction * depth)
            uvs.append((u, v))
    faces = []
    for row in range(rows):
        for column in range(columns):
            a = row * (columns + 1) + column
            faces.append((a, a + 1, a + columns + 2, a + columns + 1))
    obj = made(name, vertices, faces, uvs, material, donor, rig, bone)
    if sum(p.normal.dot(direction) for p in obj.data.polygons) > 0:
        obj.data.flip_normals()
    return obj


def trace(tree, starts, directions):
    line, normals = [], []
    for start, direction in zip(starts, directions):
        hit, normal, _, _ = tree.ray_cast(start, direction)
        if hit is not None:
            line.append(hit)
            normals.append(normal if normal.dot(direction) < 0 else -normal)
    return line, normals


def label(name):
    return surface(name, bpy.data.images.load(str(LABELS / f"{name}.png")), .5)


def bone_head(rig, name):
    return rig.matrix_world @ rig.data.bones[name].head_local


def guard_kit(rig, parts):
    shirt, trousers, cap = (parts[k] for k in ("elvs_male_shirt_tie_tucked1", "elvs_male_trouser", "mindfront_patrol_cap"))
    tree, made_parts = tree_of(shirt), []
    navy = surface("navy cloth", (.070, .085, .130), .85)
    leather = surface("belt leather", (.045, .036, .032), .42)
    metal = surface("buckle", (.62, .57, .44), .30)
    cord = surface("lanyard cord", (.60, .10, .09), .8)
    front, left = Vector((0, 1, 0)), Vector((1, 0, 0))
    chest = bone_head(rig, "spine_03")
    for side in (-1, 1):
        shoulder = bone_head(rig, "upperarm_l" if side > 0 else "upperarm_r")
        collar = Vector((side * .075, shoulder.y + .012, shoulder.z))
        path = [collar.lerp(Vector((shoulder.x - side * .004, shoulder.y + .008, shoulder.z)), i / 6) + Vector((0, 0, .3)) for i in range(7)]
        line, normals = trace(tree, path, [Vector((0, 0, -1))] * 7)
        made_parts.append(ribbon("shoulder flap", line, normals, .046, .0045, navy, shirt, rig))
        made_parts.append(ribbon("flap button", [line[1], line[1].lerp(line[2], .45)], normals[1:3], .011, .0075, metal, shirt, rig))
        arm = shoulder.lerp(bone_head(rig, "lowerarm_l" if side > 0 else "lowerarm_r"), .38)
        made_parts.append(plate("arm badge", tree, arm + Vector((side * .3, 0, 0)), Vector((-side, 0, 0)),
                                Vector((0, side, 0)), .062, .070, .003, label("arm-badge"), shirt, rig))
    plates_z = chest.z + .045
    made_parts.append(plate("name plate", tree, Vector((-.092, -.6, plates_z)), front, left, .074, .019, .005,
                            label("name-plate"), shirt, rig, (5, 1)))
    # Whistle cord from the left shoulder flap down to the pocket.
    shoulder = bone_head(rig, "upperarm_l")
    top, bottom = Vector((shoulder.x * .74, -.6, shoulder.z + .028)), Vector((.088, -.6, chest.z + .035))
    for sag in (.0, .035):
        spots = [top.lerp(bottom, i / 11) + Vector((sag * math.sin(math.pi * i / 11), 0, -sag * math.sin(math.pi * i / 11))) for i in range(12)]
        line, normals = trace(tree, spots, [front] * 12)
        made_parts.append(ribbon("lanyard", line, normals, .0055, .006, cord, shirt, rig))
    line, normals = trace(tree, [bottom + Vector((0, 0, -z)) for z in (0, .014, .030)], [front] * 3)
    made_parts.append(ribbon("whistle", line, normals, .015, .013, metal, shirt, rig))
    # Belt around the join of shirt and trousers.
    waist = max(p.z for p in points(trousers)) - .012
    both = BVHTree.FromPolygons(points(shirt) + points(trousers), [tuple(p.vertices) for p in shirt.data.polygons] +
                                [tuple(i + len(shirt.data.vertices) for i in p.vertices) for p in trousers.data.polygons])
    middle = sum((p for p in points(trousers) if p.z > waist - .03), Vector()) / max(1, sum(p.z > waist - .03 for p in points(trousers)))
    rays = [Vector((math.sin(a), -math.cos(a), 0)) for a in np.linspace(0, math.tau, 28, endpoint=False)]
    line, normals = trace(both, [Vector((middle.x, middle.y, waist)) + r * .6 for r in rays], [-r for r in rays])
    normals = [Vector((n.x, n.y, 0)).normalized() for n in normals]
    made_parts.append(ribbon("belt", line, normals, .040, .006, leather, trousers, rig, True))
    belt = tree_of(made_parts[-1])
    made_parts.append(plate("buckle", belt, Vector((middle.x, -.6, waist)), front, left, .050, .036, .004, metal, trousers, rig, (3, 2)))
    brow = min(points(cap), key=lambda p: p.y)
    cap_tree = tree_of(cap)
    high = max(p.z for p in points(cap))
    made_parts.append(plate("cap badge", cap_tree, Vector((0, -.6, brow.z + (high - brow.z) * .52)), front, left, .040, .044, .003,
                            label("cap-badge"), cap, rig, (4, 4), "head"))
    return made_parts


def moustache(body, rig, lip, colour, width):
    pixels = read(LABELS / "moustache.png")
    pixels[..., :3] = np.array(colour) * (.6 + .8 * pixels[..., :1])
    material = surface("moustache", write("moustache", pixels), .62, cut=True)
    tree, front = tree_of(body), Vector((0, 1, 0))
    droop = lambda u: -.030 * u * u - .001
    return [plate("moustache", tree, lip + Vector((0, -.2, .002)), front, Vector((1, 0, 0)), width * 2 * scale, .0195, depth,
                  material, body, rig, (12, 3), "head", droop)
            for depth, scale in ((.0012, 1.), (.0030, .93))]


def held(path, rig, colour, roughness, length, long_axis, hand, spec):
    """Import a prop and seat it in the right hand of the rest pose."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    fresh = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in fresh if o.type == "MESH"]
    vertices, faces, uvs = [], [], []
    for obj in meshes:
        base = len(vertices)
        vertices += points(obj)
        faces += [tuple(i + base for i in p.vertices) for p in obj.data.polygons]
    for obj in fresh:
        bpy.data.objects.remove(obj, do_unlink=True)
    cloud = np.array(vertices)
    centre, extent = (cloud.max(0) + cloud.min(0)) / 2, np.ptp(cloud, axis=0)
    order = np.argsort(-extent)
    scale = length / extent[order[0]]
    axes = {order[0]: hand[long_axis], order[2]: hand["palm"]}
    axes[order[1]] = axes[order[0]].cross(axes[order[2]])
    seat = hand["origin"] + hand["fingers"] * spec[0] + hand["palm"] * spec[1] + hand[long_axis] * spec[2]
    placed = [seat + sum((axes[i] * float((p[i] - centre[i]) * scale) for i in range(3)), Vector()) for p in cloud]
    uvs = [(.5, .5)] * len(placed)
    obj = made(path.stem, placed, faces, uvs, surface(path.stem, colour, roughness), None, rig, "hand_r")
    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    return obj


def hand_axes(rig, side):
    at = lambda name: bone_head(rig, f"{name}_{side}")
    fingers = (at("middle_01") - at("hand")).normalized()
    across = (at("index_01") - at("pinky_01"))
    across = (across - fingers * across.dot(fingers)).normalized()
    palm = fingers.cross(across) * (-1 if side == "r" else 1)
    return dict(origin=at("hand"), fingers=fingers, across=across, palm=palm)


def backpack(rig, shirt):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE.parent / "backpack-grey" / "backpack-grey.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    mesh = next(o for o in fresh if o.type == "MESH")
    world = mesh.matrix_world.copy()
    mesh.parent = None
    mesh.matrix_world = Matrix.Identity(4)
    mesh.data.transform(world)
    source = next(n.image for n in mesh.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and n.image)
    path = OUT / "backpack-source.png"
    source.save(filepath=str(path))
    pixels = read(path)
    path.unlink()
    finish(mesh, surface("backpack", write("backpack", cloth_pixels(pixels, (.17, .19, .22))), .8))
    for obj in fresh:
        if obj != mesh:
            bpy.data.objects.remove(obj, do_unlink=True)
    cloud = np.array([v.co for v in mesh.data.vertices])
    scale = .44 / np.ptp(cloud[:, 2])
    chest = bone_head(rig, "spine_03")
    tree = tree_of(shirt)
    back = tree.ray_cast(Vector((0, .8, chest.z)), Vector((0, -1, 0)))[0]
    centre = (cloud.max(0) + cloud.min(0)) / 2
    turned = (cloud - centre) * scale * BAG_TURN
    turned[:, 1] += back.y - turned[:, 1].min() - .025
    turned[:, 2] += chest.z - .02
    for vertex, point in zip(mesh.data.vertices, turned):
        vertex.co = point
    if BAG_TURN[0] * BAG_TURN[1] < 0:
        mesh.data.flip_normals()
    for bone, low in (("spine_03", .6), ("spine_02", .4)):
        mesh.vertex_groups.new(name=bone).add(range(len(cloud)), low, "REPLACE")
    mesh.modifiers.new("rig", "ARMATURE").object = rig
    result = [mesh]
    webbing = surface("bag strap", (.13, .145, .165), .8)
    for side in (-1, 1):
        shoulder = bone_head(rig, "upperarm_l" if side > 0 else "upperarm_r")
        hub = Vector((side * .115, shoulder.y + .01, shoulder.z - .15))
        rays = [Vector((side * .22 * max(0, -math.cos(a)), math.sin(a), math.cos(a))).normalized()
                for a in np.linspace(.95, -2.35, 17)]
        line, normals = trace(tree, [hub + r * .5 for r in rays], [-r for r in rays])
        result.append(ribbon("bag strap", line, normals, .042, .008, webbing, shirt, rig))
    return result


BAG_TURN = np.array((1., 1., 1.))


# Atlas -------------------------------------------------------------------------------------

def bake(name, mesh, head_z, ao_samples=24):
    """Pack every part once, giving the face the most texels, then bake the maps."""
    import bmesh
    layer = mesh.data.uv_layers.new(name="atlas")
    mesh.data.uv_layers.active = layer
    layer.active_render = True
    activate(mesh)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.context.scene.tool_settings.use_uv_select_sync = False
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    grid = bmesh.from_edit_mesh(mesh.data)
    uv = grid.loops.layers.uv["atlas"]
    names_ = [m.name for m in mesh.data.materials]
    for island in bmesh_linked_uv_islands(grid, uv):
        kind = names_[island[0].material_index]
        z = sum(f.calc_center_median().z for f in island) / len(island)
        scale = 1.
        if kind in ("skin", "eyes", "brows", "lashes", "moustache"):
            scale = 2.9 if z > head_z else 1.15
        elif kind in ("arm-badge", "name-plate", "cap-badge"):
            scale = 2.6
        elif kind == "hair":
            scale = .85
        elif kind in ("phone", "torch"):
            scale = .35
        if scale != 1:
            loops = [loop[uv] for face in island for loop in face.loops]
            middle = sum((l.uv for l in loops), Vector((0, 0))) / len(loops)
            for l in loops:
                l.uv = middle + (l.uv - middle) * scale
    bmesh.update_edit_mesh(mesh.data)
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0022)
    bpy.ops.object.mode_set(mode="OBJECT")

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 8
    scene.render.bake.use_clear = True
    world = bpy.data.worlds.new("bake")
    world.light_settings.distance = .12
    scene.world = world
    maps = {}
    for key, source, kind, samples in (("colour", "colour", "EMIT", 1), ("alpha", "alpha", "EMIT", 1),
                                       ("rough", "rough", "EMIT", 1), ("normal", "surface", "NORMAL", 1),
                                       ("shade", "surface", "AO", ao_samples)):
        image = bpy.data.images.new(f"{name}-{key}", SIZE, SIZE, alpha=False, float_buffer=True)
        # Bakes are linear; only the colour map is encoded, once, below.
        image.colorspace_settings.name = "Non-Color"
        for material in mesh.data.materials:
            tree, output, passes, target = PASSES[material.name]
            tree.links.new(passes[source], output.inputs[0])
            target.image = image
            tree.nodes.active = target
        scene.cycles.samples = samples
        activate(mesh)
        bpy.ops.object.bake(type=kind)
        pixels = np.empty(SIZE * SIZE * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        maps[key] = pixels.reshape(SIZE, SIZE, 4)[..., :3]
        bpy.data.images.remove(image)
        print("baked", key, flush=True)
    shade = .35 + .65 * np.maximum(maps["shade"][..., :1], .8 * (maps["alpha"][..., 1:2] > .5))
    colour = np.clip(maps["colour"] * (.45 + .55 * shade), 0, 1)
    colour = np.where(colour > .0031308, 1.055 * colour ** (1 / 2.4) - .055, colour * 12.92)
    packed = {
        "colour": np.dstack((colour, maps["alpha"][..., :1])),
        "normal": np.dstack((maps["normal"], np.ones((SIZE, SIZE, 1)))),
        "surface": np.dstack((shade, maps["rough"][..., :1], maps["alpha"][..., 2:3], np.ones((SIZE, SIZE, 1)))),
    }
    images = {}
    for key, pixels in packed.items():
        image = bpy.data.images.new(f"{name}-{key}", SIZE, SIZE, alpha=True)
        if key != "colour":
            image.colorspace_settings.name = "Non-Color"
        image.alpha_mode = "CHANNEL_PACKED"
        image.pixels.foreach_set(np.clip(pixels, 0, 1).astype(np.float32).ravel())
        image.filepath_raw = str(OUT / f"{name}-{key}.png")
        image.file_format = "PNG"
        image.save()
        images[key] = image
    cut = [bool(m["cut"]) for m in mesh.data.materials]
    flags = [int(cut[p.material_index]) for p in mesh.data.polygons]
    mesh.data.materials.clear()
    for title in ("solid", "strands"):
        material = bpy.data.materials.new(title)
        nodes, link = material.node_tree.nodes, material.node_tree.links.new
        shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        texture = {k: _node(nodes, "ShaderNodeTexImage", dict(image=i)) for k, i in images.items()}
        link(texture["colour"].outputs[0], shader.inputs["Base Color"])
        parts = nodes.new("ShaderNodeSeparateColor")
        link(texture["surface"].outputs[0], parts.inputs[0])
        link(parts.outputs[1], shader.inputs["Roughness"])
        bend = nodes.new("ShaderNodeNormalMap")
        link(texture["normal"].outputs[0], bend.inputs["Color"])
        link(bend.outputs[0], shader.inputs["Normal"])
        if title == "strands":
            link(texture["colour"].outputs[1], shader.inputs["Alpha"])
        mesh.data.materials.append(material)
    for polygon, flag in zip(mesh.data.polygons, flags):
        polygon.material_index = flag
    mesh.data.uv_layers.remove(mesh.data.uv_layers["src"])
    mesh.data.color_attributes.remove(mesh.data.color_attributes["marks"])


# Motion ------------------------------------------------------------------------------------

FPS = 30


def read_source(clips):
    """World matrices of every source bone, at rest and through each clip."""
    scene = bpy.context.scene
    existing_objects = set(bpy.data.objects)
    existing_actions = set(bpy.data.actions)
    frame_before = scene.frame_current
    bpy.ops.import_scene.gltf(filepath=str(find("UAL1_Standard.glb", "ual")))
    rig = next(o for o in bpy.context.selected_objects if o.type == "ARMATURE")
    rig.animation_data_create()
    rig.animation_data.use_nla = False
    world = rig.matrix_world
    rest = {b.name.lower(): world @ b.matrix_local for b in rig.data.bones}
    motion = {}
    for clip in {*clips.values(), "Idle_Torch_Loop"}:
        action = bpy.data.actions[clip]
        rig.animation_data.action = action
        rig.animation_data.action_slot = next(s for s in action.slots if s.target_id_type == "OBJECT")
        start, end = map(round, action.frame_range)
        frames = []
        for frame in range(start, end + 1):
            scene.frame_set(frame)
            frames.append({b.name.lower(): rig.matrix_world @ b.matrix for b in rig.pose.bones})
        motion[clip] = frames
    for obj in set(bpy.data.objects) - existing_objects:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in set(bpy.data.actions) - existing_actions:
        bpy.data.actions.remove(action)
    scene.frame_set(frame_before)
    return rest, motion


NEXT = {"thigh": "calf", "calf": "foot", "upperarm": "lowerarm", "lowerarm": "hand",
        "index_01": "index_02", "index_02": "index_03", "middle_01": "middle_02", "middle_02": "middle_03",
        "ring_01": "ring_02", "ring_02": "ring_03", "pinky_01": "pinky_02", "pinky_02": "pinky_03",
        "thumb_01": "thumb_02", "thumb_02": "thumb_03"}


def frame_of(fingers, across):
    fingers = fingers.normalized()
    across = (across - fingers * across.dot(fingers)).normalized()
    return Matrix((fingers, across, fingers.cross(across))).transposed()


class Puppet:
    """Pure-maths copy of the target rig, so limbs can be aimed before keys are written."""

    def __init__(self, rig, source_rest):
        self.rig, self.source_rest = rig, source_rest
        self.bones = sorted(rig.data.bones, key=lambda b: len(b.parent_recursive))
        self.rest = {b.name: rig.matrix_world @ b.matrix_local for b in self.bones}
        self.parent = {b.name: b.parent.name if b.parent else None for b in self.bones}
        self.match = {}
        for bone in self.bones:
            name = bone.name
            if name.lower() not in source_rest:
                continue
            stem, side = name[:-2], name[-2:]
            align = Matrix.Identity(3)
            head = lambda table, key: table[key].translation
            if stem in NEXT:
                child = NEXT[stem] + side
                mine = head(self.rest, child) - head(self.rest, name)
                theirs = head(source_rest, child) - head(source_rest, name)
                align = mine.rotation_difference(theirs).to_matrix()
            elif stem == "hand":
                frames = [frame_of(head(t, "middle_01" + side) - head(t, name),
                                   head(t, "index_01" + side) - head(t, "pinky_01" + side))
                          for t in (source_rest, self.rest)]
                align = frames[0] @ frames[1].transposed()
            self.match[name] = align
        for side in ("_l", "_r"):
            for finger in ("index", "middle", "ring", "pinky", "thumb"):
                self.match[f"{finger}_03{side}"] = self.match[f"{finger}_02{side}"]
        leg = lambda t: sum((t[f"{a}_l"].translation - t[f"{b}_l"].translation).length
                            for a, b in (("thigh", "calf"), ("calf", "foot")))
        self.ratio = leg(self.rest) / leg(source_rest)

    def pose(self, source, length=1.):
        """Copy one source frame: rotations by bone direction, hips and ankles by position."""
        now = {}
        for bone in self.bones:
            name, up = bone.name, self.parent[bone.name]
            matrix = now[up] @ self.rest[up].inverted() @ self.rest[name] if up else self.rest[name].copy()
            key = name.lower()
            if name in self.match:
                turn = source[key].to_3x3().normalized() @ self.source_rest[key].to_3x3().normalized().transposed()
                keep = .3 if name in ("head", "neck_01") else .45 if name.startswith("spine") else 1
                if keep < 1:
                    # The clip leans in and stares at the ground; people walk upright.
                    turn = Quaternion().slerp(turn.to_quaternion(), keep).to_matrix()
                rotation = turn @ self.match[name] @ self.rest[name].to_3x3().normalized()
                place = matrix.translation.copy()
                if name == "pelvis":
                    place = self.rest[name].translation + (source[key].translation - self.source_rest[key].translation) * self.ratio
                matrix = Matrix.Translation(place) @ rotation.to_4x4()
            now[name] = matrix
        for side in ("_l", "_r"):
            foot = "foot" + side
            travel = (source[foot].translation - self.source_rest[foot].translation) * self.ratio
            goal = self.rest[foot].translation + Vector((travel.x, travel.y * length, travel.z * (.45 + .55 * length)))
            self.reach(now, "thigh" + side, "calf" + side, foot, goal)
        return now

    FINGERS = ("index", "middle", "ring", "pinky", "thumb")

    def relax(self, now):
        """Replace the clip's fists with loosely curled fingers."""
        for bone in self.bones:
            finger = bone.name.split("_")[0]
            if finger in self.FINGERS:
                up, side = self.parent[bone.name], bone.name[-1]
                rest = self.rest[bone.name]
                axes = hand_axes(self.rig, side)
                bend = {"thumb": 6, "index": 13, "middle": 17, "ring": 20, "pinky": 22}[finger]
                curl = Matrix.Rotation(math.radians(bend), 3, axes["fingers"].cross(axes["palm"]))
                curled = Matrix.Translation(rest.translation) @ (curl @ rest.to_3x3().normalized()).to_4x4()
                now[bone.name] = now[up] @ self.rest[up].inverted() @ curled

    def grip(self, now):
        """Close the right hand around a prop, using the torch clip's fingers."""
        palm = self.match["hand_r"] @ self.rest["hand_r"].to_3x3().normalized()
        for bone in self.bones:
            name = bone.name
            if name.endswith("_r") and name.split("_")[0] in self.FINGERS and name in self.match:
                up = self.parent[name]
                place = (now[up] @ self.rest[up].inverted() @ self.rest[name]).translation
                turn = lambda key: self.fist[key].to_3x3().normalized() @ self.source_rest[key].to_3x3().normalized().transposed()
                # Finger rotation as seen from the source hand, replayed from this hand.
                hand = turn("hand_r") @ palm
                finger = turn(name) @ self.match[name] @ self.rest[name].to_3x3().normalized()
                now[name] = Matrix.Translation(place) @ (now["hand_r"].to_3x3().normalized() @ hand.transposed() @ finger).to_4x4()

    def move(self, now, name, matrix):
        """Set one bone and carry its children along."""
        change = matrix @ now[name].inverted()
        for bone in [self.rig.data.bones[name], *self.rig.data.bones[name].children_recursive]:
            now[bone.name] = change @ now[bone.name]

    def turn(self, now, name, rotation):
        place = now[name].translation
        self.move(now, name, Matrix.Translation(place) @ rotation.to_matrix().to_4x4() @ Matrix.Translation(-place) @ now[name])

    def reach(self, now, upper, lower, end, goal, pole=None, hold=None):
        keep = (hold or now[end].to_3x3().normalized()).to_4x4()
        a, b, c = (now[n].translation.copy() for n in (upper, lower, end))
        first, second = (b - a).length, (c - b).length
        line = goal - a
        span = min(max(line.length, abs(first - second) + .001), (first + second) * .9995)
        line.normalize()
        bend = pole if pole else b - a
        bend = (bend - line * bend.dot(line)).normalized()
        along = (first ** 2 - second ** 2 + span ** 2) / (2 * span)
        elbow = a + line * along + bend * math.sqrt(max(0, first ** 2 - along ** 2))
        self.turn(now, upper, (b - a).rotation_difference(elbow - a))
        self.turn(now, lower, (now[end].translation - now[lower].translation).rotation_difference(a + line * span - now[lower].translation))
        self.move(now, end, Matrix.Translation(now[end].translation) @ keep)

    def hand(self, side, fingers, palm):
        """Hand rotation that points the fingers and faces the palm as asked."""
        axes = hand_axes(self.rig, side)
        now = frame_of(axes["fingers"], axes["across"])
        sign = -1 if side == "r" else 1
        # palm = sign * fingers x across, so across = sign * palm x fingers
        return frame_of(fingers, palm.cross(fingers) * sign) @ now.transposed() @ self.rest["hand_" + side].to_3x3().normalized()


ARM_ROOM = .2


def hang(puppet, now, name, swing=0.):
    """Let one arm hang beside the hips; swing runs from -1 (back) to 1 (forward)."""
    sign = 1 if name == "l" else -1
    puppet.turn(now, f"clavicle_{name}", Quaternion((0, 1, 0), math.radians(4.5) * sign))
    shoulder = now[f"upperarm_{name}"].translation
    length = sum((puppet.rest[f"{a}_{name}"].translation - puppet.rest[f"{b}_{name}"].translation).length
                 for a, b in (("upperarm", "lowerarm"), ("lowerarm", "hand")))
    reach = length * (.982 - .035 * max(0, swing))
    across = sign * max(ARM_ROOM, abs(shoulder.x) + .015)
    drop = math.sqrt(max(.01, reach ** 2 - (across - shoulder.x) ** 2))
    angle = math.radians(5 + (22 if swing > 0 else 17) * swing)
    goal = Vector((across, shoulder.y - drop * math.sin(angle), shoulder.z - drop * math.cos(angle)))
    puppet.reach(now, f"upperarm_{name}", f"lowerarm_{name}", f"hand_{name}", goal, Vector((sign * .3, 1, 0)),
                 puppet.hand(name, Vector((-sign * .06, -.16 - .42 * swing, -1)), Vector((-sign, .22, 0))))


def stand(puppet, t, props):
    """Relaxed standing: weight on one leg, arms hanging, slow breathing.

    The library's idle clips are fighting stances, so only the walk comes from it.
    """
    now = {n: m.copy() for n, m in puppet.rest.items()}
    side = Vector((1, 0, 0))
    breath, sway = math.sin(math.tau * 2 * t), math.sin(math.tau * t)
    hips = now["pelvis"].copy()
    hips.translation += Vector((.016 + .005 * sway, .004 * sway, -.012))
    puppet.move(now, "pelvis", hips)
    puppet.turn(now, "pelvis", Quaternion((0, 1, 0), math.radians(1.6)))
    puppet.turn(now, "spine_01", Quaternion((0, 1, 0), math.radians(-1.8)))
    puppet.turn(now, "spine_03", Quaternion(side, math.radians(-.9 * breath)))
    puppet.turn(now, "neck_01", Quaternion(side, math.radians(.7 * breath)))
    for name, x, y, toe in (("l", .105, -.015, 9), ("r", -.095, .02, -12)):
        foot = puppet.rest[f"foot_{name}"]
        turned = Quaternion((0, 0, 1), math.radians(toe)).to_matrix() @ foot.to_3x3().normalized()
        puppet.reach(now, f"thigh_{name}", f"calf_{name}", f"foot_{name}",
                     Vector((x, foot.translation.y + y, foot.translation.z)), Vector((x * .8, -1, 0)), turned)
    for name in "lr":
        hang(puppet, now, name)
    puppet.relax(now)
    if props:
        puppet.grip(now)
    return now


def habit(name, puppet, now, t):
    """The one thing each person keeps doing, t running 0..1 over the loop."""
    up, side = Vector((0, 0, 1)), Vector((1, 0, 0))
    wave = lambda count, shift=0: math.sin(math.tau * (count * t + shift))
    chest = now["spine_03"].translation.copy()
    if name == "guard":
        look = math.radians(38) * math.tanh(2.2 * wave(1)) / math.tanh(2.2)
        for bone, share in (("spine_02", .15), ("neck_01", .35), ("head", .5)):
            puppet.turn(now, bone, Quaternion(up, look * share))
        goal = Vector((-ARM_ROOM - .01, chest.y - .24, now["pelvis"].translation.z + .06))
        puppet.reach(now, "upperarm_r", "lowerarm_r", "hand_r", goal, Vector((-.5, 1, -.3)),
                     puppet.hand("r", Vector((.12, -.62, -.78)), Vector((1, .1, .05))))
    elif name == "shopkeeper":
        puppet.turn(now, "spine_01", Quaternion(side, math.radians(7)))
        puppet.turn(now, "neck_01", Quaternion(side, math.radians(9)))
        puppet.turn(now, "head", Quaternion(side, math.radians(9)))
        goal = Vector((-.14 + .11 * wave(3), -.37 + .05 * wave(3, .25), now["pelvis"].translation.z + .09))
        puppet.reach(now, "upperarm_r", "lowerarm_r", "hand_r", goal, Vector((-.7, .5, -.6)),
                     puppet.hand("r", Vector((.25, -1, -.12)), Vector((0, 0, -1))))
    elif name == "student-phone":
        puppet.turn(now, "neck_01", Quaternion(side, math.radians(12)))
        puppet.turn(now, "head", Quaternion(side, math.radians(13)))
        goal = chest + Vector((-.055, -.25 + .004 * wave(1), -.055 + .006 * wave(2)))
        puppet.reach(now, "upperarm_r", "lowerarm_r", "hand_r", goal, Vector((-.55, .25, -1)),
                     puppet.hand("r", Vector((.35, -.45, .82)), Vector((.12, .85, .50))))
    elif name == "student-strap":
        puppet.turn(now, "head", Quaternion(up, math.radians(16) * math.tanh(2 * wave(1)) / math.tanh(2)))
        tug = max(0, wave(2)) ** 3
        goal = chest + Vector((.150, -.155, -.03 - .022 * tug))
        puppet.reach(now, "upperarm_l", "lowerarm_l", "hand_l", goal, Vector((.6, .2, -1)),
                     puppet.hand("l", Vector((-.45, -.10, .88)), Vector((-.15, .98, .05))))


def resample(frames, count):
    """The same loop in a different number of frames; the last source frame repeats the first."""
    result = []
    for index in range(count):
        at = index * (len(frames) - 1) / count
        first, share = int(at), at % 1
        a, b = frames[first], frames[first + 1]
        result.append({n: Matrix.Translation(a[n].translation.lerp(b[n].translation, share)) @
                       a[n].to_quaternion().slerp(b[n].to_quaternion(), share).to_matrix().to_4x4() for n in a})
    return result


def loosen(puppet, now, amount, apart, planted):
    """Hips turn with the leading leg, drop on the free side and settle over bent knees."""
    feet = {s: now[f"foot_{s}"].copy() for s in "lr"}
    hips = now["pelvis"].copy()
    hips.translation += Vector((.018 * amount * planted, 0, -.006 - .006 * amount))
    puppet.move(now, "pelvis", hips)
    twist, roll = math.radians(-5.5 * amount * apart), math.radians(3.2 * amount * planted)
    puppet.turn(now, "pelvis", Quaternion((0, 0, 1), twist))
    puppet.turn(now, "pelvis", Quaternion((0, 1, 0), -roll))
    puppet.turn(now, "spine_01", Quaternion((0, 1, 0), roll * 1.1))
    puppet.turn(now, "spine_02", Quaternion((0, 0, 1), -twist * 1.5))
    puppet.turn(now, "neck_01", Quaternion((0, 0, 1), twist * .5))
    for s, foot in feet.items():
        puppet.reach(now, f"thigh_{s}", f"calf_{s}", f"foot_{s}", foot.translation, Vector((0, -1, 0)), foot.to_3x3().normalized())


def animate(name, rig, rest, motion, clips, gait):
    puppet = Puppet(rig, rest)
    puppet.fist = motion["Idle_Torch_Loop"][0]
    props = name in ("guard", "student-phone")
    actions, pairs = {}, {}
    pairs["idle"] = [stand(puppet, i / 120, props) for i in range(121)]
    length, count, ease = gait
    source = resample(motion[clips["walk"]], count)
    pairs["walk"] = [puppet.pose(f, length) for f in [*source, source[0]]]
    stride = max(abs(now["foot_l"].translation.y - now["foot_r"].translation.y) for now in pairs["walk"])
    for now in pairs["walk"]:
        puppet.relax(now)
        apart = (now["foot_l"].translation.y - now["foot_r"].translation.y) / stride
        # Positive while the left foot carries the weight.
        planted = math.tanh((now["foot_r"].translation.z - now["foot_l"].translation.z) / .05)
        loosen(puppet, now, ease, -apart, planted)
        # The clip marches with bent arms, so swing them from the opposite foot instead.
        for side, swing in (("l", apart), ("r", -apart)):
            hang(puppet, now, side, swing * (.95 if ease < 1 else .72))
        if props:
            puppet.grip(now)
    speed, drift = plant(puppet, pairs["walk"])
    pairs["habit"] = [stand(puppet, i / 180, props) for i in range(181)]
    for index, now in enumerate(pairs["habit"]):
        habit(name, puppet, now, index / 180)
    for clip, poses in pairs.items():
        action = bpy.data.actions.new(clip)
        rig.animation_data_create()
        rig.animation_data.action = action
        last = {}
        for index, now in enumerate(poses):
            for bone in rig.pose.bones:
                up = puppet.parent[bone.name]
                local = puppet.rest[up].inverted() @ puppet.rest[bone.name] if up else puppet.rest[bone.name]
                base = (now[up] @ local if up else local).inverted() @ now[bone.name]
                turn = base.to_quaternion()
                if bone.name in last:
                    turn.make_compatible(last[bone.name])
                last[bone.name] = turn.copy()
                bone.rotation_mode = "QUATERNION"
                bone.rotation_quaternion = turn
                bone.keyframe_insert("rotation_quaternion", frame=index + 1)
                if bone.name == "pelvis":
                    bone.location = base.translation
                    bone.keyframe_insert("location", frame=index + 1)
        actions[clip] = action
    rig.animation_data.action = None
    for clip, action in actions.items():
        track = rig.animation_data.nla_tracks.new()
        track.name = clip
        track.strips.new(clip, 1, action)
        track.mute = True
    return actions, pairs, speed, drift


def plant(puppet, poses):
    """Move the part of each foot that touches the ground at one speed, so the root adds no slide."""
    count = len(poses) - 1
    place = lambda bone: np.array([poses[i][bone].translation for i in range(count)])
    ahead = lambda values: np.roll(values, -1) - values
    runs, contact = {}, {}
    for s in "lr":
        foot, ball = place(f"foot_{s}"), place(f"ball_{s}")
        low = np.minimum(foot[:, 2] - foot[:, 2].min(), ball[:, 2] - ball[:, 2].min()) < .012
        down = low & (ahead(foot[:, 1]) > .01)
        starts = [i for i in range(count) if down[i] and not down[i - 1]]
        runs[s] = max(([(i + k) % count for k in range(next(n for n in range(1, count + 1) if not down[(i + n) % count]))]
                       for i in starts), key=len)
        # The heel carries the weight until the ball of the foot lands.
        flat = ball[:, 2] - ball[:, 2].min() < .012
        contact[s] = np.where(flat, ahead(ball[:, 1]), ahead(foot[:, 1]))
    step = float(np.median(np.concatenate([contact[s][runs[s]] for s in "lr"])))
    worst, moves = 0, {}
    for s in "lr":
        track, run = place(f"foot_{s}"), runs[s]
        path = np.concatenate(([0], np.cumsum(step - contact[s][run])))
        run = [*run, (run[-1] + 1) % count]
        offset = np.zeros(count)
        offset[run] = path - path.mean()
        side = np.zeros(count)
        side[run] = track[run, 0].mean() - track[run, 0]
        worst = max(worst, float(np.abs(offset).max()))
        # Fade the correction out over the swing.
        rest_run = [(run[-1] + k) % count for k in range(1, count - len(run) + 1)]
        for k, i in enumerate(rest_run, 1):
            u = k / (len(rest_run) + 1)
            u = u * u * (3 - 2 * u)
            offset[i] = offset[run[-1]] * (1 - u) + offset[run[0]] * u
            side[i] = side[run[-1]] * (1 - u) + side[run[0]] * u
        moves[s] = (side, offset)
    goals = [{s: poses[i][f"foot_{s}"].translation + Vector((moves[s][0][i % count], moves[s][1][i % count], 0))
              for s in "lr"} for i in range(count + 1)]
    # Lower the hips just enough for both planted feet to stay in reach.
    limit = {s: sum((puppet.rest[f"{a}_{s}"].translation - puppet.rest[f"{b}_{s}"].translation).length
                    for a, b in (("thigh", "calf"), ("calf", "foot"))) * .995 for s in "lr"}
    dip = np.zeros(count)
    for i in range(count):
        for s in "lr":
            hip, goal = poses[i][f"thigh_{s}"].translation, goals[i][s]
            flat = (hip.x - goal.x) ** 2 + (hip.y - goal.y) ** 2
            dip[i] = max(dip[i], hip.z - goal.z - math.sqrt(max(0, limit[s] ** 2 - flat)))
    peak = np.array([max(dip[(i + k) % count] for k in range(-3, 4)) for i in range(count)])
    dip = np.array([np.mean([peak[(i + k) % count] for k in range(-3, 4)]) for i in range(count)])
    for i, now in enumerate(poses):
        lowered = now["pelvis"].copy()
        lowered.translation.z -= dip[i % count]
        puppet.move(now, "pelvis", lowered)
        for s in "lr":
            puppet.reach(now, f"thigh_{s}", f"calf_{s}", f"foot_{s}", goals[i][s])
    left = 0
    for s in "lr":
        foot, ball = place(f"foot_{s}"), place(f"ball_{s}")
        flat = ball[:, 2] - ball[:, 2].min() < .012
        rate = np.where(flat, ahead(ball[:, 1]), ahead(foot[:, 1]))[runs[s]]
        left = max(left, float(np.abs(rate - step).max()))
    print(f"walk: {step * FPS:.3f} m/s, corrected up to {worst * 100:.1f} cm, "
          f"hips down {dip.max() * 100:.1f} cm, slide now {left * 1000:.2f} mm per frame", flush=True)
    return step * FPS, left


# Export ------------------------------------------------------------------------------------

AXES = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def matrix_values(matrix):
    converted = AXES @ matrix @ AXES
    return [round(converted[row][column], 5) for column in range(4) for row in range(4)]


def export_babylon(name, rig, mesh, poses, speed, parts=None):
    """Babylon's own format: the project does not ship the glTF loader."""
    base_place = rig.matrix_world.translation
    bones = list(rig.data.bones)
    indices = {bone.name: index for index, bone in enumerate(bones)}
    stored = []
    for bone in bones:
        matrix = bone.parent.matrix_local.inverted() @ bone.matrix_local if bone.parent else bone.matrix_local
        stored.append(dict(name=bone.name, index=indices[bone.name],
                           parentBoneIndex=indices[bone.parent.name] if bone.parent else -1,
                           matrix=matrix_values(matrix)))
    ranges, keys, base = [], [[] for _ in bones], 0
    home = rig.matrix_world.inverted()
    for clip, frames in poses.items():
        for index, now in enumerate(frames):
            for bone in bones:
                matrix = now[bone.parent.name].inverted() @ now[bone.name] if bone.parent else home @ now[bone.name]
                keys[indices[bone.name]].append(dict(frame=base + index, values=matrix_values(matrix)))
        ranges.append({"name": clip, "from": base, "to": base + len(frames) - 1})
        base += len(frames) + 1
    for bone, all_keys in zip(stored, keys):
        kept = [k for i, k in enumerate(all_keys)
                if i in (0, len(all_keys) - 1) or k["values"] != all_keys[i - 1]["values"]
                or k["values"] != all_keys[i + 1]["values"]]
        bone["animation"] = dict(name=bone["name"], property="_matrix", framePerSecond=FPS,
                                 dataType=3, loopBehavior=1, keys=kept)
    native = []
    binary = bytearray()

    def pack(values, dtype):
        while len(binary) % 4:
            binary.append(0)
        offset = len(binary)
        binary.extend(np.asarray(values, dtype=dtype).tobytes())
        return [offset, len(values)]

    sources = [(title, obj, None) for title, obj in parts.items()] if parts is not None else [
        ("solid", mesh, 0), ("strands", mesh, 1)]
    for title, mesh, slot in sources:
        data = mesh.data
        data.calc_loop_triangles()
        groups = {group.index: indices[group.name] for group in mesh.vertex_groups if group.name in indices}
        uv_data = data.uv_layers["atlas"].data
        turn = mesh.matrix_world.to_3x3()
        positions, normals, uvs, faces, joints, weights, unique = [], [], [], [], [], [], {}
        for triangle in data.loop_triangles:
            if slot is not None and triangle.material_index != slot:
                continue
            for loop in triangle.loops:
                i = data.loops[loop].vertex_index
                normal = tuple(round(n, 3) for n in AXES.to_3x3() @ (turn @ data.corner_normals[loop].vector).normalized())
                key = (i, *(round(c, 5) for c in uv_data[loop].uv), normal)
                if key not in unique:
                    unique[key] = len(positions) // 3
                    vertex = data.vertices[i]
                    positions.extend(round(n, 5) for n in AXES @ (mesh.matrix_world @ vertex.co - base_place))
                    normals.extend(normal)
                    uvs.extend(key[1:3])
                    pulls = sorted(((g.weight, groups[g.group]) for g in vertex.groups
                                    if g.group in groups and g.weight > 0), reverse=True)[:4] or [(1, 0)]
                    total = sum(w for w, _ in pulls)
                    joints.extend([j for _, j in pulls] + [0] * (4 - len(pulls)))
                    weights.extend([round(w / total, 4) for w, _ in pulls] + [0] * (4 - len(pulls)))
                faces.append(unique[key])
        if faces:
            entry = dict(name=title, id=title, position=list(AXES @ base_place), rotation=[0, 0, 0],
                               scaling=[1, 1, 1], isVisible=True, isEnabled=True, positions=positions,
                               normals=normals, uvs=uvs, indices=faces, skeletonId=0, numBoneInfluencers=4,
                               matricesIndices=joints, matricesIndicesExpanded=True, matricesWeights=weights)
            if parts is not None:
                for key, dtype in (("positions", "<f4"), ("normals", "<f4"), ("uvs", "<f4"),
                                   ("indices", "<u4"), ("matricesIndices", "u1"), ("matricesWeights", "<f4")):
                    entry[key] = pack(entry[key], dtype)
                entry["morphs"] = {}
                if data.shape_keys:
                    basis, *shapes = data.shape_keys.key_blocks
                    for shape in shapes:
                        delta = [AXES.to_3x3() @ turn @ (shape.data[i].co - basis.data[i].co)
                                 for i, *_ in unique]
                        if any(d.length_squared > 1e-12 for d in delta):
                            entry["morphs"][shape.name] = pack(
                                [round(axis * 100000) for d in delta for axis in d], "<i2")
            native.append(entry)
    if parts is not None:
        (OUT / f"{name}.bin").write_bytes(binary)
    (OUT / f"{name}.babylon").write_text(json.dumps(dict(
        meshes=native, skeletons=[dict(name=name, id=0, bones=stored, ranges=ranges,
                                       metadata=dict(walkSpeed=round(speed, 4)))]),
        separators=(",", ":")), encoding="utf-8")


def export_person(name, rig, parts, poses, speed):
    export_babylon(name, rig, None, poses, speed, parts)


def face_bones(rig, left, right):
    """Place the eye pivots using world-space centres, with neutral forward axes."""
    activate(rig)
    inverse = rig.matrix_world.inverted()
    bpy.ops.object.mode_set(mode="EDIT")
    bones = rig.data.edit_bones
    head = bones["head"]
    look = bones.new("look")
    look.head, look.tail, look.roll = head.head, head.tail, head.roll
    look.parent = head
    for side, centre in (("l", left), ("r", right)):
        eye = bones.new("eye_" + side)
        eye.head = inverse @ Vector(centre)
        eye.tail = eye.head + Vector((0, 0, .015))
        eye.parent = look
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.vertex_groups.get("head") and not obj.vertex_groups.get("look"):
            obj.vertex_groups["head"].name = "look"


def build(name):
    spec = CAST[name]
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    PASSES.clear()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.scene.render.fps = FPS
    rest, motion = read_source(spec["clips"])

    detail = TargetService.get_default_macro_info_dict()
    detail.update(spec["macro"], race=spec["race"])
    body = HumanService.create_human(macro_detail_dict=detail)
    for target, weight in spec["face"].items():
        found = [p for p in (SOURCE / "mpfb/src/mpfb/data/targets").rglob("*.target.gz")
                 if p.name[:-10] in (target, "l-" + target, "r-" + target)]
        if not found:
            raise FileNotFoundError(target)
        for path in found:
            TargetService.load_target(body, str(path), weight=weight)
    lip, shape = philtrum(body)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    stem, limit, colour = spec["hair"]
    hair_file = find(f"{stem}.mhclo")
    plan = [(item, "Clothes") for item, *_ in spec["wear"]] + [
        (stem, "Hair"), ("low-poly", "Eyes"), (spec["brows"], "Eyebrows"), ("eyelashes01", "Eyelashes")]
    parts = {item: wear(body, item, kind) for item, kind in plan}

    skin = surface("skin", write("skin", skin_pixels(spec)), .52,
                   find("skin_male_african_middleage_NRM.png") if spec["macro"]["gender"] else None, skin=True)
    prepare(body, skin, BODY_TRIANGLES)
    for item, count, roughness, folds, colouring in spec["wear"]:
        path = find(f"{item}.mhclo")
        pixels = cloth_pixels(read(diffuse_of(path)), colouring)
        prepare(parts[item], surface(item, write(item, pixels), roughness, material_maps(path), folds=folds), count)
        if "shirt" in item or "tunic" in item:
            tighten(parts[item], shape)
    prepare(parts[stem], surface("hair", write("hair", hair_pixels(read(diffuse_of(hair_file)), colour)), .66,
                                 material_maps(hair_file), cut=True), limit)
    dark = tuple(min(c, .06) if name != "shopkeeper" else c * .55 for c in colour)
    prepare(parts[spec["brows"]], surface("brows", write("brows", hair_pixels(
        read(diffuse_of(find(f"{spec['brows']}.mhclo"))), dark)), .6, cut=True), 0)
    prepare(parts["eyelashes01"], surface("lashes", write("lashes", hair_pixels(
        read(diffuse_of(find("eyelashes01.mhclo"))), (.03, .026, .024))), .6, cut=True), 0)
    prepare(parts["low-poly"], surface("eyes", write("eyes", read(find("brown_eye.png"))), .12), 0)
    bpy.context.view_layer.update()

    # Where hair grows: darken the scalp below it, and the shaved jaw.
    head = bone_head(rig, "head")
    if spec.get("clear_face"):
        clear_face(parts[stem], lip, max(p.z for p in points(parts[spec["brows"]])))
    if spec.get("soft_edge"):
        paint(parts[stem], 1, hairline(parts[stem], spec["soft_edge"]))
    skin_points = points(body)
    cloud = KDTree(len(parts[stem].data.vertices))
    for index, point in enumerate(points(parts[stem])):
        cloud.insert(point, index)
    cloud.balance()
    marks = []
    for p in skin_points:
        scalp = 1 - smooth(.004, .017, cloud.find(p)[2]) if p.z > lip.z + .02 else 0
        jaw = smooth(lip.z + .012 + max(0, p.y - lip.y) * .35, lip.z - .012 + max(0, p.y - lip.y) * .35, p.z)
        jaw *= smooth(lip.z - .105, lip.z - .075, p.z) * smooth(lip.y + .135, lip.y + .10, p.y)
        mouth = math.hypot(p.x / .027, (p.z - lip.z + .020) / .011)
        jaw *= smooth(.9, 1.35, mouth)
        marks.append(max(scalp * spec["scalp"], jaw * spec["stubble"]))
    paint(body, 0, marks)
    # Sink the covered scalp a little, or the reduced skull pokes through the hair.
    inward = body.matrix_world.inverted().to_3x3()
    normals = [v.normal.copy() for v in body.data.vertices]
    for vertex, normal, p in zip(body.data.vertices, normals, skin_points):
        if p.z > lip.z + .045:
            away = (body.matrix_world.to_3x3() @ normal).normalized()
            vertex.co -= inward @ away * .009 * (1 - smooth(.004, .017, cloud.find(p)[2]))
    bends = [bone_head(rig, f"{b}_{s}") for b in ("lowerarm", "calf", "upperarm", "thigh") for s in "lr"]
    for item, _, _, folds, _ in spec["wear"]:
        if folds:
            paint(parts[item], 2, [max(1 - smooth(.04, .15, (p - b).length) for b in bends) for p in points(parts[item])])

    for inner, outer in (("punkduck_female_tight_jeans", "wdg_mycenaean_tunic"),
                         ("punkduck_male_classic_jeans", "namuhekam_male_polo_shirt"),
                         ("mindfront_male_trousers_2", "elvs_male_shirt_untucked_bd1")):
        if inner in parts and outer in parts:
            trim(parts[inner], min(p.z for p in points(parts[outer])) + .055)
    hips = bone_head(rig, "thigh_l").z
    global ARM_ROOM
    ARM_ROOM = max(abs(p.x) for item, *_ in spec["wear"] for p in points(parts[item])
                   if abs(p.z - hips) < .07 and abs(p.x) < .32) + .03

    extra = []
    if spec["moustache"]:
        extra += moustache(body, rig, lip, *spec["moustache"])
    hand = hand_axes(rig, "r")
    if name == "guard":
        cap = tree_of(parts["mindfront_patrol_cap"])
        centre = head + Vector((0, -.01, .07))
        inverse = parts[stem].matrix_world.inverted()
        for vertex, point in zip(parts[stem].data.vertices, points(parts[stem])):
            away = point - centre
            hit = cap.ray_cast(centre, away.normalized())[0]
            if hit and away.length > (hit - centre).length * .93:
                vertex.co = inverse @ (centre + away.normalized() * (hit - centre).length * .93)
        extra += guard_kit(rig, parts)
        extra.append(held(SOURCE / "torch" / "torch.glb", rig, (.05, .05, .055), .4, .165, "across", hand, (.085, .032, .02)))
    elif name == "student-phone":
        extra.append(held(SOURCE / "phone" / "phone.glb", rig, (.03, .032, .04), .18, .152, "fingers", hand, (.105, .026, .0)))
    elif name == "student-strap":
        extra += backpack(rig, parts["namuhekam_male_polo_shirt"])

    everything = [body, *parts.values(), *extra]
    floor = min(p.z for obj in everything for p in points(obj))
    top = max(p.z for p in points(parts[stem]))
    for obj in everything:
        print(f"  {obj.name}: {triangles(obj)}", flush=True)
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = world
        activate(obj)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    activate(rig)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    activate(*everything)
    bpy.ops.object.join()
    mesh = bpy.context.view_layer.objects.active
    mesh.name = name
    print(f"{name}: {triangles(mesh)} triangles, {top - floor:.3f} m tall", flush=True)
    bake(name, mesh, head.z - .03)
    mesh.location.z -= floor
    rig.location.z -= floor
    bpy.context.view_layer.update()

    actions, poses, speed, _ = animate(name, rig, rest, motion, spec["clips"], spec["gait"])
    export_babylon(name, rig, mesh, poses, speed)
    for modifier in list(mesh.modifiers):
        mesh.modifiers.remove(modifier)
    mesh.modifiers.new("rig", "ARMATURE").object = rig
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (rig, mesh):
        obj.select_set(True)
    for track in rig.animation_data.nla_tracks:
        track.mute = False
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / f"{name}.glb"), use_selection=True, export_materials="EXPORT",
        export_animation_mode="NLA_TRACKS", export_morph=False, export_all_influences=False,
        export_image_format="WEBP", export_image_quality=80)


if __name__ == "__main__":
    failed = []
    for name in names:
        # Starts are expensive on the shared lock, so one person's fault must not cost the others.
        try:
            build(name)
        except Exception:
            traceback.print_exc()
            failed.append(name)
    if failed:
        raise SystemExit(f"failed: {', '.join(failed)}")
