"""Stage downloaded parked vehicles with their original geometry and PBR finish."""
import argparse
from io import BytesIO
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vehicles import (
    LIBRARY, QA, SRC, TILES, Bodywork, atlas_material, blender, clean_vehicle_mesh,
    clean_separate_vehicle_parts, digest, evaluated_join, finish_atlas, inspect_mesh, record_placements,
    remove_vehicle_overlays, runtime_mesh, source_info, tile_uv, vehicle_mesh_findings, write_json,
)

SOURCES = {
    "truck": ("truck/truck.glb", "yard", 2.95, "Z"),
    "scooter": ("scooter-green/scooter-green.glb", "road", 1.75, "X"),
    "bicycle": ("cycle/cycle.glb", "yard", 1.06, "Z"),
    "car": ("polyhaven/covered_car/covered_car.gltf", "road", None, "Z"),
    "handcart": ("backup-junkyard/junkyard-handcart.glb", "yard", None, "X"),
}
CHANNELS = ("colour", "normal", "surface")
# Keep the shared Junkyard scene under its 120,000-triangle place budget.
NEAR_BUDGET = {"truck": 5700, "bicycle": 4000, "car": 5400, "scooter": 10200, "handcart": 11900}
FAR = {
    "scooter": ("road-far", 1.75, "X"),
    "bicycle": ("coaching", 1.8, "X"),
}
SOURCE_EDITS = {
    "car": "Retained and repacked the original covered-car scan and tyres. Lifted the cloth over the wheel "
           "openings, deepened gathered folds, added stitched edge binding and tied drawcords, and tinted "
           "the original fabric maps.",
    "truck": "Retained the original cab, painted bed, pennants, running gear and texture wear. Packed and "
             "muted the source maps, removed tiny source fragments and added sideboard tie-down ropes.",
    "scooter": "Packed the original surface maps and tinted the outer scooter separately. Preserved the "
               "bodywork and wheel profiles, added the front spindle and brake stay, and reduced dense geometry.",
    "bicycle": "Kept the original frame, tyres, laced spokes, crank and chain guard. Removed dense duplicate "
                "tread and chain geometry, added worn painted and rubber surface maps, and reduced the outer mesh.",
}


def asset_spec(vehicle, far):
    filename, variant, length, axis = SOURCES[vehicle]
    if far:
        variant, length, axis = FAR[vehicle]
    return filename, variant, length, axis


def read_source(path):
    if path.suffix == ".gltf":
        return json.loads(path.read_text(encoding="utf-8")), None
    payload = path.read_bytes()
    length, = struct.unpack_from("<I", payload, 12)
    return json.loads(payload[20:20 + length]), memoryview(payload)[28 + length:]


