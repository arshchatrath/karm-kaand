"""Material helpers for details that share an existing room's light bake."""
import bpy

import place_kit as kit


def separate_height(material):
    """Use a data copy when the same scan supplies base colour and height."""
    tree = material.node_tree
    bump = next(node for node in tree.nodes if node.type == "BUMP")
    feed = bump.inputs["Height"].links[0].from_node
    texture = tree.nodes.new("ShaderNodeTexImage")
    image = feed.image
    name = f"{image.name} (height data)"
    texture.image = bpy.data.images.get(name)
    if texture.image is None:
        texture.image = image.copy()
        texture.image.name = name
        texture.image.colorspace_settings.name = "Non-Color"
    texture.projection, texture.projection_blend = feed.projection, feed.projection_blend
    tree.links.new(feed.inputs["Vector"].links[0].from_socket, texture.inputs["Vector"])
    tree.links.new(texture.outputs["Color"], bump.inputs["Height"])


def painted_surface(name, scan, tint, tile, *, dirt=.24, rough=.68, normal=.3):
    """Use a tiled scan with its GL normal and blend the measured roughness."""
    material = kit.surface(name, scan, tint, tile, rough=rough, dirt=dirt)
    separate_height(material)
    tree = material.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    path = kit.PH / scan / f"{scan}_nor_gl.jpg"
    if path.is_file():
        position = next(node for node in tree.nodes if node.type == "NEW_GEOMETRY").outputs["Position"]
        mapping = tree.nodes.new("ShaderNodeVectorMath")
        mapping.operation = "SCALE"
        mapping.inputs["Scale"].default_value = 1 / tile
        tree.links.new(position, mapping.inputs[0])
        texture = tree.nodes.new("ShaderNodeTexImage")
        texture.image = bpy.data.images.load(str(path), check_existing=True)
        texture.image.colorspace_settings.name = "Non-Color"
        texture.projection, texture.projection_blend = "BOX", .12
        # Projected images have no common tangent frame. Use the positive RGB
        # relief signal as a height detail, layered over the scan's colour bump.
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = normal
        bump.inputs["Distance"].default_value = .002
        tree.links.new(mapping.outputs["Vector"], texture.inputs["Vector"])
        tree.links.new(texture.outputs["Color"], bump.inputs["Height"])
        tree.links.new(shader.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    roughness = shader.inputs["Roughness"].links[0].from_socket
    adjusted = kit.calc(tree, "MULTIPLY_ADD", roughness, .45, rough * .55)
    tree.links.new(adjusted, shader.inputs["Roughness"])
    return material


def marked(material, marks, color, strength=.7):
    """Add soft-edged wear at world positions, with a radius along each axis."""
    tree = material.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 44
    noise.inputs["Detail"].default_value = 3
    tree.links.new(position, noise.inputs["Vector"])
    mask = 0
    for center, radius in marks:
        delta = tree.nodes.new("ShaderNodeVectorMath")
        delta.operation = "SUBTRACT"
        delta.inputs[1].default_value = center
        tree.links.new(position, delta.inputs[0])
        spread = tree.nodes.new("ShaderNodeVectorMath")
        spread.operation = "MULTIPLY"
        spread.inputs[1].default_value = tuple(1 / value for value in radius)
        tree.links.new(delta.outputs["Vector"], spread.inputs[0])
        distance = tree.nodes.new("ShaderNodeVectorMath")
        distance.operation = "LENGTH"
        tree.links.new(spread.outputs["Vector"], distance.inputs[0])
        falloff = kit.calc(tree, "SUBTRACT", 1, distance.outputs["Value"])
        mask = kit.calc(tree, "MAXIMUM", mask, falloff)
    mask = kit.calc(tree, "MULTIPLY", mask, kit.calc(tree, "MULTIPLY", noise.outputs["Fac"], strength))
    original = shader.inputs["Base Color"].links[0].from_socket
    tree.links.new(kit.blend(tree, mask, original, color, "MULTIPLY"), shader.inputs["Base Color"])
    return material
