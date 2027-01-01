"""Make the two women who answer the doors: blender -b --factory-startup -P tools/resident_blender.py

Takes dk8026854's two saree models (CC-BY-4.0, $KARM_ASSETS/people/aunts/<name>/<name>.glb), which stand with
their arms straight out, lowers the arms, simplifies them and writes public/props/resident-<name>.glb as one
static mesh: no skeleton and no animation from the source ships. Also writes their register rows and credits.
Each stands on y = 0, 1.58 m tall, facing -z in the game.
"""
import hashlib
import json
import os
from pathlib import Path

import bmesh
import bpy
import numpy as np

REPO = Path(__file__).resolve().parents[1]
ASSETS = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets")) / "people" / "aunts"

HEIGHT = 1.58
TRIANGLES = 44000
# Where each one's arm leaves the shoulder: half the distance between the joints, and the arm's height.
SHOULDERS = {"yellow": (.150, 1.275), "brown": (.150, 1.180)}
LOWER = 75          # degrees down from straight out
BEND = 14           # forearm forward from the elbow
ELBOW = .27         # along the arm from the shoulder
TOPPING = .035      # the pivot, above the middle of the arm
SOFTEN = 16


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def gather(name):
    """The source as one mesh object in world space, 1.58 m tall, feet on the floor, facing -y."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / name / f"{name}.glb"))
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = []
    for obj in list(scene.objects):
        # "Icosphere" is the importer's own bone shape, not part of her.
        if obj.type != "MESH" or not obj.material_slots:
            continue
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), depsgraph=depsgraph)
        mesh.transform(obj.matrix_world)
        copy = bpy.data.objects.new("part", mesh)
        parts.append(copy)
    image = next(i for i in bpy.data.images if i.size[0] > 8)
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    for part in parts:
        scene.collection.objects.link(part)
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.vertex_groups.clear()
    mesh = obj.data
    if mesh.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    work = bmesh.new()
    work.from_mesh(mesh)
    bmesh.ops.remove_doubles(work, verts=work.verts, dist=1e-5)
    work.to_mesh(mesh)
    work.free()
    points = coordinates(mesh)
    low, high = points.min(0), points.max(0)
    points = (points - ((low[0] + high[0]) / 2, 0, low[2])) * (HEIGHT / (high[2] - low[2]))
    points[:, 1] -= np.median(points[:, 1])
    mesh.vertices.foreach_set("co", points.astype(np.float32).ravel())
    return obj, image


def coordinates(mesh):
    flat = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", flat)
    return flat.reshape(-1, 3).astype(float)


def lower_arms(mesh, shoulder, level):
    """Swing each arm down at the shoulder. The angle itself fades in, so the arm keeps its thickness."""
    p = coordinates(mesh)
    x, y, z = p.T
    side = np.where(x < 0, -1.0, 1.0)
    out = np.abs(x) - shoulder            # along the arm from the joint
    # The arm, and nothing of the saree below it.
    weight = smooth((out + .045) / .17) * smooth((z - (level - .17)) / .08)
    angle = np.radians(LOWER) * weight
    # Turn about a point near the top of the arm, or the shoulder rides up into a lump.
    pivot = level + TOPPING
    up = z - pivot
    along = out * np.cos(angle) + up * np.sin(angle)
    height = -out * np.sin(angle) + up * np.cos(angle)
    x = np.where(weight > 0, side * (shoulder + along), x)
    z = np.where(weight > 0, pivot + height, z)
    # A little bend at the elbow, forwards (she faces -y).
    turn = np.radians(BEND) * smooth((out - (ELBOW - .05)) / .10) * weight
    joint_z = level - ELBOW * np.sin(np.radians(LOWER))
    forward, drop = -(y - .06), z - joint_z
    y = .06 - (forward * np.cos(turn) - drop * np.sin(turn))
    z = joint_z + forward * np.sin(turn) + drop * np.cos(turn)
    mesh.vertices.foreach_set("co", np.c_[x, y, z].astype(np.float32).ravel())
    mesh.update()


def round_off(mesh, shoulder, level):
    """The joint leaves a point on top of each shoulder: bring it under a rounded slope, then even it out."""
    p = coordinates(mesh)
    x, y, z = p.T
    out = np.abs(x) - shoulder
    t = np.maximum(out + .05, 0)
    slope = level + .088 - .3 * t - 6 * t ** 2
    high = (out > -.04) & (out < .12) & (z > slope) & (z < level + .16)
    z = np.where(high, slope + (z - slope) * .2, z)
    mesh.vertices.foreach_set("co", np.c_[x, y, z].astype(np.float32).ravel())
    joint = (np.abs(out - .02) < .09) & (z > level - .06) & (z < level + .13)
    work = bmesh.new()
    work.from_mesh(mesh)
    work.verts.ensure_lookup_table()
    chosen = [work.verts[i] for i in np.nonzero(joint)[0].tolist()]
    for _ in range(SOFTEN):
        bmesh.ops.smooth_vert(work, verts=chosen, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    work.to_mesh(mesh)
    work.free()
    mesh.update()


def simplify(obj):
    """Fewer triangles, keeping more of them in her face."""
    mesh = obj.data
    keep = obj.vertex_groups.new(name="thin")
    heights = coordinates(mesh)[:, 2]
    for weight, chosen in ((1.0, heights < HEIGHT - .27), (.12, heights >= HEIGHT - .27)):
        keep.add(np.nonzero(chosen)[0].tolist(), weight, "REPLACE")
    count = sum(len(p.vertices) - 2 for p in mesh.polygons)
    thin = obj.modifiers.new("thin", "DECIMATE")
    thin.ratio = TRIANGLES / count
    thin.vertex_group = "thin"
    thin.vertex_group_factor = 4
    bpy.ops.object.modifier_apply(modifier=thin.name)
    mesh = obj.data
    obj.vertex_groups.clear()
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.update()
    z = coordinates(mesh)[:, 2]
    head = sum(len(p.vertices) - 2 for p in mesh.polygons if z[p.vertices[0]] >= HEIGHT - .27)
    total = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print(f"triangles {count} -> {total}, {head} of them in head and neck")


def dress(mesh, image):
    material = bpy.data.materials.new("saree")
    material.use_nodes = True
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Roughness"].default_value = .82
    picture = material.node_tree.nodes.new("ShaderNodeTexImage")
    picture.image = image
    material.node_tree.links.new(picture.outputs["Color"], shader.inputs["Base Color"])
    mesh.materials.clear()
    mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.material_index = 0


def make(name):
    obj, image = gather(name)
    lower_arms(obj.data, *SHOULDERS[name])
    simplify(obj)
    round_off(obj.data, *SHOULDERS[name])
    dress(obj.data, image)
    out = REPO / "public" / "props" / f"resident-{name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_image_format="JPEG",
                              export_image_quality=90, export_animations=False, export_skins=False,
                              export_morph=False, export_yup=True)
    print(name, out.stat().st_size, "bytes")


def record():
    """Register rows and credits; the CC0 woman they replace leaves the register."""
    manifest, book = REPO / "docs" / "assets.json", REPO / "public" / "CREDITS.txt"
    rows, credits = [], []
    for name in SHOULDERS:
        source = ASSETS / name / f"{name}.glb"
        info = json.loads((ASSETS / name / "source.json").read_text(encoding="utf-8"))
        if info["licence"] != "CC Attribution":
            raise SystemExit(f"{name}: {info['licence']} is not cleared for the game")
        data = (REPO / "public" / "props" / f"resident-{name}.glb").read_bytes()
        rows.append(dict(
            name=info["title"], channel="resident model", authors={info["author"]: "Model"},
            source=info["url"], url=info["url"], buildScript="tools/resident_blender.py", license="CC-BY-4.0",
            attribution=True, redistribution=True, originalBytes=source.stat().st_size,
            sourceSha256=hashlib.sha256(source.read_bytes()).hexdigest(), shippedBytes=len(data), resolution="1K",
            path=f"public/props/resident-{name}.glb", sha256=hashlib.sha256(data).hexdigest(),
            modifications="arms lowered from a T-pose, simplified, resized, material replaced; skeleton and animation removed"))
        credits.append(f'"{info["title"]}" by {info["author"]}, {info["url"]}')
    document = json.loads(manifest.read_text(encoding="utf-8"))
    gone = {r["path"] for r in rows} | {"public/props/vijay-nagar-resident.glb"}
    document["assets"] = [a for a in document["assets"] if a.get("path") not in gone] + rows
    manifest.write_text(json.dumps(document, indent=2), encoding="utf-8", newline="\n")
    heading = "The women who answer the doors, prepared by tools/resident_blender.py"
    text = book.read_text(encoding="utf-8")
    if heading not in text:
        book.write_text(text.rstrip("\n") + f"\n\n{heading}\n\n" + "\n".join(credits) +
                        "\nLicence: CC BY 4.0, http://creativecommons.org/licenses/by/4.0/\n"
                        "Changes: arms lowered, simplified and resized.\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    for who in SHOULDERS:
        make(who)
    record()
