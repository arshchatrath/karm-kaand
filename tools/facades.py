"""Metre-scale masonry for the place builders and the combined-light exporter."""
from dataclasses import dataclass
from functools import lru_cache
import math
from random import Random
import zlib

import bpy
from mathutils import Vector, noise

import place_kit as kit


def seed_for(*values):
    """Use a local, stable seed without advancing a place builder's random stream."""
    return zlib.crc32(repr(values).encode('utf-8'))


@dataclass(frozen=True)
class Opening:
    left: float
    right: float
    bottom: float
    top: float
    depth: float = .16


def _noise(tree, coordinates, scale, detail=3):
    node = tree.nodes.new('ShaderNodeTexNoise')
    node.inputs['Scale'].default_value = scale
    node.inputs['Detail'].default_value = detail
    tree.links.new(coordinates, node.inputs['Vector'])
    return node.outputs['Fac']


def _range(tree, value, low, high, start=0, end=1):
    node = tree.nodes.new('ShaderNodeMapRange')
    for socket, number in zip(node.inputs[1:5], (low, high, start, end)):
        socket.default_value = number
    tree.links.new(value, node.inputs['Value'])
    return node.outputs[0]


@lru_cache(maxsize=None)
def masonry(tint, *, scan='worn_plaster_wall', tile=1.8, weather=.48):
    """Scanned color, tangent normal and roughness with site-scale weather and cavity AO."""
    material = kit.surface(f'Facade / {scan}', tint=tint, dirt=0)
    tree = material.node_tree
    shader = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
    coords = tree.nodes.new('ShaderNodeTexCoord').outputs['UV']
    mapping = tree.nodes.new('ShaderNodeVectorMath')
    mapping.operation = 'SCALE'
    mapping.inputs['Scale'].default_value = 1 / tile
    tree.links.new(coords, mapping.inputs[0])
    folder = kit.PH / scan
    kit.credit(folder, scan)

    def image(channel):
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(str(folder / f'{scan}_{channel}.jpg'), check_existing=True)
        if channel != 'Diffuse':
            node.image.colorspace_settings.name = 'Non-Color'
        tree.links.new(mapping.outputs[0], node.inputs[0])
        return node.outputs['Color']

    color = kit.blend(tree, 1, image('Diffuse'), tint, 'MULTIPLY')
    rough = image('Rough')
    normal_file = folder / f'{scan}_nor_gl.jpg'
    if normal_file.is_file():
        normal = tree.nodes.new('ShaderNodeNormalMap')
        normal.uv_map = 'UVMap'
        normal.inputs['Strength'].default_value = .67
        tree.links.new(image('nor_gl'), normal.inputs['Color'])
        tree.links.new(normal.outputs['Normal'], shader.inputs['Normal'])
    if weather:
        uv = tree.nodes.new('ShaderNodeSeparateXYZ')
        tree.links.new(coords, uv.inputs[0])
        damp = _range(tree, uv.outputs['Y'], .10, .87, weather, 0)
        stains = _noise(tree, coords, 3.6)
        damp = kit.calc(tree, 'MULTIPLY', damp, _range(tree, stains, .28, .71, .28, 1))
        color = kit.blend(tree, damp, color, (.36, .31, .23), 'MULTIPLY')
        rough = kit.blend(tree, damp, rough, (.52, .52, .52))

        stretch = tree.nodes.new('ShaderNodeVectorMath')
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = (7.0, .28, 1)
        tree.links.new(coords, stretch.inputs[0])
        drips = _range(tree, _noise(tree, stretch.outputs[0], 1.5), .59, .76, 0, weather * .49)
        color = kit.blend(tree, drips, color, (.53, .44, .34), 'MULTIPLY')

    ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = .13
    contact = _range(tree, ao.outputs['AO'], .48, 1, .45, 0)
    tree.links.new(kit.blend(tree, contact, color, (.62, .57, .47), 'MULTIPLY'), shader.inputs['Base Color'])
    tree.links.new(rough, shader.inputs['Roughness'])
    return material


