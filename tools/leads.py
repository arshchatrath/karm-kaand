"""Make a lead character: python tools/leads.py build|pack|check|ship <name> [--draft]

build runs every stage (face model, skin, hair, sewn clothes, motion) and packs the result into qa/people,
where tools/studio_review.html shows it. check tests the packed files, ship copies them to public/people
and records them. Needs KARM_ASSETS (raw sources, outside the repository) and BLENDER.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

from leads_reduce import thin
from people import COMMON, MAKEHUMAN
from place import file_lock

REPO = Path(__file__).resolve().parents[1]
ASSETS = Path(os.environ.get("KARM_ASSETS", REPO.parent.parent / "karm-assets"))
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
DRAFTS, PUBLIC = REPO / "qa" / "people", REPO / "public" / "people"
LEADS = {
    "ira": dict(outfits=("formal", "casual"), skin="skins01/skins/cutoff3d_indian_female_skin/indian_skin2e.png",
                shoes="shoes02/clothes/elvs_flatshoe_pointy1/pointflattex1.png",
                # Triangles in the full and the light version.
                budget=dict(face=(25500, 9300), eyes=(3724, 1100), strands=(19500, 7600), solid=(30500, 8600))),
    # One outfit, so his clothes are packed with him and are called kabir-solid-*.
    "kabir": dict(outfits=("plain",), skin="skins02/skins/toigo_light_skin_male_bronze/young_lightskinned_male_diffuse_Bronze.png",
                  shoes="shoes02/clothes/punkduck_tennis_shoes/tennisshoes.png",
                  budget=dict(face=(25000, 8300), eyes=(3724, 1100), strands=(24600, 7400), solid=(23200, 7600), frames=(1840, 900), earphones=(1400, 700))),
}
FIELDS = dict(positions=("<f4", 3), normals=("<f4", 3), uvs=("<f4", 2), matricesIndices=("u1", 4), matricesWeights=("<f4", 4))
# One colour (as seen) and roughness each; the loader has the same finish in accessoryFinish.
PLAIN = {"frames": ((24, 21, 20), .32), "earphones": ((234, 231, 225), .45)}
QUALITY = dict(colour=86, normal=88, surface=80)
MOST, LIGHT, SIZE = 80_000, 27_000, 20_000_000
MOVING = {"kabir": {"stand", "stroll", "jog", "crouch", "sneak", "jump", "interact", "pickup", "push", "sitdown", "standup", "fix", "sprint",
                    "hit", "punch", "dance", "freehang", "hardland", "roll", "cover"}}
CLIPS = {"idle", "walk", "habit", "talk", "sit", "sittalk"}
SHAPES = {"blink", "lids-down", "half-smile", "worried", "suspicious", "jaw-open", "viseme-aa", "viseme-ee", "viseme-m", "viseme-oo"}
ADDED = {"look": "head", "eye_l": "look", "eye_r": "look"}
FACE = ("ICT-FaceKit face model", "USC Institute for Creative Technologies", "MIT", "https://github.com/ICT-VGL/ICT-FaceKit")
SOURCES = {
    "ira": (*COMMON, FACE,
            ("CutOff3D Indian female skin (hands and feet)", "CutOff3D", "CC0-1.0", f"{MAKEHUMAN}/skins01.html"),
            ("Flat shoes pointy 1", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/shoes02.html")),
    "kabir": (*COMMON, FACE,
              ("Light skin male bronze (hands and arms)", "MargaretToigo", "CC0-1.0", f"{MAKEHUMAN}/skins02.html"),
              ("Tennis shoes", "punkduck", "CC-BY-3.0", f"{MAKEHUMAN}/shoes02.html")),
}
# Moves that are not ours to pass on. They were already inside the kabir.babylon this file replaces.
OLD_KABIR = "3f4d7cd3fcdddca676688b76fc9eecfdaba1fe1c"  # the last version with the earlier Kabir, so a rebuild never copies its own copy
CARRIED = {
    "kabir": dict(clips=["freehang", "hardland", "roll", "cover"], source="https://www.mixamo.com", author="Adobe Mixamo",
                  license="Mixamo royalty-free", redistribution=False,
                  permission="The contributor states they have permission to use Mixamo (1 January 2027). No written copy on file.",
                  modifications="Taken from the earlier kabir.babylon and fitted to the new body."),
}
EDITS = ("An original fictional adult face mixed from the model's shape modes, with new expressions; skin, eyes, hair and fabric "
         "painted by the build scripts; clothes sewn and draped from drawn patterns; motion retargeted.")


def folder(name):
    return ASSETS / "build" / name


def read(name, stem):
    data = json.loads((folder(name) / f"{stem}.babylon").read_text(encoding="utf-8"))
    return data, (folder(name) / f"{stem}.bin").read_bytes()


def fields_of(mesh, blob):
    take = lambda span, kind, wide: np.frombuffer(blob, kind, span[1], span[0]).reshape(-1, wide)
    out = {key: take(mesh[key], *fmt) for key, fmt in FIELDS.items()}
    out["indices"] = take(mesh["indices"], "<u4", 3).astype(int)
    out["morphs"] = {key: take(span, "<i2", 3) for key, span in mesh["morphs"].items()}
    return out


class Packer:
    def __init__(self):
        self.data = bytearray()

    def add(self, values, kind):
        while len(self.data) % 4:
            self.data.append(0)
        values = np.asarray(values, dtype=kind).ravel()
        spot = [len(self.data), len(values)]
        self.data.extend(values.tobytes())
        return spot


def importance(mesh, p):
    """Where the eye looks: lids, lips, hands."""
    if mesh == "face":
        eye = np.exp(-((np.abs(p[:, 0]) - .031) / .022) ** 2 - ((p[:, 1] - np.median(p[:, 1]) - 0) / 9) ** 2)
        return 1 + 0 * eye
    return np.ones(len(p))


def lighten(title, parts, budget):
    """Cut a mesh to its budget, then find the reduced index list inside the same vertices."""
    full, light = budget
    p = parts["positions"].astype(float)
    shapes, care = [], None
    if title == "face":
        shapes = [parts["morphs"][key] / 1e5 for key in ("blink", "jaw-open", "viseme-oo", "half-smile") if key in parts["morphs"]]
        moved = sum(np.linalg.norm(s, axis=1) for s in shapes)
        care = 1 + 12 * np.clip(moved / .008, 0, 1)
        # The scalp lives under hair and the teeth in the dark.
        u, v = parts["uvs"].T
        care = np.where(v > .80, .10, np.where(u > .80, .08, care))
    if title == "solid":
        care = np.where(parts["skin"], 3.0, 1.0)
        if "seated-kurta" in parts["morphs"]:
            shapes = [parts["morphs"]["seated-kurta"] / 1e5]
    tris = parts["indices"]
    if len(tris) > full:
        tris = thin(p, tris, full, shapes, care)
    small = thin(p, tris, light, shapes, care)
    used, index = np.unique(tris, return_inverse=True)
    where = np.full(len(p), -1)
    where[used] = np.arange(len(used))
    out = {key: parts[key][used] for key in FIELDS}
    out["indices"], out["base"] = index.reshape(-1, 3), where[small]
    out["morphs"] = {key: value[used] for key, value in parts["morphs"].items()}
    return out


def store(packer, mesh, parts, lift):
    entry = {key: value for key, value in mesh.items() if key not in FIELDS and key not in ("indices", "morphs")}
    for key, (kind, _) in FIELDS.items():
        entry[key] = packer.add(parts[key], kind)
    entry["indices"] = packer.add(parts["indices"], "<u4")
    entry["baseIndices"] = packer.add(parts["base"], "<u4")
    entry["morphs"] = {key: packer.add(value, "<i2") for key, value in parts["morphs"].items() if np.abs(value).max() > 1}
    if "jaw-open" in entry["morphs"]:
        entry["morphs"]["open"] = entry["morphs"]["jaw-open"]  # the older name some scenes and tests use; same bytes
    entry["position"] = [mesh["position"][0], round(mesh["position"][1] + lift, 5), mesh["position"][2]]
    return entry


def shorten(data):
    """Bone keys: five decimals are a hundredth of a millimetre."""
    for bone in data["skeletons"][0]["bones"]:
        for key in bone["animation"]["keys"]:
            key["values"] = [int(v) if v == int(v) else round(v, 5) for v in key["values"]]


def pack(name):
    spec = LEADS[name]
    DRAFTS.mkdir(parents=True, exist_ok=True)
    data, blob = read(name, f"{name}-main")
    raws = {outfit: read(name, f"{name}-{outfit}-raw") for outfit in spec["outfits"]}
    lift = -float((folder(name) / f"{name}-{spec['outfits'][0]}-raw.drop").read_text())
    jobs = [(mesh["name"], mesh, fields_of(mesh, blob), None) for mesh in data["meshes"]]
    for outfit, (raw, bits) in raws.items():
        mesh = raw["meshes"][0]
        parts = fields_of(mesh, bits)
        tags = Image.open(folder(name) / f"{name}-{outfit}-solid-surface.png")
        glow = np.asarray(tags)[::-1, :, 2]
        spots = (parts["uvs"] * glow.shape[0]).astype(int).clip(0, glow.shape[0] - 1)
        parts["skin"] = glow[spots[:, 1], spots[:, 0]] > 60
        jobs.append(("solid", mesh, parts, outfit))
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(lighten, [j[0] for j in jobs], [j[2] for j in jobs], [spec["budget"][j[0]] for j in jobs]))
    packer, meshes, wardrobe, clothes = Packer(), [], {}, {}
    for (title, mesh, _, outfit), parts in zip(jobs, done):
        print(f"{outfit or name} {title}: {len(parts['indices']):,} triangles, light {len(parts['base']):,}, {len(parts['positions']):,} vertices")
        if outfit is None or len(raws) == 1:
            meshes.append(store(packer, mesh, parts, lift))
        else:
            clothes[outfit] = Packer()
            wardrobe[outfit] = store(clothes[outfit], mesh, parts, lift)
    data["meshes"] = meshes
    if wardrobe:
        data["wardrobe"] = wardrobe
    if name == "kabir":
        import leads_moves
        library = next((ASSETS / "people" / "ual").rglob("UAL1_Standard.glb"))
        leads_moves.add(data, json.loads(subprocess.check_output(["git", "-C", REPO, "show", f"{OLD_KABIR}:public/people/kabir.babylon"])), library)
    shorten(data)
    (DRAFTS / f"{name}.babylon").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    (DRAFTS / f"{name}.bin").write_bytes(packer.data)
    for outfit, bits in clothes.items():
        (DRAFTS / f"{name}-{outfit}.bin").write_bytes(bits.data)
    images(name)
    if name == "kabir":
        import leads_finish
        leads_finish.finish(DRAFTS)


def images(name):
    def one(job):
        (stem, title), kind = job
        image = Image.open(folder(name) / f"{stem}-{kind}.png")
        if kind == "surface" and image.width > 2048:
            image = image.resize((2048, 2048), Image.LANCZOS)
        image.save(DRAFTS / f"{title}-{kind}.webp", quality=QUALITY[kind], method=4)
    for part, (colour, rough) in PLAIN.items():
        for kind, shade in dict(colour=colour, normal=(128, 128, 255), surface=(255, round(rough * 255), 0)).items():
            if part in LEADS[name]["budget"]:
                Image.new("RGB", (64, 64), shade).save(folder(name) / f"{name}-{part}-{kind}.png")
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, [(s, k) for s in maps_of(name).items() for k in QUALITY]))
    size = sum(f.stat().st_size for f in files_of(name, DRAFTS))
    print(f"{name}: {size / 1e6:.1f} MB")


def wardrobe_of(name):
    """Outfits that are packed as files of their own; a single one goes in with the person."""
    outfits = LEADS[name]["outfits"]
    return outfits if len(outfits) > 1 else ()


def maps_of(name):
    """Stem of every texture set as it is painted, and as the game wants it."""
    outfits = LEADS[name]["outfits"]
    parts = ("face", "eyes", "strands", *(part for part in PLAIN if part in LEADS[name]["budget"]))
    return {f"{name}-{part}": f"{name}-{part}" for part in parts} | {
        f"{name}-{o}-solid": f"{name}-{o}-solid" if len(outfits) > 1 else f"{name}-solid" for o in outfits}


def files_of(name, where):
    return [where / f"{name}.babylon", where / f"{name}.bin", *(where / f"{name}-{o}.bin" for o in wardrobe_of(name)),
            *(where / f"{s}-{k}.webp" for s in maps_of(name).values() for k in QUALITY)]


def build(name, draft):
    """Every stage in order; stages that do not need each other run side by side."""
    spec, out = LEADS[name], folder(name)
    out.mkdir(parents=True, exist_ok=True)
    ict = ASSETS / "ict"
    marks = ict / "ICT-FaceKit" / "FaceXModel" / "vertex_indices.json"
    shutil.copyfile(marks, out / "vertex_indices.json")
    size = "2048" if draft else "4096"
    env = os.environ | {"PYTHONPATH": str(REPO / "tools"), "PYTHONDONTWRITEBYTECODE": "1"}
    script = lambda file, *args: subprocess.run([sys.executable, REPO / "tools" / file, *map(str, args)], check=True, env=env)
    stage = lambda *args: subprocess.run([BLENDER, "-b", "--factory-startup", "-P", REPO / "tools" / "leads_blender.py", "--",
                                          ASSETS / "people", out, out, *args], check=True, env=env)
    if not (ict / "ict.npz").exists():
        script("leads_face.py", "pack", ict / "ICT-FaceKit" / "FaceXModel", ict / "ict.npz")
    script("leads_face.py", "shape", ict / "ict.npz", name, out / "face.npz")
    stage("body", name)

    def head():
        stage("hair", name)

    def outfit(which):
        for step in ("cloth", "seat", "dress", *(["extras"] if "frames" in spec["budget"] else [])):
            stage(step, name, which)
        stage("export", name, which, "clothes")

    paint = lambda part: script("leads_skin.py", part, out / "face.npz", name, out, marks, size if part == "face" else 2048)
    with ThreadPoolExecutor(3) as pool:
        for job in [pool.submit(head), *(pool.submit(outfit, o) for o in spec["outfits"]), *(pool.submit(paint, p) for p in ("face", "eyes", "strands"))]:
            job.result()
    stage("export", name, spec["outfits"][0], "main")
    for o in spec["outfits"]:
        script("leads_fabric.py", out / f"dress-{o}.npz", out / f"{name}-face-colour.png", ASSETS / "people" / spec["skin"],
               ASSETS / "people" / spec["shoes"], name, o, out, size)
    pack(name)


def check(name, where=DRAFTS):
    """Read the files the way the game does and fail on anything it could not draw."""
    spec, files = LEADS[name], files_of(name, where)
    data = json.loads(files[0].read_text(encoding="utf-8"))
    [skeleton] = data["skeletons"]
    [guide] = json.loads((PUBLIC / "guard.babylon").read_text(encoding="utf-8"))["skeletons"]
    names = [b["name"] for b in skeleton["bones"]]
    assert set(names) == {b["name"] for b in guide["bones"]} | set(ADDED), "bone names differ from the guard"
    parent = {b["name"]: names[b["parentBoneIndex"]] if b["parentBoneIndex"] >= 0 else None for b in skeleton["bones"]}
    theirs = [b["name"] for b in guide["bones"]]
    for bone in guide["bones"]:
        up = theirs[bone["parentBoneIndex"]] if bone["parentBoneIndex"] >= 0 else None
        assert parent[bone["name"]] == up, (bone["name"], "hangs from another bone")
    assert all(parent[bone] == up for bone, up in ADDED.items())
    ranges = {r["name"]: r for r in skeleton["ranges"]}
    wanted = CLIPS | MOVING.get(name, set())
    assert set(ranges) == wanted, set(ranges) ^ wanted
    assert .6 < skeleton["metadata"]["walkSpeed"] < 1.8
    for clip in (ranges[key] for key in CLIPS):
        for bone in skeleton["bones"]:
            at = lambda frame: [k for k in bone["animation"]["keys"] if k["frame"] <= frame][-1]["values"]
            gap = np.abs(np.subtract(at(clip["from"]), at(clip["to"]))).max()
            assert gap < .002, (clip["name"], bone["name"], "does not loop", gap)

    def measure(mesh, blob):
        got = {key: np.frombuffer(blob, kind, mesh[key][1], mesh[key][0]).reshape(-1, wide) for key, (kind, wide) in FIELDS.items()}
        count = len(got["positions"])
        assert all(len(v) == count for v in got.values())
        tris, base = (np.frombuffer(blob, "<u4", mesh[key][1], mesh[key][0]) for key in ("indices", "baseIndices"))
        assert max(tris.max(), base.max()) < count and got["matricesIndices"].max() < len(names)
        assert all(np.isfinite(got[key]).all() for key in ("positions", "normals", "uvs", "matricesWeights"))
        assert np.abs(got["matricesWeights"].sum(1) - 1).max() < .001, (mesh["name"], "weights")
        for key, (offset, length) in mesh["morphs"].items():
            assert length == count * 3 and offset % 2 == 0, key
        heights = got["positions"][:, 1] + mesh["position"][1]
        return len(tris) // 3, len(base) // 3, heights.min(), heights.max()

    body = files[1].read_bytes()
    clothes = {o: (data["wardrobe"][o], (where / f"{name}-{o}.bin").read_bytes()) for o in wardrobe_of(name)} or {
        spec["outfits"][0]: (next(m for m in data["meshes"] if m["name"] == "solid"), body)}
    others = [m for m in data["meshes"] if m["name"] != "solid"]
    assert [m["name"] for m in others] == [part for part in spec["budget"] if part != "solid"]
    face = data["meshes"][0]
    assert set(face["morphs"]) == SHAPES | {"open"}, set(face["morphs"]) ^ SHAPES
    shared = [measure(mesh, body) for mesh in others]
    for outfit, (mesh, bits) in clothes.items():
        assert mesh["name"] == "solid" and set(mesh["morphs"]) == {"seated-kurta"}, outfit
        parts = [*shared, measure(mesh, bits)]
        full, light = (sum(p[k] for p in parts) for k in (0, 1))
        low, high = min(p[2] for p in parts), max(p[3] for p in parts)
        assert abs(low) < .002, f"feet at {low:.4f} m"
        assert full <= MOST and light <= LIGHT, (full, light)
        print(f"{name} {outfit}: {full:,} triangles, light {light:,}, {high:.3f} m tall")
    total = sum(f.stat().st_size for f in files)
    assert total < SIZE, f"{total:,} bytes"
    print(f"{name}: walks {skeleton['metadata']['walkSpeed']} m/s, {len(files)} files, {total:,} bytes")
    return files


def ship(name):
    """Copy the finished files and rewrite only this person's rows in the register and credits."""
    sources = [dict(title=t, author=a, license=l, url=u) for t, a, l, u in SOURCES[name]]
    authors = {}
    for s in sources:
        authors[s["author"]] = ", ".join(filter(None, (authors.get(s["author"]), s["title"])))
    rows, companions = [], []
    for file in check(name):
        data = file.read_bytes()
        (PUBLIC / file.name).write_bytes(data)
        record = dict(path=f"public/people/{file.name}", shippedBytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        if file.suffix != ".webp":
            companions.append(record)
            continue
        with Image.open(file) as image:
            resolution = f"{image.width}px"
        rows.append(dict(name=file.stem, channel="character map", person=name, authors=authors, source="tools/leads.py",
                         buildScript="tools/leads_blender.py", license="CC-BY-4.0", underlyingSources=sources, attribution=True,
                         redistribution=True, originalBytes=len(data), resolution=resolution, chapter="", modifications=EDITS, **record))
    rows[0]["companionFiles"] = companions
    manifest, book = REPO / "docs" / "assets.json", REPO / "public" / "CREDITS.txt"
    with file_lock("asset-manifest"):
        document = json.loads(manifest.read_text(encoding="utf-8"))
        ours = {f"public/people/{file.name}" for file in files_of(name, PUBLIC)}
        document["assets"] = [a for a in document["assets"] if a["path"] not in ours] + rows
        for asset in document["assets"]:
            if asset.get("person") == name and asset not in rows and "companionFiles" in asset:
                asset["companionFiles"] = [c for c in asset["companionFiles"] if c["path"] not in ours]
        document.setdefault("characterModels", {})[name] = dict(
            source="tools/leads.py", author="Karm Kaand", license="CC-BY-4.0", redistribution=True, modifications=EDITS,
            underlyingSources=sources, files=companions)
        if name in CARRIED:
            document["characterModels"][name].update(redistribution=False, carriedMotion=CARRIED[name])
        manifest.write_text(json.dumps(document, indent=2), encoding="utf-8")
        text = book.read_text(encoding="utf-8")
        heading = f"{name.capitalize()}, prepared by tools/leads.py"
        if heading not in text:
            text = text.rstrip("\n") + f"\n\n{heading}\n"
        for s in sources:
            entry = f'"{s["title"]}" by {s["author"]}, {s["url"]}'
            if entry in text:
                continue
            if s["license"] == "MIT":
                notice = (ASSETS / "ict" / "ICT-FaceKit" / "LICENSE").read_text(encoding="utf-8").strip()
                text = text.rstrip("\n") + (f"\n\n{entry}\nChanges: an original face mixed from its shape modes, with new expressions, "
                                            f"eyes and textures.\nLicence:\n\n{notice}\n")
                continue
            version = s["license"][-3:]
            licence = f"CC BY {version}, http://creativecommons.org/licenses/by/{version}/" if "BY" in s["license"] else "CC0 1.0"
            text = text.rstrip("\n") + f"\n\n{entry}\nLicence: {licence}\nChanges: simplified, refitted and recoloured for this game.\n"
        book.write_text(text, encoding="utf-8")
    print(f"shipped {name}: {len(rows)} register rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("build", "pack", "images", "check", "ship"))
    parser.add_argument("name", choices=LEADS)
    parser.add_argument("--draft", action="store_true", help="2K face and clothes maps, for quick looks")
    args = parser.parse_args()
    if args.action == "build":
        build(args.name, args.draft)
    else:
        dict(pack=pack, images=images, check=check, ship=ship)[args.action](args.name)
