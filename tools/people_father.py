"""Build Ira's father through the shared people pipeline."""
from pathlib import Path
import sys

NAME = "ira-father"
PACK = "https://static.makehumancommunity.org/assets/assetpacks"
SOURCES = (
    ("Male polo shirt", "namuhekam", "CC0-1.0", f"{PACK}/shirts01.html"),
    ("Male trouser", "Elvaerwyn", "CC-BY-4.0", f"{PACK}/pants02.html"),
    ("Male flip flop sandals 1", "Elvaerwyn", "CC-BY-4.0", f"{PACK}/shoes02.html"),
    ("Glasses Frames 01", "spamrakuen / The Base Mesh", "CC0-1.0", f"{PACK}/glasses01.html"),
    ("ARKit face units", "Mika Suominen", "CC0-1.0", f"{PACK}/faceunits01.html"),
    ("Skin Male African Middleage", "Mindfront", "CC0-1.0", f"{PACK}/skins02.html"),
)

def build():
    import math
    import random
    from zipfile import ZipFile
    import bpy
    import bmesh
    import numpy as np
    from mathutils import Quaternion, Vector
    from mathutils.kdtree import KDTree
    import people_blender as p

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    detail = p.TargetService.get_default_macro_info_dict()
    detail.update(gender=1., age=.815, weight=.79, muscle=.22, height=.50,
                  race=dict(caucasian=.38, asian=.37, african=.25))
    body = p.HumanService.create_human(macro_detail_dict=detail)
    targets = {"head-rectangular": .17, "cheek-volume-incr": .37, "eye-bag-incr": .86,
               "eye-bag-height-incr": .28, "eye-eyefold-down": .28, "eye-height1-decr": .16,
               "nose-scale-horiz-incr": .28, "chin-width-incr": .11, "neck-double-incr": .42,
               "stomach-pregnant-incr": .42, "stomach-tone-decr": .27}
    for path in (p.SOURCE / "mpfb/src/mpfb/data/targets").rglob("*.target.gz"):
        key = path.name[:-10].removeprefix("l-").removeprefix("r-")
        if key in targets:
            p.TargetService.load_target(body, str(path), weight=targets[key])

    lip, skin_fit = p.philtrum(body)
    rig = p.HumanService.add_builtin_rig(body, "game_engine")
    wear = (
        ("namuhekam_male_polo_shirt", "shirts01", 3800, (.78, .81, .80), .17),
        ("elvs_male_trouser", "pants02", 3700, (.14, .15, .17), .55),
        ("elvs_male_flip_flop_sandals1", "shoes02", 1850, (.165, .105, .072), 0),
    )

    def asset(stem, folder, kind):
        path = p.find(stem + ".mhclo", folder)
        obj = p.HumanService.add_mhclo_asset(str(path), body, asset_type=kind,
                                              subdiv_levels=0, material_type="GAMEENGINE")
        return obj, path

    print("Fitting clothes and optical frames", flush=True)
    garments = [asset(stem, folder, "Clothes") for stem, folder, *_ in wear]
    frames, _ = asset("spamrakuen_tbm_glasses_frames_01", "glasses01", "Clothes")
    eyes, _ = asset("low-poly", "system", "Eyes")
    brows, brow_path = asset("eyebrow006", "system", "Eyebrows")
    lashes, lash_path = asset("eyelashes01", "system", "Eyelashes")
    print("Preparing skin and face targets", flush=True)
    skin = p.skin_pixels(dict(skins=(("middleage_lightskinned_male_diffuse2", .26),
                                     ("old_lightskinned_male_diffuse2", .31),
                                     ("skin_male_african_middleage", .43)),
                              skin_gain=(1.035, 1., .96), warmth=.89))
    skin_material = p.surface("skin", p.write("father-skin", skin), .5,
                              p.find("skin_male_african_middleage_NRM.png"), skin=True, skin_detail=True)
    units = {
        "blink": (("eyeBlinkLeft", 1.), ("eyeBlinkRight", 1.)),
        "lids-down": (("eyeBlinkLeft", .24), ("eyeBlinkRight", .24)),
        "open": (("jawOpen", .46),),
        "stern": (("browDownLeft", .52), ("browDownRight", .52), ("mouthFrownLeft", .22), ("mouthFrownRight", .22)),
    }
    with ZipFile(p.SOURCE / "faceunits01" / "faceunits01.zip") as archive:
        for name, targets in units.items():
            vectors = np.zeros((len(body.data.vertices), 3), dtype=np.float32)
            for target, amount in targets:
                source = archive.read(f"targets/faceunits/{target}.target").decode()
                shape = p.TargetService.target_string_to_shape_key(source, target, body)
                basis = body.data.shape_keys.reference_key
                for i in range(len(vectors)):
                    vectors[i] += tuple((shape.data[i].co - basis.data[i].co) * amount)
                body.shape_key_remove(shape)
            body.data.attributes.new("father-" + name, "FLOAT_VECTOR", "POINT").data.foreach_set(
                "vector", vectors.ravel())
    p.prepare(body, skin_material, 0)
    for (garment, path), (stem, _, limit, colour, folds) in zip(garments, wear):
        pixels = p.cloth_pixels(p.read(p.diffuse_of(path)), colour)
        normal = p.material_maps(path)
        if stem == "namuhekam_male_polo_shirt":
            pixels[..., :3] = pixels[..., :3] * .21 + np.array(colour) * .79
            normal = None
        p.prepare(garment, p.surface(stem, p.write(stem, pixels), .8, normal, folds=folds), limit)
    shirt, trousers, sandals = (obj for obj, _ in garments)
    inverse_shirt = shirt.matrix_world.inverted()
    for vertex, point in zip(shirt.data.vertices, p.points(shirt)):
        if abs(point.x) < .105 or point.z < 1.23:
            continue
        near, normal, _, _ = skin_fit.find_nearest(point)
        if near is None:
            continue
        clearance = (point - near).dot(normal)
        if clearance < .007:
            vertex.co = inverse_shirt @ (point + normal * min(.018, .007 - clearance))
    silver = p.surface("spectacle-frame", (.31, .30, .29), .29)
    p.prepare(frames, silver, 2200)
    p.prepare(eyes, p.surface("eyes", p.write("brown-eye", p.read(p.find("brown_eye.png"))), .16), 0)
    print("Fitting eye pivots and lenses", flush=True)
    eye_centres = {}
    for side, sign in (("l", 1), ("r", -1)):
        coords = [v for v in p.points(eyes) if sign * v.x > 0]
        eye_centres[side] = Vector([(min(v[i] for v in coords) + max(v[i] for v in coords)) / 2
                                    for i in range(3)])
    p.face_bones(rig, eye_centres["l"], eye_centres["r"])
    eyes.vertex_groups.clear()
    for side, sign in (("l", 1), ("r", -1)):
        eyes.vertex_groups.new(name="eye_" + side).add(
            [i for i, v in enumerate(p.points(eyes)) if sign * v.x > 0], 1., "REPLACE")
    for group in list(frames.vertex_groups):
        frames.vertex_groups.remove(group)
    frames.vertex_groups.new(name="look").add(list(range(len(frames.data.vertices))), 1., "REPLACE")
    # Refine the thick source rims to a small metal profile. Two closed
    # outlines preserve the proportions of the fitted source frame.
    frame_vertices = p.points(frames)
    front_y = min(v.y for v in frame_vertices)
    frame_bvh = p.tree_of(frames)
    lenses_vertices, lenses_faces, lenses_uvs = [], [], []
    metals = []
    for side in ("l", "r"):
        eye = eye_centres[side]
        centre = Vector((eye.x * 1.13, front_y + .008, eye.z - .001))
        line, normals = [], []
        offset = len(lenses_vertices)
        lenses_vertices.append(centre + Vector((0, .0002, 0)))
        lenses_uvs.append((.5, .5))
        for i in range(64):
            angle = math.tau * i / 64
            x, z = math.cos(angle), math.sin(angle)
            shape = max(abs(x), abs(z)) ** -.49
            polar = Vector((x * .025 * shape, 0, z * .0167 * shape))
            point = centre + polar
            point.y += .0038 * abs(point.x) / .057
            line.append(point)
            normals.append(Vector((0, -1, 0)))
            lenses_vertices.append(point + Vector((0, .0014, 0)))
            lenses_uvs.append((.5 + .49 * x, .5 + .49 * z))
            lenses_faces.append((offset, offset + 1 + i, offset + 1 + (i + 1) % 64))
        metals.append(p.ribbon("thin spectacle rim", line, normals, .00145, .00055,
                               silver, frames, rig, closed=True))
        outer = line[0 if side == "l" else 32]
        tip_target = Vector((eye.x * 1.95, eye.y + .103, eye.z + .004))
        tip = frame_bvh.find_nearest(tip_target)[0]
        tip = tip_target.lerp(tip, .5)
        hinge = outer.lerp(tip, .40)
        metals.append(p.ribbon("temple", [outer, hinge, tip, tip - Vector((0, -.014, .009))],
                               [Vector((1 if side == "l" else -1, 0, 0))] * 4, .0024, .0008,
                               silver, frames, rig))
    bridge_z = eye_centres["l"].z + .007
    bridge = [Vector((x, front_y + .006, bridge_z + lift))
              for x, lift in ((-.011, 0), (-.006, .002), (0, .0029), (.006, .002), (.011, 0))]
    metals.append(p.ribbon("bridge", bridge, [Vector((0, -1, 0))] * len(bridge), .00165, .0006,
                           silver, frames, rig))
    bpy.data.objects.remove(frames, do_unlink=True)
    lenses = p.made("glass", lenses_vertices, lenses_faces, lenses_uvs,
                    p.surface("clear optical lens", (.42, .45, .43), .76), eyes, rig, "look")
    strands = []
    for obj, path, name, colour in ((brows, brow_path, "brows", (.205, .209, .212)),
                                    (lashes, lash_path, "lashes", (.065, .048, .04))):
        image = p.write(name, p.hair_pixels(p.read(p.diffuse_of(path)), colour))
        p.prepare(obj, p.surface(name, image, .65, cut=True), 0)
        strands.append(obj)
    bpy.context.view_layer.update()

    print("Grooming and fitting wearable details", flush=True)
    head = p.bone_head(rig, "head")
    eye_height = sum(v.z for v in eye_centres.values()) * .5
    warmth = []
    for point in p.points(body):
        x, y, z = point
        ear = p.smooth(.066, .094, abs(x)) * p.smooth(.082, .035, abs(z - eye_height))
        face = p.smooth(lip.y + .049, lip.y + .004, y)
        nose = .67 * p.smooth(.026, .009, abs(x)) * p.smooth(.037, .008, abs(z - lip.z - .025))
        mouth = .64 * p.smooth(.042, .012, abs(x)) * p.smooth(.019, .004, abs(z - lip.z + .015))
        lids = .46 * p.smooth(.036, .012, abs(abs(x) - abs(eye_centres["l"].x)))
        lids *= p.smooth(.022, .005, abs(z - eye_height))
        warmth.append(float(max(ear, face * max(nose, mouth, lids))))
    p.paint(body, 2, warmth)
    tree = p.tree_of(body)
    rng = random.Random(109)
    atlas = np.zeros((256, 256, 4), dtype=np.float32)
    atlas[:, :, :3] = (.24, .245, .25)
    for _ in range(85):
        x = rng.randrange(8, 246)
        end = rng.randrange(150, 255)
        colour = rng.choice((.18, .23, .28, .39, .52, .64, .74, .80))
        for y in range(end):
            col = int(x + math.sin(y * .011) * 4)
            atlas[y, col:col + 2] = (colour * .98, colour, colour * 1.015, min(1., y / 28, (end - y) / 31))
    hair = p.surface("hair", p.write("grey-hair-fibres", atlas), .62, cut=True)
    origin = Vector((0, head.y + .012, head.z + .066))
    vertices, faces, uvs = [], [], []

    def card(root, normal, tangent, length, width, lift):
        across = tangent.cross(normal).normalized()
        start = len(vertices)
        for step in range(4):
            t = step / 3
            target = root + tangent * (length * t)
            hit, _, _, _ = tree.ray_cast(origin, (target - origin).normalized())
            centre = (hit if hit is not None else target) + normal * (.00035 + lift * math.sin(t * 2.28))
            span = width * (1 - .66 * t * t)
            vertices.extend((centre - across * span, centre + across * span))
            uvs.extend(((0, t), (1, t)))
            if step:
                i = start + step * 2
                faces.append((i - 2, i, i + 1, i - 1))

    for j in range(20):
        for i in range(65):
            azimuth = math.tau * (i + rng.random()) / 65
            forward = max(0., -math.sin(azimuth))
            recession = forward * (.24 + .58 * abs(math.cos(azimuth)) ** 2)
            back = max(0., math.sin(azimuth))
            polar = (1.59 + .34 * back - recession) * (j + rng.random()) / 20
            normal = Vector((math.sin(polar) * math.cos(azimuth),
                             math.sin(polar) * math.sin(azimuth), math.cos(polar)))
            point, normal, _, _ = tree.ray_cast(origin, normal)
            if point is None or (polar < .72 and rng.random() < .29):
                continue
            flow = Vector((.57, .78, -.35))
            tangent = (flow - normal * flow.dot(normal)).normalized()
            card(point, normal, tangent, rng.uniform(.016, .029), rng.uniform(.0011, .0021), rng.uniform(.0014, .004))
    strands.append(p.made("combed salt-and-pepper cards", vertices, faces, uvs, hair, body, rig, "look"))
    short_hairs, short_faces, short_uvs = [], [], []
    for _ in range(390):
        x = rng.uniform(-.063, .063)
        z = lip.z - rng.uniform(.030, .083)
        if abs(x) > .040 and rng.random() < .22:
            continue
        root, normal, _, _ = tree.ray_cast(Vector((x, lip.y - .12, z)), Vector((0, 1, 0)))
        if root is None or normal.y > -.23 or root.y > lip.y + .052:
            continue
        tangent = normal.cross(Vector((1, 0, rng.uniform(-.38, .38)))).normalized()
        width = Vector((rng.uniform(.00008, .00014), 0, 0))
        start = len(short_hairs)
        root += normal * .00035
        short_hairs.extend((root - width, root + width, root - tangent * rng.uniform(.00065, .00165) + normal * .00036))
        short_uvs.extend(((0, 0), (.92, 0), (.5, .90)))
        short_faces.append((start, start + 2, start + 1))
    if short_faces:
        strands.append(p.made("shaved whiskers", short_hairs, short_faces, short_uvs,
                              p.surface("whiskers", (.17, .13, .10), .66, cut=True), body, rig, "look"))
    whisker_map = np.zeros((256, 960, 4), dtype=np.float32)
    whisker_map[..., :3] = (.21, .207, .204)
    for _ in range(1550):
        u = rng.uniform(-1, 1)
        length = rng.uniform(42, 112) * (1 - .48 * abs(u) ** 2)
        root = rng.uniform(158, 203) - 27 * abs(u) ** 1.7
        lean = u * rng.uniform(15, 51)
        tone = rng.choice((.095, .122, .15, .23, .35, .46, .57))
        for i in range(int(length)):
            phase = i / length
            x = int(480 + 421 * u + lean * phase)
            y = int(root - i)
            opacity = min(1., phase * 11, (1 - phase) * 12)
            whisker_map[y, x:x + 2] = (tone, tone * .997, tone * .984, opacity)
    moustache_material = p.surface("moustache", p.write("trimmed moustache", whisker_map), .67, cut=True)
    for depth, span in ((.00115, .071), (.00205, .065)):
        strands.append(p.plate("trimmed moustache", tree, lip + Vector((0, -.18, .001)),
                               Vector((0, 1, 0)), Vector((1, 0, 0)), span, .023, depth,
                               moustache_material, body, rig, (24, 8), "look", lambda u: -.055 * u * u))

    shading = []
    inverse_skin = body.matrix_world.inverted().to_3x3()
    for vertex, point in zip(body.data.vertices, p.points(body)):
        jaw = .10 * p.smooth(lip.z - .017, lip.z - .041, point.z)
        jaw *= p.smooth(lip.z - .11, lip.z - .065, point.z) * p.smooth(lip.y + .12, lip.y + .065, point.y)
        height = point.z - lip.z
        crease_x = .028 + (.029 - height) * .37
        ends = p.smooth(-.027, -.012, height) * p.smooth(.037, .022, height)
        on_face = p.smooth(lip.y + .046, lip.y + .011, point.y)
        fold = float(math.exp(-((abs(point.x) - crease_x) / .0049) ** 2) * ends * on_face)
        vertex.co += inverse_skin @ Vector((0, .0022 * fold, 0))
        shading.append(max(jaw, .125 * fold))
    p.paint(body, 0, shading)


    # Fit the shirt pocket and pen to the actual chest, following its skin weights.
    chest = p.bone_head(rig, "spine_03")
    pocket_origin = Vector((.087, -.35, chest.z + .024))
    front = Vector((0, 1, 0))
    across = Vector((1, 0, 0))
    shirt_tree = p.tree_of(shirt)
    pocket = p.plate("breast pocket", shirt_tree, pocket_origin, front, across, .079, .083, .002,
                     p.surface("pocket cloth", (.71, .755, .742), .82, folds=.25), shirt, rig)
    pen = p.plate("ink pen", shirt_tree, pocket_origin + Vector((.023, 0, .039)), front, across,
                  .007, .049, .004, p.surface("pen barrel", (.081, .119, .17), .31), shirt, rig, (2, 3))
    clip = p.plate("pen clip", shirt_tree, pocket_origin + Vector((.023, 0, .040)), front, across,
                   .002, .030, .005, silver, shirt, rig, (2, 2))

    def band(name, donor, centre, radius, width, material):
        line, normals = [], []
        tree = p.tree_of(donor)
        for i in range(48):
            angle = math.tau * i / 48
            axis = Vector((math.cos(angle), math.sin(angle), 0))
            hit = tree.ray_cast(centre, axis)[0] if radius is None else None
            if hit is None:
                if radius is None:
                    continue
                hit = centre + axis * radius
            line.append(hit + axis * .002)
            normals.append(axis)
        return p.ribbon(name, line, normals, width, .0023, material, donor, rig, closed=True)

    trouser_points = p.points(trousers)
    waist_z = max(v.z for v in trouser_points) - .027
    waist = Vector((0, sum(v.y for v in trouser_points if abs(v.z - waist_z) < .02) /
                    sum(abs(v.z - waist_z) < .02 for v in trouser_points), waist_z))
    belt = band("leather belt", trousers, waist, None, .024, p.surface("belt leather", (.11, .072, .047), .59))
    # Tuck only the hem, keeping the shirt's drape just above the belt.
    inverse = shirt.matrix_world.inverted()
    trouser_tree = p.tree_of(trousers)
    for vertex, point in zip(shirt.data.vertices, p.points(shirt)):
        if point.z > waist_z + .048 or abs(point.x) > .25:
            continue
        direction = Vector((point.x, point.y - waist.y, 0)).normalized()
        inner = Vector((0, waist.y, waist_z + .003))
        edge = trouser_tree.ray_cast(inner, direction)[0]
        if edge is not None:
            blend = float(p.smooth(waist_z + .048, waist_z - .006, point.z))
            target = edge - direction * .003
            vertex.co = inverse @ point.lerp(target, blend * .9)

    wrist = p.bone_head(rig, "hand_l").lerp(p.bone_head(rig, "lowerarm_l"), .14)
    # The limbs spread sideways in the MakeHuman bind pose.
    axis = (p.bone_head(rig, "hand_l") - p.bone_head(rig, "lowerarm_l")).normalized()
    across_watch = axis.cross(Vector((0, 1, 0))).normalized()
    forward_watch = axis.cross(across_watch).normalized()
    skin_tree = p.tree_of(body)
    line, normals = [], []
    for i in range(40):
        angle = math.tau * i / 40
        normal = across_watch * math.cos(angle) + forward_watch * math.sin(angle)
        hit = skin_tree.ray_cast(wrist, normal)[0]
        if hit is not None:
            line.append(hit + normal * .0015)
            normals.append(normal)
    watch = p.ribbon("watch strap", line, normals, .016, .002,
                     p.surface("watch leather", (.08, .063, .058), .60), body, rig, closed=True)
    dial = p.plate("watch dial", skin_tree, wrist - forward_watch * .09, forward_watch, axis,
                   .030, .028, .005, silver, body, rig, (5, 5))

    def join(title, objects):
        for obj in objects:
            world = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = world
            p.activate(obj)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        p.activate(*objects)
        if len(objects) > 1:
            bpy.ops.object.join()
        obj = bpy.context.object
        obj.name = title
        return obj

    print("Combining materials into export parts", flush=True)
    p.activate(rig)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    body = join("body", [body])
    face = body.copy()
    face.data = body.data.copy()
    bpy.context.collection.objects.link(face)
    face.name = "face"

    def keep_region(mesh, above):
        edit = bmesh.new()
        edit.from_mesh(mesh.data)
        cut = [f for f in edit.faces if (f.calc_center_median().z > lip.z - .126) != above]
        bmesh.ops.delete(edit, geom=cut, context="FACES")
        edit.to_mesh(mesh.data)
        edit.free()

    keep_region(face, True)
    keep_region(body, False)
    if p.triangles(body) > 8500:
        p.prepare(body, skin_material, 8500)
    buckle = p.plate("belt buckle", p.tree_of(belt), waist - Vector((0, .3, 0)), front, across,
                     .037, .021, .0016, silver, belt, rig, (2, 2))
    solid = join("solid", [body, shirt, trousers, sandals, *metals, pocket, pen, clip, belt, buckle, watch, dial])
    hair_mesh = join("strands", strands)
    eyes = join("eyes", [eyes])
    floor = min(v.co.z for v in solid.data.vertices)

    def father_habit(name, puppet, now, t):
        del name
        reach = p.smooth(.12, .35, t) * p.smooth(.72, .49, t)
        side = Vector((1, 0, 0))
        puppet.turn(now, "head", Quaternion(side, math.radians(-3) * reach))
        rest_hand = now["hand_r"].translation.copy()
        temple = now["head"].translation + Vector((-.103, -.097, -.021))
        hand = puppet.hand("r", Vector((.42, -.19, .89)), Vector((.65, .71, -.16)))
        if reach > 0:
            orient = now["hand_r"].to_quaternion().slerp(hand.to_quaternion(), reach).to_matrix()
            puppet.reach(now, "upperarm_r", "lowerarm_r", "hand_r", rest_hand.lerp(temple, reach),
                         Vector((-.86, .04, -.54)), orient)

    walk = dict(walk="Walk_Loop")
    rest, motion = p.read_source(walk)
    p.ARM_ROOM = .235
    p.habit = father_habit
    parts = {"face": face, "solid": solid, "strands": hair_mesh, "eyes": eyes, "glass": lenses}
    total = sum(p.triangles(mesh) for mesh in parts.values())
    assert total <= 45000, f"triangle budget: {total:,}"
    cloud = KDTree(len(face.data.vertices))
    for vertex in face.data.vertices:
        cloud.insert(vertex.co, vertex.index)
    cloud.balance()
    face.shape_key_add(name="Basis")
    hair_mesh.shape_key_add(name="Basis")
    for name in units:
        key = face.shape_key_add(name=name)
        vectors = face.data.attributes["father-" + name].data
        for vertex in face.data.vertices:
            key.data[vertex.index].co = vertex.co + vectors[vertex.index].vector
        if name in {"blink", "lids-down", "stern"}:
            key = hair_mesh.shape_key_add(name=name)
            for vertex in hair_mesh.data.vertices:
                _, index, gap = cloud.find(vertex.co)
                if gap < .007 and abs(vertex.co.x) > .010 and vertex.co.z < head.z + .105:
                    key.data[vertex.index].co = vertex.co + vectors[index].vector
    for part, mesh in parts.items():
        p.SIZE = 2048 if part in {"face", "solid", "strands"} else 512
        print(f"{part}: {p.triangles(mesh)} triangles", flush=True)
        p.bake(f"{NAME}-{part}", mesh, head.z - .03, ao_samples=4)
        mesh.location.z -= floor
    rig.location.z -= floor
    bpy.context.view_layer.update()
    print("Retargeting idle, walk and glasses adjustment", flush=True)
    shared_hang = p.hang

    def easy_hang(puppet, now, side, swing=0.):
        shared_hang(puppet, now, side, swing * .64)

    p.hang = easy_hang
    try:
        _, poses, speed, _ = p.animate(NAME, rig, rest, motion, walk, (.63, 36, .53))
    finally:
        p.hang = shared_hang
    p.export_person(NAME, rig, parts, poses, speed)