def _uv(obj, coords):
    layer = obj.data.uv_layers.new(name='UVMap')
    for polygon in obj.data.polygons:
        for index in polygon.loop_indices:
            layer.uv[index].vector = coords[obj.data.loops[index].vertex_index]


class Panel:
    """Wall face from left to right with a normal pointing toward the viewer."""

    def __init__(self, name, start, end, bottom, top, group, seed=None):
        self.name, self.group = name, group
        self.start = Vector((*start, bottom))
        delta = Vector((*end, bottom)) - self.start
        self.width, self.height = delta.length, top - bottom
        self.across = delta.normalized()
        self.out = self.across.cross(Vector((0, 0, 1)))
        self.seed = seed if seed is not None else seed_for(name, start, end, bottom, top)

    def point(self, u, v, d=0):
        return self.start + self.across * u + Vector((0, 0, v)) + self.out * d

    def mesh(self, label, verts, faces, material):
        result = kit.part(kit.mesh(f'{self.name} / {label}', [self.point(*p) for p in verts], faces, material), self.group)
        _uv(result, [(u + (self.seed % 1723) / 137, v) for u, v, _ in verts])
        return result

    def solid(self, label, left, right, bottom, top, back, front, material, bevel=0):
        obj = self.mesh(label, [(u, v, d) for u in (left, right) for d in (front, back) for v in (bottom, top)], kit.BOX, material)
        # Generate UVs by face direction so slab soffits and jambs also have area.
        layer = obj.data.uv_layers['UVMap']
        offset = (self.seed % 1723) / 137
        for poly in obj.data.polygons:
            for index in poly.loop_indices:
                p = obj.data.vertices[obj.data.loops[index].vertex_index].co - self.start
                u, v, d = p.dot(self.across), p.z, p.dot(self.out)
                if abs(poly.normal.z) > .5:
                    pair = (u + offset, d + .37)
                elif abs(poly.normal.dot(self.across)) > .5:
                    pair = (d + offset, v)
                else:
                    pair = (u + offset, v)
                layer.uv[index].vector = pair
        return eased(obj, bevel) if bevel else obj

    def render(self, plaster, *, openings=(), brick=None, detail='near', keep_edges=True):
        """Model a rough coat and window reveals. Opening coordinates are local metres."""
        w, h = self.width, self.height
        if w <= 0 or h <= 0:
            raise ValueError(f'{self.name} has a collapsed elevation')
        openings = sorted(openings, key=lambda hole: (hole.left, hole.bottom))
        for index, hole in enumerate(openings):
            if not (0 < hole.left < hole.right < w and 0 < hole.bottom < hole.top < h and hole.depth > 0):
                raise ValueError(f'{self.name} opening is outside its supporting wall: {hole}')
            if any(hole.left < other.right and other.left < hole.right and hole.bottom < other.top and other.bottom < hole.top
                   for other in openings[:index]):
                raise ValueError(f'{self.name} has overlapping openings')

        pitch = {'near': .48, 'middle': 1.05, 'far': 2.4}[detail]
        cols = max(2, math.ceil(w / pitch))
        rows = max(2, math.ceil(h / pitch))
        us = {w * i / cols for i in range(cols + 1)}
        vs = {h * j / rows for j in range(rows + 1)}
        for hole in openings:
            us.update((hole.left, hole.right))
            vs.update((hole.bottom, hole.top))
        us, vs = sorted(us), sorted(vs)
        cols, rows = len(us), len(vs)

        def relief(u, v):
            boundary = u in (0, w) or v in (0, h)
            rim = any(hole.left <= u <= hole.right and hole.bottom <= v <= hole.top for hole in openings)
            if (boundary and keep_edges) or rim:
                return 0
            phase = self.seed % 1021
            return .015 * noise.noise_vector((u * 1.7, v * 1.7, phase))[0] - .008

        verts = [(u, v, relief(u, v)) for v in vs for u in us]
        faces, edges, brick_faces = [], [], []
        rng = Random(self.seed)
        chip_x = w * rng.uniform(.25, .72)
        chip_z = min(h * rng.uniform(.32, .64), rng.uniform(.48, 1.55))
        for j, (z0, z1) in enumerate(zip(vs, vs[1:])):
            for i, (x0, x1) in enumerate(zip(us, us[1:])):
                if any(hole.left <= x0 and x1 <= hole.right and hole.bottom <= z0 and z1 <= hole.top for hole in openings):
                    continue
                a = j * cols + i
                outer = (a, a + 1, a + 1 + cols, a + cols)
                if brick is None or not (x0 < chip_x < x1 and z0 < chip_z < z1 and min(x1 - x0, z1 - z0) > .27):
                    faces.append(outer)
                    continue
                # Eight irregular points leave an intact outer quad boundary and a cast-shadow lip.
                cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
                k = len(verts)
                for d in (.001, -.024):
                    for n in range(8):
                        angle = (n - 3) * math.pi / 4
                        u = cx + (x1 - x0) * .37 * math.cos(angle) * rng.uniform(.78, 1)
                        v = cz + (z1 - z0) * .36 * math.sin(angle) * rng.uniform(.76, 1)
                        if d < 0:
                            u, v, _ = verts[k + n]
                            u, v = cx + (u - cx) * .93, cz + (v - cz) * .93
                        verts.append((u, v, relief(cx, cz) + d))
                for n, first in enumerate(outer):
                    p, q, r = (n * 2 + step for step in (0, 1, 2))
                    faces.append((first, outer[(n + 1) % 4], k + r % 8, k + q, k + p))
                edges.extend((k + n, k + (n + 1) % 8, k + 8 + (n + 1) % 8, k + n + 8) for n in range(8))
                brick_faces.append(tuple(range(k + 8, k + 16)))

        for hole in openings:
            axes = [(u, hole.bottom) for u in us if hole.left <= u < hole.right]
            axes += [(hole.right, v) for v in vs if hole.bottom <= v < hole.top]
            axes += [(u, hole.top) for u in reversed(us) if hole.left < u <= hole.right]
            axes += [(hole.left, v) for v in reversed(vs) if hole.bottom < v <= hole.top]
            front = [vs.index(v) * cols + us.index(u) for u, v in axes]
            k = len(verts)
            verts.extend((u, v, -hole.depth) for u, v in axes)
            for i, a in enumerate(front):
                j = (i + 1) % len(front)
                faces.append((a, front[j], k + j, k + i))

        used = sorted({index for face in faces + edges + brick_faces for index in face})
        remap = {old: new for new, old in enumerate(used)}
        verts = [verts[i] for i in used]
        result = self.mesh('plaster and reveals', verts,
                           [tuple(remap[i] for i in face) for face in faces + edges + brick_faces], plaster)
        if edges:
            result.data.materials.append(brick)
            for poly in list(result.data.polygons)[len(faces):]:
                poly.material_index = 1
        # The wall UVs are metric in its tangent plane; project reveal/lip depth into the other axis.
        layer = result.data.uv_layers['UVMap']
        for poly in result.data.polygons:
            if abs(poly.normal.dot(self.out)) > .68:
                continue
            for index in poly.loop_indices:
                u, v, d = verts[result.data.loops[index].vertex_index]
                if abs(poly.normal.z) > abs(poly.normal.dot(self.across)):
                    layer.uv[index].vector = (u + (self.seed % 1723) / 137, v + d)
                else:
                    layer.uv[index].vector = (u + d + (self.seed % 1723) / 137, v)
        return result

    def window(self, hole, glass, frame, concrete, *, shade=True, grille=True, bevel=True):
        a, b, z0, z1, d = hole.left, hole.right, hole.bottom, hole.top, hole.depth
        self.solid('recess backing', a, b, z0, z1, -d - .035, -d, glass)
        for u in (a + .022, (a + b) / 2, b - .022):
            self.solid('window stile', u - .022, u + .022, z0, z1, -d + .001, -d + .034, frame, .005 if bevel else 0)
        for v in (z0 + .025, z1 - .025):
            self.solid('window rail', a + .044, b - .044, v - .025, v + .025,
                       -d + .001, -d + .034, frame, .005 if bevel else 0)
        self.solid('weathered sill', a - .08, b + .08, z0 - .071, z0 + .005, -.08, .14, concrete, .012 if bevel else 0)
        if shade:
            self.solid('chajja', a - .18, b + .18, z1 + .06, z1 + .155, -.045, .45, concrete, .013 if bevel else 0)
            self.solid('chajja drip edge', a - .16, b + .16, z1 + .043, z1 + .071,
                       .386, .402, concrete, .004 if bevel else 0)
        if grille:
            count = max(2, math.ceil((b - a) / .165))
            for n in range(1, count):
                u = a + (b - a) * n / count
                self.tube('window grille', [(u, z0 + .01, -.033), (u, z1, -.033)], .009, frame, 6)
            v = z0 + (z1 - z0) * .53
            self.solid('grille crossbar', a, b, v - .009, v + .009, -.046, -.02, frame)

    def tube(self, label, points, radius, material, sides=9):
        ring = [(math.cos(math.tau * k / sides), math.sin(math.tau * k / sides)) for k in range(sides)]
        coords = [self.point(*p) for p in points]
        verts = []
        for index, centre in enumerate(coords):
            tangent = (coords[min(len(coords) - 1, index + 1)] - coords[max(0, index - 1)]).normalized()
            axis = tangent.cross(self.out).normalized()
            other = tangent.cross(axis)
            verts.extend(centre + radius * (a * axis + b * other) for a, b in ring)
        faces = [(j + k, j + (k + 1) % sides, j + sides + (k + 1) % sides, j + sides + k)
                 for j in range(0, len(verts) - sides, sides) for k in range(sides)]
        faces.extend((tuple(reversed(range(sides))), tuple(range(len(verts) - sides, len(verts)))))
        obj = kit.part(kit.mesh(f'{self.name} / {label}', verts, faces, material), self.group)
        for face in list(obj.data.polygons)[:-2]:
            face.use_smooth = True
        return obj

    def services(self, pipe, dark, metal, *, meter=False, ac=False, rebar=False):
        rng = Random(self.seed)
        u = self.width * rng.uniform(.075, .16)
        h = self.height
        if h < 1.2 or self.width < .8:
            return
        self.tube('rainwater pipe', [(u, .12, .10), (u, .24, .043), (u, h - .24, .043), (u + .09, h - .08, .043)], .026, pipe, 10)
        for v in (.55, h * .62, h - .4):
            self.solid('pipe strap', u - .043, u + .043, v - .017, v + .017, -.008, .077, metal, .004)
        if meter:
            v = min(h * .63, 1.83)
            a = u + .12
            self.solid('meter enclosure', a, a + .23, v, v + .29, -.005, .095, metal, .015)
            self.solid('meter glass', a + .035, a + .19, v + .076, v + .22, .093, .106, dark, .007)
            self.tube('meter cable', [(a + .12, v + .27, .049), (a + .12, v + .43, .018),
                      (a + .04, h - .14, .014), (self.width * .66, h - .24, .038), (self.width * .91, h - .13, .02)], .007, dark, 6)
        if ac and self.width > 1.75:
            a, v = self.width * .58, h * .59
            self.solid('condenser housing', a, a + .62, v, v + .38, .035, .276, metal, .023)
            self.solid('condenser grille backing', a + .055, a + .56, v + .042, v + .333, .273, .283, dark, .007)
            for n in range(7):
                z = v + .065 + n * .039
                self.solid('condenser vent', a + .067, a + .55, z, z + .012, .281, .297, metal)
            for x in (a + .08, a + .53):
                self.solid('condenser bracket', x, x + .031, v - .071, v + .015, -.006, .29, metal, .003)
        if rebar:
            for a in (.13, .23, .33):
                self.tube('starter bar', [(a, h - .035, -.058), (a, h + .18, -.059),
                          (a + rng.uniform(-.025, .025), h + rng.uniform(.26, .44), -.05)], .008, metal, 6)


