"""Fit the downloaded CLO suit and build the alternate formal wardrobe for Amber."""
import io
import json
import struct
import zipfile

import numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from people_dido import join, matrix, normalise_rows, pose_world, smooth, subset
from player_moves import between


def glb(stream):
    magic, version, length, size, kind = struct.unpack('<5I', stream.read(20))
    if (magic, version, kind) != (0x46546c67, 2, 0x4e4f534a):
        raise ValueError('Expected binary glTF 2.0')
    doc = json.loads(stream.read(size))
    size, kind = struct.unpack('<2I', stream.read(8))
    if kind != 0x004e4942:
        raise ValueError('Missing glTF binary chunk')
    return doc, stream.read(size)


def accessor(doc, binary, index):
    data = doc['accessors'][index]
    view = doc['bufferViews'][data['bufferView']]
    columns = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[data['type']]
    dtype = np.dtype({5123: '<u2', 5125: '<u4', 5126: '<f4'}[data['componentType']])
    offset = view.get('byteOffset', 0) + data.get('byteOffset', 0)
    stride = view.get('byteStride', columns * dtype.itemsize)
    return np.ndarray((data['count'], columns), dtype, buffer=binary, offset=offset,
                      strides=(stride, dtype.itemsize)).copy()


def casual_pieces(folder):
    with (folder / 'kurta_and_palazzo.glb').open('rb') as stream:
        doc, binary = glb(stream)
    for node in doc['nodes']:
        if 'mesh' not in node:
            continue
        source = doc['meshes'][node['mesh']]['primitives'][0]
        attributes = source['attributes']
        p = accessor(doc, binary, attributes['POSITION'])[:, [0, 2, 1]] * .001
        n = accessor(doc, binary, attributes['NORMAL'])[:, [0, 2, 1]]
        uv = accessor(doc, binary, attributes['TEXCOORD_0'])
        uv[:, 1] = 1 - uv[:, 1]
        tri = accessor(doc, binary, source['indices']).reshape(-1, 3)
        yield p, n, uv, tri, source['material']


def tile_uv(uv, origin, extent, atlas=2048):
    x, y = origin
    return np.column_stack(((x + 5 + uv[:, 0] * (extent - 10)) / atlas,
                            (atlas - y - extent + 5 + uv[:, 1] * (extent - 10)) / atlas))


def weights_from_skin(points, skin, tree):
    indices = skin['matricesIndices']
    d, near = tree.query(points, k=8)
    influence = 1 / np.maximum(d, .004) ** 2
    rows = np.arange(len(points))[:, None]
    combined = np.zeros((len(points), int(indices.max()) + 1), dtype=np.float32)
    for i in range(8):
        np.add.at(combined, (rows, indices[near[:, i]]),
                  skin['matricesWeights'][near[:, i]] * influence[:, i, None])
    joints = np.argsort(combined, axis=1)[:, -4:][:, ::-1]
    weights = np.take_along_axis(combined, joints, 1)
    weights /= weights.sum(1, keepdims=True)
    return joints, weights


def trouser_weights(points, ids, bind, right):
    y = points[:, 1]
    joints = np.column_stack((np.full(len(points), ids['pelvis']), *(
        np.where(right, ids[bone + '_r'], ids[bone + '_l']) for bone in ('thigh', 'calf', 'foot')
    )))
    hip = bind['pelvis'][1, 3]
    knee = (bind['calf_l'][1, 3] + bind['calf_r'][1, 3]) * .5
    ankle = (bind['foot_l'][1, 3] + bind['foot_r'][1, 3]) * .5
    pelvis = smooth(hip - .11, hip + .08, y)
    center = 1 - smooth(.024, .083, np.abs(points[:, 0]))
    pelvis += (1 - pelvis) * center * smooth(hip - .25, hip - .105, y)
    lower = (1 - pelvis) * (1 - smooth(knee - .075, knee + .070, y))
    shoe = .36 * lower * (1 - smooth(ankle + .015, ankle + .096, y))
    return joints, np.column_stack((pelvis, 1 - pelvis - lower, lower - shoe, shoe))


