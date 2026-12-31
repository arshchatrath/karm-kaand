"""Reusable scene construction functions. Import inside Blender."""
import json
import math
import os
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np

SRC = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
PH = SRC / "polyhaven"
SIGNS = SRC / "coaching-building" / "signs"
USED = {}  # every library item this scene loaded, for the credits


def credit(folder, name):
    """Remember who made a library item. Quixel folders have no source.json, so use the pack lists."""
    path = next((p for p in (folder / "source.json", folder.parent / "source.json") if p.is_file()), None)
    if path:
        info = json.loads(path.read_text(encoding="utf-8"))
    else:
        info = dict(name=name, author="Quixel Megascans", license="Fab Standard License")
        for pack, listing in (("junkyard_mid", "a984aac1-d20f-4232-8ce8-212e1695aaf6"),
                              ("warehouse_mid", "a3149fab-3906-4043-b6ee-3937b752a06c"),
                              ("unfinished_building_high", "25f2e7e5-5cca-48a5-99a3-35c38b8240ac")):
            guide = Path(__file__).resolve().parents[1] / "qa" / "scout" / f"{pack}.txt"
            if guide.is_file() and f" {name} " in guide.read_text(encoding="utf-8"):
                info["url"] = f"https://www.fab.com/listings/{listing}"
                break
    USED[name] = dict(name=info["name"] if info["name"] != "Bazaar" else name, author=info["author"], license=info["license"],
                      url=info.get("url", ""), modifications="Resized, simplified, retinted and baked into light textures")


BOX = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)



