"""Build, photograph, time, check and ship the street people. Blender runs through place.py's lock."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import random
import struct
import subprocess
import tempfile
import time
from urllib.request import urlopen

from place import ROOT, SRC, blender, file_lock

OUT = ROOT / "qa" / "people"
PUBLIC = ROOT / "public" / "people"
NAMES = ("guard", "shopkeeper", "student-phone", "student-strap")
MAPS = ("colour", "normal", "surface")
CLIPS = {"idle", "walk", "habit"}
PORT = 5198
MAKEHUMAN = "https://static.makehumancommunity.org/assets/assetpacks"
COMMON = (("MakeHuman base mesh, targets and system assets", "MakeHuman Community", "CC0-1.0", f"{MAKEHUMAN}/makehuman_system_assets.html"),
          ("Universal Animation Library Standard", "Quaternius", "CC0-1.0", "https://quaternius.itch.io/universal-animation-library"))
AFRICAN = ("Skin Male African Middleage (normal map; colour too on the guard)", "Mindfront", "CC0-1.0", f"{MAKEHUMAN}/skins02.html")
PARTS = {
    "guard": (AFRICAN,
              ("Male shirt tie tucked 1", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/shirts02.html"),
              ("Male trouser", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/pants02.html"),
              ("Shoes Oxford Male", "Mindfront", "CC-BY-4.0", f"{MAKEHUMAN}/shoes02.html"),
              ("Patrol Cap", "Mindfront", "CC-BY-4.0", f"{MAKEHUMAN}/hats03.html"),
              ("Tactical Flashlight", "tevy", "CC0-1.0", "https://tevy.dev/models/tactical-flashlight")),
    "shopkeeper": (AFRICAN,
                   ("Male shirt untucked bd1", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/shirts02.html"),
                   ("Male trousers 2", "Mindfront", "CC-BY-4.0", f"{MAKEHUMAN}/pants02.html"),
                   ("Male flip flop sandals 1", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/shoes02.html")),
    "student-phone": (("Indian female enhanced (skin)", "CutOff3D", "CC0-1.0", f"{MAKEHUMAN}/skins01.html"),
                      ("Lara hair", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/hair02.html"),
                      ("Mycenaean tunic", "WDG", "CC0-1.0", f"{MAKEHUMAN}/dress01.html"),
                      ("Female tight jeans", "punkduck", "CC-BY-4.0", f"{MAKEHUMAN}/pants02.html"),
                      ("Flatshoe plain 1", "Elvaerwyn", "CC-BY-4.0", f"{MAKEHUMAN}/shoes02.html"),
                      ("Smartphone", "smallbigsquare", "CC0-1.0", "https://poly.pizza/m/4DRZmTs3jq")),
    "student-strap": (AFRICAN,
                      ("Male polo shirt", "namuhekam", "CC0-1.0", f"{MAKEHUMAN}/shirts01.html"),
                      ("Male classic jeans", "punkduck", "CC-BY-4.0", f"{MAKEHUMAN}/pants02.html"),
                      ("Tennis shoes", "punkduck", "CC-BY-4.0", f"{MAKEHUMAN}/shoes02.html"),
                      ("Grey backpack", "kj3987", "CC-BY-4.0", "https://sketchfab.com/3d-models/e00d974c4e994e76a8f69e7e3fdf0a30")),
}


def labels(folder):
    """Paint the invented agency's badges and the moustache strands."""
    from PIL import Image, ImageDraw, ImageFont

    font = lambda size: ImageFont.truetype("arialbd.ttf", size)

    def centred(draw, xy, text, size, fill):
        draw.text(xy, text, font=font(size), fill=fill, anchor="mm")

    badge = Image.new("RGB", (512, 576), (14, 20, 44))
    draw = ImageDraw.Draw(badge)
    draw.rounded_rectangle((14, 14, 498, 562), 60, outline=(205, 168, 70), width=16)
    draw.polygon([(256, 130), (356, 170), (340, 320), (256, 390), (172, 320), (156, 170)], fill=(160, 30, 32), outline=(225, 195, 110))
    draw.ellipse((216, 205, 296, 285), fill=(225, 195, 110))
    centred(draw, (256, 80), "NAKSHAK", 78, (235, 222, 190))
    centred(draw, (256, 470), "SECURITY", 78, (235, 222, 190))
    badge.save(folder / "arm-badge.png")
    plate = Image.new("RGB", (512, 128), (18, 18, 20))
    draw = ImageDraw.Draw(plate)
    draw.rectangle((5, 5, 506, 122), outline=(190, 190, 185), width=5)
    centred(draw, (256, 66), "B. TIWARI", 82, (240, 240, 235))
    plate.save(folder / "name-plate.png")
    cap = Image.new("RGB", (256, 288), (18, 22, 33))
    draw = ImageDraw.Draw(cap)
    draw.polygon([(128, 20), (236, 66), (216, 200), (128, 268), (40, 200), (20, 66)], fill=(176, 140, 62), outline=(230, 205, 130))
    draw.polygon([(128, 50), (206, 84), (192, 186), (128, 236), (64, 186), (50, 84)], fill=(120, 26, 28))
    centred(draw, (128, 138), "NS", 76, (235, 215, 150))
    cap.save(folder / "cap-badge.png")

    rng = random.Random(7)
    strands = Image.new("LA", (1024, 256), (90, 0))
    draw = ImageDraw.Draw(strands)
    for _ in range(1250):
        u = rng.uniform(-.5, .5)
        x, y = 512 + u * 960, 40 + rng.random() ** .8 * 110
        length = rng.uniform(45, 95) * (1 - abs(u) * .5)
        lean = u * 1.5 + rng.uniform(-.18, .18)
        if abs(u) < .018 or rng.random() < max(0, abs(u) - .40) * 9:
            continue
        ends = [(x + length * t * lean, y + length * t * (1 - .25 * abs(lean) * t)) for t in (0, .5, 1)]
        draw.line(ends, fill=(rng.randrange(40, 200), 255), width=rng.choice((2, 3, 3)))
    strands.convert("RGBA").save(folder / "moustache.png")