def connected_faces(points, faces):
    welded, inverse = np.unique(np.round(points, 5), axis=0, return_inverse=True)
    i, j, k = inverse[faces].T
    links = coo_matrix((np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, k])), shape=(len(welded), len(welded)))
    count, groups = connected_components(links.tocsr(), directed=False)
    return welded, inverse, groups, count


def trouser_sides(points, faces):
    # The inner surface of each wide palazzo leg crosses the centerline.
    # The two cloth components below the crotch identify the correct leg there.
    lower_faces = faces[(points[faces, 1] < .78).all(axis=1)]
    welded, inverse, groups, _ = connected_faces(points, lower_faces)
    connected = np.unique(inverse[lower_faces])
    candidates, sizes = np.unique(groups[connected], return_counts=True)
    panels = candidates[np.argsort(sizes)[-2:]]
    left, right = sorted(panels, key=lambda panel: -welded[groups == panel, 0].mean())
    seeded = np.isin(groups, [left, right])
    nearby = points[:, 1] < .85
    _, nearest = cKDTree(welded[seeded]).query(points[nearby])
    side = points[:, 0] < 0
    side[nearby] = groups[seeded][nearest] == right
    side[groups[inverse] == left] = False
    side[groups[inverse] == right] = True
    return side


def sleeve_vertices(points, uv, faces, material):
    if material != 2:
        return np.full(len(points), material == 3)
    _, uv_vertices, islands, _ = connected_faces(np.column_stack((uv, np.zeros(len(uv)))), faces)
    panel = islands[uv_vertices]
    sleeves = np.zeros(len(points), dtype=bool)
    for island in np.unique(panel):
        select = panel == island
        patch = points[select]
        if patch[:, 1].min() > .89 and abs(patch[:, 0].mean()) > .173:
            sleeves[select] = True
    # The torso and sleeve duplicate vertices along their shared UV seam.
    welded, inverse = np.unique(np.round(points, 5), axis=0, return_inverse=True)
    seam = np.zeros(len(welded), dtype=bool)
    np.logical_or.at(seam, inverse, sleeves)
    return seam[inverse]


def fit_kurta(points, normals, bind, old_y, hip_y, sleeve_scale, sleeves):
    # Unbend the CLO sleeves from their hanging pose into Amber's bind pose.
    result, out_normals = points.copy(), normals.copy()
    result[:, 0] *= .92
    result[:, 1] += hip_y - old_y
    result[:, 2] = (points[:, 2] - .058) * .93 + bind['pelvis'][2, 3]
    result[:, 1] += smooth(1.13, 1.48, points[:, 1]) * (bind['neck_01'][1, 3] - (1.49 + hip_y - old_y))
    for side, sign in (('l', 1), ('r', -1)):
        upper = bind['upperarm_' + side][:3, 3]
        elbow = bind['lowerarm_' + side][:3, 3]
        old = np.array([sign * .153, 1.405, .082])
        axis = np.array([sign * .163, -.978, -.125])
        turn = between(axis, elbow - upper)
        along = (points - old) @ axis
        bend = sleeves * (points[:, 0] * sign > 0) * smooth(-.035, .145, along)
        limb = (points - old) @ turn.T * .87
        along_arm = (elbow - upper) / np.linalg.norm(elbow - upper)
        limb += ((sleeve_scale - 1) * (limb @ along_arm))[:, None] * along_arm
        limb += upper
        result += bend[:, None] * (limb - result)
        out_normals += bend[:, None] * (normals @ turn.T - out_normals)
    return result, normalise_rows(out_normals)


