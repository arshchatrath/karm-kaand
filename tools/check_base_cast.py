"""Reopen a saved master, verify the two looks, then test a bent arm and turned head."""
import bpy
from mathutils import Vector, Matrix
from pathlib import Path
import json, sys

root=Path(__file__).resolve().parents[1]
qa=root/"qa/base-cast"
source=Path("C:/dev/karm-assets/people")
standard=json.loads((source/"mpfb/src/mpfb/data/rigs/standard/rig.mixamo.json").read_bytes())["bones"]
for sex in ("male","female"):
    bpy.ops.wm.open_mainfile(filepath=str(source/"masters"/(sex+".blend")),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=="ARMATURE")
    body=next(o for o in scene.objects if o.name.startswith("CAST"))
    shirt=next(o for o in scene.objects if o.name.startswith("Wardrobe"))
    assert len(rig.data.bones)==22 and all(b.name in standard for b in rig.data.bones)
    for ob in (shirt,body):
        assert all(0<len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.00001 for v in ob.data.vertices)
    assert body.modifiers[0].total_levels==3
    assert all(i.packed_file for i in bpy.data.images if i.source=="FILE" and i.filepath)
    for i in [1,0]:
        body["Hair style"]=i
        body["Skin tone"]=.72 if i else 1.
        body.update_tag()
        bpy.context.view_layer.update()
        names=[o.name for o in scene.objects if o.type=="CURVES" and not o.hide_render]
        assert (("Low knot" if sex=="female" else "Curls") in names)==(i==0)
        assert (("Loose lengths" if sex=="female" else "Swept crop") in names)==(i==1)
        assert not any(not d.is_valid for d in body.data.materials[0].node_tree.animation_data.drivers)
    head=rig.pose.bones["mixamorig:Head"]
    hand=rig.pose.bones["mixamorig:LeftForeArm"]
    eye=next(o for o in scene.objects if o.name.endswith(".eye.L"))
    before=eye.matrix_world.translation.copy()
    for bone,angle,axis in [(head,.36,"Z"),(hand,-.74,"X")]:
        bone.matrix=Matrix.Translation(bone.head)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-bone.head)@bone.matrix
        bpy.context.view_layer.update()
    assert (eye.matrix_world.translation-before).length>.01
    graph=bpy.context.evaluated_depsgraph_get()
    mesh=body.evaluated_get(graph).to_mesh()
    print("RIG VERIFIED",sex,"body vertices",len(mesh.vertices),"armature",len(rig.data.bones),flush=True)
    body.evaluated_get(graph).to_mesh_clear()
    scene.render.resolution_x=470
    scene.render.resolution_y=610
    scene.cycles.samples=12
    scene.camera.location=(.32,-3.38,1.16)
    scene.camera.rotation_euler=(Vector((0,0,.86))-scene.camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera.data.lens=62
    scene.render.filepath=str(qa/(sex+"-posed.png"))
    bpy.ops.render.render(write_still=True)

