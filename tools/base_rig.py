"""Fit the core Mixamo-named hierarchy to Blender Studio's adult bodies in metres."""
import bpy
from mathutils import Vector
import numpy as np


def rig(body,eyes,eye,woman):
    armature=bpy.data.armatures.new("Body skeleton")
    rig=bpy.data.objects.new("Pose ? "+("female" if woman else "male"),armature)
    bpy.context.scene.collection.objects.link(rig)
    armature.display_type="OCTAHEDRAL"
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    joints=[]
    def bone(name,parent,head,tail):
        item=armature.edit_bones.new("mixamorig:"+name)
        item.head=head
        item.tail=tail
        if parent:
            item.parent=armature.edit_bones["mixamorig:"+parent]
        joints.append((item.name,head,tail))
    pelvis=.817 if woman else .854
    spine=[(0,0,pelvis),(0,0,pelvis+.086),(0,-.011,pelvis+.197),
           (0,.005,eye-.392),(0,-.006,eye-.231),(0,-.042,eye-.11),(0,-.048,eye+.092)]
    parent=None
    for i,name in enumerate(("Hips","Spine","Spine1","Spine2","Neck","Head")):
        bone(name,parent,spine[i],spine[i+1])
        parent=name
    for side,sign in (("Left",1),("Right",-1)):
        def limb(names,parent,positions):
            for index,label in enumerate(names):
                def joint(i):
                    x,y,z=positions[i]
                    return (x*sign,y,z)
                bone(side+label,parent,joint(index),joint(index+1))
                parent=side+label
        limb(("Shoulder","Arm","ForeArm","Hand"),"Spine2",
             [(.028,0,eye-.234),(.162 if woman else .18,0,eye-.26),
              (.251,.023,1.028) if woman else (.295,0,1.075),
              (.353,-.06,.829) if woman else (.38,-.085,.87),
              (.409,-.084,.708) if woman else (.424,-.124,.76)])
        limb(("UpLeg","Leg","Foot","ToeBase"),"Hips",
             [(.089 if woman else .098,0,pelvis),(.107,-.004,.45) if woman else (.136,-.002,.476),
              (.127,.038,.098) if woman else (.18,.05,.098),
              (.14,-.064,.039) if woman else (.198,-.06,.04),
              (.16,-.124,.031) if woman else (.224,-.128,.033)])
    bpy.ops.object.mode_set(mode="OBJECT")

    def bind(mesh):
        # Keep the four closest influences, normalised. Hands and shoes remain
        # independent of torso and thighs even where sleeves approach the waist.
        p=np.array([v.co[:] for v in mesh.data.vertices])
        x,y,z=p.T
        dist=[]
        for name,head,tail in joints:
            h=np.array(head)
            axis=np.array(tail)-h
            t=((p-h)@axis/(axis@axis)).clip(0,1)
            d=((p-h-axis*t[:,None])**2).sum(axis=1)
            if "Left" in name or "Right" in name:
                d+=np.where(x*(1 if "Left" in name else -1)<-.015,.1,0)
            dist.append(d)
        d=np.stack(dist,axis=1)
        width=np.where(z<.22,.023,np.where(z>eye-.18,.028,.047))
        ids=np.argsort(d,axis=1)[:,:4]
        values=np.take_along_axis(d,ids,axis=1)
        weights=np.exp(-(values-values[:,:1])/(width[:,None]**2))
        weights[weights<.006]=0
        weights/=weights.sum(axis=1)[:,None]
        groups=[mesh.vertex_groups.new(name=name) for name,_,_ in joints]
        for vertex,(indices,amounts) in enumerate(zip(ids,weights)):
            for index,w in zip(indices,amounts):
                if w>0:groups[index].add([vertex],float(w),"REPLACE")
        mod=mesh.modifiers.new("Body motion","ARMATURE")
        mod.object=rig
        mod.use_deform_preserve_volume=True
        mesh.parent=rig
    bpy.context.view_layer.update()
    for obj in list(body.children):
        if obj.name.startswith("Wardrobe"):
            bind(obj)
            continue
        saved=obj.matrix_world.copy()
        obj.parent=rig
        obj.parent_type="BONE"
        obj.parent_bone="mixamorig:Head"
        obj.matrix_world=saved
    bind(body)
    rig.select_set(False)
    return rig