def foot_mesh(before, bind, ids):
    doc = json.loads((before / 'ira.babylon').read_text(encoding='utf-8'))
    binary = (before / 'ira.bin').read_bytes()
    legacy = next(m for m in doc['meshes'] if m['name'] == 'solid')
    fields = dict(positions=('<f4', 3), normals=('<f4', 3), uvs=('<f4', 2), indices=('<u4', 3),
                  matricesIndices=('u1', 4), matricesWeights=('<f4', 4))
    mesh = {key: np.frombuffer(binary, dtype, legacy[key][1], legacy[key][0]).reshape(-1, columns)
            for key, (dtype, columns) in fields.items()}
    p, faces = mesh['positions'], mesh['indices']
    welded, inverse, groups, count = connected_faces(p, faces)
    tops = np.full(count, -np.inf)
    np.maximum.at(tops, groups, welded[:, 1])
    shoes = subset(mesh, faces[tops[groups[inverse[faces[:, 0]]]] < .065])
    old = doc['skeletons'][0]['bones']
    old_bind = pose_world(old, (matrix(b['matrix']) for b in old))
    for side in ('l', 'r'):
        foot = 'foot_' + side
        toe = 'ball_' + side
        select = np.sign(shoes['positions'][:, 0]) == np.sign(old_bind[foot][0, 3])
        former, target = old_bind[foot][:3, 3].copy(), bind[foot][:3, 3].copy()
        axes = [(rig[toe][:3, 3] - rig[foot][:3, 3]) * [1, 0, 1] for rig in (old_bind, bind)]
        turn = between(*axes)
        former[1] = target[1] = 0
        shoes['positions'][select] = (shoes['positions'][select] - former) @ turn.T + target
        shoes['normals'][select] = shoes['normals'][select] @ turn.T
        shoes['positions'][select, 1] -= shoes['positions'][select, 1].min()
    shoes['matricesIndices'] = np.array([ids.get(b['name'], ids['pelvis']) for b in old])[shoes['matricesIndices']]
    shoes['matricesWeights'] /= shoes['matricesWeights'].sum(axis=1, keepdims=True)
    shoes['uvs'] = tile_uv(shoes['uvs'], (1024, 1024), 1024)
    return shoes


def drape(kurta):
    """A continuous pleated cloth from the front, across the shoulder and down the back."""
    p = kurta['positions']
    x, center = .121, .007
    u, v = np.meshgrid(np.linspace(0, 1, 23), np.linspace(0, 1, 92))
    angle = np.pi * np.clip((v - .43) / .14, 0, 1)
    tails = np.maximum((.43 - v) / .43, (v - .57) / .43).clip(0, 1)
    front = v < .5
    width = .105 + tails * .066
    xx = x + (u - .5) * width + tails * np.where(front, -.081, -.028)
    zz = center - np.where(front, .112, .081) * np.cos(angle)
    shoulder_slope = -.34 * (u - .5) * width * (1 - tails)
    yy = 1.382 + .085 * np.sin(angle) + shoulder_slope - tails * np.where(front, .51, .55)
    yy += .003 * np.sin(26 * u + 4 * v) + tails * (u - .5) * .044
    for is_front, side in ((True, -1), (False, 1)):
        panel = p[(p[:, 2] - center) * side > 0]
        mask = (front == is_front) & (tails > 0)
        _, nearest = cKDTree(panel[:, :2]).query(np.column_stack((xx[mask], yy[mask])), k=14)
        cloth = np.quantile(panel[nearest, 2], .17 if is_front else .83, axis=1) + side * .011
        zz[mask] += smooth(0, .15, tails[mask]) * (cloth - zz[mask])
    zz += .004 * np.sin(22 * u + 6 * v) * np.cos(angle)
    points = np.stack((xx, yy, zz), axis=-1)
    normals = normalise_rows(np.cross(np.gradient(points, axis=0), np.gradient(points, axis=1))).reshape(-1, 3)
    grid = np.arange(u.size).reshape(u.shape)
    a, b, c, d = (grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:])
    triangles = np.concatenate((np.stack((a, b, c), -1), np.stack((a, c, d), -1),
                                np.stack((c, b, a), -1), np.stack((d, c, a), -1))).reshape(-1, 3)
    return points.reshape(-1, 3), normals, np.column_stack((u.ravel(), v.ravel())), triangles


