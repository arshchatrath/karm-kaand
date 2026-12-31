"""Bake night lighting on the existing city geometry."""
import json
from pathlib import Path
import sys

if "--" not in sys.argv:
    from place import ROOT, SRC, blender, ship


def relight(name, target):
    import bpy
    from mathutils import Vector

    scene = bpy.context.scene
    sky = scene.world
    if sky is None:
        sky = scene.world = bpy.data.worlds.new("Night over Vijay Nagar")
    sky.use_nodes = True
    sky.node_tree.nodes.clear()
    back = sky.node_tree.nodes.new("ShaderNodeBackground")
    back.inputs["Color"].default_value = (.23, .33, .57, 1)
    back.inputs["Strength"].default_value = .33
    out = sky.node_tree.nodes.new("ShaderNodeOutputWorld")
    sky.node_tree.links.new(back.outputs["Background"], out.inputs["Surface"])
    for light in (obj.data for obj in scene.objects if obj.type == "LIGHT"):
        if light.type == "SUN":
            light.energy = 0

    def light(label, kind, at, colour, power, radius=1):
        data = bpy.data.lights.new(label, kind)
        data.color, data.energy = colour, power
        if kind == "AREA":
            data.shape, data.size = "DISK", radius
        node = bpy.data.objects.new(label, data)
        node.location = at
        scene.collection.objects.link(node)
        return node

    moon = light("Moon above Vijay Nagar", "SUN", (0, 0, 15), (.36, .53, 1), .66)
    moon.data.angle = .09
    moon.rotation_euler = Vector((.26, -.41, -.87)).to_track_quat("-Z", "Y").to_euler()
    lamps = {
        "bend": [(-2.7, -9.1, 3.7), (3.35, -.9, 3.9), (-3.2, 7.1, 3.65)],
        "exterior": [(-16, -12.1, 3.8), (-.5, -11.5, 3.8), (12, -12.1, 3.9), (18, -24.5, 5)],
        "road": [(-33, -5.8, 4.8), (-20, 5.7, 5), (0, -5.3, 5), (18, 5.65, 5), (36, -5.8, 4.8)],
        "junkyard": [(-2.55, -5.3, 3.16), (-10.3, -7.3, 2.02)],
        "house": [(-2.45, -2.9, 2.85)]
    }
    for pos in lamps[name]:
        light("Pavement spill", "AREA", pos, (1, .61, .33), 178, 2)
    if "place" in scene:
        info = json.loads(scene["place"])
        info["sky"] = {"top": [.035, .052, .096], "horizon": [.15, .175, .234]}
        scene["place"] = json.dumps(info)
    bpy.ops.wm.save_as_mainfile(filepath=target, compress=True)


def bake(name):
    staging = ROOT / "qa" / "bakes" / "night-scenes"
    staging.mkdir(exist_ok=True)
    target = staging / f"{name}-night.blend"
    origin = SRC / "coaching-building" / "coaching.blend" if name == "exterior" else SRC / "places" / f"{name}.blend"
    blender(Path(__file__).resolve(), name, target, blend=origin)
    ship(name + "-night", 2048, 12, blend=target, source=f"tools/one_world_night.py ({name} scene)")


if __name__ == "__main__":
    if "--" in sys.argv:
        relight(*sys.argv[sys.argv.index("--") + 1:])
    else:
        bake(sys.argv[1])