def mesh(name, verts, faces, mat, uv=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    if uv:
        layer = me.uv_layers.new()
        for loop, c in zip(layer.data, uv * len(faces)):
            loop.uv = c
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o



def box(name, lo, hi, mat):
    return mesh(name, [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], BOX, mat)



def thick(o, depth=.004):
    """Give a thin sheet its own back, behind the front. Two faces in one place would shadow each other in the bake."""
    shell = o.modifiers.new("Own back", "SOLIDIFY")
    shell.thickness, shell.use_rim = depth, False
    return o


def islands(o):
    """Per connected part: vertex count, low corner, high corner."""
    me, n = o.data, len(o.data.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
    e = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", e)
    e, lab = e.reshape(-1, 2), np.arange(n)
    while True:
        low = np.minimum(lab[e[:, 0]], lab[e[:, 1]])
        new = lab.copy()
        np.minimum.at(new, e[:, 0], low)
        np.minimum.at(new, e[:, 1], low)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    _, inv, count = np.unique(lab, return_inverse=True, return_counts=True)
    lo = np.full((len(count), 3), 1e9)
    hi = -lo
    np.minimum.at(lo, inv, co)
    np.maximum.at(hi, inv, co)
    return count, lo, hi



def surface(name, folder=None, tint=(1, 1, 1), tile=2.5, rough=.8, dirt=.6, metal=0, gain=1):
    """A tiled scan plus grime: rain streaks, splash near the road and dust in corners."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    add = lambda kind, **k: (lambda n: [setattr(n, a, v) for a, v in k.items()] and n or n)(t.nodes.new("ShaderNode" + kind))
    link = lambda a, b: t.links.new(a, b)
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rough, metal
    pos = add("NewGeometry").outputs["Position"]

    def mix(kind, fac, a, b):
        n = add("Mix", data_type="RGBA", blend_type=kind)
        for i, v in ((0, fac), (6, a), (7, b)):
            link(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v)
        return n.outputs[2]

    def noise(scale, lo, hi):
        mp = add("Mapping")
        mp.inputs["Scale"].default_value = scale
        link(pos, mp.inputs["Vector"])
        n = add("TexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1, 6
        link(mp.outputs[0], n.inputs["Vector"])
        r = add("MapRange")
        r.inputs[1].default_value, r.inputs[2].default_value = lo, hi
        link(n.outputs[0], r.inputs[0])
        return r.outputs[0]

    color = (*tint, 1)
    if folder:
        credit(PH / folder, folder)
        mp = add("Mapping")
        mp.inputs["Scale"].default_value = (1 / tile,) * 3
        link(pos, mp.inputs["Vector"])

        def image(channel):
            n = add("TexImage", projection="BOX", projection_blend=.2)
            n.image = bpy.data.images.load(str(PH / folder / f"{folder}_{channel}.jpg"), check_existing=True)
            if channel != "Diffuse":
                n.image.colorspace_settings.name = "Non-Color"
            link(mp.outputs[0], n.inputs[0])
            return n.outputs[0]
        color = mix("MULTIPLY", 1.0, image("Diffuse"), (*(c * gain for c in tint), 1))
        link(image("Rough"), bsdf.inputs["Roughness"])
        bump = add("Bump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .35, .02
        link(image("Diffuse"), bump.inputs["Height"])
        link(bump.outputs[0], bsdf.inputs["Normal"])
    if dirt:
        scaled = lambda v, k: (lambda n: (link(v, n.inputs[0]), setattr(n.inputs[1], "default_value", k), n.outputs[0])[-1])(add("Math", operation="MULTIPLY"))
        color = mix("MULTIPLY", scaled(noise((2.6, 2.6, .16), .5, .78), dirt), color, (.33, .29, .24, 1))
        color = mix("MULTIPLY", scaled(noise((.35, .35, .3), .45, .7), dirt * .7), color, (.62, .55, .45, 1))
        ao = add("AmbientOcclusion", samples=6)
        ao.inputs["Distance"].default_value = .5
        r = add("MapRange")
        r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .35, .95, 1, 0
        link(ao.outputs["AO"], r.inputs[0])
        color = mix("MULTIPLY", scaled(r.outputs[0], dirt), color, (.36, .31, .26, 1))
        z = add("SeparateXYZ")
        link(pos, z.inputs[0])
        r = add("MapRange")
        r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .1, 1.5, 1, 0
        link(z.outputs[2], r.inputs[0])
        color = mix("MULTIPLY", scaled(r.outputs[0], dirt), color, (.5, .4, .3, 1))
    if hasattr(color, "links"):
        link(color, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = color
    return m



def sign_material(name, painted=False):
    m = surface(name, rough=.92 if painted else .45, dirt=0)
    t = m.node_tree
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    img = t.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(str(SIGNS / f"{name}.png"))
    img.extension = "EXTEND"
    fade = t.nodes.new("ShaderNodeHueSaturation")  # years of sun
    fade.inputs["Saturation"].default_value, fade.inputs["Value"].default_value = .78, .82
    t.links.new(img.outputs[0], fade.inputs["Color"])
    noise = t.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.2, 8
    ramp = t.nodes.new("ShaderNodeMapRange")
    ramp.inputs[1].default_value, ramp.inputs[2].default_value, ramp.inputs[4].default_value = .48, .8, .55
    t.links.new(noise.outputs[0], ramp.inputs[0])
    dust = t.nodes.new("ShaderNodeMix")
    dust.data_type = "RGBA"
    dust.inputs[7].default_value = (.3, .25, .19, 1)
    t.links.new(ramp.outputs[0], dust.inputs[0])
    t.links.new(fade.outputs[0], dust.inputs[6])
    color = dust.outputs[2]
    if painted:  # old paint on plaster: rain streaks, and the wall showing through where it has flaked
        fade.inputs["Value"].default_value, fade.inputs["Saturation"].default_value = .72, .85
        pos, at = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeMapping")
        t.links.new(pos.outputs["Position"], at.inputs["Vector"])
        at.inputs["Scale"].default_value = (1 / 3,) * 3
        wall = t.nodes.new("ShaderNodeTexImage")
        wall.projection, wall.projection_blend = "BOX", .2
        wall.image = bpy.data.images.load(str(PH / "painted_plaster_wall" / "painted_plaster_wall_Diffuse.jpg"), check_existing=True)
        t.links.new(at.outputs[0], wall.inputs[0])
        for scale, lo, hi, most in (((5, 5, 5), .56, .66, .9), ((3, 3, .2), .5, .8, .55)):
            streak, fleck, amount, layer = (t.nodes.new("ShaderNode" + k) for k in ("Mapping", "TexNoise", "MapRange", "Mix"))
            streak.inputs["Scale"].default_value = scale
            t.links.new(pos.outputs["Position"], streak.inputs["Vector"])
            t.links.new(streak.outputs[0], fleck.inputs["Vector"])
            fleck.inputs["Scale"].default_value, fleck.inputs["Detail"].default_value = 1, 9
            for i, v in ((1, lo), (2, hi), (4, most)):
                amount.inputs[i].default_value = v
            t.links.new(fleck.outputs[0], amount.inputs[0])
            layer.data_type = "RGBA"
            t.links.new(amount.outputs[0], layer.inputs[0])
            t.links.new(color, layer.inputs[6])
            t.links.new(wall.outputs[0], layer.inputs[7])
            color = layer.outputs[2]
    t.links.new(color, bsdf.inputs["Base Color"])
    return m



def _fab_material(name, folder, maps):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    bsdf = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")

    def image(path, data=False):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path), check_existing=bool(maps))
        if data:
            node.image.colorspace_settings.name = "Non-Color"
        return node.outputs["Color"]

    if not maps:
        bsdf.inputs["Roughness"].default_value = .85
        tree.links.new(image(min(folder.glob("*.jpg"))), bsdf.inputs["Base Color"])
        return m

    def channel(key):
        return image(folder / "pbr" / f"{name}_{maps}K_{key}.jpg", data=key != "BaseColor")

    # This archive uses OpenGL normals. Green follows the height slope in the upward UV direction.
    normal = tree.nodes.new("ShaderNodeNormalMap")
    tree.links.new(channel("Normal"), normal.inputs["Color"])
    tree.links.new(normal.outputs[0], bsdf.inputs["Normal"])
    tree.links.new(channel("Roughness"), bsdf.inputs["Roughness"])

    occlusion = "AO" if (folder / "pbr" / f"{name}_{maps}K_AO.jpg").exists() else "Cavity"
    ao = tree.nodes.new("ShaderNodeMixRGB")
    ao.blend_type, ao.inputs[0].default_value = "MULTIPLY", .52 if occlusion == "AO" else .33
    tree.links.new(channel("BaseColor"), ao.inputs[1])
    tree.links.new(channel(occlusion), ao.inputs[2])
    tint = tree.nodes.new("ShaderNodeMixRGB")
    tint.name = "Scan tint"
    tint.blend_type, tint.inputs[0].default_value = "MULTIPLY", 1
    tint.inputs[2].default_value = (1, 1, 1, 1)
    tree.links.new(ao.outputs[0], tint.inputs[1])
    tree.links.new(tint.outputs[0], bsdf.inputs["Base Color"])
    return m


def load(name, pick=None, *, maps=None):
    """Use the existing preview material, or an explicit full-map Bazaar resolution in Ki pixels."""
    had = set(bpy.data.objects)
    path = next((path for library in ("bazaar", "quixel", "polyhaven")
                 for ext in ("fbx", "gltf", "glb")
                 if (path := SRC / library / name / f"{name}.{ext}").is_file()), None)
    if path is None:
        raise FileNotFoundError(f"{name}: model missing from bazaar, quixel and polyhaven in {SRC}")
    credit(path.parent, name)
    fab = path.suffix == ".fbx"
    if fab:
        bpy.ops.import_scene.fbx(filepath=str(path))
    else:
        bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in had]
    keep = [o for o in new if o.type == "MESH" and (not pick or o.name.split(".")[0] in pick)]
    parts = {}
    for o in keep:
        o.data.transform(o.matrix_world)
        pts = np.array([v.co[:] for v in o.data.vertices])
        lo, hi = pts.min(0), pts.max(0)
        o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
        if fab:
            m = _fab_material(name, path.parent, maps)
            o.data.materials.clear()
            o.data.materials.append(m)
        parts[o.name.split(".")[0]] = (o.data, hi - lo)
    for o in new:
        bpy.data.objects.remove(o)
    return parts



def put(part, at, yaw=0, scale=1, limit=None):
    o = bpy.data.objects.new("prop", part[0])
    o.location, o.rotation_euler = at, (0, 0, yaw)
    o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    bpy.context.scene.collection.objects.link(o)
    if limit and tris(o) > limit:
        o.modifiers.new("d", "DECIMATE").ratio = limit / tris(o)
    return o



def wires(ends, thickness=.011, mat=None):
    cu = bpy.data.curves.new("wires", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", thickness, 0
    for a, b, sag in ends:
        s = cu.splines.new("POLY")
        s.points.add(11)
        for i, p in enumerate(s.points):
            k = i / 11
            q = Vector(a).lerp(Vector(b), k)
            p.co = (q.x, q.y, q.z - sag * 4 * k * (1 - k), 1)
    cu.materials.append(mat or surface("black", tint=(.018, .018, .02), rough=.42, dirt=.3))
    obj = bpy.data.objects.new("wires", cu)
    bpy.context.scene.collection.objects.link(obj)
    return obj



def wheel(lo, hi, materials=None):
    """A light bicycle wheel (tyre, rim, spokes) filling the box of the original."""
    RUBBER, CHROME = materials or (
        surface("rubber", tint=(.03, .03, .03), dirt=.25),
        surface("chrome", tint=(.5, .5, .48), rough=.35, metal=.8, dirt=.3),
    )
    c, radius = (lo + hi) / 2, (hi - lo).max() / 2
    thin = int(np.argmin(hi - lo))
    side, a, b = np.eye(3)[thin], np.eye(3)[(thin + 1) % 3], np.eye(3)[(thin + 2) % 3]
    out = lambda k, n: a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)
    def ring(r, t, n, m, mat):
        verts = [c + out(i, n) * (r + t * math.cos(2 * math.pi * j / m)) + side * t * math.sin(2 * math.pi * j / m) for i in range(n) for j in range(m)]
        faces = [(i * m + j, i * m + (j + 1) % m, (i + 1) % n * m + (j + 1) % m, (i + 1) % n * m + j) for i in range(n) for j in range(m)]
        return mesh("wheel", verts, faces, mat)
    t, verts, faces = radius * .055, [], []
    for i in range(28):
        hub, rim, w = c + side * t * (1 if i % 2 else -1), c + out(i, 28) * radius * .9, radius * .004
        o, k = out(i + 7, 28), len(verts)
        verts += [p + w * q for p in (hub, rim) for q in (o + side, -o + side, -2 * side)]
        faces += [(k + n, k + (n + 1) % 3, k + 3 + (n + 1) % 3, k + 3 + n) for n in range(3)]
    return [ring(radius - t, t, 32, 7, RUBBER), ring(radius * .885, t * .5, 32, 5, CHROME), ring(t * 1.2, t * .9, 8, 5, CHROME), mesh("wheel", verts, faces, CHROME)]



def detailed_vehicle(name, variant, lod):
    """Load generated vehicle mesh data in its place-builder coordinate frame."""
    folder = SRC / "vehicles" / name
    path = folder / variant / f"{lod}.blend"
    with bpy.data.libraries.load(str(path), link=False) as (available, requested):
        if "Vehicle" not in available.meshes:
            raise ValueError(f"{path} has no Vehicle mesh")
        requested.meshes = ["Vehicle"]
    [vehicle_mesh] = requested.meshes
    coordinates = np.array([vertex.co[:] for vertex in vehicle_mesh.vertices])
    size = coordinates.max(axis=0) - coordinates.min(axis=0)
    credit(folder, f"{name}-{variant}-{lod}")
    reference = json.loads((folder / "source.json").read_text(encoding="utf-8"))
    USED[f"{name}-{variant}-{lod}"].update({
        key: reference[key] for key in ("sourceSha256", "modifications") if key in reference
    })
    return vehicle_mesh, size


def vehicle(name, length, cover=(), wheels="", wheel_materials=None):
    """A downloaded model as one mesh: nose to tail along X, wheels on the ground."""
    had = set(bpy.data.objects)
    credit(SRC / name, name)
    bpy.ops.import_scene.gltf(filepath=str(SRC / name / f"{name}.glb"))
    new = [o for o in bpy.data.objects if o not in had]
    keep = [o for o in new if o.type == "MESH"]
    for o in keep:
        o.data.transform(o.matrix_world)
        o.parent, o.matrix_world = None, Matrix()
    if wheels:  # spokes and tyre treads cannot be simplified: build new ones where they were
        fresh = []
        for o in [o for o in keep if o.name.split("_")[0] in wheels]:
            pts = np.array([v.co[:] for v in o.data.vertices])
            fresh += wheel(pts.min(0), pts.max(0), wheel_materials)
        keep = [o for o in keep if not any(w in o.name for w in ("Tire", "Spokes", "Spikes")) and tris(o) < 9000] + fresh  # the 34,000-triangle chain goes; its guard stays
    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    if len(keep) > 1:
        bpy.ops.object.join()
    me = bpy.context.view_layer.objects.active.data
    for image, x0, y0, x1, y1 in ((i, *c) for i in {n.image for m in me.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and
                                                     any(l.to_socket.name == "Base Color" for l in n.outputs[0].links)} for c in cover):
        w, h = image.size  # maker's badges: painted over with the colour beside them
        px = np.empty(w * h * 4, np.float32)
        image.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)
        px[int((1 - y1) * h):int((1 - y0) * h), int(x0 * w):int(x1 * w)] = px[int((1 - y1) * h) - 3, int(x0 * w)]
        image.pixels.foreach_set(px.ravel())
        image.update()
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0004 * length)  # closed seams, or simplifying tears holes
    b.to_mesh(me)
    b.free()
    pts = np.array([v.co[:] for v in me.vertices])
    flat = pts[:, :2] - pts[:, :2].mean(0)
    axis = np.linalg.eigh(flat.T @ flat)[1][:, 1]
    me.transform(Matrix.Rotation(-math.atan2(axis[1], axis[0]), 4, "Z"))
    pts = np.array([v.co[:] for v in me.vertices])
    lo, hi = pts.min(0), pts.max(0)
    me.transform(Matrix.Scale(length / (hi[0] - lo[0]), 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
    for o in set(bpy.data.objects) - had:
        bpy.data.objects.remove(o)
    print("VEHICLE", name, ((hi - lo) * length / (hi[0] - lo[0])).round(2), flush=True)
    return me, hi - lo



def shade(x0, x1, y0, y1, z, tint, poles=None):
    """A plastic sheet on four bamboo poles, sagging in the middle."""
    n, m = 9, 6
    verts = [(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * j / (m - 1),
              z + .35 * j / (m - 1) - .22 * math.sin(math.pi * i / (n - 1)) * math.sin(math.pi * (j + .6) / m) + .025 * math.sin(i * 2.1 + j)) for j in range(m) for i in range(n)]
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]
    sheet = surface("sheet", tint=tint, rough=.55, dirt=.35)
    for up in (True, False):
        o = mesh("prop", [(x, y, h + .006 * up) for x, y, h in verts], [f if up else f[::-1] for f in faces], sheet)
        o.data.polygons.foreach_set("use_smooth", [True] * len(faces))
    bamboo = poles or surface("bamboo", tint=(.42, .3, .16), dirt=.4)
    for x, y, h in ((x0, y0, z), (x1, y0, z), (x0, y1, z + .35), (x1, y1, z + .35)):
        box("prop", (x - .025, y - .025, .15), (x + .025, y + .025, h + .08), bamboo)



def model(name, height=None, limit=None):
    """Load a GLB as one mesh, centred horizontally and resting at zero. Slum pack pieces go by their name after SM_F05_."""
    previous = set(bpy.data.objects)
    path = SRC / name / f"{name}.glb"
    if path.is_file():
        credit(path.parent, name)
    else:
        path = SRC / "slum" / f"SM_F05_{name}.glb"
        USED[name] = dict(name=f"Slum Alley: {name}", author="Slum Alley pack on Fab", license="Fab Standard License",
                          url="https://www.fab.com/listings/56c35579-348b-41f1-bfe5-a8e738a4e25c",
                          modifications="Resized, simplified, retinted and baked into light textures")
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = set(bpy.data.objects) - previous
    meshes = sorted((obj for obj in imported if obj.type == "MESH"), key=lambda obj: obj.name)
    if not meshes:
        raise ValueError(f"{name}: GLB contains no mesh")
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
    points = np.array([vertex.co[:] for vertex in active.data.vertices])
    lo, hi = points.min(0), points.max(0)
    size = hi - lo
    scale = height / size[2] if height is not None else 1
    centre = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
    active.data.transform(Matrix.Scale(scale, 4) @ Matrix.Translation(centre))
    if limit and tris(active) > limit:
        modifier = active.modifiers.new("Decimate", "DECIMATE")
        modifier.ratio = limit / tris(active)
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    data = active.data
    for obj in set(bpy.data.objects) - previous:
        bpy.data.objects.remove(obj)
    return data, size * scale


def calc(tree, operation, *values, clamp=True):
    """One math node; values are numbers or sockets."""
    node = tree.nodes.new("ShaderNodeMath")
    node.operation, node.use_clamp = operation, clamp
    for socket, value in zip(node.inputs, values):
        if hasattr(value, "links"):
            tree.links.new(value, socket)
        else:
            socket.default_value = value
    return node.outputs[0]


def blend(tree, fac, a, b, mode="MIX"):
    """One colour mix node; colours are (r, g, b) or sockets."""
    node = tree.nodes.new("ShaderNodeMixRGB")
    node.blend_type = mode
    for socket, value in zip(node.inputs, (fac, a, b)):
        if hasattr(value, "links"):
            tree.links.new(value, socket)
        else:
            socket.default_value = value if isinstance(value, (int, float)) else (*value, 1)
    return node.outputs[0]


def marked_floor(material, area, *, worn=(), ruts=(), oil=(), water=(), dust="dirt_floor", dust_tint=(.66, .6, .53),
                 dust_tile=2.4, water_color=(.23, .23, .25), pixels=36, seed=7):
    """Draw use into a scanned floor: worn paths, wheel ruts, stains and puddles.

    area is (x0, x1, y0, y1). worn holds lines of points, ruts (line, half gauge), oil and water (x, y, rx, ry)."""
    x0, x1, y0, y1 = area
    gx, gy = np.meshgrid(np.arange(x0, x1, 1 / pixels), np.arange(y0, y1, 1 / pixels))
    rng = np.random.default_rng(seed)

    def blotches(cell):
        u, v = (gx - x0) / cell, (gy - y0) / cell
        table = rng.random((int(v.max()) + 3, int(u.max()) + 3))
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        return (table[j, i] * (1 - a) + table[j, i + 1] * a) * (1 - b) + (table[j + 1, i] * (1 - a) + table[j + 1, i + 1] * a) * b

    def away(line):
        best = np.full(gx.shape, 99.)
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            dx, dy = bx - ax, by - ay
            t = np.clip(((gx - ax) * dx + (gy - ay) * dy) / (dx * dx + dy * dy), 0, 1)
            best = np.minimum(best, np.hypot(gx - ax - t * dx, gy - ay - t * dy))
        return best

    rough = .5 * blotches(1.3) + .3 * blotches(.45) + .2 * blotches(.14)
    layers = {name: np.zeros(gx.shape) for name in ("worn", "ruts", "oil", "water", "damp")}
    for line in worn:
        layers["worn"] = np.maximum(layers["worn"], np.clip(1.35 - away(line) / .75 + (rough - .5) * 1.1, 0, 1))
    for line, gauge in ruts:
        cleats = .72 + .28 * np.sign(np.sin((gx + gy * 1.3) * 34))
        track = np.clip(1.5 - np.abs(away(line) - gauge) / .1, 0, 1)
        layers["ruts"] = np.maximum(layers["ruts"], track * cleats * np.clip(rough * 3 - .75, 0, 1))
    for x, y, rx, ry in oil:
        layers["oil"] = np.maximum(layers["oil"], .9 * (1.5 - np.hypot((gx - x) / rx, (gy - y) / ry) - (rough - .4) * 1.5))
    for x, y, rx, ry in water:
        layers["water"] = np.maximum(layers["water"], 16 * (1.05 - np.hypot((gx - x) / rx, (gy - y) / ry) - (rough - .5) * 1.3))
    wet = np.clip(layers["water"], 0, 1)
    for reach, strength in ((2, 1), (5, .8), (9, .55), (14, .3), (20, .12)):
        for i in range(8):
            shift = (round(reach * math.sin(i * .785)), round(reach * math.cos(i * .785)))
            layers["damp"] = np.maximum(layers["damp"], strength * np.roll(wet, shift, (0, 1)))

    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    where = tree.nodes.new("ShaderNodeMapping")
    where.inputs["Location"].default_value = (-x0 / (x1 - x0), -y0 / (y1 - y0), 0)
    where.inputs["Scale"].default_value = (1 / (x1 - x0), 1 / (y1 - y0), 1)
    tree.links.new(position, where.inputs["Vector"])
    mask = {}
    for name, values in layers.items():
        values = np.clip(values, 0, 1).astype(np.float32)
        image = bpy.data.images.new(f"{material.name} {name}", values.shape[1], values.shape[0], float_buffer=True)
        image.colorspace_settings.name = "Non-Color"
        image.pixels.foreach_set(np.repeat(values[:, :, None], 4, 2).ravel())
        image.pack()
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image, node.extension = image, "EXTEND"
        tree.links.new(where.outputs[0], node.inputs[0])
        mask[name] = node.outputs[0]
    credit(PH / dust, dust)
    tiled = tree.nodes.new("ShaderNodeMapping")
    tiled.inputs["Scale"].default_value = (1 / dust_tile,) * 3
    tree.links.new(position, tiled.inputs["Vector"])
    dry = tree.nodes.new("ShaderNodeTexImage")
    dry.image = bpy.data.images.load(str(PH / dust / f"{dust}_Diffuse.jpg"), check_existing=True)
    tree.links.new(tiled.outputs[0], dry.inputs[0])

    color = shader.inputs["Base Color"].links[0].from_socket
    color = blend(tree, calc(tree, "MULTIPLY", mask["worn"], .8), color, blend(tree, 1, dry.outputs[0], dust_tint, "MULTIPLY"))
    color = blend(tree, calc(tree, "MULTIPLY", mask["ruts"], .8), color, (.075, .058, .042))
    color = blend(tree, mask["damp"], color, (.42, .38, .35), "MULTIPLY")
    color = blend(tree, mask["oil"], color, (.13, .125, .13), "MULTIPLY")
    tree.links.new(blend(tree, mask["water"], color, water_color), shader.inputs["Base Color"])
    gloss = blend(tree, mask["oil"], shader.inputs["Roughness"].links[0].from_socket, (.38,) * 3)
    tree.links.new(blend(tree, mask["water"], gloss, (.05,) * 3), shader.inputs["Roughness"])
    tree.links.new(calc(tree, "MULTIPLY", calc(tree, "SUBTRACT", mask["water"], .85), 3.3), shader.inputs["Metallic"])
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .8, .05
    tree.links.new(calc(tree, "SUBTRACT", .9, mask["ruts"]), bump.inputs["Height"])
    tree.links.new(shader.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    still = tree.nodes.new("ShaderNodeMix")
    still.data_type = "VECTOR"
    tree.links.new(mask["water"], still.inputs[0])
    tree.links.new(bump.outputs[0], still.inputs[4])
    still.inputs[5].default_value = (0, 0, 1)
    tree.links.new(still.outputs[1], shader.inputs["Normal"])


def dome(material, radius=70, low=-6):
    """A sky picture around the place, baked as its own part. The exporter keeps it out of the lighting."""
    columns, rows = 48, 14
    verts, faces, uv = [], [], []
    for j in range(rows + 1):
        up = math.radians(low + (89.5 - low) * (j / rows) ** 1.3)
        verts += [(radius * math.cos(up) * math.cos(math.tau * i / columns), radius * math.cos(up) * math.sin(math.tau * i / columns),
                   radius * math.sin(up)) for i in range(columns)]
    for j in range(rows):
        for i in range(columns):
            faces.append((j * columns + i, (j + 1) * columns + i, (j + 1) * columns + (i + 1) % columns, j * columns + (i + 1) % columns))
            uv += [(i / columns, j / rows), (i / columns, (j + 1) / rows), ((i + 1) / columns, (j + 1) / rows), ((i + 1) / columns, j / rows)]
    o = part(mesh("sky", verts, faces, material), "sky")
    layer = o.data.uv_layers.active or o.data.uv_layers.new(name="UVMap")
    layer.uv.foreach_set("vector", [v for pair in uv for v in pair])
    o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = False
    return o


def finish(prefix, walk, obstacles, spawn, exits_note, sky, *, sources=(), chapter="", metadata=None):
    """Save the scene and version 1 metadata. Pass the exit as [x, y]."""
    scene = bpy.context.scene
    scene["place"] = json.dumps(dict(walk=walk, obstacles=obstacles, spawn=spawn,
                                     entrance=exits_note, sky=sky, **(metadata or {})))
    scene["place_sources"] = json.dumps(list(sources) or list(USED.values()))
    scene["place_chapter"] = chapter
    print("PLACE", scene["place"], flush=True)
    path = SRC / "places" / f"{prefix}.blend"
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


def part(object, name):
    """Assign a mesh or curve to a baked atlas."""
    object["place_part"] = name
    return object