def encode(name):
    """Turn the baked PNG maps into the shipped WebP set."""
    from PIL import Image

    for key, size, quality in (("colour", 2048, 88), ("normal", 2048, 84), ("surface", 1024, 82)):
        path = OUT / f"{name}-{key}.png"
        with Image.open(path) as image:
            image = image.convert("RGBA" if key == "colour" else "RGB")
            if size != image.width:
                image = image.resize((size, size), Image.Resampling.LANCZOS)
            image.save(path.with_suffix(".webp"), quality=quality, method=5, exact=True)
        path.unlink()


def build(people):
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        labels(Path(folder))
        try:
            blender(ROOT / "tools" / "people_blender.py", SRC / "people", OUT, folder, *people)
        finally:
            for name in people:
                if all((OUT / f"{name}-{key}.png").exists() for key in MAPS):
                    encode(name)


def read(name, folder=OUT):
    """Load one shipped person and fail on anything the game could not draw."""
    data = json.loads((folder / f"{name}.babylon").read_text(encoding="utf-8"))
    [skeleton] = data["skeletons"]
    assert {r["name"] for r in skeleton["ranges"]} == CLIPS, f"{name}: clips"
    assert .6 < skeleton["metadata"]["walkSpeed"] < 1.8, f"{name}: walk speed"
    bones = len(skeleton["bones"])
    for mesh in data["meshes"]:
        count = len(mesh["positions"]) // 3
        assert len(mesh["matricesWeights"]) == len(mesh["matricesIndices"]) == count * 4, f"{name}: influences"
        assert max(mesh["indices"]) < count and max(mesh["matricesIndices"]) < bones
        assert all(math.isfinite(v) for v in mesh["positions"])
    files = [folder / f"{name}.babylon", *(folder / f"{name}-{key}.webp" for key in MAPS)]
    size = sum(f.stat().st_size for f in files)
    faces = sum(len(m["indices"]) for m in data["meshes"]) // 3
    assert faces <= 17_000, f"{name}: {faces:,} triangles"
    return dict(triangles=faces, bytes=size, speed=skeleton["metadata"]["walkSpeed"], files=files)


def check(people):
    for name in people:
        info = read(name)
        glb = (OUT / f"{name}.glb").read_bytes()
        length = struct.unpack_from("<I", glb, 12)[0]
        document = json.loads(glb[20:20 + length])
        assert struct.unpack_from("<4sII", glb) == (b"glTF", 2, len(glb)) and len(glb) < 4_000_000, f"{name}: {len(glb):,} byte GLB"
        assert not any("JOINTS_1" in p["attributes"] for m in document["meshes"] for p in m["primitives"])
        assert {c["name"] for c in document["animations"]} == CLIPS
        print(f"{name}: {info['triangles']:,} triangles, game files {info['bytes']:,} bytes, "
              f"GLB {len(glb):,} bytes, walks {info['speed']} m/s")


