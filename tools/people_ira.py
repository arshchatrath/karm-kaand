"""Fit Ira's MakeHuman base, build her close-up expressions and export through people.py."""
from pathlib import Path
import sys
from zipfile import ZipFile

NAME = "ira"
PACK = "https://static.makehumancommunity.org/assets/assetpacks"
SOURCES = (
    ("Indian female skin", "CutOff3D", "CC0-1.0", f"{PACK}/skins01.html"),
    ("Mycenaean tunic", "WDG", "CC0-1.0", f"{PACK}/dress01.html"),
    ("Female tight jeans", "punkduck", "CC-BY-4.0", f"{PACK}/pants02.html"),
    ("Flatshoe plain 1", "Elvaerwyn", "CC-BY-4.0", f"{PACK}/shoes02.html"),
    ("Pearl earrings", "MargaretToigo", "CC0-1.0", "https://www.makehumancommunity.org/node/1029"),
    ("Face units", "Mika Suominen", "CC0-1.0", f"{PACK}/faceunits01.html"),
)
GARMENTS = (
    ("wdg_mycenaean_tunic", 5200, .84, .47, "kurta"),
    ("punkduck_female_tight_jeans", 4100, .79, .52, "denim"),
    ("elvs_flatshoe_plain1", 1500, .52, 0, (.30, .23, .19)),
)
EXPRESSIONS = {
    "blink": {"eyeBlinkLeft": 1, "eyeBlinkRight": 1},
    "lids-down": {"eyeBlinkLeft": .28, "eyeBlinkRight": .28},
    "half-smile": {"mouthSmileLeft": .72, "mouthSmileRight": .32, "cheekSquintLeft": .25},
    "worried": {"browInnerUp": .67, "mouthFrownLeft": .29, "mouthFrownRight": .29},
    "suspicious": {"browDownLeft": .52, "browOuterUpRight": .45, "eyeSquintLeft": .42},
    "open": {"jawOpen": .58},
}


def accessories(p, rig, body, tunic):
    import math
    from mathutils import Vector

    wrist = p.bone_head(rig, "hand_l").lerp(p.bone_head(rig, "lowerarm_l"), .15)
    limb = (p.bone_head(rig, "hand_l") - p.bone_head(rig, "lowerarm_l")).normalized()
    across = limb.cross(Vector((0, 1, 0))).normalized()
    up = limb.cross(across).normalized()
    skin = p.tree_of(body)
    line, normals = [], []
    for i in range(24):
        angle = math.tau * i / 24
        axis = across * math.cos(angle) + up * math.sin(angle)
        hit = skin.ray_cast(wrist, axis)[0]
        if hit is not None:
            line.append(hit + axis * .0012)
            normals.append(axis)
    parts = []
    if len(line) >= 18:
        leather = p.surface("watch strap", (.17, .105, .084), .64)
        parts.append(p.ribbon("watch strap", line, normals, .013, .0018, leather, body, rig, closed=True))
        watch_face = p.plate("watch face", skin, wrist + across * .065, -across, limb, .023, .022,
                             .0035, p.surface("watch case", (.46, .41, .32), .27), body, rig, grid=(4, 4))
        parts.append(watch_face)

    shoulder = p.bone_head(rig, "upperarm_r")
    tree = p.tree_of(tunic)
    vertices, uvs, faces = [], [], []
    rows, cols = 25, 9
    for row in range(rows):
        t = 2 * row / (rows - 1) - 1
        turn = math.pi * t / 2
        outward = Vector((0, math.sin(turn), math.cos(turn)))
        for column in range(cols):
            u = column / (cols - 1)
            span = .052 + .061 * abs(t) ** 2
            centre = Vector((shoulder.x * .73 + span * (u - .5), shoulder.y,
                             shoulder.z - .27 * abs(t) ** 3))
            hit = tree.ray_cast(centre + outward * .33, -outward)[0]
            if hit is None:
                hit = tree.find_nearest(centre + outward * .075)[0]
            fold = .5 + .5 * math.sin(math.tau * (2.1 * u + .11 * t))
            vertices.append(hit + outward * (.005 + .011 * fold))
            uvs.append((u, (t + 1) / 2))
            if row and column:
                index = row * cols + column
                faces.append((index - cols - 1, index - cols, index, index - 1))
    scarf = p.made("cotton dupatta", vertices, faces, uvs,
                   p.surface("dupatta cotton", (.66, .50, .36), .87, folds=.27), tunic, rig)
    mid = len(scarf.data.polygons) // 2
    if scarf.data.polygons[mid].normal.z < 0:
        scarf.data.flip_normals()
    return [*parts, scarf]


