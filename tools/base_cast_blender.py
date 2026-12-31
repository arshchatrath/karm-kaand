"""Build two fully clothed, offline Blender Studio character masters and portrait studies."""
import bpy
import numpy as np
from math import sin,cos,pi,exp,sqrt
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from base_rig import rig
OUT = ROOT/"qa"/"base-cast"
LIB = Path("C:/dev/karm-assets/people")
DEST = LIB/"masters"
DEST.mkdir(exist_ok=True)
BUNDLE = next((LIB/"base-meshes").glob("*/*.blend"))
names = {"male":"kabir","female":"ira"}


def link(name,data):
    ob=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def shader(name,rgb,roughness):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*rgb,1)
    p=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value=(*rgb,1)
    p.inputs["Roughness"].default_value=roughness
    return mat,p


def drive(prop,field,control,key,expression):
    d=prop.driver_add(field).driver
    v=d.variables.new()
    v.name="value"
    v.type="SINGLE_PROP"
    v.targets[0].id=control
    v.targets[0].data_path='["'+key+'"]'
    d.expression=expression


def image_layer(tree,file,scale,bias,vertical=2):
    n=tree.nodes.new
    L=tree.links.new
    tex=n("ShaderNodeTexCoord")
    tex.location=(-1460,50)
    split=n("ShaderNodeSeparateXYZ")
    split.location=(-1240,190)
    coord=tex.outputs["Object"]
    if file!="iris.png":
        rest=n("ShaderNodeAttribute")
        rest.attribute_name="portrait_rest"
        rest.location=(-1500,350)
        coord=rest.outputs["Vector"]
    L(coord,split.inputs[0])
    comb=n("ShaderNodeCombineXYZ")
    comb.location=(-1040,190)
    L(split.outputs[0],comb.inputs[0])
    L(split.outputs[vertical],comb.inputs[1])
    uv=n("ShaderNodeVectorMath")
    uv.operation="MULTIPLY_ADD"
    uv.location=(-850,170)
    L(comb.outputs[0],uv.inputs[0])
    uv.inputs[1].default_value=(scale,scale,1)
    uv.inputs[2].default_value=(.5,bias,0)
    image=n("ShaderNodeTexImage")
    image.image=bpy.data.images.load(str(OUT/file),check_existing=True)
    image.image.pack()
    image.extension='EXTEND'
    image.location=(-645,220)
    L(uv.outputs[0],image.inputs[0])
    return image.outputs[0],split.outputs[1],coord


def skin(sex,eye,control):
    mat,p=shader("Dermis ? "+sex,(.36,.16,.09),.48)
    p.inputs["Subsurface Weight"].default_value=.095
    p.inputs["Subsurface Scale"].default_value=.004
    p.inputs["Specular IOR Level"].default_value=.28
    p.inputs["IOR"].default_value=1.43
    tree=mat.node_tree
    n,L=tree.nodes.new,tree.links.new
    color,depth,coord=image_layer(tree,names[sex]+"-pigment.png",1/.256,(.141-eye)/.256)
    # The UVs of the Studio original remain intact. Limit the portrait to the face,
    # so freckles, lips and eyebrows cannot project through to the back of the head.
    mask=n("ShaderNodeMapRange")
    mask.location=(-660,490)
    L(depth,mask.inputs[0])
    mask.inputs[1].default_value=-.076
    mask.inputs[2].default_value=-.112
    mix=n("ShaderNodeMixRGB")
    mix.location=(-330,270)
    mix.inputs[1].default_value=(.308,.13,.075,1) if sex=="male" else (.402,.18,.101,1)
    L(mask.outputs[0],mix.inputs[0])
    L(color,mix.inputs[2])
    tone=n("ShaderNodeVectorMath")
    tone.operation="SCALE"
    tone.location=(-135,290)
    L(mix.outputs[0],tone.inputs[0])
    drive(tone.inputs["Scale"],"default_value",control,"Skin tone","value")
    L(tone.outputs[0],p.inputs["Base Color"])
    noise=n("ShaderNodeTexNoise")
    noise.location=(-940,-275)
    noise.inputs["Scale"].default_value=1620
    noise.inputs["Detail"].default_value=2.8
    L(coord,noise.inputs[0])
    bump=n("ShaderNodeBump")
    bump.location=(-300,-500)
    bump.inputs["Strength"].default_value=.28
    bump.inputs["Distance"].default_value=.00023
    L(noise.outputs[0],bump.inputs["Height"])
    L(bump.outputs[0],p.inputs["Normal"])
    rough=n("ShaderNodeMapRange")
    rough.location=(-530,-130)
    rough.inputs[3].default_value=.31
    rough.inputs[4].default_value=.64
    L(noise.outputs[0],rough.inputs[0])
    L(rough.outputs[0],p.inputs["Roughness"])
    return mat


