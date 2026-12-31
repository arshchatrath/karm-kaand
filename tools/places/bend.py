"""Rearrange the licensed Station Road kit for the two turns at the exam hall."""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shutter import ROOT, STAGE, backup, blender, ship
from place import SRC


def layout():
    import bpy
    from mathutils import Matrix, Vector
    import place_kit as kit

    scene = bpy.context.scene
    source = [o for o in scene.objects if o.type in ("MESH", "CURVE")]
    lots = [i for i, obj in enumerate(source) if "Back of premises" in obj.name]
    assert len(lots) == 36
    for o in source:
        scene.collection.objects.unlink(o)
    tar = bpy.data.materials["Granular tar and wheel wear"]
    curb = bpy.data.materials["Worn concrete"]
    paving = bpy.data.materials["Uneven sidewalk"]
    iron = bpy.data.materials["Dark iron"]
    brick = bpy.data.materials["Burnt clay brick"]
    # Line up the worn centre of the road mask with the long arm.
    mapping = next(n for n in tar.node_tree.nodes if n.type == "MAPPING" and n.inputs["Location"].default_value[0] == .5)
    mapping.inputs["Location"].default_value = (.71,.5,0)
    mapping.inputs["Rotation"].default_value[2] = math.pi/2
    mapping.inputs["Scale"].default_value = (1/68,1/90,1)

    def slab(name, lo, hi, material):
        return kit.part(kit.box(name, lo, hi, material), "kerbs")

    def place(obj, matrix, group):
        copy = obj.copy()
        scene.collection.objects.link(copy)
        copy.matrix_world = matrix @ obj.matrix_world
        kit.part(copy, group)
        return copy

    def prop(name, x, y, h, angle=0):
        orig = bpy.data.objects[name]
        corners = [orig.matrix_world @ Vector(v) for v in orig.bound_box]
        anchor = sum(corners, Vector()) / 8
        anchor.z = min(p.z for p in corners)
        world = Matrix.Translation((x,y,h)) @ Matrix.Rotation(angle,4,"Z") @ Matrix.Translation(-anchor)
        place(orig, world, "goods")

    # Coordinates relative to (28,-15). All four kerb returns stay outside the through line.
    for x0,x1,y0,y1 in [(-5.6,4.36,-10.36,-1.64),(-4.36,4.36,-1.64,1.64),(-4.36,6.65,1.64,10.36)]:
        kit.part(kit.mesh("Worn tarmac", [(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)], [(0,1,2,3)], tar), "ground")
    # source lot, original centre and face, turn, new centre and face, fitted width
    fronts = [(2,-19.75,8.11,2,-2.78,-10.36,5.64), (1,-31.6,8.12,2,2.18,-10.36,4.27),
              (4,-7.65,8.17,1,-4.36,.36,3.98), (6,13.1,8.13,1,-4.36,6.36,7.97),
              (7,27.7,8.03,0,-1.7,10.36,5.28), (8,33.35,8.17,0,3.58,10.36,5.24),
              (9,38.85,7.9,3,4.36,-7.49,5.7), (5,8.15,8.05,3,4.36,-1.47,6.18)]
    for index,x,y,turn,a,b,width in fronts:
        objects = source[lots[index]:lots[index+1]]
        span = objects[0].dimensions.x
        rotation = Matrix.Rotation(turn*math.pi/2,4,"Z")
        transform = Matrix.Translation((a,b,0)) @ rotation
        fit = transform @ Matrix.Diagonal((width/span,.62,1,1)) @ Matrix.Translation((-x,-y,0))
        for obj in objects:
            if obj.get("place_part") == "props" and len(obj.data.polygons) == 552:
                continue  # shared roller assembly is installed by the game
            place(obj, fit, "shops" if obj.get("place_part") != "props" else "goods")
        # Recessed shadow behind the guide channels and a closed plinth.
        backing = slab("Rear reveal", (-width/2,.34,-.12), (width/2,.58,3.12), brick)
        backing.matrix_world = transform
        n = math.ceil(width/1.7)
        for i in range(n):
            lo = -width/2+i*width/n
            hi = lo+width/n
            for label,d0,d1,h,mat in [("Paving",-.65,.24,.103,paving),("Kerb",-.78,-.65,.096,curb),
                                      ("Drain",-.99,-.78,.012,iron)]:
                obj = slab(label,(lo+.003,d0,-.12),(hi-.003,d1,h),mat)
                obj.matrix_world = transform
            if i%3 == 1:
                for j in range(11):
                    u = lo+.16+j*.085
                    grate = slab("Drain grate",(u,-.985,.012),(u+.041,-.78,.029),curb)
                    grate.matrix_world = transform
    prop("Scooter",-2.84,5.2,.013,1.56)
    prop("prop.241",3.03,-8.82,.018,-.08)
    prop("prop.240",2.84,-8.05,.016,.3)
    prop("prop.242",-2.98,8.58,.02)
    prop("prop.244",3.47,-4.21,.034,-.31)
    prop("prop.236",.15,9.88,.108)
    prop("prop.016",-4.01,3.2,.11)
    prop("prop.146",3.94,.59,.11)
    kit.part(kit.wires([((-4.4,.4,5.5),(4.39,-5.9,5.27),.56),
                         ((-4.4,.69,5.46),(4.39,-5.7,5.29),.67),
                         ((-4.4,4,5.2),(3.9,10.4,4.8),.47)], thickness=.016, mat=iron), "shops")
    info = json.loads(scene["place"])
    info.update(walk=[-4.34,4.34,-10.3,10.3], spawn=[0,1.6,0,0], entrance=[0,0],
                obstacles=[[-2.84,5.2,1,1.86],[3,-8.5,1.34,1.7],[-2.98,8.58,.53,.47],
                           [3.47,-4.21,.56,.59],[.15,9.88,1.5,.29],[-4.01,3.2,.3,.31],[3.94,.59,.3,.31]])
    scene["place"] = json.dumps(info)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(STAGE/"bend.blend"), compress=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        if sys.argv[-1] == "night":
            from one_world_night import relight
            relight("bend", str(STAGE/"bend-night.blend"))
        else:
            layout()
    else:
        STAGE.mkdir(parents=True, exist_ok=True)
        for prefix in sys.argv[1:] or ["bend","bend-night"]:
            backup(prefix)
            night = prefix == "bend-night"
            origin = STAGE/"bend.blend" if night else SRC/"places/road.blend"
            blender(Path(__file__).resolve(), "night" if night else "day", blend=origin)
            ship(prefix,2048,12,blend=STAGE/(prefix+".blend"),source="tools/places/bend.py")
            with (ROOT/"qa/briefs/ONE-WORLD-LOG.md").open("a", encoding="utf-8") as log:
                log.write(f"- Astra. {prefix} exported and published locally using the Station Road source kit.\n")
