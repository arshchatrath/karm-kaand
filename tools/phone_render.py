"""Render the Grab3D handset face-on for the HTML screen. Blender CLI script."""

import sys
from pathlib import Path

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


source, output = map(Path, sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(source))
body = bpy.data.objects['smartphone_body']
glass = bpy.data.objects['smartphone_glass']


def surface(name, colour, metal, roughness):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    node = material.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value = (*colour, 1)
    node.inputs['Metallic'].default_value = metal
    node.inputs['Roughness'].default_value = roughness
    return material


# Keep the housing, switches, and original normal map. Tint the blush finish dark pewter.
material = body.data.materials[0]
tree = material.node_tree
node = tree.nodes.get('Principled BSDF')
base = node.inputs['Base Color']
tint = tree.nodes.new('ShaderNodeMixRGB')
tint.blend_type = 'MULTIPLY'
tint.inputs[0].default_value = 1
tint.inputs[2].default_value = (.13, .24, .29, 1)
tree.links.new(base.links[0].from_socket, tint.inputs[1])
tree.links.new(tint.outputs[0], base)
for socket, value in [('Metallic', .78), ('Roughness', .29)]:
    for link in list(node.inputs[socket].links):
        tree.links.remove(link)
    node.inputs[socket].default_value = value

# Remove the decorative display tiles and recolour the remaining glass.
mesh = bmesh.new()
mesh.from_mesh(glass.data)
bmesh.ops.delete(mesh, geom=[face for face in mesh.faces if face.material_index > 0], context='FACES')
mesh.to_mesh(glass.data)
mesh.free()
glass.data.materials[0] = surface('Black display glass', (.004, .006, .010), .16, .23)

bpy.ops.object.camera_add(location=(.066, 0, .265))
camera = bpy.context.object
camera.rotation_euler.y = .247
camera.data.type = 'ORTHO'
camera.data.ortho_scale = .153
scene.camera = camera


def softbox(name, position, energy, colour, width, height):
    light = bpy.data.lights.new(name, 'AREA')
    light.energy, light.color = energy, colour
    light.shape, light.size, light.size_y = 'RECTANGLE', width, height
    obj = bpy.data.objects.new(name, light)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (-obj.location).to_track_quat('-Z', 'Y').to_euler()


softbox('Overhead strip', (-.095, .055, .125), 4, (.78, .87, 1), .05, .22)
softbox('Right edge strip', (.095, -.025, .045), 2, (.89, .93, 1), .032, .16)
softbox('Warm bounce', (.005, -.15, .045), 1.7, (1, .78, .55), .18, .085)
scene.world = bpy.data.worlds.new('Dim studio')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.29, .35, .45, 1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .18

scene.render.engine = 'CYCLES'
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = 740, 1440
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.filepath = str(output)

# Print the display's rectangular projection for matching the HTML aperture.
bpy.context.view_layer.update()
for x, y in [(-.034, .072), (.034, -.072)]:
    coord = world_to_camera_view(scene, camera, Vector((x, y, .009)))
    print(f'Display corner: {coord.x:.5f}, {1-coord.y:.5f}')
bpy.ops.render.render(write_still=True)