def dress(body,sex,eye):
    # Preserve the complete multires sculpt and use its topology to fit a cotton
    # jersey with its own neck and sleeve borders. A matching underlay covers bends.
    shirt,p=shader("Cotton jersey",(.105,.012,.022) if sex=="female" else (.009,.014,.024),.78)
    p.inputs["Sheen Weight"].default_value=.075
    tree=shirt.node_tree
    tex=tree.nodes.new("ShaderNodeTexNoise")
    tex.location=(-500,-240)
    tex.inputs["Scale"].default_value=620
    relief=tree.nodes.new("ShaderNodeBump")
    relief.location=(-215,-240)
    relief.inputs["Strength"].default_value=.32
    relief.inputs["Distance"].default_value=.00048
    tree.links.new(tex.outputs[0],relief.inputs["Height"])
    tree.links.new(relief.outputs[0],p.inputs["Normal"])
    denim,_=shader("Washed indigo",(.034,.056,.095),.82)
    body.data.materials.append(shirt)
    body.data.materials.append(denim)
    verts,faces,indices,lookup=[],[],[],{}
    def neckline(x,y):
        return eye-.201+.046*min(1,(x/.099)**2)+.020*min(1,max(0,(y+.06)*8))
    for polygon in body.data.polygons:
        x,y,z=polygon.center
        sleeve=1.155 if sex=="female" else 1.188
        if z>neckline(x,y) or (abs(x)>.197 and z<sleeve): continue
        if z<.111: continue
        kind=int(z<eye*.55 and abs(x)<.26)
        if z<eye-.222:
            polygon.material_index=1+kind
        row=[]
        for idx in polygon.vertices:
            if idx not in lookup:
                v=body.data.vertices[idx]
                pos=v.co.copy()
                thick=.012+.0015*sin(pos.x*122+pos.z*63)+.0009*cos(pos.y*185+pos.z*97)
                pos+=v.normal*thick
                lookup[idx]=len(verts)
                verts.append(pos[:])
            row.append(lookup[idx])
        faces.append(row)
        indices.append(kind)
    # Snap the top ring to a continuous scoop and turn it back over the fabric.
    edge_count={}
    for row in faces:
        for a,b in zip(row,row[1:]+row[:1]):
            if (b,a) in edge_count:del edge_count[(b,a)]
            else:edge_count[(a,b)]=1
    ring={}
    for (a,b),count in edge_count.items():
        if count!=1 or min(verts[a][2],verts[b][2])<eye-.24:continue
        for i in (a,b):
            if i in ring:continue
            x,y,z=verts[i]
            z=neckline(x,y)
            verts[i]=(x,y,z)
            ring[i]=len(verts)
            verts.append((x*.95,y*.96,z+.012))
        faces.append([b,a,ring[a],ring[b]])
        indices.append(0)
    garment=bpy.data.meshes.new("Fitted tee and trousers")
    garment.from_pydata(verts,[],faces)
    garment.materials.append(shirt)
    garment.materials.append(denim)
    for poly,k in zip(garment.polygons,indices):
        poly.material_index=k
        poly.use_smooth=True
    obj=link("Wardrobe ? fitted cotton and indigo",garment)
    obj.parent=body
    smooth=obj.modifiers.new("Fabric tension","SMOOTH")
    smooth.factor=.48
    smooth.iterations=2
    sub=obj.modifiers.new("Weave silhouette","SUBSURF")
    sub.levels=1
    sub.render_levels=2
    edge=obj.modifiers.new("Folded hems","SOLIDIFY")
    edge.thickness=.004