def weight_kurta_hem(points, joints, weights, hip, ids):
    skirt = points[:, 1] < hip - .015
    left = smooth(-.075, .075, points[skirt, 0])
    # The two panels follow the thighs progressively from the waist to below the lap.
    sway = 1 - smooth(hip - .41, hip - .015, points[skirt, 1])
    joints[skirt] = [ids['pelvis'], ids['thigh_l'], ids['thigh_r'], 0]
    weights[skirt] = np.column_stack((1 - sway, left * sway, (1 - left) * sway, np.zeros(len(sway))))


def seated_kurta(mesh, skin_matrices, hip):
    p, uv = mesh['positions'], mesh['uvs']
    transform = np.einsum('njab,nj->nab', skin_matrices[mesh['matricesIndices']], mesh['matricesWeights'])
    seated = np.einsum('nab,nb->na', transform[:, :3], np.column_stack((p, np.ones(len(p)))))
    trousers = (uv[:, 0] > .5) & (uv[:, 1] > .5) & (p[:, 1] > .48) & (p[:, 1] < hip + .08)
    lap = seated[trousers]
    kurta = (uv[:, 0] < .5) & (uv[:, 1] > .5) & (p[:, 1] < hip + .12) & (p[:, 2] < -.02)
    front, points = seated[kurta], p[kurta]
    _, near = cKDTree(lap[:, [0, 2]]).query(front[:, [0, 2]], k=28)
    top = np.quantile(lap[near, 1], .88, axis=1) + .027
    fade = (1 - smooth(hip - .035, hip + .12, points[:, 1])) * (1 - smooth(-.075, -.02, points[:, 2]))
    lift = np.clip(top - front[:, 1], 0, .21) * fade
    correction = np.zeros_like(p)
    # Store the vertical clearance in bind space so the sit clip can skin it normally.
    correction[kurta] = np.linalg.inv(transform[kurta, :3, :3])[:, :, 1] * lift[:, None]
    return correction


def wardrobe(folder, before, skin, bind, ids, formal, sitting):
    tree = cKDTree(skin['positions'])
    hip = bind['pelvis'][1, 3]
    ankle = np.mean([bind['foot_' + side][1, 3] for side in ('l', 'r')])
    pieces = []
    for p, n, uv, tri, material in casual_pieces(folder):
        if material == 4:  # The source brand label sits inside the collar.
            continue
        trousers = material == 0
        if trousers:
            right = trouser_sides(p, tri)
            p[:, 1] = .063 + (p[:, 1] - .106) * (hip + .124 - .063) / .991
            side = np.where(right, -1, 1)
            leg = np.column_stack([bind['thigh_' + s][:3, 3] for s in ('l', 'r')])
            feet = np.column_stack([bind['foot_' + s][:3, 3] for s in ('l', 'r')])
            amount = smooth(ankle, hip, p[:, 1])
            target = feet[:, (side < 0).astype(int)].T * (1 - amount[:, None]) + leg[:, (side < 0).astype(int)].T * amount[:, None]
            if formal:
                center_pull = (target[:, 0] - side * .101) * smooth(0, .09, np.abs(p[:, 0]))
                p[:, 0] = p[:, 0] * (.65 + .21 * amount) + center_pull * (1 - amount) * .75
                p[:, 2] = target[:, 2] + (p[:, 2] - .053) * (.52 + .23 * amount)
                p[:, 0] += side * .0035 * np.sin(310 * p[:, 1]) * (1 - smooth(.12, .34, p[:, 1]))
            else:
                p[:, 0] += (target[:, 0] - side * .101) * (1 - amount) * .8
                p[:, 2] -= .047
        else:
            sleeves = sleeve_vertices(p, uv, tri, material)
            p, n = fit_kurta(p, n, bind, 1.035, hip, .83 if formal else 1, sleeves)
        if trousers:
            joints, weights = trouser_weights(p, ids, bind, right)
        else:
            joints, weights = weights_from_skin(p, skin, tree)
        if material == 2:
            weight_kurta_hem(p, joints, weights, hip, ids)
            kurta = dict(positions=p, matricesIndices=joints, matricesWeights=weights)
        uv = tile_uv(uv.clip(0, 1), (1024 if trousers or material == 3 else 0, 0), 1024)
        if material == 5:  # Subtle buttons share the solid material.
            uv[:] = [.492, .508]
        pieces.append(dict(positions=p, normals=n, uvs=uv, indices=tri,
                           matricesIndices=joints, matricesWeights=weights))
    closure_y = np.linspace(.70, 1.31, 30)
    xx, yy = np.meshgrid([-.023, .023], closure_y)
    zz = np.full_like(xx, -.079)
    closure, n = fit_kurta(np.column_stack((xx.ravel(), yy.ravel(), zz.ravel())),
                          np.tile((0., 0., -1.), (xx.size, 1)), bind, 1.035, hip, 1, np.zeros(xx.size))
    joints, weights = weights_from_skin(closure, skin, tree)
    weight_kurta_hem(closure, joints, weights, hip, ids)
    edge = np.arange(0, len(closure) - 2, 2)
    triangles = np.concatenate((np.column_stack((edge, edge + 1, edge + 2)),
                                np.column_stack((edge + 1, edge + 3, edge + 2))))
    uv = np.column_stack(((xx.ravel() + .023) * 4 + .31, (yy.ravel() - .70) * .34 + .47))
    pieces.append(dict(positions=closure, normals=n, uvs=tile_uv(uv, (0, 0), 1024),
                       indices=triangles, matricesIndices=joints, matricesWeights=weights))
    if formal:
        p, n, uv, tri = drape(kurta)
        joints, weights = weights_from_skin(p, kurta, cKDTree(kurta['positions']))
        pieces.append(dict(positions=p, normals=n, uvs=tile_uv(uv, (0, 1024), 1024),
                           indices=tri, matricesIndices=joints, matricesWeights=weights))
    fitted = join([*pieces, foot_mesh(before, bind, ids)])
    correction = seated_kurta(fitted, sitting, hip)
    fitted['morphs'] = {'seated-kurta': correction if formal else correction * .70}
    return fitted


