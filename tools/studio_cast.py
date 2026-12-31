"""Build, check and ship the named characters that src/people.js loads in its packed format.

    KARM_ASSETS=<folder> BLENDER=<blender> python tools/studio_cast.py build manu [--draft]
    python tools/studio_cast.py check manu      then look at /tools/studio_review.html?person=manu
    python tools/studio_cast.py ship manu

KARM_ASSETS holds people/{mpfb,system,ual,shirts01,...}: the MPFB source, the MakeHuman asset
packs and the Quaternius library, each unpacked in its own folder.
"""
import argparse
import hashlib
import json
import math
import struct
import tempfile

from people import COMMON, MAKEHUMAN, MAPS, OUT, PUBLIC, encode
from place import ROOT, SRC, blender, file_lock

SIZES = {"I": 4, "f": 4, "B": 1}
FIELDS = {"positions": "f", "normals": "f", "uvs": "f", "indices": "I", "matricesIndices": "B", "matricesWeights": "f"}
BUDGET = 25_000
PARTS = {
    "manu": (("Aksel skin (normal map)", "Mindfront", "CC0-1.0", f"{MAKEHUMAN}/skins02.html"),
             ("Male shirt untucked bd1", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/shirts02.html"),
             ("Basic tucked T-shirt", "MargaretToigo", "CC0-1.0", f"{MAKEHUMAN}/shirts01.html"),
             ("Jeans straight leg", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/pants02.html"),
             ("Running shoes 01", "punkduck", "CC-BY-3.0", f"{MAKEHUMAN}/shoes02.html"),
             ("TBM glasses frames 01", "spamrakuen", "CC0-1.0", f"{MAKEHUMAN}/glasses01.html")),
}


def files_of(name, folder):
    return [folder / f"{name}.babylon", folder / f"{name}.bin", *(folder / f"{name}-{key}.webp" for key in MAPS)]


def build(name, draft):
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as empty:
        blender(ROOT / "tools" / "studio_cast_blender.py", SRC / "people", OUT, empty, name, *(["--draft"] if draft else []))
    encode(name, keep_smaller=True)


def check(name, folder=OUT):
    """Read the files the way the game does and fail on anything it could not draw."""
    model, binary, *_ = files = files_of(name, folder)
    data, payload = json.loads(model.read_text(encoding="utf-8")), binary.read_bytes()
    [skeleton] = data["skeletons"]
    [guide] = json.loads((PUBLIC / "guard.babylon").read_text(encoding="utf-8"))["skeletons"]
    assert [b["name"] for b in skeleton["bones"]] == [b["name"] for b in guide["bones"]], "bone names differ from the guard"
    ranges = {r["name"]: r for r in skeleton["ranges"]}
    assert set(ranges) == {"idle", "walk", "habit"}
    assert .6 < skeleton["metadata"]["walkSpeed"] < 1.8
    for clip in ranges.values():
        for bone in skeleton["bones"]:
            at = lambda frame: [k for k in bone["animation"]["keys"] if k["frame"] <= frame][-1]["values"]
            assert max(abs(a - b) for a, b in zip(at(clip["from"]), at(clip["to"]))) < .002, (clip["name"], bone["name"])
    assert [m["name"] for m in data["meshes"]] == ["solid", "strands"]
    total, low, high = 0, math.inf, -math.inf
    for mesh in data["meshes"]:
        got = {}
        for key, fmt in FIELDS.items():
            offset, length = mesh[key]
            assert offset % SIZES[fmt] == 0, (key, "alignment")
            got[key] = struct.unpack_from(f"<{length}{fmt}", payload, offset)
        count = len(got["positions"]) // 3
        assert len(got["normals"]) == count * 3 and len(got["uvs"]) == count * 2
        assert len(got["matricesIndices"]) == len(got["matricesWeights"]) == count * 4
        assert max(got["indices"]) < count and max(got["matricesIndices"]) < len(skeleton["bones"])
        assert all(map(math.isfinite, got["positions"] + got["normals"] + got["uvs"]))
        assert all(abs(sum(got["matricesWeights"][i:i + 4]) - 1) < .001 for i in range(0, count * 4, 4))
        assert mesh["morphs"] == {}
        heights = [y + mesh["position"][1] for y in got["positions"][1::3]]
        low, high = min(low, *heights), max(high, *heights)
        total += len(got["indices"]) // 3
    assert abs(low) < .002, f"feet at {low:.4f} m"
    assert total <= BUDGET, f"{total:,} triangles"
    print(f"{name}: {total:,} triangles, {high:.3f} m tall, walks {skeleton['metadata']['walkSpeed']} m/s, "
          f"{sum(f.stat().st_size for f in files):,} bytes")
    return files


def ship(name):
    """Copy the finished files and rewrite only this person's rows in the register and credits."""
    from PIL import Image

    sources = [dict(title=t, author=a, license=l, url=u) for t, a, l, u in (*COMMON, *PARTS[name])]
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
        rows.append(dict(
            name=file.stem, channel="character map", person=name, authors=authors,
            source="tools/studio_cast.py", buildScript="tools/studio_cast_blender.py", license="CC-BY-4.0",
            underlyingSources=sources, attribution=True, redistribution=True, originalBytes=len(data),
            resolution=resolution, chapter="", modifications="Body shaped into an original fictional face, garments refitted and "
            "recoloured, hair cards drawn by the build script, all baked on one atlas; motion retargeted.", **record))
    rows[0]["companionFiles"] = companions
    manifest = ROOT / "docs" / "assets.json"
    with file_lock("asset-manifest"):
        document = json.loads(manifest.read_text(encoding="utf-8"))
        document["assets"] = [a for a in document["assets"] if a.get("person") != name] + rows
        manifest.write_text(json.dumps(document, indent=2), encoding="utf-8")
        book = ROOT / "public" / "CREDITS.txt"
        text = book.read_text(encoding="utf-8")
        heading = f"{name.capitalize()}, prepared by tools/studio_cast.py"
        if heading not in text:
            text = text.rstrip("\n") + f"\n\n{heading}\n"
        for s in sources:
            entry = f'"{s["title"]}" by {s["author"]}, {s["url"]}'
            if entry in text:
                continue
            kind, version = ("by", s["license"][-3:]) if "BY" in s["license"] else (None, None)
            licence = f"CC BY {version}, http://creativecommons.org/licenses/by/{version}/" if kind else "CC0 1.0"
            text = text.rstrip("\n") + (f"\n\n{entry}\nLicence: {licence}\n"
                                        "Changes: simplified, refitted, recoloured and baked together for this game.\n")
        book.write_text(text, encoding="utf-8")
    print(f"shipped {name}: {len(rows)} register rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("build", "check", "ship"))
    parser.add_argument("name", choices=PARTS)
    parser.add_argument("--draft", action="store_true", help="1K maps and few shadow samples, for quick looks")
    args = parser.parse_args()
    if args.command == "build":
        build(args.name, args.draft)
    {"build": check, "check": check, "ship": ship}[args.command](args.name)
