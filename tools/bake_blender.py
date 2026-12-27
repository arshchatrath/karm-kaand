"""Runs inside Blender; called by bake.py. Babylon (x, y, z) becomes Blender (x, z, y)."""
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np

TMP = Path(sys.argv[sys.argv.index("--") + 1])
JOB = json.loads((TMP / "job.json").read_text())
SIZE, SAMPLES = JOB["size"], JOB["samples"]
# Same sun as main.js: direction, colour, intensity.
SUN_DIR, SUN_RGB, SUN = (1, .42, -.49), (1, .79, .52), 13
SKY_RGB, SKY = (.8, .91, 1), 4.5
TUBE_RGB, TUBE = (.86, .95, 1), 14
clock = time.time()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP"):
    try:
        prefs.compute_device_type = kind
    except TypeError:
        continue
    prefs.get_devices()
    devices = [d for d in prefs.devices if d.type == kind]
    if devices:
        for d in prefs.devices:
            d.use = d.type == kind
        scene.cycles.device = "GPU"
        break
scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 10
scene.cycles.sample_clamp_indirect = 6
scene.cycles.use_adaptive_sampling = False
scene.cycles.samples = SAMPLES


def shader(name, kind, **inputs):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    node, out = tree.nodes.new(kind), tree.nodes.new("ShaderNodeOutputMaterial")
    for key, value in inputs.items():
        node.inputs[key].default_value = value
    tree.links.new(node.outputs[0], out.inputs[0])
    return mat, tree, node


def surface(m):
    mat, tree, bsdf = shader(m["name"], "ShaderNodeBsdfDiffuse")
    colour = tree.nodes.new("ShaderNodeVertexColor")
    colour.layer_name = "Col"
    last = colour.outputs[0]
    if m["image"]:
        tex, uv = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeUVMap")
        tex.image, uv.uv_map = bpy.data.images.load(m["image"]), "map"
        mix = tree.nodes.new("ShaderNodeVectorMath")
        mix.operation = "MULTIPLY"
        tree.links.new(uv.outputs[0], tex.inputs[0])
        tree.links.new(last, mix.inputs[0])
        tree.links.new(tex.outputs[0], mix.inputs[1])
        last = mix.outputs[0]
    cap = tree.nodes.new("ShaderNodeVectorMath")
    cap.operation = "MINIMUM"
    cap.inputs[1].default_value = (.85, .85, .85)
    tree.links.new(last, cap.inputs[0])
    tree.links.new(cap.outputs[0], bsdf.inputs[0])
    return mat, tree


baked, tubes = [], None
for m in JOB["meshes"]:
    if m["name"] in ("room-contact", "room-outside", "room-scribble", "room-street"):
        continue
    pos = np.array(m["positions"], "f4").reshape(-1, 3)[:, [0, 2, 1]]
    nor = np.array(m["normals"], "f4").reshape(-1, 3)[:, [0, 2, 1]]
    tri = np.array(m["indices"], "i4").reshape(-1, 3)
    face = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    flip = (face * nor[tri].sum(1)).sum(1) < 0
    corner = np.tile([0, 1, 2], (len(tri), 1))
    corner[flip] = [0, 2, 1]
    order = np.take_along_axis(tri, corner, 1)
    mesh = bpy.data.meshes.new(m["name"])
    mesh.from_pydata(pos.tolist(), [], order.tolist())
    if len(mesh.polygons) != len(tri):
        raise RuntimeError("Blender dropped faces in " + m["name"])
    obj = bpy.data.objects.new(m["name"], mesh)
    scene.collection.objects.link(obj)
    if not m["bake"]:
        tubes, _, emission = shader("tube", "ShaderNodeEmission", Color=(*TUBE_RGB, 1), Strength=TUBE)
        mesh.materials.append(tubes)
        continue
    loops = order.ravel()
    uv = mesh.uv_layers.new(name="map")
    uv.data.foreach_set("uv", np.array(m["uvs"], "f4").reshape(-1, 2)[loops].ravel())
    col = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    col.data.foreach_set("color", np.array(m["colors"], "f4"))
    light = mesh.uv_layers.new(name="light")
    mesh.uv_layers.active = light
    mat, tree = surface(m)
    mesh.materials.append(mat)
    baked.append((obj, m, corner, tri, tree))

# Sunlit street outside: its bounce is what lights the ceiling.
ground = bpy.data.meshes.new("street")
ground.from_pydata([(-60, -40, -.4), (-5.2, -40, -.4), (-5.2, 40, -.4), (-60, 40, -.4)], [], [(0, 1, 2, 3)])
ground.materials.append(shader("street", "ShaderNodeBsdfDiffuse", Color=(.36, .31, .25, 1))[0])
scene.collection.objects.link(bpy.data.objects.new("street", ground))

bpy.ops.object.select_all(action="DESELECT")
for obj, *_ in baked:
    obj.select_set(True)
bpy.context.view_layer.objects.active = baked[0][0]
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=.9, island_margin=2.5 / SIZE, margin_method="ADD", area_weight=0, correct_aspect=False,
                         scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")
print("UNWRAPPED", round(time.time() - clock), "s", flush=True)