def formal_fabrics(folder):
    """Sample skin-free olive and maroon fabric from the original colour, normal and ORM maps."""
    with zipfile.ZipFile(folder / '3d-kurta.zip') as archive:
        glb_name = next(name for name in archive.namelist() if name.endswith('.glb'))
        with archive.open(glb_name) as stream:
            doc, binary = glb(stream)
    material = doc['materials'][0]
    pbr = material['pbrMetallicRoughness']
    images = []
    for index in (pbr['baseColorTexture']['index'], material['normalTexture']['index'],
                  pbr['metallicRoughnessTexture']['index']):
        image = doc['images'][doc['textures'][index]['source']]
        view = doc['bufferViews'][image['bufferView']]
        at = view.get('byteOffset', 0)
        images.append(Image.open(io.BytesIO(binary[at:at + view['byteLength']])).convert('RGB'))
    rgb = np.asarray(images[0].resize((512, 512))).astype(float)
    r, g, b = rgb.transpose(2, 0, 1)
    from scipy.ndimage import uniform_filter
    masks = [(g > b * 1.18) & (r < g * 1.25) & (g > 28) & (g < 175),
             (r > g * 1.35) & (r > b * 1.2) & (r > 45) & (r < 166)]
    result = []
    for mask in masks:
        density = uniform_filter(mask.astype(float), size=51, mode='constant')
        y, x = np.unravel_index(density.argmax(), density.shape)
        if density[y, x] < .85:
            raise ValueError('Formal cloth could not be separated from the source scan')
        crops = [i.crop(tuple(round(k * (i.width if j % 2 == 0 else i.height) / 512)
                             for j, k in enumerate((x - 25, y - 25, x + 26, y + 26)))) for i in images]
        result.append(crops)
    return result


