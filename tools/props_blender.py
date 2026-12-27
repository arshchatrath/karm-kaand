"""Runs inside Blender; called by props.py. Shrinks downloaded models into src/props/*.json + public/prop-*.jpg."""
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np

ARGS = sys.argv[sys.argv.index("--") + 1:]
SRC, ROOT, ONLY = Path(ARGS[0]), Path(ARGS[1]), ARGS[2:]
# height in metres, triangle budget
PROPS = {
    "almirah": dict(model="locker-old", height=1.98, tris=5000),
    "fan": dict(model="fan", height=.56, tris=1938, hang=True),
    "bag-a": dict(model="backpack-grey", height=.45, tris=1398),
    "bag-b": dict(model="backpack-black", height=.44, tris=3600),
    "bottle": dict(model="bottle-steel", height=.235, tris=700, parts=True),
}


def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SRC / name / f"{name}.glb"))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        world = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(world)
        if world.determinant() < 0:
            o.data.flip_normals()
        o.matrix_world = Matrix()
    return meshes


def bounds(meshes):
    pts = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in meshes])
    return pts, pts.min(0), pts.max(0)


def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def join(meshes):
    activate(meshes[0])
    for o in meshes:
        o.select_set(True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def decimate(obj, tris):
    activate(obj)
    count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if count > tris:
        mod = obj.modifiers.new("d", "DECIMATE")
        mod.ratio = tris / count
        bpy.ops.object.modifier_apply(modifier=mod.name)


def write(obj, name):
    """Babylon is left handed and y up: (x, y, z) -> (x, z, y), clockwise triangles."""
    me = obj.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data if me.uv_layers else None
    seen, pos, nor, uvs, idx = {}, [], [], [], []
    for t in me.loop_triangles:
        corner = []
        for loop, n in zip(t.loops, t.split_normals):
            p = me.vertices[me.loops[loop].vertex_index].co
            u = uv[loop].uv if uv else (0, 0)
            row = (round(p.x * 1e4), round(p.z * 1e4), round(p.y * 1e4), round(n[0] * 100), round(n[2] * 100), round(n[1] * 100),
                   round(u[0] * 8192), round(u[1] * 8192))
            if row not in seen:
                seen[row] = len(seen)
                pos += row[:3]
                nor += row[3:6]
                uvs += row[6:]
            corner.append(seen[row])
        a, b, c = (np.array(pos[i * 3:i * 3 + 3], float) for i in corner)
        n = sum(np.array(nor[i * 3:i * 3 + 3], float) for i in corner)
        idx += corner if np.dot(np.cross(b - a, c - a), n) < 0 else [corner[0], corner[2], corner[1]]
    out = ROOT / "src" / "props" / f"{name}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(positions=pos, normals=nor, uvs=uvs, indices=idx), separators=(",", ":")))
    print("PROP", name, len(idx) // 3, "tris", len(seen), "verts", out.stat().st_size, flush=True)


def source_image(socket):
    todo = [socket]
    while todo:
        for link in todo.pop().links:
            if link.from_node.type == "TEX_IMAGE":
                return link.from_node.image
            todo += [s for s in link.from_node.inputs if s.is_linked]


def save(image, name, size=1024):
    if image.size[0] > size:  # never copy(): a freshly baked image copies as black
        image.scale(size, size)
    image.filepath_raw, image.file_format = str(ROOT / "public" / f"{name}.jpg"), "JPEG"
    image.save(quality=88)


def prop(name, model, height, tris, hang=False, parts=False):
    meshes = load(model)
    pts, lo, hi = bounds(meshes)
    k = height / (hi[2] - lo[2])
    if hang:  # origin on the rod, at the ceiling
        rod = pts[pts[:, 2] > hi[2] - .1 * (hi[2] - lo[2])]
        origin = (*((rod.min(0) + rod.max(0)) / 2)[:2], hi[2])
    else:
        origin = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])
    for o in meshes:
        o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(origin)))
    if parts:
        for o in meshes:
            decimate(o, tris * len(o.data.polygons) // sum(len(m.data.polygons) for m in meshes))
            write(o, f"{name}-{'cap' if 'cap' in o.name else 'body'}")
        return
    obj = join(meshes)
    decimate(obj, tris)
    write(obj, name)
    shader = next(n for n in obj.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for key, suffix in (("Base Color", "Diffuse"), ("Normal", "nor_gl"), ("Roughness", "Rough")):
        image = source_image(shader.inputs[key])
        if image:
            save(image, f"prop-{name}_{suffix}")


def street():
    """The block across the road: far away and never lit by the game, so its light is baked in."""
    meshes = load("soviet-block")
    pts, lo, hi = bounds(meshes)
    ground = max(meshes, key=lambda o: o.dimensions.x * o.dimensions.y / max(o.dimensions.z, .01))
    walls, wlo, whi = bounds([o for o in meshes if o is not ground])
    obj = join(meshes)
    turn = Matrix.Rotation(math.pi / 2 if whi[0] - wlo[0] > whi[1] - wlo[1] else 0, 4, "Z")
    obj.data.transform(turn @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -wlo[2])))
    _, lo, hi = bounds([obj])
    obj.data.transform(Matrix.Translation((-5.3 - hi[0], 0, -.35)))  # lot ends at our wall
    print("STREET", [round(float(n), 1) for n in (*lo, *hi)], "walls", (whi - wlo).round(1), flush=True)
    decimate(obj, 26000)
    # Only what the classroom can see: up, or towards +x.
    activate(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.x < .05 and f.normal.z < .5], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    atlas = obj.data.uv_layers.new(name="atlas")
    for layer in obj.data.uv_layers:  # source textures keep reading the original layer
        layer.active_render = layer.name != "atlas"
    obj.data.uv_layers.active = atlas
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.1, island_margin=.0008)
    bpy.ops.object.mode_set(mode="OBJECT")
    image = bpy.data.images.new("street", 4096, 4096)
    for mat in obj.data.materials:
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        mat.node_tree.nodes.active = node
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 64
    world = scene.world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.62, .74, .9, 1)
    lamp = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    lamp.data.energy, lamp.data.color = 3, (1, .84, .62)
    lamp.rotation_euler = Vector((-.35, .75, -.5)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(lamp)
    bpy.ops.object.bake(type="COMBINED", margin=4)
    save(image, "prop-street_Diffuse", 4096)
    write(obj, "street")


for name, spec in PROPS.items():
    if not ONLY or name in ONLY:
        prop(name, **spec)
if not ONLY or "street" in ONLY:
    street()
