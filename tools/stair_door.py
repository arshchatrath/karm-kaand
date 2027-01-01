"""The shut door from the coaching stair head to the roof (src/coaching-stairs.js draws it on one quad).

    python tools/stair_door.py

Renders the steel door leaf of the local Slum Alley pack (AtlasKits, Fab Standard License) from the
front, with soft light baked in, and writes public/stairs-door.webp. The raw model stays in the library.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MODEL = Path("C:/dev/karm-assets/slum/SM_F05_Door_Leaf_Steel_Blue.glb")
WIDE, TALL = 400, 1040
SS = 2  # render larger, then shrink for clean edges

try:
    import bpy
except ImportError:
    from PIL import Image
    from place import blender

    raw = ROOT / "qa" / "stair-door.png"
    raw.parent.mkdir(exist_ok=True)
    blender(Path(__file__), raw)
    picture = Image.open(raw).convert("RGBA")
    flat = Image.new("RGB", picture.size, (24, 28, 34))  # the gap round the leaf
    flat.paste(picture, mask=picture.getchannel("A"))
    flat.resize((WIDE, TALL), Image.LANCZOS).save(ROOT / "public" / "stairs-door.webp", quality=90)
else:
    import math
    from mathutils import Vector

    out = sys.argv[sys.argv.index("--") + 1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH"]
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    low = Vector([min(c[i] for c in corners) for i in range(3)])
    high = Vector([max(c[i] for c in corners) for i in range(3)])
    # The leaf is 0.78 x 2.06 m. The handle side faces -y after the glTF import.
    centre = (low + high) / 2
    camera = bpy.data.cameras.new("front")
    camera.type = "ORTHO"
    height = 2.062
    camera.ortho_scale = height
    eye = bpy.data.objects.new("front", camera)
    eye.location = (.391, -3, 1.031)
    eye.rotation_euler = (math.pi / 2, 0, 0)
    scene.collection.objects.link(eye)
    scene.camera = eye

    world = bpy.data.worlds.new("fill")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (.75, .72, .68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .75
    scene.world = world
    # A low key from above and the side picks out the pressed panels and the handle.
    sun = bpy.data.lights.new("key", "SUN")
    sun.energy = 2.6
    sun.angle = math.radians(25)
    sun.color = (1, .93, .84)
    lamp = bpy.data.objects.new("key", sun)
    lamp.rotation_euler = (math.radians(48), math.radians(-28), 0)
    scene.collection.objects.link(lamp)

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = WIDE * SS
    scene.render.resolution_y = TALL * SS
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
