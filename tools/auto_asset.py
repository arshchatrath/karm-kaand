"""Prepare the local CC BY auto-rickshaw for Babylon without Blender."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('C:/dev/karm-assets/auto-simple/auto-simple.glb')
SOURCE_SHA256 = 'c2b82ad90f026964eb1e0629031ffe10f607276e2b193300751911c74156c99e'
LENGTH = 2.6


def convert(source, output, credits):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError('The source differs from the verified CC BY 4.0 download')
    json_size = struct.unpack_from('<I', raw, 12)[0]
    gltf = json.loads(raw[20:20 + json_size])
    binary = memoryview(raw)[28 + json_size:]

    def buffer_view(index):
        view = gltf['bufferViews'][index]
        start = view.get('byteOffset', 0)
        return binary[start:start + view['byteLength']]

    def read(index, dtype, width):
        entry = gltf['accessors'][index]
        return np.frombuffer(buffer_view(entry['bufferView']), dtype,
                             count=entry['count'] * width,
                             offset=entry.get('byteOffset', 0)).reshape(-1, width)

    [primitive] = gltf['meshes'][0]['primitives']
    attr = primitive['attributes']
    # The photographed mesh is Z-up with its single front wheel at +Y.
    # Flatten the source hierarchy, centre the footprint, and keep the nose at +Z.
    positions = read(attr['POSITION'], '<f4', 3)[:, [0, 2, 1]]
    low, high = positions.min(axis=0), positions.max(axis=0)
    centre = (low + high) / 2
    centre[1] = low[1]
    positions = (positions - centre) * (LENGTH / (high[2] - low[2]))
    normals = read(attr['NORMAL'], '<f4', 3)[:, [0, 2, 1]]
    uvs = read(attr['TEXCOORD_0'], '<f4', 2).copy()
    uvs[:, 1] = 1 - uvs[:, 1]
    # The axis swap mirrors the glTF mesh into Babylon's left-handed space.
    triangles = read(primitive['indices'], '<u4', 1).reshape(-1, 3)

    def packed(values, decimals):
        return [round(float(value), decimals) for value in values.ravel()]

    mesh = dict(name='Station Road auto', id='station-road-auto', position=[0, 0, 0],
                rotation=[0, 0, 0], scaling=[1, 1, 1], isVisible=True, isEnabled=True,
                positions=packed(positions, 5), normals=packed(normals, 5),
                uvs=packed(uvs, 6), indices=triangles.ravel().tolist())
    output.mkdir(parents=True, exist_ok=True)
    model = output / 'station-auto.babylon'
    model.write_text(json.dumps({'meshes': [mesh]}, separators=(',', ':')), encoding='utf-8')

    colour = gltf['images'][0]
    with Image.open(BytesIO(buffer_view(colour['bufferView']))) as image:
        pixels = np.array(image.convert('RGBA'))
    # The source's translucent glass has no driver behind it. Shade that glass
    # and ship it opaque so there is no transparent sorting over the whole body.
    glass = pixels[..., 3] < 250
    pixels[glass, :3] = (pixels[glass, :3] * .62).astype(np.uint8)
    atlas = output / 'station-auto.webp'
    Image.fromarray(pixels[..., :3]).save(atlas, 'WEBP', quality=88, method=6)

    asset = gltf['asset']['extras']
    entries = []
    edits = {
        model: 'Flattened to Babylon mesh data, aligned and scaled to 2.6 m, with rounded geometry and UV data.',
        atlas: 'Preserved the unbranded source diffuse atlas, darkened its windshield, removed alpha, and encoded as WebP.',
    }
    for file, modifications in edits.items():
        data = file.read_bytes()
        entries.append(dict(name=asset['title'], path=f'public/traffic/{file.name}',
                            channel='traffic model' if file == model else 'traffic colour', place='road',
                            source='https://sketchfab.com/3d-models/5775d012693741008acff9dad410e92d',
                            url=asset['source'], author='bhagathartworks',
                            authors=['bhagathartworks'], license='CC-BY-4.0',
                            licenseUrl='https://creativecommons.org/licenses/by/4.0/',
                            attribution=True, redistribution=True, modifications=modifications,
                            originalBytes=len(raw), shippedBytes=len(data), sha256=sha256(data).hexdigest(),
                            sourceSha256=SOURCE_SHA256))
    credits.parent.mkdir(parents=True, exist_ok=True)
    credits.write_text(json.dumps({'assets': entries}, indent=2) + '\n', encoding='utf-8')
    print(f'{len(triangles):,} triangles, {sum(a["shippedBytes"] for a in entries):,} bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, default=ROOT / 'public/traffic')
    parser.add_argument('--credits', type=Path, default=ROOT / 'qa/traffic/credits.json')
    args = parser.parse_args()
    convert(args.source, args.output, args.credits)
