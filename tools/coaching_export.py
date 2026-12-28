"""Bake a saved Blender scene into visible geometry and light atlases."""
import json
import math
from pathlib import Path
import random
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

SCALE = 2.0  # texture 1.0 = this much light
WALK = (-22, 22, -26, -10.75)  # Blender y is the game's z
OBSTACLES = [(-8.2, -13.7, 4.5, 1.9), (2.6, -11.6, 2.6, .75), (4.1, -10.95, 2.7, .9), (-4.4, -10.9, 1.95, 1),
             (-11.2, -10.2, .95, .85), (1.8, -10.95, 1.7, .9), (-14.5, -12.6, .3, .3), (9.5, -12.6, .3, .3),
             (6.6, -13.7, 2.6, 1.35), (-4.75, -13.35, .95, 1.95), (-3.7, -13.3, .75, 1.75), (-2.95, -13.25, .5, 1.8), (11.2, -12.75, 1.8, .5), (-17.65, -10.4, 3.7, 2.1), (16.4, -10.3, 3.8, 2.2)]


def exterior_group(o):
    name = o.name.split(".")[0]
    if name in ("main", "roof", "side-sign", "wall-advert") or name.startswith(("banner-", "shop-")) and not name.endswith("-back"):
        return "signs"
    if name in ("road", "footpath"):
        return "ground"
    if name in ("neighbour", "shop", "pane", "ledge", "grill", "far", "cloth"):
        return "neighbours"
    if name == "vehicle":
        return "vehicles"
    if name in ("prop", "wires"):
        return "props"
    return "shopfront" if min((o.matrix_world @ Vector(c)).z for c in o.bound_box) < 4.55 and max((o.matrix_world @ Vector(c)).z for c in o.bound_box) < 7 else "upper"


# ---------- atlas: only visible faces get space ----------
def shelves(me, layer, seen, size_pixels):
    """Pack flat rectangles in rows, longest first, at one scale. For signs and road slabs."""
    quads = []
    for p in me.polygons:
        if seen[p.index]:
            a, b, _, d = (me.vertices[i].co for i in p.vertices)
            quads.append(((b - a).length, (d - a).length, p.loop_indices))
    gap, size = .06, max(max(max(q[:2]) for q in quads), math.sqrt(sum(q[0] * q[1] for q in quads)))
    while True:
        x = y = row = 0
        spots = []
        for w, h, loops in sorted(((max(w, h), min(w, h), l if w >= h else [*l[1:], l[0]]) for w, h, l in quads), key=lambda q: (-q[1], -q[0])):
            if x + w > size:
                x, y, row = 0, y + row + gap, 0
            spots.append((x, y, w, h, loops))
            x, row = x + w + gap, max(row, h)
        if y + row <= size:
            break
        size *= 1.02
    for x, y, w, h, loops in spots:
        for i, (u, v) in zip(loops, ((x, y), (x + w, y), (x + w, y + h), (x, y + h))):
            layer.uv[i].vector = (u / size, v / size)
    print("SHELVES", me.name, round(size_pixels / size), "px per metre", flush=True)
    return size_pixels / size




def configure_cycles(scene, samples):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
    except (TypeError, RuntimeError):
        scene.cycles.device = "CPU"
    else:
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
        scene.cycles.device = "GPU" if any(device.use for device in prefs.devices) else "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True