def polish(folder, stage):
    """Tune the fitted game asset between Babylon reviews without rebaking unchanged maps."""
    import json
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    model = folder / f"{NAME}.babylon"
    geometry = folder / f"{NAME}.bin"
    data = json.loads(model.read_text(encoding="utf-8"))
    meta = data["skeletons"][0]["metadata"]
    payload = bytearray(geometry.read_bytes())
    meshes = {mesh["name"]: mesh for mesh in data["meshes"]}

    def buffer(mesh, key, dtype):
        offset, length = meshes[mesh][key]
        return np.frombuffer(payload, dtype, length, offset)

    def finish_map(mesh, key, filter_pixels):
        path = folder / f"{NAME}-{mesh}-{key}.webp"
        with Image.open(path) as texture:
            pixels = np.array(texture)
        filter_pixels(pixels)
        Image.fromarray(pixels).save(path, quality=92, method=5, exact=True)

    if meta.get("fatherFinish", 2) < 3 <= stage:
        for mesh in ("solid", "glass"):
            coords = buffer(mesh, "positions", "<f4").reshape(-1, 3)
            glasses = coords[:, 1] > 1.54
            depth = np.clip((-coords[glasses, 2] - .04) / .09, 0, 1)
            coords[glasses, 2] -= .0105 * depth
        del coords

        def clear_lens(pixels):
            pixels[..., :3] = (196, 199, 197)
        finish_map("glass", "colour", clear_lens)
        def dull_reflection(pixels):
            pixels[..., :3] = (255, 247, 0)
        finish_map("glass", "surface", dull_reflection)
        meta["fatherFinish"] = 3
    if meta.get("fatherFinish", 2) < 4 <= stage:
        glass = meshes["glass"]
        faces = buffer("glass", "indices", "<u4").reshape(-1, 3).copy()
        positions = buffer("glass", "positions", "<f4").reshape(-1, 3).copy()
        centres = set(np.flatnonzero(np.bincount(faces.ravel()) > 24))
        edge_to_inner = {}
        inner_positions = []
        edge_faces = []
        for face in faces:
            centre_index = next(i for i, vertex in enumerate(face) if vertex in centres)
            centre, a, b = np.roll(face, -centre_index)
            for vertex in (a, b):
                if vertex not in edge_to_inner:
                    edge_to_inner[vertex] = len(positions) + len(inner_positions)
                    inner_positions.append(positions[vertex] * .94 + positions[centre] * .06)
            ia, ib = edge_to_inner[a], edge_to_inner[b]
            edge_faces.extend(((a, b, ib), (a, ib, ia)))

        def append(array, dtype):
            payload.extend(b"\x00" * (-len(payload) % 4))
            offset = len(payload)
            array = np.asarray(array, dtype=dtype)
            payload.extend(array.tobytes())
            return [offset, array.size]

        for key, dtype, stride in (
            ("positions", "<f4", 3), ("normals", "<f4", 3), ("uvs", "<f4", 2),
            ("matricesIndices", "u1", 4), ("matricesWeights", "<f4", 4),
        ):
            vertices = buffer("glass", key, dtype).reshape(-1, stride).copy()
            inner = inner_positions if key == "positions" else vertices[list(edge_to_inner)]
            glass[key] = append(np.concatenate((vertices, inner)), dtype)
        glass["indices"] = append(edge_faces, "<u4")

        frame = buffer("solid", "positions", "<f4").reshape(-1, 3)
        temple = (frame[:, 1] > 1.54) & (frame[:, 2] > -.122)
        settle = np.clip((frame[temple, 2] + .122) / .038, 0, 1)
        frame[temple, 0] += np.sign(frame[temple, 0]) * .009 * settle
        del frame

        def grey_strands(pixels):
            rgb = pixels[..., :3].astype(np.float32)
            grey = rgb @ np.array((.30, .59, .11), dtype=np.float32)
            pixels[..., :3] = np.clip(.35 * rgb + .65 * grey[..., None] * 1.34, 0, 255)
        finish_map("strands", "colour", grey_strands)
        meta["fatherFinish"] = 4
    if meta.get("fatherFinish", 2) < 5 <= stage:
        strands_y = buffer("strands", "positions", "<f4").reshape(-1, 3)[:, 1]
        strands_uv = buffer("strands", "uvs", "<f4").reshape(-1, 2)
        strand_faces = buffer("strands", "indices", "<u4").reshape(-1, 3)

        def salt_and_pepper(pixels):
            h, w = pixels.shape[:2]
            region = Image.new("L", (w, h))
            draw = ImageDraw.Draw(region)
            selected = strand_faces[np.min(strands_y[strand_faces], axis=1) > 1.633]
            for triangle in strands_uv[selected]:
                draw.polygon([(float(u * w), float((1 - v) * h)) for u, v in triangle], fill=255)
            scalp = np.asarray(region) > 0
            rgb = pixels[scalp, :3].astype(np.float32)
            grey = rgb @ np.array((.30, .59, .11), dtype=np.float32)
            # Lift the pale strands already present in the groom while keeping dark roots.
            lifted = grey + 46 * np.clip((grey - 25) / 90, 0, 1)
            pixels[scalp, :3] = np.clip(.22 * rgb + .78 * lifted[:, None], 0, 255)

        def eye_tone(pixels):
            rgb = pixels[..., :3].astype(np.float32)
            neutral = 1 - np.clip((rgb[..., 0] - rgb[..., 2]) / 52, 0, 1)
            lift = neutral * np.clip((rgb.mean(-1) - 39) / 118, 0, 1) * 27
            red = np.clip((rgb[..., 0] - rgb[..., 1]) / 85, 0, 1) * 15
            rgb += lift[..., None]
            rgb[..., 0] -= red
            pixels[..., :3] = np.clip(rgb, 0, 255)

        def face_surface(pixels):
            roughness = pixels[..., 1].astype(np.int16)
            pixels[..., 1] = np.clip(roughness + 13, 0, 255)

        finish_map("strands", "colour", salt_and_pepper)
        finish_map("eyes", "colour", eye_tone)
        finish_map("face", "surface", face_surface)
        meta["fatherFinish"] = 5
    if meta.get("fatherFinish", 2) < 6 <= stage:
        def grade_region(mesh, condition, apply, feather=0):
            positions = buffer(mesh, "positions", "<f4").reshape(-1, 3)
            uvs = buffer(mesh, "uvs", "<f4").reshape(-1, 2)
            triangles = buffer(mesh, "indices", "<u4").reshape(-1, 3)
            selected = triangles[condition(positions[triangles].mean(1))]

            def tint(pixels):
                h, w = pixels.shape[:2]
                region = Image.new("L", (w, h))
                draw = ImageDraw.Draw(region)
                for triangle in uvs[selected]:
                    draw.polygon([(float(u * w), float((1 - v) * h)) for u, v in triangle], fill=255)
                if feather:
                    region = region.filter(ImageFilter.GaussianBlur(feather))
                alpha = np.asarray(region, dtype=np.float32)[..., None] / 255
                rgb = pixels[..., :3].astype(np.float32)
                pixels[..., :3] = np.clip(rgb * (1 - alpha) + apply(rgb) * alpha, 0, 255)

            finish_map(mesh, "colour", tint)

        def hair_region(points):
            _, y, z = points.T
            return (y > 1.631) | ((y > 1.599) & (z > -.057))

        def salt_silver(rgb):
            light = rgb.mean(-1, keepdims=True)
            return np.minimum(200, light * .90 + 34) * np.array((.96, 1., 1.025))

        def scalp_region(points):
            x, y, z = points.T
            front = np.clip((-z - .020) / .111, 0, 1)
            recession = .014 * front * np.clip(abs(x) / .060, 0, 1)
            return y > 1.588 + .061 * front + recession

        def scalp_tone(rgb):
            light = rgb.mean(-1, keepdims=True)
            return rgb * .17 + light * .54

        grade_region("strands", hair_region, salt_silver, 1.2)
        grade_region("face", scalp_region, scalp_tone, 14)

        solid = buffer("solid", "positions", "<f4").reshape(-1, 3)
        solid_uv = buffer("solid", "uvs", "<f4").reshape(-1, 2)
        solid_faces = buffer("solid", "indices", "<u4").reshape(-1, 3)
        coordinates = solid_uv[solid_faces].mean(1)
        with Image.open(folder / f"{NAME}-solid-colour.webp") as shirt_texture:
            rgb = np.asarray(shirt_texture.convert("RGB"))
        row = np.clip(((1 - coordinates[:, 1]) * rgb.shape[0]).astype(int), 0, rgb.shape[0] - 1)
        col = np.clip((coordinates[:, 0] * rgb.shape[1]).astype(int), 0, rgb.shape[1] - 1)
        face_luma = rgb[row, col].mean(1)
        location = solid[solid_faces].mean(1)
        torso = (abs(location[:, 0]) < .215) & (location[:, 1] > .84) & (location[:, 1] < 1.15)
        shirt = np.unique(solid_faces[torso & (face_luma > 116)])
        pants = np.unique(solid_faces[torso & (face_luma < 102)])
        pants = np.setdiff1d(pants, shirt)

        def ease(t):
            t = np.clip(t, 0, 1)
            return t * t * (3 - 2 * t)

        # Pull the trousers behind the shirt across the front of the waist. Compress
        # the untucked front tail without adding a hard edge at the belt.
        x, y, z = solid[pants].T
        front = ease((-z - .113) / .065)
        waist = ease((y - .874) / .071)
        solid[pants, 2] = z + .073 * front * waist
        x, y, z = solid[shirt].T
        centre = ease((.176 - abs(x)) / .077)
        front = ease((-z - .102) / .08)
        lower = ease((1.057 - y) / .085)
        solid[shirt, 1] = y + np.maximum(.971 - y, 0) * .76 * centre * front
        solid[shirt, 2] = z + .038 * centre * front * lower
        del solid, solid_uv, solid_faces
        meta["fatherFinish"] = 6
    if meta.get("fatherFinish", 2) < 7 <= stage:
        solid = buffer("solid", "positions", "<f4").reshape(-1, 3)
        uvs = buffer("solid", "uvs", "<f4").reshape(-1, 2)
        faces = buffer("solid", "indices", "<u4").reshape(-1, 3)
        coordinates = uvs[faces].mean(1)

        def sample_map(key):
            with Image.open(folder / f"{NAME}-solid-{key}.webp") as image:
                pixels = np.asarray(image.convert("RGB"))
            h, w = pixels.shape[:2]
            row = np.clip(((1 - coordinates[:, 1]) * h).astype(int), 0, h - 1)
            col = np.clip((coordinates[:, 0] * w).astype(int), 0, w - 1)
            return pixels[row, col]

        skin_channel = sample_map("surface")[:, 2]
        points = solid[faces]
        centre = points.mean(1)
        covered_torso = (skin_channel > 57) & (abs(centre[:, 0]) < .216)
        covered_torso &= (centre[:, 1] > .785) & (centre[:, 1] < 1.117)
        remaining = faces[~covered_torso]
        faces[:len(remaining)] = remaining
        meshes["solid"]["indices"][1] = remaining.size

        def grey_hair(pixels):
            h, w = pixels.shape[:2]
            region = Image.new("L", (w, h))
            draw = ImageDraw.Draw(region)
            groom = buffer("strands", "positions", "<f4").reshape(-1, 3)
            groom_uv = buffer("strands", "uvs", "<f4").reshape(-1, 2)
            cards = buffer("strands", "indices", "<u4").reshape(-1, 3)
            _, mid_y, mid_z = groom[cards].mean(1).T
            for triangle in groom_uv[cards[(mid_y > 1.628) | ((mid_y > 1.598) & (mid_z > -.057))]]:
                draw.polygon([(float(u * w), float((1 - v) * h)) for u, v in triangle], fill=255)
            select = np.asarray(region) > 0
            light = pixels[select, :3].mean(1, keepdims=True)
            cool = np.clip(light * 1.22 + 20, 0, 225)
            pixels[select, :3] = cool * np.array((.973, .992, 1.022))

        finish_map("strands", "colour", grey_hair)
        meta["fatherFinish"] = 7
    geometry.write_bytes(payload)
    model.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


