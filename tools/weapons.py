"""Convert the two cosmetic carry props. Run from the project root with Python.

The source library stays outside the project. Blender handles evaluated mesh geometry under
the shared GPU lock. Pillow packs the maps and writes only the derived game assets.
"""

import hashlib
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = Path('C:/dev/karm-assets')
RIFLE = LIBRARY / 'people/lee_enfield_mkiii.glb'
PISTOL = LIBRARY / 'weapons/blendswap-11816/M1911.blend'
TILES = dict(Wood=(0, 0, 512), Metal=(512, 0, 512), Strap=(0, 512, 256),
             Magazine=(256, 512, 256), Mechanic=(512, 512, 256),
             Steel=(0, 0, 512), Grip=(512, 0, 512))
PADDING = 8
SIZE = 1024
FILES = ('colour', 'surface', 'normal')


def glb(path):
    with path.open('rb') as stream:
        assert stream.read(4) == b'glTF'
        stream.read(8)
        size, tag = struct.unpack('<II', stream.read(8))
        assert tag == 0x4E4F534A
        manifest = json.loads(stream.read(size))
        size, tag = struct.unpack('<II', stream.read(8))
        assert tag == 0x004E4942
        return manifest, stream.read(size)


def texture_sets(rifle):
    from io import BytesIO
    from PIL import Image

    manifest, payload = glb(rifle)

    def image(texture):
        entry = manifest['images'][manifest['textures'][texture['index']]['source']]
        view = manifest['bufferViews'][entry['bufferView']]
        start = view.get('byteOffset', 0)
        return Image.open(BytesIO(payload[start:start + view['byteLength']])).convert('RGB')

    for material in manifest['materials']:
        name = material['name']
        if name not in TILES:
            continue
        pbr = material['pbrMetallicRoughness']
        yield name, (image(pbr['baseColorTexture']), image(pbr['metallicRoughnessTexture']),
                     image(material['normalTexture']))


def pistol_finish():
    import numpy as np
    from PIL import Image

    rng = np.random.default_rng(1911)
    y, x = np.mgrid[0:512, 0:512]
    for name, base, rough, metal in (('Steel', (68, 72, 76), 143, 175), ('Grip', (100, 65, 43), 202, 0)):
        noise = rng.normal(0, 1.8, x.shape)
        if name == 'Grip':
            grain = np.sin(x * .52 + np.sin(y * .019 + x * .009) * 4) * 5
            stipple = np.abs(np.sin((x + y) * .51) * np.sin((x - y) * .51))
            wear = grain + (stipple - .5) * 11
        else:
            brushing = np.sin(y * 1.12 + np.sin(x * .018)) * 1.8
            rub = np.maximum(0, np.sin(x * .055 + y * .007) * np.sin(y * .022)) ** 12 * 11
            wear = brushing + rub
        shade = wear + noise
        colour = np.asarray(base) + shade[..., None]
        surface = np.stack((np.full(x.shape, 248), rough - wear, np.full(x.shape, metal)), axis=-1)
        dy, dx = np.gradient(wear)
        normal = np.stack((128 - dx * 1.4, 128 - dy * 1.4, np.full(x.shape, 254)), axis=-1)
        yield name, tuple(Image.fromarray(np.clip(pixels, 0, 255).astype('uint8')) for pixels in (colour, surface, normal))


def atlas(output, name, sets):
    import numpy as np
    from PIL import Image

    maps = [Image.new('RGB', (SIZE, SIZE), c) for c in ((48, 48, 48), (255, 192, 0), (128, 128, 255))]
    for part, images in sets:
        x, y, size = TILES[part]
        for picture, image in zip(maps, images):
            resized = image.resize((size - 2 * PADDING,) * 2, Image.Resampling.LANCZOS)
            padded = np.pad(np.asarray(resized), ((PADDING, PADDING), (PADDING, PADDING), (0, 0)), mode='edge')
            picture.paste(Image.fromarray(padded), (x, SIZE - y - size))
    for kind, picture in zip(FILES, maps):
        picture.save(output / f'carried-{name}-{kind}.webp', quality=92, lossless=kind != 'colour')


def pack_uv(uv, tile):
    x, y, size = TILES[tile]
    width = size - 2 * PADDING - 1
    u, v = (min(1, max(0, value)) for value in uv)
    return (round((x + PADDING + .5 + width * u) / SIZE, 6),
            round((y + PADDING + .5 + width * v) / SIZE, 6))


def evaluated(objects, budget):
    import bpy

    graph = bpy.context.evaluated_depsgraph_get()
    def count(obj):
        mesh = obj.evaluated_get(graph).data
        mesh.calc_loop_triangles()
        return len(mesh.loop_triangles)

    counts = [(obj, count(obj)) for obj in objects]
    total = sum(value for _, value in counts)
    for obj, count in counts:
        if not count:
            continue
        ratio = max(budget / total, min(1, 64 / count))
        if ratio < 1:
            obj.modifiers.new('Game triangle budget', 'DECIMATE').ratio = ratio
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    result = []
    for obj, _ in counts:
        evaluated_obj = obj.evaluated_get(graph)
        mesh = bpy.data.meshes.new_from_object(evaluated_obj, preserve_all_data_layers=True, depsgraph=graph)
        mesh.transform(evaluated_obj.matrix_world)
        mesh.calc_loop_triangles()
        if len(mesh.loop_triangles):
            result.append(mesh)
    return result


