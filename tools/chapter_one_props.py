"""Pack the chapter 1 cutscene props (CC0, Poly Haven) and give Ira her mustard dupatta.

    python tools/chapter_one_props.py
Writes public/props/dream.glb, public/props/chai-table.glb and public/people/ira-formal-solid-colour.webp,
and updates their records in docs/assets.json.
"""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path('C:/dev/karm-assets')
HOUSE, POLY = ASSETS / 'house-sources/polyhaven', ASSETS / 'polyhaven'
# output -> (piece, source folder, materials left out, texture size, scale)
PACKS = {
    'dream': [
        ('frame', HOUSE / 'hanging_picture_frame_01', ('_artwork', '_glass'), 512, 1),
        ('mirror', HOUSE / 'ornate_mirror_01', (), 1024, 1),
        ('fan', POLY / 'ceiling_fan', (), 512, 1),
        ('chair', POLY / 'plastic_monobloc_chair_01', (), 512, 1),
    ],
    'chai-table': [
        ('table', HOUSE / 'wooden_table_02', (), 1024, 1),
        ('chair', POLY / 'plastic_monobloc_chair_01', (), 512, 1),
    ],
}
DTYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def pack(pieces):
    blob = bytearray()
    out = dict(asset={'version': '2.0'}, scene=0, scenes=[{'nodes': []}], nodes=[], meshes=[], materials=[],
               textures=[], images=[], accessors=[], bufferViews=[])

    def view(data):
        blob.extend(b'\0' * (-len(blob) % 4))
        out['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data)))
        blob.extend(data)
        return len(out['bufferViews']) - 1

    for piece, folder, skip, size, scale in pieces:
        file = folder / (folder.name + '.gltf')
        g = json.loads(file.read_text())
        raw = (folder / g['buffers'][0]['uri']).read_bytes()

        def read(i):
            a = g['accessors'][i]
            v = g['bufferViews'][a['bufferView']]
            start = v.get('byteOffset', 0) + a.get('byteOffset', 0)
            width = WIDTH[a['type']]
            return np.frombuffer(raw, DTYPES[a['componentType']], a['count'] * width, start).reshape(-1, width)

        def texture(info):
            if not info:
                return None
            image = Image.open(folder / g['images'][g['textures'][info['index']]['source']]['uri']).convert('RGB')
            data = io.BytesIO()
            image.resize((size, size), Image.LANCZOS).save(data, 'JPEG', quality=88)
            out['images'].append(dict(bufferView=view(data.getvalue()), mimeType='image/jpeg'))
            out['textures'].append(dict(source=len(out['images']) - 1))
            return dict(index=len(out['textures']) - 1)

        for node in g['nodes']:
            for p in g['meshes'][node['mesh']]['primitives']:
                m = g['materials'][p['material']]
                if m['name'].endswith(tuple(skip) or ('\0',)):
                    continue
                name = piece + ('-blades' if node['name'].endswith('_blades') else '')
                look = m.get('pbrMetallicRoughness', {})
                material = dict(name=name, pbrMetallicRoughness=dict(
                    metallicFactor=look.get('metallicFactor', 1), roughnessFactor=look.get('roughnessFactor', 1)))
                for key in ('baseColorTexture', 'metallicRoughnessTexture'):
                    if found := texture(look.get(key)):
                        material['pbrMetallicRoughness'][key] = found
                if found := texture(m.get('normalTexture')):
                    material['normalTexture'] = found
                out['materials'].append(material)
                accessors = {}
                for key, factor in (('POSITION', scale), ('NORMAL', 1), ('TEXCOORD_0', 1)):
                    data = (read(p['attributes'][key]) * factor).astype(np.float32)
                    out['accessors'].append(dict(bufferView=view(data.tobytes()), componentType=5126, count=len(data),
                                                 type='VEC2' if key == 'TEXCOORD_0' else 'VEC3',
                                                 min=data.min(0).tolist(), max=data.max(0).tolist()))
                    accessors[key] = len(out['accessors']) - 1
                index = read(p['indices']).astype(np.uint32)
                out['accessors'].append(dict(bufferView=view(index.tobytes()), componentType=5125, count=len(index), type='SCALAR'))
                out['meshes'].append(dict(primitives=[dict(attributes=accessors, indices=len(out['accessors']) - 1,
                                                           material=len(out['materials']) - 1)]))
                out['nodes'].append(dict(name=name, mesh=len(out['meshes']) - 1))
                out['scenes'][0]['nodes'].append(len(out['nodes']) - 1)
    out['buffers'] = [dict(byteLength=len(blob))]
    head = json.dumps(out, separators=(',', ':')).encode()
    head += b' ' * (-len(head) % 4)
    blob.extend(b'\0' * (-len(blob) % 4))
    total = 28 + len(head) + len(blob)
    word = lambda n: int(n).to_bytes(4, 'little')
    return b'glTF' + word(2) + word(total) + word(len(head)) + b'JSON' + head + word(len(blob)) + b'BIN\0' + bytes(blob)


def mustard(path):
    """The dupatta fills the lower left quarter of the outfit map."""
    image = Image.open(path).convert('RGB')
    if image.size != (2048, 2048):
        raise SystemExit('Unexpected outfit map')
    box = (0, 1024, 1024, 2048)
    cloth = np.asarray(image.crop(box)).astype(np.float32) / 255
    if cloth[..., 1].mean() > cloth[..., 0].mean() * .6:
        return None  # already mustard
    shade = cloth.max(2)
    shade = np.clip(.62 + (shade - shade.mean()) * 1.1, .2, 1)[..., None]
    gold = np.clip((cloth[..., 1] - .28) * 2.2, 0, 1)[..., None]  # the printed borders stay a little redder
    colour = shade * (np.array([1, .66, .13]) * (1 - gold) + np.array([.86, .42, .12]) * gold)
    image.paste(Image.fromarray((colour * 255).astype(np.uint8)), box)
    image.save(path, 'WEBP', quality=92, method=6)
    return path


def main():
    file = ROOT / 'docs/assets.json'
    manifest = json.loads(file.read_text(encoding='utf-8'))
    records = {a['path']: a for a in manifest['assets']}
    for name, pieces in PACKS.items():
        path = ROOT / 'public/props' / (name + '.glb')
        path.write_bytes(pack(pieces))
        sources = [json.loads((folder / 'source.json').read_text()) for _, folder, *_ in pieces]
        key = path.relative_to(ROOT).as_posix()
        record = dict(
            name=name, channel='cutscene prop', authors={s['author']: s['name'] for s in sources},
            source=sources[0]['url'], url=sources[0]['url'], license='CC0-1.0', attribution=False, redistribution=True,
            originalBytes=sum(f.stat().st_size for _, folder, *_ in pieces for f in folder.rglob('*') if f.is_file()),
            modifications='Packed together by tools/chapter_one_props.py with smaller textures; frame artwork and glass left out',
            underlyingSources=[dict(name=s['name'], author=s['author'], license='CC0-1.0', url=s['url']) for s in sources], path=key)
        if key in records:
            records[key].update(record)
        else:
            manifest['assets'].append(record)
            records[key] = record
    outfit = 'public/people/ira-formal-solid-colour.webp'
    if mustard(ROOT / outfit):
        for used in records[outfit]['underlyingSources']:
            if used.get('outfit') == 'formal':
                used['modifications'].append('Dupatta recoloured mustard to match the final script (tools/chapter_one_props.py)')
    for key in [outfit] + [f'public/props/{name}.glb' for name in PACKS]:
        data = (ROOT / key).read_bytes()
        records[key].update(shippedBytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        print(key, len(data))
    file.write_text(json.dumps(manifest, indent=INDENT, ensure_ascii=False) + '\n', encoding='utf-8')


INDENT = 2
if __name__ == '__main__':
    main()