def clean_hem(folder):
    """Replace the polo tail and cut away the geometry hidden by the new hem."""
    import json
    import math
    import numpy as np

    model = folder / f"{NAME}.babylon"
    geometry = folder / f"{NAME}.bin"
    data = json.loads(model.read_text(encoding="utf-8"))
    skeleton = data["skeletons"][0]
    meta = skeleton["metadata"]
    if meta.get("fatherHem") == 1:
        return
    assert meta.get("fatherFinish") == 7, "Start with the reviewed aged asset"
    payload = bytearray(geometry.read_bytes())
    mesh = next(item for item in data["meshes"] if item["name"] == "solid")
    fields = (
        ("positions", "<f4", 3), ("normals", "<f4", 3), ("uvs", "<f4", 2),
        ("matricesIndices", "u1", 4), ("matricesWeights", "<f4", 4),
    )
    arrays = []
    for key, kind, stride in fields:
        offset, length = mesh[key]
        arrays.append(np.frombuffer(payload, kind, length, offset).reshape(-1, stride).tolist())
    points, normals, uvs, joints, weights = arrays
    offset, length = mesh["indices"]
    faces = np.frombuffer(payload, "<u4", length, offset).reshape(-1, 3).tolist()
    updated = []
    joint_pelvis = next(bone["index"] for bone in skeleton["bones"] if bone["name"] == "pelvis")
    shirt_top, pants_top, hem = 1.047, .903, .882
    cut_cache = {}
    hem_vertices = {}
    join_edges = []

    def influences(index):
        return {joint: weight for joint, weight in zip(joints[index], weights[index]) if weight}

    def vertex(point, normal, uv, pulls):
        length = math.sqrt(sum(axis * axis for axis in normal))
        sorted_pulls = sorted(pulls.items(), key=lambda item: -item[1])[:4]
        total = sum(weight for _, weight in sorted_pulls)
        index = len(points)
        points.append(point)
        normals.append([axis / length for axis in normal])
        uvs.append(uv)
        joints.append([bone for bone, _ in sorted_pulls] + [0] * (4 - len(sorted_pulls)))
        weights.append([weight / total for _, weight in sorted_pulls] + [0.] * (4 - len(sorted_pulls)))
        return index

    def cross(a, b, height):
        key = (min(a, b), max(a, b), height)
        if key not in cut_cache:
            t = (height - points[a][1]) / (points[b][1] - points[a][1])

            def blend(a_values, b_values):
                return [x + (y - x) * t for x, y in zip(a_values, b_values)]

            pulls_a, pulls_b = influences(a), influences(b)
            pulls = {j: pulls_a.get(j, 0) * (1 - t) + pulls_b.get(j, 0) * t
                     for j in pulls_a.keys() | pulls_b.keys()}
            cut = vertex(blend(points[a], points[b]), blend(normals[a], normals[b]),
                         blend(uvs[a], uvs[b]), pulls)
            points[cut][1] = height
            below = a if points[a][1] < height else b
            cut_cache[key] = cut
            if height == shirt_top:
                hem_vertices[cut] = (below, [])
        return cut_cache[key]

    def clip(face, height, above):
        output = []
        for a, b in zip(face, face[1:] + face[:1]):
            a_kept = (points[a][1] >= height) == above
            b_kept = (points[b][1] >= height) == above
            if a_kept:
                output.append(a)
            if a_kept != b_kept:
                output.append(cross(a, b, height))
        if len(output) >= 3:
            for i in range(1, len(output) - 1):
                updated.append((output[0], output[i], output[i + 1]))
        return output

    for face in faces:
        coordinates = [points[index] for index in face]
        low = min(point[1] for point in coordinates)
        high = max(point[1] for point in coordinates)
        central = max(abs(point[0]) for point in coordinates) < .263
        if not central or low >= shirt_top or high <= pants_top:
            updated.append(face)
        elif high > shirt_top:
            clipped = clip(face, shirt_top, above=True)
            for a, b in zip(clipped, clipped[1:] + clipped[:1]):
                if a in hem_vertices and b in hem_vertices:
                    join_edges.append((a, b))
        elif low < pants_top:
            clip(face, pants_top, above=False)

    # Confirm that the cut follows the closed torso loop across atlas seams.
    edge_degree = {}
    for edge in join_edges:
        for index in edge:
            key = tuple(round(value, 5) for value in points[index])
            edge_degree[key] = edge_degree.get(key, 0) + 1
    assert len(join_edges) >= 40 and set(edge_degree.values()) == {2}, "Open shirt cut"

    def tail(index, step):
        below, rings = hem_vertices[index]
        if len(rings) == step - 1:
            x, y, z = points[index]
            t = step / 3
            normal = [normals[index][0], 0., normals[index][2]]
            radial_x, radial_z = x, z + .056
            radial = math.atan2(radial_z / .175, radial_x / .192)
            # Ease the cloth clear of the hips and leave room for the moving thighs.
            bottom_x = math.cos(radial) * .221
            bottom_z = math.sin(radial) * (.172 if radial_z < 0 else .223) - .048
            uv = [a + (b - a) * t * .24 for a, b in zip(uvs[index], uvs[below])]
            weight_pelvis = t * .96
            pulls = {j: w * (1 - weight_pelvis) for j, w in influences(index).items()}
            pulls[joint_pelvis] = pulls.get(joint_pelvis, 0.) + weight_pelvis
            point = [x + (bottom_x - x) * t, y + (hem - y) * t, z + (bottom_z - z) * t]
            outward = [a * (1 - t) + b * t for a, b in zip(normal, (math.cos(radial), .04, math.sin(radial)))]
            rings.append(vertex(point, outward, uv, pulls))
        return rings[step - 1]

    for a, b in join_edges:
        a_ring, b_ring = a, b
        for step in range(1, 4):
            a_next, b_next = tail(a, step), tail(b, step)
            updated.extend(((b_ring, a_ring, a_next), (b_ring, a_next, b_next)))
            a_ring, b_ring = a_next, b_next

    # Repack only solid. The face, groom, eyes, glass and rig keep their bytes.
    def pack(key, values, dtype):
        payload.extend(b"\x00" * (-len(payload) % 4))
        offset = len(payload)
        array = np.asarray(values, dtype=dtype)
        payload.extend(array.tobytes())
        mesh[key] = [offset, array.size]

    for (key, kind, _), values in zip(fields, arrays):
        pack(key, values, kind)
    pack("indices", updated, "<u4")
    meta["fatherHem"] = 1
    geometry.write_bytes(payload)
    model.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