def eased(obj, width=.009):
    """Round corners on ordinary structural trim while leaving the wall plane in place."""
    bevel = obj.modifiers.new('Worn arris', 'BEVEL')
    bevel.width, bevel.segments, bevel.limit_method = width, 2, 'ANGLE'
    return obj


def paste_ups(panel, at, papers):
    """Small torn paper layers that follow the wall without changing its outline."""
    u, v = at
    rng = Random(panel.seed ^ seed_for(at))
    for index, paper in enumerate(papers):
        width, height = rng.uniform(.14, .31), rng.uniform(.21, .37)
        x = u + index * rng.uniform(.12, .22)
        y = v + rng.uniform(-.085, .092)
        points = ((0, .015), (.32, 0), (.68, .065), (.92, .018), (1, .28),
                  (.965, .95), (.73, 1), (.37, .94), (.06, .99))
        points = [(x + width * a, y + height * b, .009 + .006 * index + .012 * (a > .9))
                  for a, b in points]
        # Fan leaves the ripped top corner slightly lifted.
        hub = (x + width * .45, y + height * .51, .009 + .006 * index)
        panel.mesh('torn paste-up', [hub, *points],
                   [(0, i + 1, (i + 1) % len(points) + 1) for i in range(len(points))], paper)


def wall_box(name, lo, hi, original, group, *, tint=None, detail='near', sides=None, weather=.38, chip=True,
             scan='worn_plaster_wall'):
    """Refinish selected vertical sides of an axis-aligned box and retain its other faces."""
    x, y, z = lo
    X, Y, Z = hi
    if min(X - x, Y - y, Z - z) <= .04:
        return kit.part(kit.box(name, lo, hi, original), group)
    spans = {'south': ((x, y), (X, y), 2), 'east': ((X, y), (X, Y), 1),
             'north': ((X, Y), (x, Y), 3), 'west': ((x, Y), (x, y), 0)}
    # Existing construction may use world-space artwork. Leave those material graphs on the shell.
    if tint is None:
        return eased(kit.part(kit.box(name, lo, hi, original), group), .006)
    sides = tuple(sides) if sides is not None else (('south', 'north') if X - x >= Y - y else ('east', 'west'))
    omit = {spans[side][2] for side in sides}
    # BOX index 0/1 are west/east, 2/3 are south/north, 4/5 are bottom/top.
    corners = [(a, b, c) for a in (x, X) for b in (y, Y) for c in (z, Z)]
    core = kit.part(kit.mesh(name, corners, [face for i, face in enumerate(kit.BOX) if i not in omit], original), group)
    plaster = masonry(tuple(tint), scan=scan, weather=weather)
    exposed = masonry((.78, .69, .62), scan='red_brick_03', tile=1.25, weather=.22) if chip else None
    for side in sides:
        start, end, _ = spans[side]
        Panel(f'{name} {side}', start, end, z, Z, group).render(plaster, brick=exposed, detail=detail)
    return core