def eyes(objects,eye):
    mat,p=shader("Iris ? chestnut",(.03,.01,.005),.2)
    color,_,_=image_layer(mat.node_tree,"iris.png",.86/.028,.5,1 if eye>1.55 else 2)
    mat.node_tree.links.new(color,p.inputs["Base Color"])
    p.inputs["Coat Weight"].default_value=.52
    p.inputs["Coat Roughness"].default_value=.09
    p.inputs["IOR"].default_value=1.376
    for ob in objects:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for f in ob.data.polygons:f.use_smooth=True
        ob.modifiers.new("Cornea","SUBSURF").render_levels=2


def frames(body,eye):
    sys.path.insert(0,str(ROOT/"tools"))
    from kabir_model import spectacles
    original=spectacles(LIB)
    vertices=[(x*1.07,y+.014,eye+h-1.733) for x,h,y in original.vertices]
    data=bpy.data.meshes.new("TBM 01 • spamrakuen")
    data.from_pydata(vertices,[],[f[::-1] for f in original.faces])
    acetate,p=shader("Polished acetate",(.006,.005,.005),.29)
    p.inputs["Coat Weight"].default_value=.28
    data.materials.append(acetate)
    for f in data.polygons:f.use_smooth=True
    frame=link("Spectacles",data)
    frame.parent=body
    edge=frame.modifiers.new("Polished edges","BEVEL")
    edge.width=.00042
    edge.segments=3
    body["Glasses"]=True
    for k in ("hide_render","hide_viewport"):
        drive(frame,k,body,"Glasses","not value")


def expression(body,eye,woman):
    # Move only soft tissue, leaving each eye and the tear duct seated in its orbit.
    for v in body.data.vertices:
        x,y,h=v.co
        if y>-.071 or h<eye-.136:continue
        a=abs(x)*1000
        b=(h-eye)*1000
        def weight(X,Y,W,H):
            return exp(-((a-X)/W)**2-((b-Y)/H)**2)
        v.co.y+=.0019*weight(0,-32,12,11)-.0021*weight(43,-21,19,15)
        v.co.y-=.0014*weight(32,14,23,8)
        v.co.z+=(.0028 if woman else .0009)*weight(24,-67,11,10)
        v.co.z+=.0006*(1 if x>0 else -1)*weight(31,17,17,9)
        v.co.z-=.00085*weight(32,5.5,10,2.5)
        v.co.z+=.00066*weight(33,-5,12,2.8)
        v.co.x+=(-.0021 if woman else .0027)*weight(48,-76,20,24)*(1 if x>0 else -1)
    body.data.update()


def strands(label,paths,radius,body,style=None):
    data=bpy.data.hair_curves.new(label)
    paths=np.asarray(paths,'f')
    count,steps,_=paths.shape
    data.add_curves([steps]*count)
    data.attributes["position"].data.foreach_set("vector",paths.ravel())
    rad=data.attributes.get("radius") or data.attributes.new("radius","FLOAT","POINT")
    size=np.linspace(1,.045,steps)**.61*radius
    rad.data.foreach_set("value",np.tile(size,count).astype('f'))
    material=bpy.data.materials.get("Espresso hair")
    if not material:
        material,p=shader("Espresso hair",(.015,.007,.004),.42)
        tree=material.node_tree
        h=tree.nodes.new("ShaderNodeBsdfHairPrincipled")
        h.parametrization="MELANIN"
        h.inputs["Melanin"].default_value=.995
        h.inputs["Roughness"].default_value=.34
        h.inputs["Random Color"].default_value=.025
        h.inputs["Tint"].default_value=(.085,.082,.08,1)
        tree.links.new(h.outputs[0],next(n for n in tree.nodes if n.type=="OUTPUT_MATERIAL").inputs[0])
        tree.nodes.remove(p)
    data.materials.append(material)
    obj=link(label,data)
    obj.parent=body
    if style is not None:
        for k in ("hide_render","hide_viewport"):
            drive(obj,k,body,"Hair style","value != "+str(style))
    return obj