def record_age_pass():
    """Describe this revision on the father rows produced by the common shipper."""
    import json
    from place import ROOT, file_lock

    manifest = ROOT / "docs" / "assets.json"
    with file_lock("asset-manifest"):
        document = json.loads(manifest.read_text(encoding="utf-8"))
        for asset in document["assets"]:
            if asset.get("person") == NAME:
                asset["modifications"] = (
                    "Reshaped and retargeted for the fictional character. Aged head and neck, fitted half-sleeve "
                    "shirt and trousers, receding salt-and-pepper groom, fuller grey moustache, "
                    "thin spectacle frames, and reduced walk stride and arm swing. Rebuilt the untucked hem and "
                    "removed hidden trouser and body geometry at the waist. Baked and packed for Babylon."
                )
        draft = manifest.with_suffix(".father.tmp")
        draft.write_text(json.dumps(document, indent=2), encoding="utf-8")
        draft.replace(manifest)


if __name__ == "__main__":
    if "--" in sys.argv:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        build()
    else:
        from people import OUT, run_main
        if sys.argv[1:2] == ["polish"]:
            polish(OUT / NAME, int(sys.argv[2]))
        elif sys.argv[1:2] == ["hem"]:
            clean_hem(OUT / NAME)
        else:
            run_main(NAME, Path(__file__).resolve(), SOURCES)
            if sys.argv[1:2] == ["build"]:
                polish(OUT / NAME, 7)
                clean_hem(OUT / NAME)
            if sys.argv[1:2] == ["ship"]:
                record_age_pass()