def flyaways(p, hair, rig, head):
    import math
    import random
    import numpy as np
    from mathutils import Vector

    rng = random.Random(81)
    tree = p.tree_of(hair)
    vertices, uvs, faces = [], [], []
    atlas = np.zeros((96, 32, 4), dtype=np.float32)
    atlas[..., :3] = (.115, .077, .059)
    for y in range(len(atlas)):
        for x, alpha in ((13, .38), (14, .78), (15, 1), (16, .59), (18, .27), (19, .55), (20, .35)):
            atlas[y, x, 3] = min(1., alpha * 1.18) * (1 - p.smooth(.68, 1, y / 95))
    for i in range(94):
        angle = math.tau * (i + rng.random()) / 94
        ray = Vector((math.cos(angle), math.sin(angle), rng.uniform(.20, 1.3))).normalized()
        origin = head + Vector((0, 0, .054))
        hit, normal, _, _ = tree.ray_cast(origin + ray * .22, -ray)
        if hit is None:
            continue
        direction = Vector((.11 + rng.uniform(-.4, .3), .87, -.54))
        direction = (direction - ray * direction.dot(ray)).normalized()
        across = ray.cross(direction).normalized() * rng.uniform(.00065, .00125)
        length = rng.uniform(.021, .057)
        lift = rng.uniform(.006, .016)
        for j in range(5):
            t = j / 4
            aim = hit + direction * (length * t)
            floor, _, _, _ = tree.find_nearest(aim)
            point = floor + ray * (lift * (.25 * t + math.sin(t * math.pi * .8)))
            vertices.extend((point - across, point + across))
            uvs.extend(((0, t), (1, t)))
            if j:
                n = len(vertices)
                faces.append((n - 4, n - 3, n - 1, n - 2))
    material = p.surface("loose fibres", p.write("ira-fibres", atlas), .62, cut=True)
    return p.made("loose flyaway strands", vertices, faces, uvs, material, hair, rig, "look")


