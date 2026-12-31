"""Round trip the shipped rest meshes through Blender, retaining skeletons, UV seams and facial actions."""
import base64
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from kabir_model import TINT, pieces, curls

source, out, samples, width, *names = sys.argv[sys.argv.index("--") + 1:]
source, out = Path(source), Path(out)
AXES = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
# Eye line and cornea in the rig's rest frame. Last four columns are millimetres
# of outer brow lift, brow ridge projection, cheek projection and jaw width.
FEATURES = {
    "kabir": (1.737, -.153, 1.1, 2.2, 1.9, -1.8),
    "student-strap": (1.737, -.153, 1.7, 2.35, 1.5, 2.6),
    "ira": (1.3996, -.120, 1.8, .85, 1.7, -.55),
    "ira-father": (1.5902, -.136, -.9, 1.1, 1.55, 1.35),
    "guard": (1.6329, -.142, 2.1, 2.4, 1.4, 1.5),
    "student-phone": (1.451, -.124, 1.15, 1.15, 1.3, -.6),
    "shopkeeper": (1.5585, -.137, -1.2, 1.95, 2.0, 1.0),
}


def sculpt(points, name):
    """A continuous displacement field keeps hair, mouth corners and skin together."""
    eye, front, arch, brow, cheek, jaw = FEATURES[name]
    x, h, z = (points - [0, eye, front]).T * 1000
    u = np.abs(x)
    def brush(cx, cy, w, r):
        return np.exp(-((u-cx)/w)**2 - ((h-cy)/r)**2)
    mask = np.clip((56-z)/28, 0, 1) * np.clip((z+50)/17, 0, 1)
    mask *= np.clip((h+135)/19, 0, 1) * np.clip((70-h)/20, 0, 1)
    side = np.tanh(x/17)
    brow_line = brush(30, 16, 25, 9)
    corner = brush(23, -68, 11, 8)
    # Keep a quiet resting expression. Dynamically driven eyelids still meet.
    dx = side * (jaw*brush(53, -73, 25, 32) + .55*brush(15, -39, 9, 9))
    dx += .72*brush(0, -38, 13, 21)
    dy = brow_line * (arch*np.tanh((u-25)/12) + .77*side)
    dy += (.68*side - .22)*corner
    dz = -brow*brow_line - cheek*brush(42, -23+side, 18, 15)
    dz += .76*brush(32, -10, 14, 4.6) + .85*brush(31, -47, 8, 19)
    dz -= 1.4*brush(0, -98, 20, 16) + .65*brush(8, -65, 13, 8)
    dz += .65*brush(0, -83, 14, 5) - .85*brush(0, -40, 10, 8)
    if name == "kabir":
        # Taper the lower jaw and relax the gap between the lips.
        dy += 1.1*brush(4,-74,23,5) - .7*brush(4,-65,21,4)
        dz -= .9*brush(0,-74,18,4)
        dx -= .9*side*brush(46,-91,18,15)
    if name == "ira":
        dy += .65*brush(44, 0, 11, 8)
        dz -= .9*brush(37,-19,20,10)
    if name == "ira-father":
        # Rigid bridge and eye sockets sit beneath the glasses.
        mask *= np.clip((np.abs(h)-15)/9, 0, 1)
    return points + np.column_stack((dx, dy, dz))*mask[:, None]*.001


def normal_field(p, n, name):
    # Inverse transpose of the sculpt Jacobian. Preserve the original split normals.
    axes = np.identity(3)*.0001
    j = np.stack([(sculpt(p+d, name) - sculpt(p-d, name))/.0002 for d in axes], axis=1)
    result = (np.linalg.inv(j) @ n[:, :, None])[:, :, 0]
    return result / np.maximum(np.linalg.norm(result, axis=1, keepdims=True), 1.e-8)


def rig_matrix(values):
    return AXES @ Matrix(np.reshape(values, (4, 4)).T.tolist()) @ AXES


def armature(name, bones):
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    matrices = []
    for item in bones:
        parent = item["parentBoneIndex"]
        rest = rig_matrix(item["matrix"])
        bone = data.edit_bones.new(item["name"])
        if parent >= 0:
            rest = matrices[parent] @ rest
            bone.parent = data.edit_bones[bones[parent]["name"]]
        matrices.append(rest)
        bone.tail = (0, .055, 0)
        bone.matrix = rest
        bone.length = .04
    bpy.ops.object.mode_set(mode="OBJECT")
    for item in bones:
        bone = rig.pose.bones[item["name"]]
        pose = rig_matrix(item["animation"]["keys"][0]["values"])
        bone.matrix_basis = rig_matrix(item["matrix"]).inverted() @ pose
    data.display_type = 'STICK'
    return rig


