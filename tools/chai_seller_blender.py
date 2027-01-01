"""The man at the tea stall: blender -b --factory-startup -P tools/chai_seller_blender.py

Takes bhagathartworks' walking man (CC-BY-4.0, $KARM_ASSETS/people/chaiwala-uncle), stands him still and writes
public/props/chai-seller.glb as static meshes, 1.7 m tall, feet on y = 0, facing -z in the game.
"""
import hashlib
import json
import os
from pathlib import Path

import bpy
import mathutils

REPO = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets")) / "people" / "chaiwala-uncle"
OUT = REPO / "public" / "props" / "chai-seller.glb"
ARMS = ("Shoulder", "Arm", "Hand")


def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE / "chaiwala-uncle.glb"))
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    # Halfway through a step both arms hang by his sides. Everything else goes back to standing straight.
    first, last = rig.animation_data.action.frame_range
    scene.frame_set(round(first + (last - first) * .25))
    kept = {b.name: b.matrix_basis.copy() for b in rig.pose.bones if any(word in b.name for word in ARMS)}
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis = kept.get(bone.name, mathutils.Matrix())
    bpy.context.view_layer.update()
    graph, parts = bpy.context.evaluated_depsgraph_get(), []
    for obj in list(scene.objects):
        if obj.type != "MESH" or not obj.material_slots:
            continue
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph)
        mesh.transform(obj.matrix_world)
        parts.append(bpy.data.objects.new(obj.name, mesh))
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    points = [v.co for part in parts for v in part.data.vertices]
    low, high = (mathutils.Vector(f(p[i] for p in points) for i in range(3)) for f in (min, max))
    scale = 1.7 / (high.z - low.z)
    move = mathutils.Matrix.Scale(scale, 4) @ mathutils.Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))
    for part in parts:
        part.data.transform(move)
        scene.collection.objects.link(part)
        for slot in part.material_slots:
            slot.material.use_backface_culling = False
    for image in bpy.data.images:
        if max(image.size) > 1024:
            image.scale(1024, 1024)
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_image_format="JPEG", export_image_quality=88,
                              export_animations=False, export_skins=False, export_morph=False, export_yup=True)
    print("SIZE", OUT.stat().st_size, "width", (high.x - low.x) * scale)


def record():
    source, info = SOURCE / "chaiwala-uncle.glb", json.loads((SOURCE / "source.json").read_text(encoding="utf-8"))
    assert info["license"] == "CC Attribution"
    data = OUT.read_bytes()
    row = dict(name="Chai seller", channel="resident model", authors={info["author"]: "Model"}, source=info["url"], url=info["url"],
               buildScript="tools/chai_seller_blender.py", license="CC-BY-4.0", attribution=True, redistribution=True,
               originalBytes=source.stat().st_size, sourceSha256=hashlib.sha256(source.read_bytes()).hexdigest(),
               shippedBytes=len(data), resolution="1K", path="public/props/chai-seller.glb", sha256=hashlib.sha256(data).hexdigest(),
               modifications="Posed standing still and made static; skeleton and animation removed")
    manifest, book = REPO / "docs" / "assets.json", REPO / "public" / "CREDITS.txt"
    document = json.loads(manifest.read_text(encoding="utf-8"))
    document["assets"] = [a for a in document["assets"] if a["path"] != row["path"]] + [row]
    manifest.write_text(json.dumps(document, indent=2), encoding="utf-8", newline="\n")
    text = book.read_text(encoding="utf-8")
    if info["url"] not in text:
        book.write_text(text.rstrip("\n") + f'\n\nChai seller (character model) by {info["author"]}, {info["url"]}\n'
                        "Licence: CC BY 4.0, http://creativecommons.org/licenses/by/4.0/\n"
                        "Includes glasses from https://skfb.ly/oRJTZ and a pen from https://skfb.ly/66SGv, as credited by the author.\n"
                        "Changes: posed standing still and made static.\n", encoding="utf-8", newline="\n")


make()
record()
