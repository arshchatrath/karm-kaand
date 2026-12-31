"""Assemble Amber as Ira, with shared skinning and separately loaded wardrobes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image

from people_amber_clothes import outfit_maps, tile_uv, wardrobe
from people_dido import AXES, FACE_SHAPES, bind_index, join, matrix, pack_mesh, pose_world, skeleton, values
from player_moves import Source, UAL, retarget


ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / 'qa/ira-amber'
LIBRARY = Path('C:/dev/karm-assets/people')
AMBER = LIBRARY / 'amber'
TILES = {
    'face': (4096, {'Std_Skin_Head': (0, 0, 2048), 'Std_Skin_Body': (2048, 0, 1024),
                    'Std_Skin_Arm': (3072, 0, 1024), 'Std_Nails': (2048, 1024, 512),
                    'Std_Upper_Teeth': (2560, 1024, 512), 'Std_Lower_Teeth': (3072, 1024, 512),
                    'Std_Tongue': (3584, 1024, 512)}),
    'eyes': (1024, {'Std_Eye_L': (0, 0, 512), 'Std_Eye_R': (512, 0, 512)}),
    'strands': (4096, {'hair': (0, 0, 1536), 'bun': (1536, 0, 1536),
                       'loose': (0, 1536, 1536), 'bangs': (1536, 1536, 1536),
                       'brow': (3072, 1024, 1024),
                       'Std_Eyelash': (3072, 2048, 1024)}),
}
GROOM = {'hair': ('Hair_Base', ''), 'bun': ('Bun', '_0001'),
         'loose': ('Real_Hair', '_0002'), 'bangs': ('Bang', '_0003')}
LIMITS = {'Std_Skin_Head': 19000, 'Std_Skin_Body': 1300, 'Std_Skin_Arm': 5200, 'Std_Nails': 600,
          'Std_Eyelash': 1400, 'Std_Eye_L': 1300, 'Std_Eye_R': 1300,
          'Std_Upper_Teeth': 900, 'Std_Lower_Teeth': 800, 'Std_Tongue': 500,
          'hair': 7000, 'bun': 6500, 'loose': 6300, 'bangs': 7900, 'brow': 2300}
MOVES = {
    'idle': ([('Idle_Loop', 0, 1)], 1, 1, True),
    'stroll': ([('Walk_Loop', 0, 1)], 1, 1, True),
    'talk': ([('Idle_Talking_Loop', 0, 1)], 1, 1, True),
    'sit': ([('Sitting_Idle_Loop', 0, 1)], 1, 1, True),
}


def mesh(points, triangles, uv, normals, joints, weights, shapes):
    vertex_ids = triangles[:, 0]
    tuples = np.column_stack((triangles[:, 0], np.round(uv, 6), np.round(normals, 5)))
    _, unique, indices = np.unique(tuples, axis=0, return_index=True, return_inverse=True)
    vertices = vertex_ids[unique]
    return dict(positions=points[vertices], normals=normals[unique], uvs=uv[unique],
                matricesIndices=joints[vertices], matricesWeights=weights[vertices],
                indices=indices.reshape(-1, 3), morphs={k: v[vertices] for k, v in shapes.items()})


def reduce_triangles(item, limit):
    indices, p = item['indices'], item['positions']
    def remove_collapsed(faces):
        tris = p[faces]
        return faces[np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) > 1e-10]

    indices = remove_collapsed(indices)
    if len(indices) <= limit:
        return indices
    box = np.maximum(item['uvs'].max(0) - item['uvs'].min(0), .001)
    attrs = np.column_stack((item['normals'], item['uvs'] / box)).astype('<f4')
    with tempfile.TemporaryDirectory(prefix='ira-reduce-') as folder:
        source, result = Path(folder) / 'source', Path(folder) / 'result'
        with source.open('wb') as out:
            np.array([len(p), indices.size], dtype='<u4').tofile(out)
            p.astype('<f4').tofile(out)
            attrs.tofile(out)
            indices.astype('<u4').tofile(out)
        subprocess.run(['node', str(ROOT / 'tools/people_amber_reduce.mjs'), str(source), str(result), str(limit)],
                       check=True, cwd=ROOT)
        return remove_collapsed(np.fromfile(result, dtype='<u4').reshape(-1, 3))


def compact(item, indices):
    keep, remap = np.unique(indices, return_inverse=True)
    morphs = {key: value[keep] for key, value in item.get('morphs', {}).items()}
    fields = {key: array[keep] for key, array in item.items() if key not in ('indices', 'morphs')}
    return {**fields, 'morphs': morphs, 'indices': remap.reshape(-1, 3)}


def pack_quality(binary, name, item, base_share):
    part = pack_mesh(binary, name, item)
    if 'jaw-open' in part['morphs']:
        part['morphs']['open'] = part['morphs']['jaw-open']
    lower = reduce_triangles(item, int(len(item['indices']) * base_share)).astype('<u4')
    binary.extend(bytes(-len(binary) % 4))
    part['baseIndices'] = [len(binary), lower.size]
    binary.extend(lower.tobytes())
    return part


def material_key(material, part):
    material = material.split('.')[0]
    if material.startswith('Female_Brow'):
        return 'strands', 'brow-base' if '_Base_' in material else 'brow'
    if material.startswith(('Hair_', 'Scalp_')):
        if 'scalp' in part.lower() or 'scalp' in material.lower():
            return None, None  # The smooth duplicate beneath the cards forms a visible band in the game.
        return 'strands', next((key for key, (name, _) in GROOM.items() if part.startswith(name)), 'hair')
    for group, (_, tiles) in TILES.items():
        if material in tiles:
            return group, material
    return None, None


def rig_data(raw):
    base = raw['bones']
    rest = {b['name']: np.asarray(b['rest']) for b in base}
    source = [rest['CC_Base_' + name][:3, 3] @ AXES[:3, :3] for name in ('L_Foot', 'R_Foot', 'Head')]
    ankle = (source[0] + source[1]) / 2
    scale = 1.455 / (source[2][1] - ankle[1])
    offset = np.array([0., .071, 0.]) - ankle * scale
    head = 'CC_Base_Head'
    augmented = []
    for entry in base:
        look_child = entry['parent'] == head or entry['name'] in ('CC_Base_L_Eye', 'CC_Base_R_Eye')
        augmented.append({**entry, 'parent': 'look' if look_child else entry['parent']})
        if entry['name'] == head:
            augmented.append(dict(name='look', parent=head, rest=entry['rest']))
    bones, bind = skeleton(augmented, offset, scale)
    ids = bind_index(bones)
    exported = {entry['name']: i for i, entry in enumerate(augmented)}
    reindex = np.array([exported['look' if b['name'] == head else b['name']] for b in base], dtype=np.uint8)
    return bones, bind, ids, reindex, scale, offset


def clips(bones):
    for bone in bones:
        bone['animation'] = dict(name=bone['name'], property='_matrix', framePerSecond=30,
                                 dataType=3, loopBehavior=1, keys=[dict(frame=0, values=bone['matrix'])])
    motions = list(retarget(bones, Source(UAL), MOVES))
    for bone in bones:
        bone['animation']['keys'].clear()
    ranges = []
    start = 0
    walk_speed = 0
    for clip, speed, frames in motions:
        if clip == 'stroll':
            clip, walk_speed = 'walk', speed
        end = start + len(frames) - 1
        span = {'name': clip, 'from': start, 'to': end}
        ranges.append(span)
        if clip == 'talk':
            ranges.append({**span, 'name': 'habit'})
        for bone in bones:
            keys = [values(frame[bone['name']]) for frame in frames]
            bone['animation']['keys'].extend(dict(frame=start + i, values=key) for i, key in enumerate(keys)
                                             if i == 0 or i == len(keys) - 1 or key != keys[i - 1] or key != keys[i + 1])
        start = end + 2
        print(f'{clip}: {len(frames)} frames, {speed:.4f} m/s', flush=True)
    for bone in bones:
        bone['animation']['to'] = ranges[-1]['to']
    return dict(name='ira', id=0, bones=bones, ranges=ranges, metadata={'walkSpeed': round(walk_speed, 4)})


def extract_meshes(work, raw, reindex, scale, offset, make_geometry=True):
    parts = {}
    brow_samples = []
    head_samples = []
    skin = None
    for i, entry in enumerate(raw['parts']):
        if not make_geometry and not any(m.startswith(('Std_Skin_Head', 'Female_Brow')) for m in entry['materials']):
            continue
        with np.load(work / f'part-{i}.npz') as data:
            p = data['points'] @ AXES[:3, :3] * scale + offset
            tris = data['tris']
            loops, uv = data['loops'], data['uv']
            if make_geometry:
                n = data['normals'] @ AXES[:3, :3]
                joints, weights = reindex[data['joints']], data['weights']
                shape_deltas = {k[6:]: data[k] @ AXES[:3, :3] * scale for k in data if k.startswith('shape:')}
        if make_geometry and any(m.startswith('Std_Skin_Head') for m in entry['materials']):
            skin = dict(positions=p, matricesIndices=joints, matricesWeights=weights)
        for slot, mat in enumerate(entry['materials']):
            group, tile = material_key(mat, entry['name'])
            if not group:
                continue
            corners = tris[tris[:, 0] == slot, 1:]
            if not len(corners):
                continue
            vi = loops[corners]
            centers = p[vi].mean(axis=1)
            if tile == 'Std_Skin_Body':
                corners = corners[(centers[:, 1] > 1.377) & (np.abs(centers[:, 0]) < .106)]
            if tile == 'Std_Skin_Arm':
                corners = corners[np.abs(centers[:, 0]) > .432]
            if not len(corners):
                continue
            if tile == 'Std_Skin_Head':
                head_samples.append((p[loops[corners]], uv[corners]))
            if tile in ('brow-base', 'brow'):
                brow_samples.append((tile, p[loops[corners]], uv[corners]))
                if tile == 'brow-base':
                    continue  # The dense root is baked into the head. The outer cards keep their edge detail.
            if not make_geometry:
                continue
            atlas_size, tiles = TILES[group]
            x, y, size = tiles[tile]
            flat = corners.ravel()
            mapped = tile_uv(uv[flat].clip(0, 1), (x, y), size, atlas_size)
            shapes = {}
            if tile in ('Std_Skin_Head', 'Std_Eyelash', 'Std_Upper_Teeth', 'Std_Lower_Teeth', 'Std_Tongue', 'brow'):
                for target, keys in FACE_SHAPES.items():
                    use = [shape_deltas[k] for k in keys if k in shape_deltas]
                    if use:
                        gain = .23 if target == 'lids-down' else .48 if target == 'half-smile' else 1
                        shapes[target] = sum(use) * gain
            item = mesh(p, loops[flat, None], mapped, n[flat], joints, weights, shapes)
            reduced = compact(item, reduce_triangles(item, LIMITS[tile]))
            parts.setdefault(group, []).append(reduced)
            print(f'{entry["name"]}/{mat}: {len(corners):,} to {len(reduced["indices"]):,} triangles', flush=True)
    merged = {}
    for group, items in parts.items():
        merged[group] = join(items)
        names = set().union(*(item['morphs'] for item in items))
        merged[group]['morphs'] = {k: np.concatenate([m['morphs'].get(k, np.zeros_like(m['positions']))
                                                   for m in items]) for k in sorted(names)}
    if make_geometry and (skin is None or set(merged) != set(TILES)):
        raise ValueError(f'Incomplete Amber source meshes: {list(merged)}')
    return merged, skin, head_samples, brow_samples


class TextureSources:
    def __init__(self, work):
        self.files = {}
        for folder in (AMBER / 'textures', AMBER / 'embedded', work / 'maps', work.parent / 'maps'):
            for file in folder.rglob('*'):
                if file.is_file():
                    self.files.setdefault(file.stem.lower(), file)

    def load(self, name, size, mode, default, folder=None):
        file = next(folder.rglob(name + '.*'), None) if folder else None
        file = file or self.files.get(name.lower())
        if file:
            with Image.open(file) as image:
                return image.convert(mode).resize((size, size), Image.Resampling.LANCZOS)
        if default is None:
            raise FileNotFoundError(name)
        return Image.new(mode, (size, size), default)


def brow_alpha(source, kind, size):
    material = 'Female_Brow_Base_Transparency' if kind == 'brow-base' else 'Female_Brow_Transparency'
    factor = .45 if kind == 'brow-base' else .8
    alpha = np.asarray(source.load(material + '_Opacity', size, 'L', None), dtype=float)
    return np.uint8(alpha * factor)


def interpolate(tri, shape):
    """Yield the covered pixels and barycentric coordinates of a pixel-space triangle."""
    a, b, c = tri
    lo = np.maximum(np.floor(tri.min(axis=0)).astype(int), 0)
    hi = np.minimum(np.ceil(tri.max(axis=0)).astype(int) + 1, np.array(shape)[::-1])
    if np.any(lo >= hi):
        return
    d, e = b - a, c - a
    det = d[0] * e[1] - d[1] * e[0]
    if abs(det) < 1e-8:
        return
    yy, xx = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]
    dx, dy = xx + .5 - a[0], yy + .5 - a[1]
    v, w = (dx * e[1] - dy * e[0]) / det, (d[0] * dy - d[1] * dx) / det
    keep = (v >= 0) & (w >= 0) & (v + w <= 1)
    if keep.any():
        return yy[keep], xx[keep], np.column_stack((1 - v[keep] - w[keep], v[keep], w[keep]))


def bake_brows(colour, head, brows, source):
    if not brows:
        raise ValueError('Missing source eyebrow cards')
    all_points = np.concatenate([p.reshape(-1, 3) for _, p, _ in brows])
    low, high = all_points[:, :2].min(0) - .001, all_points[:, :2].max(0) + .001
    scale = np.array([1024, 512]) / (high - low)
    alpha = np.zeros((512, 1024), dtype=float)
    for key, points, coordinates in brows:
        texture = brow_alpha(source, key, 1024) / 255
        for tri, uv in zip(points, coordinates):
            patch = interpolate((tri[:, :2] - low) * scale, alpha.shape)
            if patch:
                yy, xx, interp = patch
                st = np.clip((interp @ uv * [1023, -1023] + [0, 1023]).astype(int), 0, 1023)
                value = texture[st[:, 1], st[:, 0]]
                alpha[yy, xx] = np.maximum(alpha[yy, xx], value * (.58 if key == 'brow' else 1))
    mapped = np.zeros((colour.height, colour.width), dtype=np.uint8)
    for points, coordinates in head:
        inside = (points[:, :, :2].max(axis=1) >= low).all(axis=1) & (points[:, :, :2].min(axis=1) <= high).all(axis=1)
        front = points[:, :, 2].mean(axis=1) < np.quantile(all_points[:, 2], .96) + .019
        for tri, uv in zip(points[inside & front], coordinates[inside & front]):
            patch = interpolate(uv * [colour.width, -colour.height] + [0, colour.height], mapped.shape)
            if patch:
                yy, xx, interp = patch
                px = ((interp @ tri[:, :2] - low) * scale).astype(int)
                keep = ((px >= 0) & (px < (1024, 512))).all(axis=1)
                mapped[yy[keep], xx[keep]] = np.uint8(alpha[px[keep, 1], px[keep, 0]] * 218)
    colour.paste((51, 31, 24), mask=Image.fromarray(mapped))
    print('Baked brow pixels:', np.count_nonzero(mapped), flush=True)


def skin_grade(color):
    rgb = np.asarray(color).astype(float) / 255
    luma = rgb @ [.2126, .7152, .0722]
    # Warm tan midtones, retain the original blush, lip colour and pore contrast.
    curve = np.interp(luma, [0, .17, .38, .58, .78, 1], [0, .13, .28, .445, .644, .92])
    residual = rgb - luma[..., None]
    graded = curve[..., None] + residual * [.70, .84, .78] + [.014, .016, .024]
    return Image.fromarray(np.uint8(graded.clip(0, 1) * 255))


def eye_grade(colour):
    rgb = np.asarray(colour, dtype=np.float32) / 255
    luma = rgb @ [.2126, .7152, .0722]
    white = np.clip((luma - .30) / .31, 0, 1)[..., None]
    residual = rgb - luma[..., None]
    # Keep radial iris detail and reduce the source sclera's strong pink cast.
    graded = luma[..., None] + residual * (.74 - .42 * white) + white * [.002, .014, .027]
    return Image.fromarray(np.uint8(graded.clip(0, 1) * 255))


def material_maps(source, out, head, brows):
    for group, (size, tiles) in TILES.items():
        colour_atlas = Image.new('RGBA' if group == 'strands' else 'RGB', (size, size))
        normal_atlas = Image.new('RGB', (size, size), (128, 128, 255))
        surface_atlas = Image.new('RGB', (size, size), (255, 210, 0))
        for key, (x, y, extent) in tiles.items():
            skin = key.startswith('Std_Skin') or key == 'Std_Nails'
            eye = key in ('Std_Eye_L', 'Std_Eye_R')
            mat, folder = key, None
            work_size = extent - 10
            if key in GROOM:
                part, suffix = GROOM[key]
                mat = 'Hair_Transparency'
                folder = AMBER / 'textures/Amber' / part
                value = np.asarray(source.load(mat + '_Diffuse' + suffix, work_size, 'L', None)).astype(float) / 255
                # Brown stays legible under direct light. Retain variation from the original RGB strands.
                tone = value ** 1.14
                colour = Image.fromarray(np.uint8(np.stack((47 + 81*tone, 32 + 58*tone, 23 + 43*tone), axis=-1)))
                alpha = source.load(mat + '_Opacity' + suffix, work_size, 'L', None)
                colour.putalpha(alpha)
            elif key == 'brow':
                colour = Image.new('RGB', (work_size, work_size), (47, 29, 22))
                colour.putalpha(Image.fromarray(brow_alpha(source, key, work_size)))
            else:
                colour = source.load(mat + '_Diffuse', work_size, 'RGB', None)
                if skin:
                    colour = skin_grade(colour)
                if eye:
                    colour = eye_grade(colour)
                if key == 'Std_Skin_Head':
                    bake_brows(colour, head, brows, source)
                if key == 'Std_Eyelash':
                    colour.putalpha(source.load(mat + '_Opacity', work_size, 'L', None))
            normal = source.load(mat + '_Normal', work_size, 'RGB', (128, 128, 255), folder)
            rough = source.load(mat + '_roughness', work_size, 'L', 61 if eye else 174, folder)
            if key == 'Std_Skin_Head':
                rough = rough.point(lambda value: min(255, int(value * .76 + 53)))
            ao = source.load(mat + '_ao', work_size, 'L', 255, folder)
            surface = Image.merge('RGB', (ao, rough, Image.new('L', rough.size, 255 if skin else 0)))
            for atlas, image in zip((colour_atlas, normal_atlas, surface_atlas), (colour, normal, surface)):
                pixels = np.asarray(image.convert(atlas.mode))
                padded = np.pad(pixels, ((5, 5), (5, 5), (0, 0)), mode='edge')
                atlas.paste(Image.fromarray(padded), (x, y))
        for suffix, img, quality in zip(('colour', 'normal', 'surface'), (colour_atlas, normal_atlas, surface_atlas), (93, 88, 84)):
            img.save(out / f'ira-{group}-{suffix}.webp', quality=quality, method=5, exact=True)


def credits(out):
    target = QA / 'assets-fragment.json'
    data = json.loads(target.read_text(encoding='utf-8'))
    amber = data['assets'][0]
    amber['modifications'] = ['CC rig exported with four-weight skinning and retargeted UAL clips',
                              'Modest wardrobe replaces source garments and occluded body geometry',
                              'Skin and sclera graded from the source maps, with original pore and iris detail retained',
                              'Brow roots baked and original fringe, bun and loose dark-brown hair cards retained',
                              'Packed game mesh and WebP material maps']
    data['assets'] = [amber]
    folder = LIBRARY / 'ira-suit'
    for variant, author, title, uid, filename, edits in (
            ('formal', 'UmarSajjad1208', '3D Kurta', '3d-kurta-1746898247374f39a193dce82d9a00fb', '3d-kurta.zip',
             ['Olive and maroon colour, normal and roughness transferred to the fitted CLO cut and pleated dupatta',
              'Dupatta fitted over the shoulder and chest, with hem weights and a lap correction for the seated pose']),
            ('casual', 'virtualpandora', 'Kurta and palazzo', 'kurta-and-palazzo-8f0e0e368fa9401ba93e5ae2f7703335', 'kurta_and_palazzo.glb',
             ['CLO garment and palazzo fitted to Amber in metres and skinned', 'Mint colour, teal pants, block print and cotton weave',
              'Source collar label removed', 'Kurta hem weights and lap clearance refined for the seated pose',
              'Also used as the adaptable formal cut'])):
        file = folder / filename
        with file.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        data['assets'].append(dict(name=title, author=author, outfit=variant, archive=file.as_posix(),
                                   source=f'https://sketchfab.com/3d-models/{uid}', license='CC-BY-4.0',
                                   sha256=digest, modifications=edits))
    motion = json.loads((LIBRARY / 'ual/source.json').read_text())
    motion['modifications'] = ['Retargeted idle, forward walk, stand talking and sitting idle to Amber’s CC skeleton']
    data['assets'].append(motion)
    shoe = LIBRARY / 'shoes02/clothes/elvs_flatshoe_plain1/elvs_basic_flatshoe2a.obj'
    data['assets'].append(dict(name='Flatshoe plain 1', author='Elvaerwyn', license='CC-BY-4.0',
                               source='https://static.makehumancommunity.org/assets/assetpacks/shoes02.html',
                               sha256=hashlib.sha256(shoe.read_bytes()).hexdigest(), archive=shoe.as_posix(),
                               modifications=['Reused from backed-up Ira and fitted to Amber’s ankles']))
    data['outputs'] = {file.name: {'bytes': file.stat().st_size, 'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}
                       for file in sorted(out.iterdir()) if file.is_file() and file.name.startswith('ira')}
    target.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=QA / 'work')
    parser.add_argument('--out', type=Path, default=QA / 'final')
    parser.add_argument('--only', choices=('geometry', 'textures', 'credits'))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.only == 'credits':
        credits(args.out)
        return
    raw = json.loads((args.work / 'source.json').read_text())
    bones, bind, ids, reindex, scale, offset = rig_data(raw)
    parts, skin, head, brows = extract_meshes(args.work, raw, reindex, scale, offset, args.only != 'textures')
    if args.only != 'textures':
        motion = clips(bones)
        sit_frame = next(clip['from'] for clip in motion['ranges'] if clip['name'] == 'sit') + 14
        pose = pose_world(bones, [matrix(next(key['values'] for key in reversed(bone['animation']['keys'])
                                              if key['frame'] <= sit_frame)) for bone in bones])
        sitting = np.stack([pose[bone['name']] @ np.linalg.inv(bind[bone['name']]) for bone in bones])
        binary = bytearray()
        base = {'face': .59, 'strands': .47, 'eyes': .65}
        entries = [pack_quality(binary, name, item, base[name]) for name, item in parts.items()]
        suits = {}
        for formal, name in ((True, 'formal'), (False, 'casual')):
            solid = wardrobe(LIBRARY / 'ira-suit', QA / 'before', skin, bind, ids, formal, sitting)
            buffer = bytearray()
            solid = compact(solid, reduce_triangles(solid, 25500))
            suits[name] = pack_quality(buffer, 'solid', solid, .56)
            (args.out / f'ira-{name}.bin').write_bytes(buffer)
            print(f'{name}: {len(solid["indices"]):,} triangles', flush=True)
        for name, item in parts.items():
            print(f'{name}: {len(item["indices"]):,} triangles, {len(item["morphs"])} morphs', flush=True)
        doc = dict(meshes=entries, skeletons=[motion], wardrobe=suits)
        (args.out / 'ira.babylon').write_text(json.dumps(doc, separators=(',', ':')), encoding='utf-8')
        (args.out / 'ira.bin').write_bytes(binary)
    if args.only != 'geometry':
        material_maps(TextureSources(args.work), args.out, head, brows)
        for formal in (True, False):
            outfit_maps(LIBRARY / 'ira-suit', QA / 'before', args.out, formal)
    if args.only is None:
        credits(args.out)


if __name__ == '__main__':
    main()