@lru_cache(maxsize=128)
def _city_material(color, haze, night):
    if not night:
        return kit.surface('City / mineral finish', tint=color, rough=.83, dirt=.22)
    material = bpy.data.materials.new('City / night finish')
    material.use_nodes = True
    tree = material.node_tree
    point = tree.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    grain = _range(tree, _noise(tree, point, 2.4), .16, .87, .85, 1)
    wash = tuple(a * (1 - haze) + b * haze for a, b in zip(color, (.105, .088, .092)))
    glow = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(kit.blend(tree, grain, (.012, .013, .019), wash), glow.inputs['Color'])
    tree.links.new(glow.outputs[0], next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    return material


class _FacadeMesh:
    """Combine small skyline fittings into one mesh per elevation."""

    def __init__(self, panel):
        self.panel = panel
        self.points, self.faces, self.materials, self.slots = [], [], [], []

    def add(self, points, faces, material):
        start = len(self.points)
        self.points.extend(points)
        self.faces.extend(tuple(start + i for i in face) for face in faces)
        if material not in self.materials:
            self.materials.append(material)
        self.slots.extend([self.materials.index(material)] * len(faces))

    def quad(self, a, b, z, Z, depth, material):
        self.add([(a, z, depth), (b, z, depth), (b, Z, depth), (a, Z, depth)], [(0, 1, 2, 3)], material)

    def solid(self, a, b, z, Z, back, front, material):
        self.add([(u, v, d) for u in (a, b) for d in (front, back) for v in (z, Z)], kit.BOX, material)

    def opening(self, a, b, z, Z, depth, material):
        rim = [(a, z), (b, z), (b, Z), (a, Z)]
        self.add([(u, v, d) for d in (0, -depth) for u, v in rim],
                 [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)], material)

    def radial(self, u, z, d, profile, material, *, sides=12, dish=False):
        rings = []
        for height, radius in profile:
            ring = []
            for i in range(sides):
                angle = math.tau * i / sides
                x, y = radius * math.cos(angle), radius * math.sin(angle)
                ring.append((u + x, z + y, d + height) if dish else (u + x, z + height, d - y))
            rings.extend(ring)
        faces = [(r + i, r + (i + 1) % sides, r + sides + (i + 1) % sides, r + sides + i)
                 for r in range(0, len(rings) - sides, sides) for i in range(sides)]
        faces.extend((tuple(reversed(range(sides))), tuple(range(len(rings) - sides, len(rings)))))
        self.add(rings, faces, material)

    def finish(self):
        result = self.panel.mesh('recessed elevation and fittings', self.points, self.faces, self.materials[0])
        for material in self.materials[1:]:
            result.data.materials.append(material)
        for face, slot in zip(result.data.polygons, self.slots):
            face.material_index = slot
        return result