def groom(body,eye,woman):
    rng=np.random.default_rng(13+woman)
    U=rng.uniform
    tree=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
    def skin_y(x,z):
        p=tree.ray_cast((x,-.25,z),(0,1,0))[0]
        return p.y if p else 0.
    brows,lashes,stubble=[],[],[]
    for side in (-1,1):
        for _ in range(480):
            t=U(0,1)
            x=side*(.010+.043*t+rng.normal(0,.0014))
            z=eye+.013+.006*sin(t*2.85)-.003*t+rng.normal(0,.0024 if woman else .0029)*(1-.79*t**2)
            dx=side*U(.003,.008)*(.32+t)
            dz=U(.003,.006)*(1-1.61*t)
            strand=[(x+dx*j,skin_y(x+dx*j,z+dz*j)-.00025-.0008*sin(pi*j),z+dz*j)
                    for j in np.linspace(0,1,5)]
            if all(y<-.081 for _,y,_ in strand):brows.append(strand)
        for _ in range(112):
            t=U(-.97,.98)
            x=side*(.032+.012*t)
            # Trace the actual upper eyelid from the gap in front of the cornea.
            zs=np.linspace(eye-.002,eye+.010,42)
            cutoff=next((z for z in zs if skin_y(x,z)<-.123),eye+.004)
            y=skin_y(x,cutoff)
            if y>-.12:continue
            length=U(.003,.006) if woman else U(.002,.0045)
            lashes.append([(x+side*j*length*(.25+.38*t),y-j*length,cutoff+length*(j**2*.6-.18*j))
                           for j in np.linspace(0,1,5)])
        if not woman:
            for _ in range(3900):
                distance=U(.0005,.065)
                x=side*distance
                if distance<.024 and U(0,1)<.45:
                    h=-.052-distance*.29+rng.normal(0,.0017)
                    if h<-.056-distance*.25:continue
                else:
                    cheek=-.091+.031*(distance/.065)**1.7
                    jaw=-.119+.035*(distance/.065)**2
                    h=U(jaw,cheek+.006)
                    fade=np.clip((cheek+.006-h)/.012,0,1)
                    if U(0,1)>fade or (distance<.03 and h>-.088):continue
                z=eye+h
                y=skin_y(x,z)
                if y>-.083:continue
                length=U(.0008,.0036)
                spread=side*length*(.23 if h>-.066 else .12)
                stubble.append([(x+spread*t,skin_y(x+spread*t,z-length*t)-length*.35*sin(t*pi/2),z-length*t)
                                for t in (0,.33,.67,1)])
    strands("Brow arches",brows,.000056,body)
    if lashes:strands("Upper lashes",lashes,.000066,body)
    if stubble:strands("Fine stubble",stubble,.000058,body)
    origin=Vector((0,-.044,eye+.019))
    def surface(a,b):
        normal=Vector((sin(a)*sin(b),-cos(a)*sin(b),cos(b)))
        hit=tree.ray_cast(origin,normal)[0]
        if hit is None or (hit-origin).length>.137:
            hit=origin+normal*.094
        return np.array(hit), np.array(normal)
    def hairline(a):
        front=1.03 if woman else 1.10
        return front+.43*(1-cos(a))+.075*sin(3*a)**2+.022*sin(a*11)+.012*sin(a*23)
    # Dark undergrowth follows the skull and fills the centre of a parted groom.
    roots,_=shader("Hair roots",(.009,.005,.004),.62)
    verts,faces=[],[]
    for j in range(18):
        for i in range(92):
            a=2*pi*i/92
            p,v=surface(a,(hairline(a)-.055)*(j+1)/18)
            verts.append(p+.0008*v)
            if j:
                k=92*j+i
                h=92*j+(i+1)%92
                faces.append((k-92,k,h,h-92))
    faces.append(tuple(range(92)))
    cap=bpy.data.meshes.new("Hair roots")
    cap.from_pydata(verts,[],faces)
    cap.materials.append(roots)
    for f in cap.polygons:f.use_smooth=True
    link("Underpart",cap).parent=body
    def bundle(points,num,spread=.002):
        pts=np.asarray(points)
        t=np.linspace(0,1,len(points))[None,:,None]
        variation=rng.normal(0,spread,(num,1,3))*(1-t*.6)
        drift=rng.normal(0,spread*.48,(num,1,3))*np.sin(5*t+U(0,6,(num,1,1)))
        return pts[None,:,:]+variation+drift+rng.normal(0,.0001,(num,len(points),3))
    for style in (0,1):
        paths=[]
        curls=not woman and style==0
        for k in range(1080):
            a=U(-pi,pi)
            lim=hairline(a)
            b=lim*(1-U(0,.99)**1.6) if k<860 else lim*U(.95,1)
            p,v=surface(a,b)
            pts=[]
            if curls:
                # Independent clumps break the outline, with tiny strands around each curl.
                u=np.cross(v,[0.,1.,0.])
                u/=np.linalg.norm(u)
                w=np.cross(v,u)
                r=U(.005,.014)
                volume=U(.012,.034)*(1-.45*abs(sin(a))*min(1,b))
                phase=U(0,6.28)
                twist=U(4.8,9.4)
                for j in np.linspace(0,1,18):
                    theta=phase+twist*j
                    fringe=.033*max(0,cos(a))**3+.01
                    pts.append(p+v*(volume*j+.021*sin(pi*j))+
                               (u*cos(theta)+w*sin(theta))*r*min(1,j*4)+np.array([0,0,-fringe*j*j]))
            else:
                side=1 if a>(-.42 if woman else -.64) else -1
                lift=U(.002,.008)
                end=side*(pi-U(.04,.22)) if woman else a+side*U(.32,.84)
                for j in np.linspace(0,1,26):
                    theta=a+(end-a)*j
                    wave=sin(pi*j)
                    elev=b+((2.14 if woman else b+.20)-b)*j-(.19+.055*sin(a*5))*wave
                    q,n=surface(theta,elev)
                    pts.append(q+n*(.001+min(j*6,1)*lift*(1+.65*sin(j*pi))))
                if woman and style==1:
                    length=U(.098,.178)
                    for i in range(1,11):
                        t=(11-i)/10
                        sweep=.017*sin(a)*t+.009*sin(1.5*pi*t)
                        pts[-i]=pts[-11]+np.array([sweep,.027*t-.017*t*t,-length*t])
            paths.extend(bundle(pts,16,.00165 if curls else .0022))
        label=("Low knot" if not style else "Loose lengths") if woman else ("Curls" if not style else "Swept crop")
        strands(label,paths,.000075,body,style)
        if woman and style==0:
            bun=[]
            for _ in range(310):
                a=U(0,pi*2)
                layer=U(.014,.029)
                bun.extend(bundle([(.031*sin(a)+layer*cos(a)*sin(t), .06+layer*cos(t),
                                   eye-.039+.034*cos(a)-layer*sin(a)*sin(t))
                                   for t in np.linspace(0,2*pi,20)],12))
            strands("Braided knot",bun,.00012,body,style)
        if woman:
            loose=[]
            for side in (-1,1):
                for k in range(24):
                    a=side*U(.74,1.22)
                    x=side*U(.072,.080)
                    y=U(-.126,-.105)
                    p,n=surface(a,hairline(a)-.13)
                    length=U(.07,.202)
                    loose.extend(bundle([p+(np.array([x,y,eye])-p)*min(1,j*3)+
                                        np.array([.003*sin(j*13),.006*cos(j*9),-length*j**1.65])
                                        for j in np.linspace(0,1,20)],4,.0009))
            strands("Temple wisps "+str(style),loose,.000065,body,style)


