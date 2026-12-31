"""Read the downloaded Mixamo characters and clips into plain arrays for tools/mixamo_cast.py. Run with Blender.

blender -b --factory-startup -P tools/mixamo_read.py -- <folder with the character FBXs> <clip folder> <output folder>
"""
import sys
from pathlib import Path

import bpy
import numpy as np

models, clips, out = map(Path, sys.argv[sys.argv.index("--") + 1:])
out.mkdir(parents=True, exist_ok=True)
short = lambda name: name.split(":")[-1]


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    bpy.ops.wm.fbx_import(filepath=str(path))  # reads the older 6100 files too
    return next(o for o in bpy.data.objects if o.type == "ARMATURE")


def rest(rig):
    bones = list(rig.data.bones)
    return dict(bones=[short(b.name) for b in bones], parents=[short(b.parent.name) if b.parent else "" for b in bones],
                rest=np.array([rig.matrix_world @ b.matrix_local for b in bones]))


for path in sorted(models.glob("*.fbx")):
    rig = load(path)
    data = rest(rig)
    order = {name: i for i, name in enumerate(data["bones"])}
    P, N, UV, J, W, F, slot, part, names, images = [], [], [], [], [], [], [], [], [], []
    base = 0
    for obj in (o for o in bpy.data.objects if o.type == "MESH"):
        mesh = obj.data
        mesh.calc_loop_triangles()
        verts = np.array([obj.matrix_world @ v.co for v in mesh.vertices])
        turn = np.array(obj.matrix_world.to_3x3().normalized())
        groups = {g.index: order.get(short(g.name), 0) for g in obj.vertex_groups}
        joints, weights = np.zeros((len(verts), 4), int), np.zeros((len(verts), 4))
        for v in mesh.vertices:
            pulls = sorted(((g.weight, groups[g.group]) for g in v.groups), reverse=True)[:4]
            for k, (w, j) in enumerate(pulls):
                joints[v.index, k], weights[v.index, k] = j, w
        parent = list(range(len(verts)))  # loose parts, so eyes and teeth can be told from skin
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]; a = parent[a]
            return a
        for e in mesh.edges:
            a, b = map(find, e.vertices)
            parent[a] = b
        roots = np.array([find(i) for i in range(len(verts))])
        loops = np.array([t.loops for t in mesh.loop_triangles]).ravel()
        vertex = np.array([l.vertex_index for l in mesh.loops])[loops]
        uv = np.array([mesh.uv_layers.active.data[i].uv for i in loops])
        normal = np.array([mesh.corner_normals[i].vector for i in loops]) @ turn.T
        key = np.concatenate([vertex[:, None], (uv * 1e5).round(), (normal * 1e2).round()], 1).astype(np.int64)
        _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        P.append(verts[vertex[first]]); N.append(normal[first]); UV.append(uv[first])
        J.append(joints[vertex[first]]); W.append(weights[vertex[first]])
        F.append(back.reshape(-1, 3) + base); base += len(first)
        material = [m.name for m in mesh.materials]
        slot += [f"{obj.name.split(':')[-1]}|{material[t.material_index]}" for t in mesh.loop_triangles]
        part.append(np.unique(roots, return_inverse=True)[1][vertex[first]])
    W = np.concatenate(W); W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    np.savez_compressed(out / f"{path.stem}.npz", **data, P=np.concatenate(P), N=np.concatenate(N), UV=np.concatenate(UV),
                        J=np.concatenate(J), W=W, F=np.concatenate(F), slot=slot, part=np.concatenate(part))
    print("READ", path.stem, base, len(slot), sorted(set(slot)), flush=True)

for path in sorted(clips.glob("*.fbx")):
    rig = load(path)
    data = rest(rig)
    scene = bpy.context.scene
    start, end = map(round, rig.animation_data.action.frame_range)
    frames = []
    for frame in range(start, end + 1):
        scene.frame_set(frame)
        frames.append([rig.matrix_world @ rig.pose.bones[b.name].matrix for b in rig.data.bones])
    frames = np.array(frames)
    np.savez_compressed(out / f"clip-{path.stem}.npz", **data, frames=frames)
    print("CLIP", path.stem, len(frames), "loop gap", np.abs(frames[0] - frames[-1]).max().round(3), flush=True)
