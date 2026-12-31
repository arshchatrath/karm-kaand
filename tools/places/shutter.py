"""One 3.30 x 2.42 m rolling shutter for the city. Run with Python from the project root."""
import hashlib
import json
from math import exp
from pathlib import Path
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from place import ROOT, blender, ship

FOLDER = ROOT / "qa/one-world/before-astra"
STAGE = ROOT / "qa/one-world/desktop-roads/source"


def backup(prefix):
    for path in [ROOT / "docs/assets.json", *(ROOT / "public").glob(prefix + "*")]:
        dest = FOLDER / path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            dest.write_bytes(path.read_bytes())


def build(target):
    import bpy
    import place_kit as kit
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene["fit_light"] = True
    scene.unit_settings.system = "METRIC"
    paint = kit.surface("Sun bleached enamel", "worn_shutter", (.48, .74, .79), 2.65, dirt=.71, metal=.25)
    rust = kit.surface("Chipped oxides", "rusty_painted_metal", (.77, .61, .48), .95, dirt=.57, metal=.36)
    iron = kit.surface("Blackened guides", "worn_shutter", (.18, .22, .24), .72, dirt=.42, metal=.54)
    zinc = kit.surface("Polished pulls", tint=(.52, .49, .39), rough=.34, metal=.67, dirt=.42)
    # The kit derives relief from the scan. Keep its height sample linear
    # without changing the sRGB image shared by the colour nodes.
    height_maps = {}
    for material in (paint, rust, iron):
        bump = next(n for n in material.node_tree.nodes if n.type == "BUMP")
        sample = bump.inputs["Height"].links[0].from_node
        if sample.image not in height_maps:
            linear = height_maps[sample.image] = sample.image.copy()
            linear.colorspace_settings.name = "Non-Color"
        sample.image = height_maps[sample.image]

    def trim(label, lo, hi, mat, radius=.004):
        obj = kit.part(kit.box(label, lo, hi, mat), "metalwork")
        bevel = obj.modifiers.new("Folded edges", "BEVEL")
        bevel.width, bevel.segments = radius, 2

    # The seams double back under the next slat. Dents cross adjacent leaves.
    profile = [(0, -.013), (.09, -.024), (.21, -.025), (.30, -.016),
               (.72, -.009), (.87, -.012), (.97, -.021), (1, -.013)]
    xs = [-1.61, -1.35, -1.06, -.95, -.86, -.73, -.53, -.28, .36, .67, .82, 1.04, 1.33, 1.61]
    points, faces = [], []
    for row in range(25):
        start = len(points)
        for t, y in profile:
            z = .092 + (row + t) * .086
            for x in xs:
                dent = .034 * exp(-((x+.91)/.14)**2 - ((z-.58)/.18)**2)
                dent += .022 * exp(-((x-.72)/.17)**2 - ((z-1.15)/.14)**2)
                points.append((x, y + dent, z))
        for j in range(len(profile)-1):
            for i in range(len(xs)-1):
                a = start + j * len(xs) + i
                faces.append((a, a+1, a+1+len(xs), a+len(xs)))
    kit.part(kit.mesh("Interlocking dented slats", points, faces, paint), "metalwork")
    trim("Hood", (-1.65,-.115,2.216), (1.65,.052,2.42), paint, .018)
    trim("Hood lip", (-1.65,-.131,2.21), (1.65,-.104,2.24), iron)
    trim("Weighted rail", (-1.6,-.058,.018), (1.6,.02,.099), rust)
    trim("Rubber seal", (-1.6,-.039,0), (1.6,.012,.022), iron)
    for sign in (-1, 1):
        x = sign*1.612
        trim("Guide", (x-.038,-.061,.004), (x+.038,.048,2.23), iron)
        trim("Return", (x-.026,-.071,.014), (x+.026,-.06,2.226), rust)
        x = sign*.93
        for end in (x-.098, x+.098):
            trim("Ear", (end-.017,-.095,.083), (end+.017,-.021,.123), iron)
            trim("Rivet", (end-.008,-.115,.091), (end+.008,-.101,.107), zinc)
        trim("Pull", (x-.112,-.107,.086), (x+.112,-.083,.112), zinc, .01)
    trim("Hasp plate", (-.088,-.074,.026), (.088,-.054,.154), rust)
    for x in [-.037, .015]:
        trim("Lock eye", (x,-.125,.056), (x+.022,-.072,.117), iron)
    trim("Pin", (-.061,-.111,.084), (.061,-.096,.099), zinc)
    trim("Brass padlock", (.028,-.137,.022), (.101,-.083,.083), rust, .007)
    world = scene.world = bpy.data.worlds.new("Shaded shop")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Strength"].default_value = .53
    bg.inputs["Color"].default_value = (.74, .81, .91, 1)
    light = bpy.data.lights.new("Skylight", "AREA")
    light.energy, light.size = 215, 3.8
    lamp = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(lamp)
    lamp.location = (-1.3, -2.2, 4)
    lamp.rotation_euler = Vector((1.3, 2.2, -2.95)).to_track_quat("-Z", "Y").to_euler()
    scene["place"] = json.dumps(dict(walk=[-3,3,-6,-.1], spawn=[0,1.6,-2,0], obstacles=[],
                                     entrance=[0,0], sky=dict(top=[.5,.6,.7], horizon=[.8,.8,.8])))
    credits = []
    for name in ("worn_shutter", "rusty_painted_metal"):
        folder = kit.PH / name
        source = json.loads((folder / "source.json").read_text())
        assert source["licenseUrl"].endswith("/zero/1.0/")
        source.update(license="CC0-1.0", modifications="Tiled, tinted and baked on the shop shutter",
                      sha256={p.relative_to(kit.SRC).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in folder.glob("*.jpg") if p.stem.endswith(("_Diffuse", "_Rough"))})
        credits.append(source)
    scene["place_sources"] = json.dumps(credits)
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        build(sys.argv[-1])
    else:
        STAGE.mkdir(parents=True, exist_ok=True)
        backup("shutter")
        blend = STAGE / "shutter.blend"
        blender(Path(__file__).resolve(), blend, blend=None)
        ship("shutter", 2048, 16, blend=blend)