def material(name, part, packed):
    mat = bpy.data.materials.new(part)
    tree = mat.node_tree
    def node(kind, x, y):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = x, y
        return n
    link = tree.links.new
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    if part in TINT:
        color, gloss = TINT[part]
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = gloss
        if part == "curls":
            bsdf.inputs["Specular IOR Level"].default_value = .09
        return mat
    prefix = name + "-" + (part + "-" if packed else "")
    def tex(key, y):
        n = node("TexImage", -1030, y)
        n.image = bpy.data.images.load(str(out/(prefix + key + ".webp")), check_existing=True)
        if key != "colour":
            n.image.colorspace_settings.name = "Non-Color"
        if not n.image.packed_file:
            n.image.pack()
        return n
    colour, surface, normal = tex("colour", 430), tex("surface", 100), tex("normal", -230)
    channels = node("SeparateColor", -730, 100)
    link(surface.outputs[0], channels.inputs[0])
    cavity = node("MixRGB", -460, 440)
    cavity.blend_type = "MULTIPLY"
    cavity.inputs[0].default_value = .34
    link(colour.outputs[0], cavity.inputs[1])
    link(channels.outputs[0], cavity.inputs[2])
    link(cavity.outputs[0], bsdf.inputs["Base Color"])
    link(channels.outputs[1], bsdf.inputs["Roughness"])
    bend = node("NormalMap", -720, -210)
    bend.inputs[0].default_value = .72
    link(normal.outputs[0], bend.inputs["Color"])
    link(bend.outputs[0], bsdf.inputs["Normal"])
    if part == "strands":
        link(colour.outputs[1], bsdf.inputs["Alpha"])
        bsdf.inputs["Specular IOR Level"].default_value = .16
        bsdf.inputs["Sheen Weight"].default_value = .018
    elif part == "eyes":
        bsdf.inputs["Coat Weight"].default_value = .66
        bsdf.inputs["Coat Roughness"].default_value = .075
        bsdf.inputs["IOR"].default_value = 1.38
    elif part == "glass":
        bsdf.inputs["Alpha"].default_value = .085
    else:
        softness = node("Math", -455, -30)
        softness.operation = "MULTIPLY"
        softness.inputs[1].default_value = .15
        link(channels.outputs[2], softness.inputs[0])
        link(softness.outputs[0], bsdf.inputs["Subsurface Weight"])
        bsdf.inputs["Subsurface Scale"].default_value = .00155
        bsdf.inputs["Subsurface Radius"].default_value = (1., .46, .24)
        # Physical scale on the deformed surface, kept off the eyes and clothing.
        skin = node("TexNoise", -1100, -620)
        coords = node("TexCoord", -1400, -630)
        link(coords.outputs["Object"], skin.inputs["Vector"])
        skin.inputs["Scale"].default_value = 1560
        skin.inputs["Detail"].default_value = 2.3
        pore = node("Bump", -435, -410)
        pore.inputs["Distance"].default_value = .00016
        link(channels.outputs[2], pore.inputs["Strength"])
        link(skin.outputs["Fac"], pore.inputs["Height"])
        link(bend.outputs[0], pore.inputs["Normal"])
        link(pore.outputs[0], bsdf.inputs["Normal"])
    return mat


def brow_shape(p, faces, name):
    """Thicken the inner brows on their own islands without moving the lashes."""
    eye, front = FEATURES[name][:2]
    neighbours = {}
    for ids in faces:
        for vertex in ids:
            neighbours.setdefault(vertex, set()).update(ids)
    while neighbours:
        todo = [next(iter(neighbours))]
        component = []
        while todo:
            index = todo.pop()
            if index in neighbours:
                component.append(index)
                todo.extend(neighbours.pop(index))
        group = p[component]
        lo, hi = group.min(axis=0), group.max(axis=0)
        if not (.032 < hi[0]-lo[0] < .061 and eye+.008 < hi[1] < eye+.029
                and lo[1] > eye-.003 and hi[2] < front+.05):
            continue
        x = np.abs(group[:, 0])
        # Fit the brow arch before increasing its thickness, so the tail remains tapered.
        centre = np.polyval(np.polyfit(x, group[:, 1], 3), x)
        shape = np.clip((.058-x)/.033, 0, 1)
        scale = {"ira-father": 1.85, "student-strap": .86, "kabir": .96, "ira": .32}.get(name, .6)
        group[:, 1] += (group[:, 1]-centre)*scale*shape
        group[:, 2] -= .00045*shape
        p[component] = np.round(group, 5)