def build():
    import math
    import bpy
    import numpy as np
    from mathutils import Quaternion, Vector
    from mathutils.kdtree import KDTree
    import people_blender as p

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    clips = {"walk": "Walk_Loop"}
    rest, motion = p.read_source(clips)
    detail = p.TargetService.get_default_macro_info_dict()
    detail.update(gender=0., age=.43, weight=.49, muscle=.35, height=.48,
                  race=dict(asian=.39, caucasian=.40, african=.21))
    human_scale = .1
    body = p.HumanService.create_human(scale=human_scale, macro_detail_dict=detail)
    shape = {"head-oval": .28, "cheek-bones-incr": .23, "nose-scale-horiz-incr": .23,
             "chin-width-decr": .17, "eye-scale-decr": .07, "mouth-lowerlip-volume-incr": .14}
    for path in (p.SOURCE / "mpfb/src/mpfb/data/targets").rglob("*.target.gz"):
        key = path.name[:-10].removeprefix("l-").removeprefix("r-")
        if key in shape:
            p.TargetService.load_target(body, str(path), weight=shape[key])

    lip, chest = p.philtrum(body)
    rig = p.HumanService.add_builtin_rig(body, "game_engine")
    garments = {stem: p.wear(body, stem, "Clothes") for stem, *_ in GARMENTS}
    studs = p.LABELS / "earrings"
    studs.mkdir(exist_ok=True)
    with ZipFile(p.SOURCE / "jewelry01/jewelry01.zip") as archive:
        for filename in ("toigo_pearl_earrings.mhclo", "pearl_earrings.obj", "pearl_earrings.mhmat", "Earring.png"):
            (studs / filename).write_bytes(archive.read(f"clothes/toigo_pearl_earrings/{filename}"))
    earrings = p.HumanService.add_mhclo_asset(
        str(studs / "toigo_pearl_earrings.mhclo"), body, asset_type="Clothes",
        subdiv_levels=0, material_type="GAMEENGINE")
    hair_stem = "ponytail01"
    hair = p.wear(body, hair_stem, "Hair")
    eyes = p.wear(body, "low-poly", "Eyes")
    brows = p.wear(body, "eyebrow002", "Eyebrows")
    lashes = p.wear(body, "eyelashes01", "Eyelashes")
    bpy.context.view_layer.update()

    # Preserve the source vertex IDs through the body mask so face-unit deltas
    # still address the right skin vertices. Cards follow the nearest skin points.
    original = body.data.attributes.new("faceSource", "INT", "POINT")
    original.data.foreach_set("value", list(range(len(body.data.vertices))))
    texture = p.skin_pixels(dict(skins=(("indian_skin2e", .66),
                                       ("young_lightskinned_female_diffuse3", .34)),
                                 skin_gain=(.90, .87, .84), warmth=.91))
    p.prepare(body, p.surface("skin", p.write("ira-skin", texture), .46, skin=True, skin_detail=True), 0)
    for stem, count, roughness, folds, colour in GARMENTS:
        path = p.find(stem + ".mhclo")
        source = p.read(p.diffuse_of(path))
        if colour == "kurta":
            # MakeHuman's woven trim supplies the pattern placement. Recolour it
            # to a muted maroon with a small ivory and ochre floral repeat.
            source = p.cloth_pixels(source, "kurti")
            fabric = source[..., 2] > source[..., 0]
            source[fabric, :3] = (.39, .16, .20)
            source[~fabric, :3] *= (.87, .80, .78)
        else:
            source = p.cloth_pixels(source, colour)
        material = p.surface(stem, p.write(stem, source), roughness, p.material_maps(path), folds=folds)
        p.prepare(garments[stem], material, count)
    p.prepare(earrings, p.surface("pearl studs", (.76, .69, .57), .29), 700)
    tunic = garments[GARMENTS[0][0]]
    p.tighten(tunic, chest)
    p.trim(garments[GARMENTS[1][0]], min(v.z for v in p.points(tunic)) + .055)

    for obj, stem, name, tint, limit in (
        (hair, hair_stem, "hair", (.125, .090, .071), 8300),
        (brows, "eyebrow002", "brows", (.105, .072, .061), 0),
        (lashes, "eyelashes01", "lashes", (.084, .055, .051), 0),
    ):
        path = p.find(stem + ".mhclo")
        pixels = p.hair_pixels(p.read(p.diffuse_of(path)), tint)
        p.prepare(obj, p.surface(name, p.write(name, pixels), .56, p.material_maps(path), cut=True), limit)
    eye_pixels = p.read(p.find("brown_eye.png"))
    eye_rgb = eye_pixels[..., :3]
    luma = eye_rgb @ np.array((.3, .59, .11))
    iris = np.clip((eye_rgb[..., 0] - eye_rgb[..., 1]) * 3.5, 0, 1)[..., None]
    natural_iris = luma[..., None] * np.array((1.08, .84, .68))
    sclera = np.clip(eye_rgb * 1.25, 0, 1)
    eye_pixels[..., :3] = sclera * (1 - iris) + natural_iris * iris
    p.prepare(eyes, p.surface("eyes", p.write("ira-iris", eye_pixels), .21), 0)
    bpy.context.view_layer.update()

    eye_points = p.points(eyes)
    centres = {}
    for side, sign in (("l", 1), ("r", -1)):
        half = [v for v in eye_points if v.x * sign > 0]
        centres[side] = Vector([(min(v[i] for v in half) + max(v[i] for v in half)) / 2 for i in range(3)])
    p.face_bones(rig, centres["l"], centres["r"])
    eyes.vertex_groups.clear()
    for side, sign in (("l", 1), ("r", -1)):
        eyes.vertex_groups.new(name=f"eye_{side}").add(
            [i for i, v in enumerate(eye_points) if v.x * sign > 0], 1, "REPLACE")

    head = p.bone_head(rig, "head")
    loose_hair = flyaways(p, hair, rig, head)
    hair_cloud = KDTree(len(hair.data.vertices))
    for i, point in enumerate(p.points(hair)):
        hair_cloud.insert(point, i)
    hair_cloud.balance()
    body_points = p.points(body)
    amounts = [(1 - p.smooth(.004, .014, hair_cloud.find(v)[2])) if v.z > lip.z + .046 else 0
               for v in body_points]
    p.paint(body, 0, [.47 * a for a in amounts])
    p.paint(hair, 1, [.45 * value for value in p.hairline(hair, .008)])
    front = min(v.y for v in body_points if v.z > lip.z)
    warmth = []
    for v in body_points:
        ear = p.smooth(.063, .085, abs(v.x)) * p.smooth(lip.z - .005, lip.z + .022, v.z)
        ear *= p.smooth(lip.z + .108, lip.z + .083, v.z)
        nose = math.exp(-((v.x / .023) ** 2 + ((v.z - lip.z - .043) / .022) ** 2
                          + ((v.y - front) / .023) ** 2))
        warmth.append(min(1., ear + nose * .65))
    p.paint(body, 2, warmth)
    skin_turn = body.matrix_world.to_3x3()
    inverse = skin_turn.inverted()
    for vertex, amount in zip(body.data.vertices, amounts):
        vertex.co -= inverse @ (skin_turn @ vertex.normal).normalized() * (.0055 * amount)

    # Shape keys are assembled only after topology changes and atlas baking.
    target_names = {target for mix in EXPRESSIONS.values() for target in mix}
    with ZipFile(p.SOURCE / "faceunits01/faceunits01.zip") as archive:
        target_data = {}
        for target in target_names:
            lines = archive.read(f"targets/faceunits/{target}.target").decode().splitlines()
            deltas = {}
            for line in lines:
                fields = line.split()
                if len(fields) == 4 and fields[0].isdigit():
                    index = int(fields[0])
                    x, y, z = map(float, fields[1:])
                    deltas[index] = skin_turn @ Vector((x, -z, y)) * human_scale
            target_data[target] = deltas

    cloud = KDTree(len(body_points))
    for i, point in enumerate(p.points(body)):
        cloud.insert(point, i)
    cloud.balance()
    def source_ids(obj):
        if obj == body:
            return [entry.value for entry in body.data.attributes["faceSource"].data]
        ids = body.data.attributes["faceSource"].data
        return [ids[cloud.find(point)[1]].value for point in p.points(obj)]
    face_ids = source_ids(body)
    card_ids = [-1] * len(hair.data.vertices)
    card_ids.extend(source_ids(brows))
    card_ids.extend(source_ids(lashes))
    card_ids.extend([-1] * len(loose_hair.data.vertices))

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
        result = bpy.context.object
        result.name = title
        return result

    details = accessories(p, rig, body, tunic)
    p.activate(rig)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    parts = {"face": join("face", [body]), "solid": join("solid", [*garments.values(), earrings, *details]),
             "strands": join("strands", [hair, brows, lashes, loose_hair]), "eyes": join("eyes", [eyes])}
    floor = min(v.co.z for mesh in parts.values() for v in mesh.data.vertices)
    for title, mesh in parts.items():
        p.SIZE = {"face": 2048, "solid": 2048, "strands": 2048, "eyes": 512}[title]
        print(f"{title}: {p.triangles(mesh):,} triangles", flush=True)
        p.bake(f"{NAME}-{title}", mesh, head.z - .03, ao_samples=6)
        if title in ("face", "strands"):
            ids = face_ids if title == "face" else card_ids
            assert len(ids) == len(mesh.data.vertices)
            basis = mesh.shape_key_add(name="Basis")
            for expression, mix in EXPRESSIONS.items():
                key = mesh.shape_key_add(name=expression)
                for i, index in enumerate(ids):
                    delta = sum((target_data[target][index] * amount for target, amount in mix.items()
                                 if index in target_data[target]), Vector())
                    key.data[i].co = basis.data[i].co + delta
        mesh.location.z -= floor
    rig.location.z -= floor
    bpy.context.view_layer.update()
    def listen(_name, puppet, pose, t):
        amount = p.smooth(.12, .40, t) * p.smooth(.88, .63, t)
        puppet.turn(pose, "neck_01", Quaternion((0, 1, 0), math.radians(2.8) * amount))
        puppet.turn(pose, "head", Quaternion((0, 0, 1), math.radians(-6) * amount))

    p.ARM_ROOM = .198
    p.habit = listen
    _, poses, speed, _ = p.animate(NAME, rig, rest, motion, clips, (.72, 36, .94))
    p.export_person(NAME, rig, parts, poses, speed)


if __name__ == "__main__":
    if "--" in sys.argv:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        build()
    else:
        from people import run_main
        run_main(NAME, Path(__file__).resolve(), SOURCES)