def rifle_parts(source):
    import bmesh
    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    selected = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH' and obj.data.materials and
                obj.data.materials[0].name in ('Wood', 'Metal', 'Strap', 'Magazine', 'Mechanic')]
    meshes = evaluated(selected, 7850)
    metal = next(mesh for mesh in meshes if mesh.materials[0].name == 'Metal')
    topology = bmesh.new()
    try:
        topology.from_mesh(metal)
        bmesh.ops.remove_doubles(topology, verts=topology.verts[:], dist=.00002)
        bmesh.ops.recalc_face_normals(topology, faces=topology.faces[:])
        topology.to_mesh(metal)
    finally:
        topology.free()
    metal.update()
    metal.calc_loop_triangles()
    stock = max(v.co.y for mesh in meshes for v in mesh.vertices)
    muzzle = min(v.co.y for mesh in meshes for v in mesh.vertices)
    scale = 1.05 / (stock - muzzle)
    turn = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, 1)))
    pivot = Vector((0, stock, 0))

    def finish(mesh, triangle, index, _):
        return pack_uv(mesh.uv_layers.active.data[index].uv, mesh.materials[triangle.material_index].name)

    return meshes, turn, pivot, scale, finish


def pistol_parts(source):
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector

    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    selected = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH' and not obj.hide_render]
    print('pistol source meshes', [(obj.name, len(obj.data.polygons)) for obj in selected])
    meshes = evaluated(selected, 4750)
    coords = np.array([tuple(v.co) for mesh in meshes for v in mesh.vertices])
    ranges = np.ptp(coords, axis=0)
    width, height, length = np.argsort(ranges)
    lo, hi = coords.min(axis=0), coords.max(axis=0)
    midpoint = (lo + hi) * .5
    lower = coords[coords[:, height] < midpoint[height]]
    upper = coords[coords[:, height] >= midpoint[height]]
    top = 1 if np.ptp(upper[:, length]) >= np.ptp(lower[:, length]) else -1
    grip = lower if top > 0 else upper
    grip_front = (grip[:, length].min() + grip[:, length].max()) * .5
    forward = 1 if grip_front < midpoint[length] else -1
    direction = np.eye(3)[[width, height, length]] * np.array([[1], [top], [forward]])
    if np.linalg.det(direction) > 0:
        direction[0] *= -1
    midpoint[height] -= top * ranges[height] * .17
    midpoint[length] = grip_front - forward * ranges[length] * .06
    scale = .225 / ranges[length]
    oriented = (coords - midpoint) @ direction.T * scale
    bottom = oriented.min(axis=0)
    spans = np.ptp(oriented, axis=0)
    print('pistol axes', tuple(int(axis) for axis in (width, height, length)), top, forward)

    def finish(mesh, triangle, index, point):
        face = mesh.polygons[triangle.polygon_index]
        centre = direction @ (np.array(face.center) - midpoint) * scale
        wood = abs(centre[0]) > .009 and centre[1] < .026 and -.047 < centre[2] < .024
        face_axis = int(np.argmax(np.abs(direction @ np.array(face.normal))))
        u, v = ((2, 1), (2, 0), (0, 1))[face_axis]
        uv = ((point[u] - bottom[u]) / spans[u], (point[v] - bottom[v]) / spans[v])
        return pack_uv(uv, 'Grip' if wood else 'Steel')

    return meshes, Matrix(direction.tolist()), Vector(midpoint), scale, finish


def geometry(name, source, output):
    from mathutils import Vector

    meshes, turn, pivot, scale, finish = {'rifle': rifle_parts, 'pistol': pistol_parts}[name](source)
    unique, positions, normals, uvs, indices = {}, [], [], [], []
    for mesh in meshes:
        for triangle in mesh.loop_triangles:
            for index in triangle.loops:
                vertex = mesh.vertices[mesh.loops[index].vertex_index]
                point = turn @ (vertex.co - pivot) * scale
                normal = turn @ mesh.corner_normals[index].vector
                position = tuple(round(value, 6) for value in point)
                direction = tuple(round(value, 5) for value in normal)
                uv = finish(mesh, triangle, index, point)
                key = position, direction, uv
                if key not in unique:
                    unique[key] = len(positions) // 3
                    positions.extend(position)
                    normals.extend(direction)
                    uvs.extend(uv)
                indices.append(unique[key])
    assert positions and len(indices) % 3 == 0
    dims = tuple(round(max(positions[i::3]) - min(positions[i::3]), 4) for i in range(3))
    assert min(dims) > 0 and max(dims) < 2
    mesh = dict(name=f'carried-{name}', id=f'carried-{name}', position=list(Vector()), rotation=[0, 0, 0],
                scaling=[1, 1, 1], isVisible=True, isEnabled=True, positions=positions, normals=normals,
                uvs=uvs, indices=indices)
    output.write_text(json.dumps({'meshes': [mesh]}, separators=(',', ':')), encoding='utf-8')
    print(name, len(indices) // 3, 'triangles', len(positions) // 3, 'vertices', dims, output.stat().st_size, 'bytes')


def main():
    from place import blender

    output = ROOT / 'public/props'
    with TemporaryDirectory(prefix='karm-carried-') as directory:
        stage = Path(directory)
        atlas(stage, 'rifle', texture_sets(RIFLE))
        atlas(stage, 'pistol', pistol_finish())
        blender(Path(__file__).resolve(), stage)
        output.mkdir(exist_ok=True)
        for file in sorted(stage.iterdir()):
            data = file.read_bytes()
            (output / file.name).write_bytes(data)
            print(file.name, hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    if '--' in sys.argv:
        stage = Path(sys.argv[sys.argv.index('--') + 1])
        geometry('rifle', RIFLE, stage / 'carried-rifle.babylon')
        geometry('pistol', PISTOL, stage / 'carried-pistol.babylon')
    else:
        main()