def city_block(name, lo, hi, *, group='skyline', seed=None, tint=(.34, .26, .18), night=False,
               haze=.1, detail=True, facing=('south', 'east', 'west', 'north'), levels=None):
    """Build a compact apartment block with real window wells and modeled roof furniture."""
    x, y, bottom = lo
    X, Y, top = hi
    if min(X - x, Y - y, top - bottom) <= 0:
        raise ValueError(f'{name}: invalid city block bounds')
    rng = Random(seed if seed is not None else seed_for(name, lo, hi))
    if night:
        tint = tuple(a * b for a, b in zip(tint, (.018, .022, .031)))

    def shade(color, factor=1):
        return _city_material(tuple(round(a * factor, 4) for a in color), round(haze, 2), night)

    shell = shade(tint)
    coping = shade(tint, 1.45)
    iron = shade((.023, .019, .014) if not night else (.015, .018, .027))
    glass = shade((.043, .059, .065) if not night else (.008, .013, .024))
    roof = kit.part(kit.box(f'{name} / roof slab', (x + .002, y + .002, top - .17), (X - .002, Y - .002, top), shell), group)
    spans = {'south': ((x, y), (X, y)), 'east': ((X, y), (X, Y)),
             'north': ((X, Y), (x, Y)), 'west': ((x, Y), (x, y))}
    storeys = levels or max(1, round((top - bottom) / rng.uniform(2.25, 2.85)))
    height = (top - bottom) / storeys
    for side, (a, b) in spans.items():
        panel = Panel(f'{name} {side}', a, b, bottom, top, group)
        mesh = _FacadeMesh(panel)
        w, h = panel.width, panel.height
        mesh.solid(.03, w - .03, h - .09, h + rng.uniform(.34, .54), -.15, .043, shell)
        mesh.solid(.016, w - .016, h - .11, h - .025, -.17, .13, coping)
        if side not in facing or w < 1.4:
            mesh.quad(0, w, 0, h - .08, 0, shell)
            mesh.finish()
            continue
        bays = max(1, round(w / (2.05 if detail else 3.2)))
        pitch = w / bays
        for floor in range(storeys):
            z, Z = floor * height, (floor + 1) * height
            sill = z + height * .22
            head = z + height * .73
            mesh.quad(0, w, z, sill, 0, shell)
            mesh.quad(0, w, head, Z - (.08 if floor == storeys - 1 else 0), 0, shell)
            last = 0
            for index in range(bays):
                centre = (index + .5) * pitch + rng.uniform(-.07, .07) * pitch
                span = pitch * rng.uniform(.42, .66)
                a, b = centre - span / 2, centre + span / 2
                mesh.quad(last, a, sill, head, 0, shell)
                last = b
                depth = .22 if not detail else rng.uniform(.24, .37)
                mesh.opening(a, b, sill, head, depth, coping)
                lit = night and rng.random() < .4
                color = rng.choice(((.42, .19, .052), (.24, .27, .37), (.38, .30, .15), (.16, .29, .30)))
                room = shade(color, rng.choice((.9, 1.5, 2.4))) if lit else glass
                mesh.quad(a, b, sill, head, -depth, room)
                mesh.quad(centre - .027, centre + .027, sill, head, -depth * .62, iron)
                if lit:
                    curtain = shade(color, rng.choice((.45, .7, 1.1)))
                    edge = a + span * rng.uniform(.2, .46)
                    mesh.quad(a + .027, edge, sill + .025, head - .02, -depth * .73, curtain)
                    mesh.quad(edge - .045, edge, sill + .034, head - .025, -depth * .68, room)
                balcony = detail and index % 2 == 0 and floor > 0 and rng.random() < .56
                mesh.solid(a - .07, b + .07, sill - .09, sill - .005, -.042, .61 if balcony else .19, coping)
                if balcony:
                    rail = sill + min(.63, height * .26)
                    mesh.solid(a - .065, b + .065, rail - .054, rail, .53, .58, iron)
                    for j in range(5):
                        u = a + span * j / 4
                        mesh.quad(u - .023, u + .023, sill - .007, rail - .04, .56, iron)
                    if rng.random() < .48:
                        cloth = shade(rng.choice(((.18, .072, .050), (.093, .14, .14), (.27, .22, .15))), .55 if night else 1)
                        u = a + span * .23
                        mesh.add([(u, sill - .095, .59), (u + span * .42, sill + .04, .58),
                                  (u + span * .37, rail, .58), (u + .07, rail + .015, .585)], [(0, 1, 2, 3)], cloth)
                elif detail:
                    mesh.solid(a - .09, b + .09, head + .045, head + .134, -.045, .30, coping)
                    for u in (a + span / 4, b - span / 4):
                        mesh.quad(u - .014, u + .014, sill + .012, head - .012, -.07, iron)
            mesh.quad(last, w, sill, head, 0, shell)
        if detail:
            u = .10 * w
            panel.tube('downpipe', [(u + .09, .02, .10), (u, .19, .08), (u, h - .10, .08)], .041, iron, 7)
        # Both long fronts get a readable roof silhouette from their approach.
        if side in ('south', 'north'):
            u = rng.uniform(.29, .74) * w
            stand = h + .17
            mesh.solid(u - .26, u + .26, h - .02, stand, -1.04, -.53, coping)
            mesh.radial(u, stand, -.78, ((0, .28), (.08, .35), (.51, .35), (.59, .27), (.64, .14)), iron)
            if detail:
                u = w * .2 if u > w * .48 else w * .81
                mesh.solid(u - .033, u + .033, h, h + .65, -.29, -.22, iron)
                mesh.radial(u, h + .62, -.23, ((0, .06), (.05, .19), (.12, .255), (.16, .28)), coping, dish=True)
        mesh.finish()
    return roof


def night_skyline(x, y, width, depth, top, *, seed=None, bottom=-9, group='skyline', detail=True):
    """One site skyline building at its original footprint, facing the construction site."""
    side = 'south' if y >= 0 else 'north'
    haze = min(.45, max(.03, (abs(y) - 18) * .011))
    rng = Random(seed if seed is not None else seed_for(x, y, width, depth, top))
    facing = (side, 'east' if x < 0 else 'west') if detail else (side,)
    return city_block('Night flats', (x, y, bottom), (x + width, y + depth, top), group=group,
                      seed=rng.randrange(2**32), tint=rng.choice(((.62, .59, .62), (.72, .58, .43), (.42, .51, .67))),
                      night=True, haze=haze, detail=detail, facing=facing)