def scene_setup(eye,width,samples):
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    settings=bpy.context.preferences.addons["cycles"].preferences
    try:
        settings.compute_device_type="OPTIX"
        settings.refresh_devices()
        devices=[d for d in settings.devices if d.type=="OPTIX"]
        if devices:
            for d in settings.devices:d.use=d.type=="OPTIX"
            scene.cycles.device="GPU"
    except (TypeError,RuntimeError):
        pass
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.pixel_filter_type='BLACKMAN_HARRIS'
    scene.cycles.filter_width=1.25
    scene.cycles.max_bounces=5
    scene.render.threads_mode='FIXED'
    scene.render.threads=5
    scene.render.resolution_x=width
    scene.render.resolution_y=5*width//4
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.world=bpy.data.worlds.new("Slate")
    scene.world.color=(.093,.121,.15)
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.48
    centre=Vector((0,-.063,eye-.041))
    def aim(obj,xyz):
        obj.location=centre+Vector(xyz)
        obj.rotation_euler=(-Vector(xyz)).to_track_quat("-Z","Y").to_euler()
    cam=bpy.data.cameras.new("Portrait 82mm")
    cam.lens=82
    cam.clip_start=.02
    scene.camera=link("Portrait",cam)
    aim(scene.camera,(.155,-.986,.028))
    for key,pos,power,size,rgb in [
        ("Softbox",(-.47,-.59,.43),19,.56,(1.,.86,.73)),
        ("Bounce",(.64,-.49,.09),6,.68,(.72,.83,1.)),
        ("Edge",(.32,.32,.48),10,.39,(1.,.87,.73))]:
        light=bpy.data.lights.new(key,"AREA")
        light.energy=power
        light.size=size
        light.color=rgb
        aim(link(key,light),pos)
    return scene