def part_mesh(name, m, blob, rig, bones):
    packed = blob is not None
    def attr(key, size, dtype="<f4"):
        if packed:
            start, count = m[key]
            a = np.frombuffer(blob, dtype=dtype, count=count, offset=start)
        else:
            a = np.array(m[key], dtype=dtype)
        return a.reshape(-1, size)
    p, n = attr("positions", 3), attr("normals", 3)
    uv, faces = attr("uvs", 2), attr("indices", 3, "<u4")
    joints, weights = attr("matricesIndices", 4, "u1"), attr("matricesWeights", 4)
    original = p.astype(float)
    if m["name"] not in ("eyes", "glass") and m["name"] not in TINT:
        p[:] = np.round(sculpt(original, name), 5)
        n[:] = np.round(normal_field(original, n, name), 5)
    if m["name"] == "strands":
        brow_shape(p, faces, name)
    if not packed:
        for key, array in [("positions", p), ("normals", n)]:
            m[key] = array.astype(float).round(5).ravel().tolist()
    # Weld export splits, retaining atlas coordinates and authored normals per loop.
    xyz, first, mapping = np.unique(p, axis=0, return_index=True, return_inverse=True)
    if m["name"] == "strands":
        # Coincident hair cards can have different opacity masks on either side.
        xyz = p
        first = mapping = np.arange(len(p))
    mesh = bpy.data.meshes.new(m["name"])
    triangles = mapping.reshape(-1)[faces]
    keep = np.all(triangles != np.roll(triangles, 1, axis=1), axis=1)
    _, unique = np.unique(np.sort(triangles, axis=1), axis=0, return_index=True)
    keep &= np.isin(np.arange(len(faces)), unique)
    faces = faces[keep]
    mesh.from_pydata(xyz[:, [0, 2, 1]].tolist(), [], triangles[keep].tolist())
    mesh.update()
    if mesh.validate(verbose=True):
        raise ValueError("Invalid mesh after welding: " + m["name"])
    layer = mesh.uv_layers.new(name="atlas")
    loops = faces.ravel()
    layer.data.foreach_set("uv", uv[loops].ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.normals_split_custom_set(n[loops][:, [0, 2, 1]].tolist())
    obj = bpy.data.objects.new(m["name"], mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material(name, m["name"], packed))
    obj.parent = rig
    groups = [obj.vertex_groups.new(name=b["name"]) for b in bones]
    for i, j in enumerate(first):
        for joint, weight in zip(joints[j], weights[j]):
            if weight > 0:
                groups[joint].add([i], float(weight), 'REPLACE')
    if m.get("morphs"):
        obj.shape_key_add(name="Basis")
        for label, (offset, count) in m["morphs"].items():
            delta = np.frombuffer(blob, "<i2", count, offset).reshape(-1, 3)
            key = obj.shape_key_add(name=label, from_mix=False)
            key.data.foreach_set("co", (xyz+delta[first]/100000)[:, [0, 2, 1]].astype("f").ravel())
            key.value = {"stern": .61, "half-smile": .19, "suspicious": .11}.get(label, 0)
    obj.modifiers.new("Motion", "ARMATURE").object = rig
    if m["name"] in ("frames","curls"):
        obj.modifiers.new("Smooth contours", "SUBSURF").render_levels = 1
    if m["name"] in ("face", "eyes", "solid"):
        sub = obj.modifiers.new("Portrait detail", "SUBSURF")
        sub.levels = sub.render_levels = 2
        sub.use_custom_normals = True
        sub.uv_smooth = 'PRESERVE_BOUNDARIES'
    return p.copy(), n.copy(), faces.copy()

def comb(name, strand_mesh, rand):
    """Use the actual outer scalp as a guide for locks growing back from the temples."""
    if name == "guard":
        return
    vertices, _, faces = strand_mesh
    eye, front = FEATURES[name][:2]
    crown = Vector((0, eye+.028, front+.094))
    scalp = BVHTree.FromPolygons(vertices.tolist(), faces.tolist(), all_triangles=True)
    for _ in range(160):
        az = rand.uniform(-1.46, 1.46)
        elevation = rand.uniform(.18, 1.39)
        reach = rand.uniform(.021, .043)
        turn = -.62 if name == "student-strap" else .4*math.sin(az)
        lift = rand.uniform(.0008, .003 if name == "ira" else .008)
        for _ in range(13):
            a = az + rand.gauss(0, .027)
            e = elevation + rand.gauss(0, .034)
            axis = Vector((math.sin(a)*math.cos(e), math.sin(e), -math.cos(a)*math.cos(e)))
            root = scalp.ray_cast(crown + axis*.21, -axis, .17)[0]
            if root is None or root.y < eye+.037:
                continue
            flow = Vector((turn + rand.uniform(-.09, .09), .37, 1.))
            tangent = (flow - axis*axis.dot(flow)).normalized()
            length = reach * rand.uniform(.82, 1.12)
            tip = root + tangent*length - axis*(length**2/.19)
            bend = root.lerp(tip,.49)+axis*(lift+rand.uniform(0,.002))
            yield root-axis*.00026, bend, tip


def fibres(name, rig, meshes, skeleton):
    """Root short flyaways in the actual hair cards. Export guides in 0.1 mm units."""
    rand = random.Random(317 + sum(map(ord, name)))
    eye, front = FEATURES[name][:2]
    records = []
    curve = bpy.data.curves.new("Groom", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = .00009
    curve.bevel_resolution = 0
    hair = bpy.data.materials.new("Warm dark hair")
    shader = next(n for n in hair.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (.017, .011, .008, 1)
    shader.inputs["Roughness"].default_value = .51
    curve.materials.append(hair)
    if name == "ira-father":
        silver = hair.copy()
        silver.name = "Silver at the chin"
        grey = next(n for n in silver.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        grey.inputs["Base Color"].default_value = (.33,.31,.26,1.)
        curve.materials.append(silver)
    def guide(points, width, include):
        if include:
            records.append([round(v*10000) for pt in points for v in pt])
        spline = curve.splines.new("POLY")
        if name == "ira-father" and points[0].y < eye-.075:
            spline.material_index = int(rand.random() < (.49 if abs(points[0].x)<.031 else .095))
        spline.points.add(2)
        for pt, co, radius in zip(spline.points, points, (.95, .75, .08)):
            pt.co = (*[co[i] for i in (0, 2, 1)], 1.)
            pt.radius = radius*width

    for points in comb(name, meshes["strands"], rand):
        guide(points, 1.38, rand.random() < .67)
    if name == "kabir":
        def locks(path, u, v):
            for strand in range(5):
                shift = u*rand.uniform(-.004,.004) + v*rand.uniform(-.004,.004)
                for j in range(0,12,3):
                    guide([path[k]+shift for k in [j,j+1,j+3]], 1.2, strand < 2)
        curls(random.Random(813), locks)
    if name == "ira":
        for sign in (-1,1):
            for strand in range(27):
                lateral = rand.gauss(0,.00092)
                length = rand.uniform(.7,1.1)
                line = []
                for j in range(9):
                    t = j/8*length
                    line.append(Vector((sign*(.045+.026*t+.004*math.sin(5*t)+lateral),
                                        eye+.077-.135*t, front+.023+.015*t-.013*math.sin(4*t)+lateral)))
                for j in range(0,8,2):
                    guide(line[j:j+3],1.07,True)
    for part in ["strands", "face" if "face" in meshes else "solid"]:
        beard = part != "strands"
        if beard and name not in ("student-strap", "kabir", "guard", "shopkeeper", "ira-father"):
            continue
        p, normals, faces = meshes[part]
        candidates = []
        areas = []
        for tri in faces:
            a, b, c = p[tri]
            x, y, z = (a+b+c)/3 - [0, eye, front]
            if beard:
                if not (-.104 < y < -.037 and z < .043 and abs(x) < .060):
                    continue
                if y > -.083 and abs(x) < .030:
                    continue
                if y > -.081 + .70*abs(x):
                    continue
            elif y < .044 or name == "guard":
                continue
            candidates.append(tri)
            areas.append(float(np.linalg.norm(np.cross(b-a, c-a))))
        if not candidates:
            continue
        full = beard and name == "ira-father"
        for tri in rand.choices(candidates, weights=areas, k=(7400 if full else 1950) if beard else 3400):
            a, b, c = p[tri]
            u, v = rand.random(), rand.random()
            if u+v > 1:
                u, v = 1-u, 1-v
            root = Vector(a + u*(b-a) + v*(c-a))
            normal = Vector(normals[tri].mean(axis=0)).normalized()
            radial = (root - Vector((0, eye+.028, front+.102))).normalized()
            if normal.dot(radial) < 0:
                normal.negate()
            if beard:
                if normal.z > .2 or normal.y > .55:
                    continue
                length = rand.uniform(.0007, .0021)
                if full:
                    length = rand.uniform(.008,.019) * (1.3 - abs(root.x)*9)
                aim = Vector((rand.uniform(-.34, .34), -.83, -.2))
                lift = length*.37
            else:
                if normal.dot(radial) < .12:
                    continue
                length = rand.uniform(.013, .036)
                aim = Vector((-.74 if name == "student-strap" else root.x*4, -.21, 1.))
                aim.x += rand.uniform(-.29, .29)
                aim -= normal * aim.dot(normal)
                lift = rand.uniform(.0006, .003 if name == "ira" else .0078)
            end = root + aim.normalized()*length + normal*(lift*.21)
            middle = root.lerp(end, .52) + normal*lift
            points = (root - normal*.00018, middle, end)
            guide(points, 2.4 if full else 1., rand.random() < .56)
    obj = bpy.data.objects.new("Hair and stubble guides", curve)
    bpy.context.collection.objects.link(obj)
    bone_name = "look" if rig.data.bones.get("look") else "head"
    obj.parent, obj.parent_type, obj.parent_bone = rig, 'BONE', bone_name
    rest = rig.data.bones[bone_name]
    obj.matrix_parent_inverse = (rest.matrix_local @ Matrix.Translation((0, rest.length, 0))).inverted()
    skeleton["metadata"]["fibres"] = base64.b64encode(np.asarray(records, "<i2").tobytes()).decode("ascii")


def portrait(name, rig):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 20
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 6
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(width)*5//4
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out/(name + ".png"))
    scene.world = bpy.data.worlds.new("Window light")
    scene.world.color = (.21, .25, .29)
    bpy.context.view_layer.update()
    head = rig.pose.bones["head"]
    eye, front = FEATURES[name][:2]
    centre = head.matrix @ head.bone.matrix_local.inverted() @ Vector((0, front+.04, eye-.034))
    def aim(obj, offset):
        obj.location = centre+Vector(offset)
        obj.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
    camera = bpy.data.cameras.new("85mm")
    camera.lens = 85
    camera.clip_start = .02
    scene.camera = bpy.data.objects.new("Portrait", camera)
    bpy.context.collection.objects.link(scene.camera)
    aim(scene.camera, (.22, -.95, .047))
    for label, pos, energy, size, colour in [
            ("Window", (-.66, -.81, .59), 35, .74, (1., .84, .69)),
            ("Sky", (.65, -.68, .36), 14, 1., (.69, .83, 1.)),
            ("Hair light", (.34, .55, .61), 18, .52, (1., .86, .68))]:
        light = bpy.data.lights.new(label, 'AREA')
        light.energy, light.size, light.color = energy, size, colour
        lamp = bpy.data.objects.new(label, light)
        bpy.context.collection.objects.link(lamp)
        aim(lamp, pos)
    scene.view_settings.look = "AgX - Medium High Contrast"
    graph = bpy.context.evaluated_depsgraph_get()
    counts = {}
    for obj in scene.objects:
        if obj.type in ("MESH", "CURVE"):
            evaluated = obj.evaluated_get(graph)
            data = evaluated.to_mesh()
            counts[obj.name] = len(data.loop_triangles)
            evaluated.to_mesh_clear()
    (out/(name+".json")).write_text(json.dumps(counts, indent=2))
    print(name, "evaluated triangles", sum(counts.values()), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(source.parent/(name+".blend")), compress=True)
    bpy.ops.render.render(write_still=True)


def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    asset = source / (("student-strap" if name == "kabir" else name)+".babylon")
    data = json.loads(asset.read_bytes())
    skeleton = data["skeletons"][0]
    if name == "kabir":
        skeleton["name"] = name
        data["meshes"].extend(pieces(source.parent.parent, data["meshes"][0], skeleton["bones"]))
    binary = asset.with_suffix(".bin")
    blob = bytearray(binary.read_bytes()) if binary.exists() else None
    rig = armature(name, skeleton["bones"])
    meshes = {m["name"]: part_mesh(name, m, blob, rig, skeleton["bones"]) for m in data["meshes"]}
    fibres(name, rig, meshes, skeleton)
    if name == "kabir":
        blob = bytearray()
        for m in data["meshes"]:
            for field, kind in (("positions","<f4"),("normals","<f4"),("indices","<u4"),
                                ("uvs","<f4"),("matricesWeights","<f4"),("matricesIndices","u1")):
                values = np.asarray(m[field], dtype=kind)
                m[field] = [len(blob), len(values)]
                blob.extend(values.tobytes())
            m["morphs"] = {}
    if blob is not None:
        (out/(name+".bin")).write_bytes(blob)
    (out/(name+".babylon")).write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    portrait(name, rig)


for actor in names:
    build(actor)