image = bpy.data.images.new("light", SIZE, SIZE, float_buffer=True, alpha=False)
image.colorspace_settings.name = "Non-Color"
for *_, tree in baked:
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    uv = tree.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "light"
    tree.links.new(uv.outputs[0], node.inputs[0])
    tree.nodes.active = node

from mathutils import Vector
lamp = bpy.data.lights.new("sun", "SUN")
lamp.energy, lamp.color, lamp.angle = SUN, SUN_RGB, .009
sun = bpy.data.objects.new("sun", lamp)
sun.rotation_euler = Vector(SUN_DIR).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
world = scene.world = bpy.data.worlds.new("sky")
world.use_nodes = True
background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
background.inputs[0].default_value = (*SKY_RGB, 1)


def bake(sun_on, passes):
    sun.hide_render = not sun_on
    background.inputs[1].default_value = 0 if sun_on else SKY
    emission.inputs["Strength"].default_value = 0 if sun_on else TUBE
    bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, margin=4, margin_type="ADJACENT_FACES", use_clear=True)
    out = np.empty(SIZE * SIZE * 4, "f4")
    image.pixels.foreach_get(out)
    print("BAKE", sun_on, round(time.time() - clock), "s", flush=True)
    return out.reshape(SIZE, SIZE, 4)[..., :3].copy()


# The game lights the sun's first hit itself, so only its bounces are baked.
total = bake(True, {"INDIRECT"}) + bake(False, {"DIRECT", "INDIRECT"})


def denoise(rgb):
    src = bpy.data.images.new("noisy", SIZE, SIZE, float_buffer=True, alpha=False)
    src.colorspace_settings.name = "Non-Color"
    src.pixels.foreach_set(np.dstack([rgb, np.ones((SIZE, SIZE, 1), "f4")]).ravel())
    src.filepath_raw, src.file_format = str(TMP / "noisy.exr"), "OPEN_EXR"
    src.save()
    comp = bpy.data.scenes.new("denoise")
    comp.render.resolution_x = comp.render.resolution_y = SIZE
    comp.render.resolution_percentage = 100
    comp.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    comp.collection.objects.link(comp.camera)
    comp.render.engine = "CYCLES"
    comp.cycles.samples = 1
    tree = bpy.data.node_groups.new("denoise", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    comp.compositing_node_group = tree
    a, b, c = (tree.nodes.new(n) for n in ("CompositorNodeImage", "CompositorNodeDenoise", "NodeGroupOutput"))
    a.image = bpy.data.images.load(src.filepath_raw)
    a.image.colorspace_settings.name = "Non-Color"
    tree.links.new(a.outputs[0], b.inputs[0])
    tree.links.new(b.outputs[0], c.inputs[0])
    comp.render.use_compositing = True
    comp.render.image_settings.file_format = "OPEN_EXR"
    comp.render.image_settings.color_depth = "32"
    comp.render.filepath = str(TMP / "clean.exr")
    bpy.ops.render.render(write_still=True, scene=comp.name)
    clean = bpy.data.images.load(comp.render.filepath)
    clean.colorspace_settings.name = "Non-Color"
    out = np.empty(SIZE * SIZE * 4, "f4")
    clean.pixels.foreach_get(out)
    out = out.reshape(SIZE, SIZE, 4)[..., :3]
    if abs(out.mean() / rgb.mean() - 1) > .1:
        raise RuntimeError(f"denoise changed the energy: {rgb.mean()} -> {out.mean()}")
    return out


total = np.maximum(denoise(total), 0)
lit = total[total.max(2) > 0]
span = float(np.percentile(lit, 99.9))
print("LIGHT mean", lit.mean(0), "p99.9", span, "coverage", len(lit) / SIZE ** 2, flush=True)

out = bpy.data.images.new("out", SIZE, SIZE, alpha=False)
out.colorspace_settings.name = "Non-Color"
out.pixels.foreach_set(np.dstack([np.sqrt(np.clip(total / span, 0, 1)), np.ones((SIZE, SIZE, 1), "f4")]).astype("f4").ravel())
out.filepath_raw, out.file_format = str(TMP / "light.png"), "PNG"
out.save()

blob, rows = bytearray(), []
for obj, m, corner, tri, _ in baked:
    uv = np.empty(len(tri) * 6, "f4")
    obj.data.uv_layers["light"].data.foreach_get("uv", uv)
    back = np.argsort(corner, 1)  # undo the winding flips
    uv = np.take_along_axis(uv.reshape(-1, 3, 2), back[..., None], 1).reshape(-1, 2)
    q = np.round(np.clip(uv, 0, 1) * 65535).astype("u4")
    keys = np.column_stack([tri.ravel(), q])
    unique, index = np.unique(keys, axis=0, return_inverse=True)
    rows.append(dict(name=m["name"], signature=m["signature"], vertices=len(unique), indices=int(tri.size), offset=len(blob)))
    blob += unique[:, 0].astype("<u4").tobytes() + index.ravel().astype("<u4").tobytes() + unique[:, 1:].astype("<u2").tobytes()
(TMP / "room-light.bin").write_bytes(blob)
(TMP / "room-light.json").write_text(json.dumps(dict(range=span, meshes=rows)))
print("DONE", round(time.time() - clock), "s")