def cloth_tile(colour, pattern, texture=None):
    size = 1024
    y, x = np.mgrid[:size, :size].astype(np.float32)
    weave = np.sin(x * np.pi / 2) * np.sin(y * np.pi / 2)
    grain = np.random.default_rng(238).normal(0, 1, x.shape)
    if texture:
        base, normal, orm = [np.asarray(im.resize((256, 256))) for im in texture]
        base = np.asarray(colour) + (base.astype(float) - np.median(base, axis=(0, 1))) * .42
        normal = np.array([128, 128, 255]) + (normal.astype(float) - [128, 128, 255]) * .52
        reflect = np.r_[np.arange(256), np.arange(255, -1, -1)]
        reflect = np.tile(reflect, 2)
        base, normal, orm = [im[reflect[:, None], reflect] for im in (base, normal, orm)]
    else:
        base = np.broadcast_to(colour, (*x.shape, 3))
        normal = np.broadcast_to([128, 128, 255], (*x.shape, 3))
        orm = np.broadcast_to([255, 206, 0], (*x.shape, 3))
    colour_map = Image.fromarray(np.uint8(np.clip(base + (1.7 * weave + 1.1 * grain)[..., None], 0, 255)))
    paint = Image.new('L', (size, size))
    pen = ImageDraw.Draw(paint)
    if pattern in ('mint', 'olive'):
        step = 48 if pattern == 'olive' else 52
        for row, yy in enumerate(range(14, size, step)):
            for xx in range(14 + (row % 2) * (step // 2), size, step):
                pen.line((xx - 4, yy + 7, xx + 3, yy - 6), fill=134, width=2)
                for dx, dy in [(-4, -3), (2, -7), (4, 0)]:
                    pen.ellipse((xx+dx-2, yy+dy-2, xx+dx+2, yy+dy+2), fill=172)
                pen.ellipse((xx - 3, yy - 3, xx + 3, yy + 3), fill=126)
        colour_map.paste((72, 108, 91) if pattern == 'mint' else (154, 141, 102), mask=paint)
    if pattern == 'maroon':
        for axis in (0, size - 1):
            sign = 1 if axis == 0 else -1
            for offset in (11, 16, 29, 33):
                at = axis + sign * offset
                pen.line((at, 0, at, size), fill=205, width=2)
                pen.line((0, at, size, at), fill=205, width=2)
            for yy in range(12, size, 22):
                at = axis + sign * 23
                pen.polygon([(at-3, yy), (at, yy-6), (at+3, yy), (at, yy+6)], fill=179)
        colour_map.paste((208, 158, 90), mask=paint)
    n = normal.astype(np.float32).copy()
    n[..., 0] += 5 * np.sin(x * np.pi / 2)
    n[..., 1] += 5 * np.sin(y * np.pi / 2)
    s = orm.astype(np.float32).copy()
    s[..., 0] = np.maximum(226, s[..., 0])
    s[..., 1] = s[..., 1] * .37 + 136 + 4 * weave
    s[..., 2] = 0
    return colour_map, Image.fromarray(np.uint8(n.clip(0, 255))), Image.fromarray(np.uint8(s.clip(0, 255)))


def outfit_maps(folder, before, out, formal):
    tiles = [Image.new('RGB', (2048, 2048), colour) for colour in ((86, 60, 49), (128, 128, 255), (255, 214, 0))]
    olive, maroon = formal_fabrics(folder) if formal else (None, None)
    fabrics = [((0, 0), (111, 103, 64) if formal else (175, 192, 181), 'olive' if formal else 'mint', olive),
               ((1024, 0), (99, 92, 57) if formal else (42, 120, 132), '', olive if formal else None)]
    if formal:
        fabrics.append(((0, 1024), (103, 39, 49), 'maroon', maroon))
    for origin, colour, pattern, texture in fabrics:
        for atlas, tile in zip(tiles, cloth_tile(colour, pattern, texture)):
            atlas.paste(tile, origin)
    name = 'formal' if formal else 'casual'
    for suffix, atlas, quality in zip(('colour', 'normal', 'surface'), tiles, (90, 85, 80)):
        with Image.open(before / f'ira-solid-{suffix}.webp') as legacy:
            atlas.paste(legacy.convert('RGB').resize((1024, 1024), Image.Resampling.LANCZOS), (1024, 1024))
        atlas.save(out / f'ira-{name}-solid-{suffix}.webp', quality=quality, method=5)