def build_atlas(vehicle, far=False):
    from PIL import Image

    filename, variant, _, _ = asset_spec(vehicle, far)
    path = SRC / filename
    gltf, buffer = read_source(path)
    materials = gltf["materials"]
    rng = np.random.default_rng(889 if far else 514)
    resolution = 2048 if vehicle in {"truck", "car"} else 1024
    # Four larger cells, with sixteen half-size cells in the lower half.
    cells = [(i * 512, 0, 512) for i in range(4)] + [
        (i % 8 * 256, 512 + i // 8 * 256, 256) for i in range(16)
    ] if resolution == 2048 else (
        [(0, 0, 1024)] if len(materials) == 1 else
        [(i % 2 * 512, i // 2 * 512, 512) for i in range(4)] if len(materials) <= 4 else
        [(i % 4 * 256, i // 4 * 256, 256) for i in range(16)]
    )
    if vehicle == "car":
        cells = [(0, 0, 1024), (1024, 0, 1024)]
    maps = [np.full((resolution, resolution * 2, 3), base, dtype=np.uint8)
            for base in ((0, 0, 0), (128, 128, 255), (255, 180, 0))]

    def pixels(texture, size, default):
        if texture is None:
            return np.full((size, size, 3), default, np.uint8)
        image = gltf["images"][gltf["textures"][texture["index"]]["source"]]
        if buffer is None:
            filename = path.parent / image["uri"]
        else:
            view = gltf["bufferViews"][image["bufferView"]]
            start = view.get("byteOffset", 0)
            filename = BytesIO(buffer[start:start + view["byteLength"]])
        with Image.open(filename) as source:
            return np.array(source.convert("RGB").resize((size, size), Image.Resampling.LANCZOS))

    placements = []
    for index, (material, (x, y, width)) in enumerate(zip(materials, cells)):
        pbr = material.get("pbrMetallicRoughness", {})
        size = width - 8
        colour = pixels(pbr.get("baseColorTexture"), size, (255, 255, 255)).astype(np.float32)
        factor = np.array(pbr.get("baseColorFactor", [1, 1, 1, 1])[:3], dtype=np.float32)
        if far:
            factor *= (.86, .93, .89)
        colour *= np.where(factor <= .00313, factor * 12.92, 1.055 * factor ** (1 / 2.4) - .055)
        surface = pixels(pbr.get("metallicRoughnessTexture"), size, (255, 255, 255))
        surface[:, :, 0] = pixels(material.get("occlusionTexture"), size, (255, 255, 255))[:, :, 0]
        surface[:, :, 1] = np.maximum(35, surface[:, :, 1] * pbr.get("roughnessFactor", 1))
        surface[:, :, 2] = surface[:, :, 2] * pbr.get("metallicFactor", 1)
        if vehicle == "car" and index == 1:
            # Keep the scan's dirt and creases while restoring contrast to the faded fabric.
            colour = 113 + (colour - 113) * 1.30
            colour *= (.91, .97, 1.06)
            surface[:, :, 1] = np.maximum(surface[:, :, 1], 216)
            surface[:, :, 2] = 0
        elif vehicle == "truck":
            luma = colour @ np.array((.2126, .7152, .0722), dtype=np.float32)
            colour = .91 * (.82 * colour + .18 * luma[:, :, None])
        entries = (colour.clip(0, 255).astype(np.uint8),
                   pixels(material.get("normalTexture"), size, (128, 128, 255)), surface)
        for atlas, tile in zip(maps, entries, strict=True):
            atlas[y:y + width, x:x + width] = np.pad(tile, ((4, 4), (4, 4), (0, 0)), mode="edge")
        placements.append((material.get("name", ""), (x + 4) / (2 * resolution),
                           1 - (y + width - 4) / resolution, size / (2 * resolution), size / resolution))

    folder = LIBRARY / vehicle / variant
    if resolution == 2048:
        # Keep the same normalized detail tile coordinates as the other vehicles.
        import tempfile

        with tempfile.TemporaryDirectory() as detail:
            detail = Path(detail)
            tiles = [np.zeros((1024, 2048, 3), np.uint8) for _ in CHANNELS]
            finish_atlas(detail, vehicle, rng, *tiles)
            for name, atlas in zip(CHANNELS, maps, strict=True):
                with Image.open(detail / f"{name}.png") as image:
                    tile = image.crop((1024, 0, 2048, 1024))
                    atlas[:, 2048:] = np.asarray(tile.resize((2048, 2048), Image.Resampling.BILINEAR))
        folder.mkdir(parents=True, exist_ok=True)
        for name, atlas in zip(CHANNELS, maps, strict=True):
            image = Image.fromarray(atlas)
            image.save(folder / f"{name}.png")
            image.save(folder / f"{name}.webp", lossless=name == "surface", quality=92, method=4)
    else:
        finish_atlas(folder, vehicle, rng, *maps)
    write_json(folder / "source-uv.json", placements)
    if vehicle == "handcart":
        info = dict(name="Junkyard handcart", author="Project Margin", license="project-original",
                    sourceSha256=digest(path), modifications="Preserved the mission cart and added plank grain, "
                    "steel deck clamps and bolt heads.")
    else:
        info = source_info(path.parent, path, SOURCE_EDITS[vehicle])
    if buffer is None:
        files = [path.parent / item["uri"] for kind in ("buffers", "images") for item in gltf[kind]]
        info["sourceFiles"] = {file.relative_to(SRC).as_posix(): digest(file) for file in files}
    write_json(folder.parent / "source.json", info)


def selected_objects(vehicle, objects):
    if vehicle != "bicycle":
        return objects
    # Keep the actual source rims, tyres, hubs and laced spokes. The chain has
    # a second, 872-triangle piece and does not need its 34k-triangle duplicate.
    return [obj for obj in objects if len(obj.data.polygons) < 9000
            and "Tire-Pattern" not in obj.name and "Gear-Spikes" not in obj.name]


def gather_car_cover(obj):
    """Gather the sampled cloth above each tyre and pull folds into the lower skirt."""
    for vertex in obj.data.vertices:
        x, y, z = vertex.co
        side = min(1, max(0, (abs(x) - .46) / .25))
        arch = max(math.exp(-((y - axle) / .34) ** 2) for axle in (-1.29, 1.29))
        skirt = min(1, max(0, (.78 - z) / .54))
        # The offset phases create diagonal creases running into the tensioned hem.
        wave = math.sin(y * 16 + z * 10 + math.copysign(1.2, x))
        crease = .032 * wave + .012 * math.sin(y * 29 + z * 20)
        vertex.co.x += math.copysign(1, x) * side * skirt * (crease - .030 * arch)
        vertex.co.z += side * skirt * (.31 * arch + .024 * math.sin(8 * y))
        upper = min(1, max(0, (z - .58) / .19))
        taper = max(0, 1 - (x / .83) ** 2)
        sweep = math.exp(-((abs(y) - 1.14) / .68) ** 2)
        vertex.co.z += .028 * upper * taper * sweep * math.sin(18 * y + 6 * x + 3 * x * x)
    obj.data.update()


def car_trim(body, cover):
    """Fit stitched binding and short drawcord knots to the deformed scan."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    mesh = cover.data
    skin = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons])
    for end in (-1, 1):
        seam = []
        for x in np.linspace(-.69, .69, 16):
            y = end * (1.04 + .16 * (x / .69) ** 2)
            at, _, _, _ = skin.ray_cast(Vector((x, y, 1.65)), Vector((0, 0, -1)), 1.3)
            if at is not None:
                at.z += .002
                seam.append(at)
        if len(seam) > 1:
            body.pipe("Topstitched end panel", seam, .009, "dust", 5)
    for side in (-1, 1):
        def pin(y, z):
            for lift in (0, .035, .07, .12, .19):
                at, _, _, _ = skin.ray_cast(Vector((side * 1.1, y, z + lift)), Vector((-side, 0, 0)), .75)
                if at is not None:
                    at.x += side * .003
                    return at
            return None

        ys = [-1.97 + index * 3.94 / 34 for index in range(35)]
        hem = []
        for y in ys:
            rise = max(math.exp(-((y - axle) / .35) ** 2) for axle in (-1.29, 1.29))
            at = pin(y, .32 + .21 * rise)
            if at is not None:
                hem.append(at)
        if len(hem) > 1:
            body.pipe("Folded and stitched lower binding", hem, .013, "dash", 5)
        # The side panel's raised seam follows the bonnet, shoulder and boot.
        shoulder = [at for y in ys[1:-1] if (at := pin(y, .56 + .33 *
                    math.exp(-(y / .87) ** 4))) is not None]
        if len(shoulder) > 1:
            body.pipe("Raised side panel seam", shoulder, .008, "dust", 4)
        tie = pin(.53, .38)
        if tie is not None:
            for sign in (-1, 1):
                path = [(tie.x - side * .005, tie.y, tie.z),
                        (tie.x + side * .032, tie.y + sign * .071, tie.z + .033),
                        (tie.x + side * .037, tie.y + sign * .074, tie.z - .014),
                        (tie.x + side * .012, tie.y, tie.z),
                        (tie.x + side * .019, tie.y - sign * .052, tie.z - .104)]
                body.pipe("Tied canvas drawcord", path, .012, "rope", 6)
    for axle in (-1.29, 1.29):
        body.rod("Wheel axle", (-.79, axle, .30), (.79, axle, .30), .027, "dash", 8)
    body.block("Sill and undertray", (-.60, -1.38, .286), (.60, 1.38, .43), "dash")


def import_shell(vehicle, body, folder, revision, far):
    import bmesh
    import bpy
    from mathutils import Matrix
    import place_kit as kit

    filename, _, length, axis = asset_spec(vehicle, far)
    bpy.ops.import_scene.gltf(filepath=str(SRC / filename))
    bpy.context.view_layer.update()
    objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    original = np.concatenate([np.array([obj.matrix_world @ v.co for v in obj.data.vertices]) for obj in objects])
    alignment = Matrix.Identity(4)
    if axis == "X" and vehicle != "handcart":
        flat = original[:, :2] - original[:, :2].mean(0)
        direction = np.linalg.eigh(flat.T @ flat)[1][:, 1]
        alignment = Matrix.Rotation(-math.atan2(direction[1], direction[0]), 4, "Z")
    aligned = original @ np.array(alignment)[:3, :3].T
    low, high = aligned.min(0), aligned.max(0)
    centre = -(low + high) / 2
    centre[2] = -low[2]
    scale = 1 if length is None else length / (high - low)[0 if axis == "X" else 2]
    base = (Matrix.Identity(4) if vehicle == "handcart" else
            Matrix.Scale(scale, 4) @ Matrix.Translation(centre) @ alignment)
    objects = selected_objects(vehicle, objects)
    counts = [kit.tris(obj) for obj in objects]
    budget = NEAR_BUDGET[vehicle] - (300 if revision > 1 else 0)
    if far:
        budget = 2300 if vehicle == "bicycle" else 5300
    remaining = sum(counts)
    placements = json.loads((folder / "source-uv.json").read_text(encoding="utf-8"))
    rectangles = dict((name, index) for index, (name, *_rect) in reversed(list(enumerate(placements))))
    transforms = [obj.matrix_world.copy() for obj in objects]
    for obj, count, world in zip(objects, counts, transforms, strict=True):
        car_cover = vehicle == "car" and "wheel" not in obj.name.lower()
        obj.data = obj.data.copy()
        obj.data.transform(base @ world)
        if world.determinant() < 0:
            obj.data.flip_normals()
        obj.parent = None
        obj.matrix_world = Matrix.Identity(4)
        uv = obj.data.uv_layers.active or obj.data.uv_layers.new(name="UVMap")
        uv.name = "UVMap"
        if vehicle == "bicycle":
            material_tiles = {
                "Bicycle-Body": "enamel", "Bicycle-Iron": "worn alloy",
                "Bicycle-Tire": "tread", "Bicycle-Seat": "vinyl",
                "Bicycle-HandleBars": "rubber", "Bicycle-Pedal": "rubber",
            }
        for polygon in obj.data.polygons:
            material = obj.data.materials[polygon.material_index]
            index = int(car_cover) if vehicle == "car" else rectangles.get(material.name, 0)
            _, u0, v0, du, dv = placements[index]
            for loop in polygon.loop_indices:
                u, v = uv.data[loop].uv
                if vehicle == "handcart":
                    x, y, _z = obj.data.vertices[obj.data.loops[loop].vertex_index].co
                    u, v = (x + 1) / 2.4, (y + .55) / 1.1
                if vehicle == "bicycle":
                    x, y, z = obj.data.vertices[obj.data.loops[loop].vertex_index].co
                    tile = material_tiles.get(material.name, "steel")
                    uv.data[loop].uv = tile_uv(tile, (x + y * .23 + 4) % 1, (z + y * .39 + 4) % 1)
                else:
                    uv.data[loop].uv = (u0 + du * min(1, max(0, u)), v0 + dv * min(1, max(0, v)))
        obj.data.materials.clear()
        obj.data.materials.append(body.material)
        topology = bmesh.new()
        topology.from_mesh(obj.data)
        bmesh.ops.remove_doubles(topology, verts=list(topology.verts), dist=.00008)
        topology.to_mesh(obj.data)
        topology.free()
        if vehicle == "car":
            if car_cover:
                gather_car_cover(obj)
            target = 3150 if car_cover else 325
            if count > target:
                obj.modifiers.new("Preserve cloth and tyre profiles", "DECIMATE").ratio = target / count
        elif count > 150 and remaining > budget:
            decimate = obj.modifiers.new("Preserve each source component", "DECIMATE")
            decimate.ratio = min(1, max(48 / count, budget / remaining))
        body.parts.append(obj)
        if vehicle == "car" and car_cover:
            cover = obj
    if vehicle == "car":
        car_trim(body, cover)
    return (high - low) * scale

def portable_cart_materials(obj, folder):
    """Keep the mission GLB compatible with the game's flat-material loader."""
    import bpy

    source_file = SRC / SOURCES["handcart"][0]
    gltf, _ = read_source(source_file)
    rectangles = json.loads((folder / "source-uv.json").read_text(encoding="utf-8"))
    materials = []

    def add(name, colour, metal, rough):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        shader = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        for key, value in (("Base Color", (*colour[:3], 1)), ("Metallic", metal), ("Roughness", rough)):
            shader.inputs[key].default_value = value
        materials.append(material)

    for material in gltf["materials"]:
        original = material.get("pbrMetallicRoughness", {})
        add(material["name"], original.get("baseColorFactor", (1, 1, 1, 1)),
            original.get("metallicFactor", 1), original.get("roughnessFactor", 1))
    for name in ("wood", "coach frame", "worn alloy"):
        colour, rough, metal = TILES[name]
        linear = tuple(((channel / 255 + .055) / 1.055) ** 2.4 for channel in colour)
        add(name, linear, metal, rough)
    obj.data.materials.clear()
    for material in materials:
        obj.data.materials.append(material)
    uv = obj.data.uv_layers.active.data
    detail = [tile_uv(name, .5, .5) for name in ("wood", "coach frame", "worn alloy")]
    for face in obj.data.polygons:
        u, v = np.mean([uv[loop].uv[:] for loop in face.loop_indices], axis=0)
        if u >= .5:
            index = min(range(len(detail)), key=lambda i: math.hypot(u - detail[i][0], v - detail[i][1]))
            face.material_index = len(rectangles) + index
        else:
            face.material_index = next((i for i, (_, x, y, w, h) in enumerate(rectangles)
                                        if x - .0001 <= u <= x + w + .0001
                                        and y - .0001 <= v <= y + h + .0001), 0)

def build(vehicle, revision, far=False):
    import bpy
    from mathutils import Matrix
    import place_kit as kit

    _, variant, length, axis = asset_spec(vehicle, far)
    lod = "far" if far else "near"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    folder = LIBRARY / vehicle / variant
    body = Bodywork(atlas_material(folder))
    source_size = import_shell(vehicle, body, folder, revision, far)
    if vehicle == "scooter" and revision >= 2:
        body.rod("Front hub spindle", (.662, -.14, .24), (.662, .13, .24), .023, "worn alloy", 10)
        body.pipe("Front brake stay", [(.616, -.093, .278), (.65, -.094, .252), (.662, -.051, .24)],
                  .018, "steel", 8)
        body.pipe("Suspension lower link", [(.663, .053, .24), (.60, .059, .34), (.52, .07, .48)],
                  .026, "steel", 8)
    if vehicle == "truck" and revision >= 2:
        for side in (-1, 1):
            x = side * 1.051
            for y in (-1.76, .04, 1.71, 3.21):
                body.pipe("Weathered rope around sideboard",
                          [(x - side * .041, y, 2.34), (x + side * .016, y + .05, 2.29),
                           (x + side * .02, y + .16, 1.88), (x - side * .045, y + .20, 1.81)],
                          .018, "rope", 6)
    if vehicle == "handcart":
        rng = np.random.default_rng(81)
        for row in range(7):
            y = -.36 + row * .103
            for column in range(9):
                x = -.82 + column * .18 + rng.uniform(0, .035)
                y0 = y + rng.uniform(.017, .079)
                end = x + rng.uniform(.043, .13)
                body.mesh("Exposed timber fibre",
                          [(x, y0, .5334), (end, y0 + .001, .5334),
                           (end - .025, y0 + .004, .5334), (x, y0 + .002, .5334)],
                          [(0, 1, 2, 3)], "wood")
        for x in (-.55, .45):
            body.block("Deck clamp", (x - .025, -.399, .516), (x + .025, .399, .540), "coach frame", .005)
            for y in (-.35, .35):
                body.rod("Rivet head", (x, y, .537), (x, y, .547), .011, "worn alloy", 6)
    obj = evaluated_join(body, "Vehicle")
    clean_vehicle_mesh(obj)
    if length is not None:
        vertices = np.asarray([vertex.co[:] for vertex in obj.data.vertices])
        low, high = vertices.min(0), vertices.max(0)
        centre = -(low + high) / 2
        centre[2] = -low[2]
        axis_index = 0 if axis == "X" else 2
        scale = length / (high - low)[axis_index]
        sizing = (Matrix.Diagonal((*list(source_size / (high - low)), 1))
                  if vehicle == "truck" else Matrix.Scale(scale, 4))
        obj.data.transform(sizing @ Matrix.Translation(centre))
        obj.data.update()
    if vehicle in {"truck", "bicycle", "car"}:
        remove_vehicle_overlays(obj)
    clean_separate_vehicle_parts(obj)
    if vehicle == "truck" or vehicle == "bicycle" and far:
        # Removing an island can expose a second splinter previously touching it.
        for _ in range(3):
            findings = vehicle_mesh_findings()
            fragments = [part for part in findings["floating"] if part["island_verts"] <= 15]
            if not fragments:
                break
            clean_separate_vehicle_parts(obj, fragments)
    count = kit.tris(obj)
    if count > (6500 if far else 12000):
        raise ValueError(f"{vehicle} uses {count:,} triangles")
    runtime_mesh(obj, folder / f"{lod}.babylon", vehicle.title(), f"parked-{vehicle}",
                 longitudinal="X" if axis == "X" else "Y")
    if vehicle == "handcart":
        portable_cart_materials(obj, folder)
        bpy.ops.export_scene.gltf(filepath=str(folder / "preview.glb"), export_format="GLB",
                                 use_selection=True, export_apply=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"{lod}.blend"), compress=True)
    print("BUILT", vehicle, variant, lod, count, tuple(round(value, 4) for value in obj.dimensions), flush=True)
    inspect_mesh(vehicle, variant, lod)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vehicle", choices=SOURCES)
    parser.add_argument("--round", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--reuse-atlas", action="store_true")
    parser.add_argument("--far", action="store_true")
    parser.add_argument("--record", action="store_true")
    options = parser.parse_args()
    if options.far and options.vehicle not in FAR:
        parser.error("far meshes are used by the scooter and bicycle")
    if options.record:
        vehicle = options.vehicle
        _, variant, _, _ = asset_spec(vehicle, False)
        variants = {variant: "near"}
        if vehicle in FAR:
            variants[FAR[vehicle][0]] = "far"
        record_placements(vehicle, variants)
        return
    if not options.reuse_atlas:
        build_atlas(options.vehicle, options.far)
    (QA / options.vehicle).mkdir(exist_ok=True)
    blender(Path(__file__).resolve(), options.vehicle, options.round, "far" if options.far else "near")


if __name__ == "__main__":
    if "--" in sys.argv:
        vehicle, revision, *lod = sys.argv[sys.argv.index("--") + 1:]
        build(vehicle, int(revision), lod == ["far"])
    else:
        main()