def export(tmp, size_pixels, samples, prefix):
    scene = bpy.context.scene
    if "place" in scene:
        metadata = json.loads(scene["place"])
    elif prefix == "exterior":
        metadata = dict(spawn=[-9, 1.6, -21, .42], walk=WALK, obstacles=OBSTACLES, entrance=[-1.4, -10.9],
                        sky=dict(top=[.5, .62, .84], horizon=[.86, .87, .86]))
    else:
        raise ValueError(f"{prefix}: saved scene has no place metadata")
    random.seed(1729)

    # ---------- flatten: one mesh per group, world space ----------
    dg = bpy.context.evaluated_depsgraph_get()
    groups = {}
    for o in [o for o in scene.objects if o.type in ("MESH", "CURVE")]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0:
            me.flip_normals()
        used = next((l for l in me.uv_layers if l.active_render), None)
        for l in [l.name for l in me.uv_layers if used and l.name != used.name]:
            me.uv_layers.remove(me.uv_layers[l])
        if me.uv_layers:
            me.uv_layers[0].name = "UVMap"
        else:
            me.uv_layers.new(name="UVMap")
        if not me.materials or any(material is None for material in me.materials):
            fallback = bpy.data.materials.get("Unassigned bake material")
            if fallback is None:
                fallback = bpy.data.materials.new("Unassigned bake material")
                fallback.use_nodes = True
            if not me.materials:
                me.materials.append(fallback)
            for index, material in enumerate(me.materials):
                if material is None:
                    me.materials[index] = fallback
        name = o.get("place_part")
        if name is None:
            name = exterior_group(o) if prefix == "exterior" else "structure"
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError(f"Invalid bake part name: {name!r}")
        groups.setdefault(name, []).append(bpy.data.objects.new(o.name, me))
    for o in list(scene.objects):
        if o.type in ("MESH", "CURVE"):
            bpy.data.objects.remove(o)
    parts = {}
    for name, objs in groups.items():
        for o in objs:
            scene.collection.objects.link(o)
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        parts[name] = bpy.context.view_layer.objects.active
        parts[name].name = name
    for name in ("sky", "skyline"):  # pictures only: they must not block the world light or the sun
        if name in parts:
            far = parts[name]
            far.visible_diffuse = far.visible_glossy = far.visible_transmission = far.visible_shadow = False

    # ---------- what can the player see? ----------
    verts, polys, base = [], [], 0
    for o in parts.values():
        verts += [v.co[:] for v in o.data.vertices]
        polys += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
        base += len(o.data.vertices)
    tree = BVHTree.FromPolygons(verts, polys)
    x0, x1, y0, y1 = metadata["walk"]
    eyes = [Vector((x, y, 1.6)) for x in np.linspace(x0, x1, 13) for y in np.linspace(y0, y1, 6)]
    random.shuffle(eyes)
    visible, tris = {}, {}
    for name, o in parts.items():
        o.data.calc_loop_triangles()
        tris[name] = {}
        for t in o.data.loop_triangles:
            tris[name].setdefault(t.polygon_index, []).append((t.area + 1e-9, *(o.data.vertices[i].co.copy() for i in t.vertices)))
    for name, o in parts.items():
        flags = np.zeros(len(o.data.polygons), bool)
        for p in o.data.polygons:
            c, n = p.center, p.normal
            points = [c]
            if p.area > .005:  # big walls with window holes show only slivers, so sample them by area
                fan = tris[name].get(p.index, [])
                weights = [t[0] for t in fan]
                for _ in range(min(60, max(4, int(p.area * 8))) if fan else 0):
                    _, a, b, k = random.choices(fan, weights)[0]
                    u, v = sorted((random.random(), random.random()))
                    points.append(a * u + b * (v - u) + k * (1 - v))
            for eye in eyes:
                # Only front-facing surfaces are rendered by the game.
                for q in points:
                    d = eye - q
                    far = d.length
                    if far <= .01:
                        continue
                    d /= far
                    if d.dot(n) <= 0:
                        break
                    if tree.ray_cast(q + d * .004, d, far - .01)[0] is None:
                        flags[p.index] = True
                        break
                if flags[p.index]:
                    break
        visible[name] = flags
        print("VISIBLE", name, len(flags), "->", int(flags.sum()), flush=True)

    # Check the budget before the slow part, not after it.
    shown = sum(len(fan) for name in parts for index, fan in tris[name].items() if visible[name][index])
    count = sum(bool(flags.any()) for flags in visible.values())
    print("BUDGET", shown, "tris in", count, "parts", flush=True)
    if prefix != "exterior" and (count > 8 or shown > 120_000):
        raise ValueError(f"{prefix}: {shown:,} triangles in {count} parts exceeds the 8-part or 120,000-triangle budget")

    # Invisible parts still cast shadows during baking but need no atlas.
    parts = {name: obj for name, obj in parts.items() if visible[name].any()}

    density = {}
    for name, o in parts.items():
        me = o.data
        atlas = me.uv_layers.new(name="atlas")
        atlas.uv.foreach_set("vector", np.full(len(me.loops) * 2, -1.0, np.float32))  # unseen: off the page
        me.uv_layers.active = atlas
        for l in me.uv_layers:
            l.active_render = l.name != "atlas"
        if name == "sky":  # keep the dome's own unwrap, with half a texel of margin at the edges
            uv = np.empty(len(me.loops) * 2, np.float32)
            me.uv_layers[0].uv.foreach_get("vector", uv)
            atlas.uv.foreach_set("vector", uv * (1 - 2 / size_pixels) + 1 / size_pixels)
            continue
        if name in ("signs", "ground"):
            density[name] = shelves(me, atlas, visible[name], size_pixels)
            continue
        me.polygons.foreach_set("select", visible[name])
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.context.scene.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=.0006)
        bpy.ops.object.mode_set(mode="OBJECT")

    # ---------- bake ----------
    configure_cycles(scene, samples)
    scene.cycles.max_bounces, scene.cycles.sample_clamp_indirect = 6, 4
    info, blob = [], bytearray()
    for name, o in parts.items():
        small = prefix == "exterior" and name in ("upper", "neighbours") or density.get(name, 0) > 1500  # nobody stands that close
        size = size_pixels // 2 if small else size_pixels
        image = bpy.data.images.new(name, size, size, float_buffer=True)
        for m in {m.name: m for m in o.data.materials if m}.values():
            m.use_nodes = True
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = image
            m.node_tree.nodes.active = node
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type="COMBINED", margin=6)
        px = np.empty(size * size * 4, np.float32)
        image.pixels.foreach_get(px)
        light, scale = px.reshape(size, size, 4)[:, :, :3], SCALE
        if scene.get("fit_light"):  # a dark part uses all 256 steps, or the compression shows as black squares
            lit = light.max(2)
            scale = round(float(np.clip(np.percentile(lit[lit > 0], 99.9) * 1.05, .125, SCALE)), 4)
        rgb = np.clip(light / scale, 0, 1)
        rgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - .055)
        rgb = np.clip(rgb + (np.random.default_rng(1).random(rgb.shape) - .5) / 255, 0, 1)
        out = bpy.data.images.new(name + "-out", size, size)
        out.colorspace_settings.name = "Non-Color"
        out.pixels.foreach_set(np.concatenate([rgb, np.ones((size, size, 1))], 2).astype(np.float32).ravel())
        out.filepath_raw, out.file_format = str(tmp / f"{name}.png"), "PNG"
        out.save()

        me = o.data
        me.calc_loop_triangles()
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers["atlas"].uv.foreach_get("vector", uv)
        uv = uv.reshape(-1, 2)
        keep = np.array([t.loops[:] for t in me.loop_triangles if visible[name][t.polygon_index]])
        vert = np.array([l.vertex_index for l in me.loops])
        co = np.array([v.co[:] for v in me.vertices], np.float32)
        loops = keep.ravel()  # the y and z swap already turns the winding over, as Babylon wants
        rows = np.concatenate([co[vert[loops]][:, [0, 2, 1]].round(4), uv[loops].round(6)], 1)
        uniq, inverse = np.unique(rows, axis=0, return_inverse=True)
        entry = dict(name=name, texture=f"{prefix}-{name}.webp", scale=scale, vertices=len(uniq), indices=len(loops))
        for key, data in (("positions", uniq[:, :3].astype("<f4")), ("uvs", uniq[:, 3:].astype("<f4")), ("indices", inverse.ravel().astype("<u4"))):
            entry[key + "Offset"] = len(blob)
            blob += data.tobytes()
        info.append(entry)
        print("PART", name, len(keep), "tris", size, "px, scale", scale, "clipped", round(float((light > scale).mean()), 4), flush=True)
    (tmp / f"{prefix}.bin").write_bytes(blob)
    (tmp / f"{prefix}.json").write_text(json.dumps(dict(version=1, parts=info, **metadata), separators=(",", ":")), encoding="utf-8")
    if "place_sources" in scene:
        credits = dict(sources=json.loads(scene["place_sources"]), chapter=scene.get("place_chapter", ""))
        (tmp / "sources.json").write_text(json.dumps(credits), encoding="utf-8")
    if prefix != "exterior" and (len(info) > 8 or sum(p["indices"] for p in info) > 360_000):
        raise ValueError(f"{prefix}: bake exceeded the 8-part or 120,000-triangle budget")
    print("EXPORTED", sum(p["indices"] for p in info) // 3, "tris", len(blob), "bytes", flush=True)


if __name__ == "__main__":
    folder, size, samples, prefix = sys.argv[sys.argv.index("--") + 1:]
    export(Path(folder), int(size), int(samples), prefix)
