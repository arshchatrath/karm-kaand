"""The gate in front of Ira's house: blender -b --factory-startup -P tools/house_gate_blender.py

Takes one leaf of Poly Haven's large iron gate (CC0, python tools/polyhaven_models.py large_iron_gate downloads the
surfaces; the .gltf and .bin come from the same page) and writes public/props/house-gate.glb: 0.97 m wide, its foot on
y = 0 and its hinge on x = 0, so turning the node swings it.
"""
import hashlib
import json
import os
from pathlib import Path

import bpy
import mathutils

REPO = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets")) / "polyhaven" / "large_iron_gate"
OUT = REPO / "public" / "props" / "house-gate.glb"
WIDTH, TRIANGLES = .97, 7000

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SOURCE / "large_iron_gate.gltf"))
for obj in list(bpy.context.scene.objects):
    if "left_door" not in obj.name:
        bpy.data.objects.remove(obj)
leaf = bpy.context.scene.objects[0]
leaf.data.transform(leaf.matrix_world)
leaf.matrix_world = mathutils.Matrix()
low, high = (mathutils.Vector(f(v.co[i] for v in leaf.data.vertices) for i in range(3)) for f in (min, max))
leaf.data.transform(mathutils.Matrix.Scale(WIDTH / (high.x - low.x), 4) @ mathutils.Matrix.Translation((-low.x, 0, -low.z)))
bpy.context.view_layer.objects.active = leaf
thin = leaf.modifiers.new("thin", "DECIMATE")
thin.ratio = TRIANGLES / sum(len(p.vertices) - 2 for p in leaf.data.polygons)
bpy.ops.object.modifier_apply(modifier="thin")
for image in bpy.data.images:
    if max(image.size) > 512:
        image.scale(512, 512)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_image_format="JPEG", export_image_quality=85,
                          export_animations=False, export_yup=True)

info, data = json.loads((SOURCE / "source.json").read_text(encoding="utf-8")), OUT.read_bytes()
parts = sorted(p for p in SOURCE.rglob("*") if p.suffix in (".gltf", ".bin"))
row = dict(name="House gate", channel="model", authors={info["author"]: "Model"}, source=info["url"], url=info["url"],
           buildScript="tools/house_gate_blender.py", license="CC0-1.0", attribution=False, redistribution=True,
           originalBytes=sum(p.stat().st_size for p in parts), sourceSha256=hashlib.sha256(parts[0].read_bytes()).hexdigest(),
           shippedBytes=len(data), resolution="512", path="public/props/house-gate.glb", sha256=hashlib.sha256(data).hexdigest(),
           modifications="One leaf kept, resized to a house gate and simplified")
manifest = REPO / "docs" / "assets.json"
document = json.loads(manifest.read_text(encoding="utf-8"))
document["assets"] = [a for a in document["assets"] if a["path"] != row["path"]] + [row]
manifest.write_text(json.dumps(document, indent=2), encoding="utf-8", newline="\n")
print("SIZE", len(data), "tall", (high.z - low.z) * WIDTH / (high.x - low.x))