def shots(people, folder, views, timing=False):
    """Photograph people.html in Edge, on the renderer the game uses."""
    from PIL import Image
    from playwright.sync_api import sync_playwright

    folder.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                               "--port", str(PORT), "--strictPort"], cwd=ROOT, stdout=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                with urlopen(f"http://127.0.0.1:{PORT}/people.html", timeout=.5):
                    break
            except OSError:
                time.sleep(.25)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True, args=["--force_high_performance_gpu"])
            page = browser.new_page(viewport={"width": 560, "height": 760})
            errors, rows = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            for name in people:
                page.goto(f"http://127.0.0.1:{PORT}/people.html?person={name}&bare", wait_until="domcontentloaded")
                page.wait_for_function("window.people?.ready || window.people?.error", timeout=60000)
                assert not page.evaluate("window.people.error") and not errors, errors or page.evaluate("window.people.error")
                frames = []
                for label, view, clip, at in views:
                    page.evaluate("v => window.people.still(...v)", [view, clip, at])
                    page.wait_for_timeout(120)
                    frame = Image.open(io.BytesIO(page.screenshot(type="png"))).convert("RGB")
                    frame.save(folder / f"{name}-{label}.jpg", quality=92)
                    frames.append(frame.resize((280, 380), Image.Resampling.LANCZOS))
                rows.append(frames)
            sheet = Image.new("RGB", (280 * len(views), 380 * len(rows)))
            for y, row in enumerate(rows):
                for x, frame in enumerate(row):
                    sheet.paste(frame, (x * 280, y * 380))
            sheet.save(folder / "sheet.jpg", quality=92)
            if timing:
                page.set_viewport_size({"width": 1920, "height": 1080})
                result = {name: {label: page.evaluate("v => window.people.time(...v)", [name, soft])
                                 for label, soft in (("softSkin", True), ("plainSkin", False))} for name in people}
                result["renderer"] = page.evaluate("window.people.renderer()")
                (OUT / "timing.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
                print(json.dumps(result, indent=2))
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=8)


VIEWS = [("front", "front", "idle", 0), ("side", "side", "idle", 0), ("back", "back", "idle", 0),
         ("face", "face", "idle", 0), ("face-quarter", "face-quarter", "idle", 0), ("habit", "quarter", "habit", .25),
         ("walk-1", "side", "walk", 0), ("walk-2", "side", "walk", .25), ("walk-3", "side", "walk", .5),
         ("walk-4", "front", "walk", .75)]


def ship(people):
    """Copy the baked people into the game and rewrite only their rows of the asset register."""
    PUBLIC.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in people:
        info = read(name)
        for path in info["files"]:
            data = path.read_bytes()
            target = PUBLIC / path.name
            target.write_bytes(data)
            if path.suffix != ".webp":
                continue
            sources = [dict(title=t, author=a, license=l, url=u) for t, a, l, u in (*COMMON, *PARTS[name])]
            rows.append(dict(
                name=path.stem, channel="character map", person=name,
                authors={s["author"]: s["title"] for s in sources}, source="tools/people.py", license="CC-BY-4.0",
                underlyingSources=sources, attribution=True, redistribution=True, originalBytes=len(data),
                shippedBytes=len(data), resolution="1024px" if path.stem.endswith("surface") else "2048px", chapter="",
                path=target.relative_to(ROOT).as_posix(),
                modifications="Garments and skins recoloured, reduced and combined on one baked atlas.",
                sha256=hashlib.sha256(data).hexdigest()))
    manifest = ROOT / "docs" / "assets.json"
    with file_lock("asset-manifest"):
        document = json.loads(manifest.read_text(encoding="utf-8"))
        document["assets"] = [a for a in document["assets"] if a.get("person") not in people] + rows
        draft = manifest.with_suffix(".people.tmp")
        draft.write_text(json.dumps(document, indent=2), encoding="utf-8")
        draft.replace(manifest)
    print(f"shipped {', '.join(people)}: {len(rows)} register rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "look", "time", "check", "ship"))
    parser.add_argument("people", nargs="*", default=NAMES)
    parser.add_argument("--round", default="draft")
    args = parser.parse_args()
    unknown = set(args.people) - set(NAMES)
    if unknown:
        parser.error(f"unknown people: {', '.join(sorted(unknown))}")
    if args.command == "build":
        build(args.people)
    elif args.command == "look":
        shots(args.people, OUT / f"round-{args.round}", VIEWS)
    elif args.command == "time":
        with tempfile.TemporaryDirectory() as folder:
            shots(args.people, Path(folder), VIEWS[:1], timing=True)
    elif args.command == "check":
        check(args.people)
    else:
        ship(args.people)


if __name__ == "__main__":
    main()