def build(sex,width,samples,both):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    prefix="GEO-body_"+sex+"_realistic"
    with bpy.data.libraries.load(str(BUNDLE)) as (src,dst):
        dst.objects=[prefix,prefix+".eye.L",prefix+".eye.R"]
    body,*pair=dst.objects
    for ob in dst.objects:
        bpy.context.scene.collection.objects.link(ob)
        ob.hide_viewport=False
        ob.hide_render=False
        ob.hide_set(False)
    body.location=(0,0,0)
    body.name="CAST ? "+sex.title()+" ? edit custom properties"
    woman=sex=="female"
    eye=1.53444 if woman else 1.5737
    body["Skin tone"]=1.0
    body.id_properties_ui("Skin tone").update(min=.35,max=1.68,description="Pigment brightness in linear light")
    body["Hair style"]=0
    body.id_properties_ui("Hair style").update(min=0,max=1,description="0 knot, 1 loose" if woman else "0 curls, 1 sweep")
    expression(body,eye,woman)
    rest=body.data.attributes.new("portrait_rest","FLOAT_VECTOR","POINT")
    rest.data.foreach_set("vector",np.array([v.co[:] for v in body.data.vertices],"f").ravel())
    body.data.materials.clear()
    body.data.materials.append(skin(sex,eye,body))
    body.modifiers[0].levels=2
    body.modifiers[0].render_levels=3
    for f in body.data.polygons:f.use_smooth=True
    eyes(pair,eye)
    dress(body,sex,eye)
    if not woman:frames(body,eye)
    bpy.context.view_layer.update()
    groom(body,eye,woman)
    rig(body,pair,eye,woman)
    # Sample the multires sculpt before posing. The game transfer reads metric
    # offsets from the eye line and front of the cornea, retaining the game rigs.
    bpy.context.view_layer.update()
    obj=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=obj.to_mesh()
    points=np.empty(len(mesh.vertices)*3,"f")
    mesh.vertices.foreach_get("co",points)
    points=points.reshape(-1,3)[:,[0,2,1]]-[0,eye,-.134]
    np.save(OUT/(sex+"-sculpt.npy"),points[(abs(points[:,0])<.086)&(abs(points[:,1])<.129)&(points[:,2]<.06)])
    obj.to_mesh_clear()
    scene=scene_setup(eye,width,samples)
    body.select_set(True)
    bpy.context.view_layer.objects.active=body
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_perspective="CAMERA"
            space.overlay.show_overlays=False
            space.shading.color_type="MATERIAL"
        if area.type=="PROPERTIES":area.spaces.active.context="OBJECT"
    bpy.context.view_layer.update()
    scene.render.filepath=str(OUT/(sex+"-0.png"))
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST/(sex+".blend")),compress=True)
    for k in range(1+both):
        if k:
            body["Skin tone"]=.63 if woman else 1.31
            body["Hair style"]=1
            if not woman:body["Glasses"]=False
            body.update_tag()
            scene.camera.location.x=-.34
            scene.camera.rotation_euler=(Vector((0,-.063,eye-.041))-scene.camera.location).to_track_quat("-Z","Y").to_euler()
        bpy.context.view_layer.update()
        scene.render.filepath=str(OUT/(sex+"-"+str(k)+".png"))
        print("STUDY",sex,k,scene.cycles.device,[o.name for o in scene.objects if o.type=="CURVES" and not o.hide_render],flush=True)
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    width,samples,variants,*characters=sys.argv[sys.argv.index("--")+1:]
    for name in characters:
        build(name,int(width),int(samples),int(variants))

