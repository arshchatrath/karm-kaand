"""Build, inspect and bake places through a shared Blender process lock."""
import argparse
from contextlib import contextmanager, suppress
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")


@contextmanager
def file_lock(name):
    """The OS releases this lock when the owning process closes or dies."""
    with (Path(tempfile.gettempdir()) / f"karm-kaand-{name}.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            while True:
                lock.seek(0)
                try:
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as error:
                    if error.errno not in (errno.EACCES, errno.EAGAIN):
                        raise
                    time.sleep(.25)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def try_lock(file):
    try:
        if os.name == "nt":
            import msvcrt

            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        if error.errno not in (errno.EACCES, errno.EAGAIN):
            raise
        return False
    return True


def waiting(ticket):
    """Whether a live process still holds this ticket; a dead one is removed."""
    try:
        with ticket.open("r+b") as file:
            if not try_lock(file):
                return True
        ticket.unlink()
    except FileNotFoundError:
        pass
    except PermissionError:  # Windows: its owner is closing it right now.
        return True
    return False


@contextmanager
def fair_lock(name):
    """file_lock, first come first served; older code still meets us at the main lock."""
    folder = Path(tempfile.gettempdir())
    # The gate stops anyone taking a new ticket for a dead one before it is locked.
    with file_lock(f"{name}-gate"):
        mine = folder / f"karm-kaand-{name}-{time.time_ns()}-{os.getpid()}.ticket"
        held = mine.open("xb")
        try_lock(held)

    def leave():
        held.close()
        with suppress(OSError):  # Someone is reading it; they will remove it.
            mine.unlink()

    try:
        while True:
            with file_lock(f"{name}-gate"):
                ahead = any(waiting(ticket) for ticket in sorted(folder.glob(f"karm-kaand-{name}-*.ticket")) if ticket.name < mine.name)
            if not ahead:
                break
            time.sleep(.25)
        with file_lock(name):
            leave()
            yield
    finally:
        leave()


def blender(script, *args, blend=None):
    command = [BLENDER, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1"]
    if blend is not None:
        command.append(str(blend))
    command.extend(("--python", str(script), "--", *map(str, args)))
    with fair_lock("blender"):
        subprocess.run(command, check=True, cwd=ROOT)


def ship(prefix, size, samples, *, blend=None, source=None, chapter=""):
    """Bake a saved scene and write its version 1 files and texture credits."""
    from PIL import Image

    blend = blend or SRC / "places" / f"{prefix}.blend"
    source = source or f"tools/places/{prefix}.py"
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        blender(ROOT / "tools" / "coaching_export.py", tmp, size, samples, prefix, blend=blend)
        info = json.loads((tmp / f"{prefix}.json").read_text(encoding="utf-8"))
        sources_file = tmp / "sources.json"
        credits = json.loads(sources_file.read_text(encoding="utf-8")) if sources_file.exists() else {}
        sources = credits.get("sources", [])
        chapter = chapter or credits.get("chapter", "")
        licenses = ", ".join(sorted({item["license"] for item in sources}))
        shipped_names = [f"{prefix}.bin", *(entry["texture"] for entry in info["parts"]), f"{prefix}.json"]
        widths = {}
        for quality in (90, 86, 82):  # a bake is too slow to throw away over a few hundred kilobytes
            for entry in info["parts"]:
                with Image.open(tmp / f"{entry['name']}.png") as image:
                    widths[entry["name"]] = image.width
                    image.convert("RGB").save(tmp / entry["texture"], quality=quality, method=5)
            size_bytes = sum((tmp / name).stat().st_size for name in shipped_names)
            print("QUALITY", quality, f"{size_bytes:,} bytes", flush=True)
            if prefix == "exterior" or size_bytes <= 12_000_000:
                break
        else:
            raise ValueError(f"{prefix}: bake exceeds 12 MB ({size_bytes:,} bytes)")
        rows = []
        for entry in info["parts"]:
            name, texture = entry["name"], entry["texture"]
            data = (tmp / texture).read_bytes()
            rows.append(dict(
                name=f"{prefix}-{name}", channel="baked light", place=prefix,
                authors={"Project": f"Path traced from {source}"}, source=source,
                license="project-original", underlyingLicense=licenses or "CC-BY-4.0, CC0-1.0, Fab Standard License",
                attribution=True, redistribution=False, originalBytes=len(data), shippedBytes=len(data),
                resolution=f"{widths[name]}px", chapter=chapter, path=f"public/{texture}", modifications="none",
                sha256=hashlib.sha256(data).hexdigest(),
            ))
        if sources:
            for row in rows:
                row["underlyingSources"] = sources
        manifest = ROOT / "docs" / "assets.json"
        with file_lock("asset-manifest"):
            doc = json.loads(manifest.read_text(encoding="utf-8"))
            old = [asset for asset in doc["assets"] if asset["channel"] == "baked light"
                   and (asset.get("place") == prefix or
                        asset.get("place") is None and prefix == "exterior" and asset["source"] == "tools/coaching.py")]
            for name in shipped_names:
                (ROOT / "public" / name).write_bytes((tmp / name).read_bytes())
            new_paths = {row["path"] for row in rows}
            for asset in old:
                if asset["path"] not in new_paths:
                    (ROOT / asset["path"]).unlink(missing_ok=True)
            doc["assets"] = [asset for asset in doc["assets"] if asset not in old] + rows
            with tempfile.NamedTemporaryFile(dir=manifest.parent, delete=False, mode="w", encoding="utf-8") as draft:
                json.dump(doc, draft, indent=2)
            draft_path = Path(draft.name)
            try:
                draft_path.replace(manifest)
            finally:
                draft_path.unlink(missing_ok=True)


def render_views(prefix, views):
    import bpy
    from mathutils import Vector

    scene = bpy.context.scene
    camera = scene.camera
    if camera is None:
        camera = bpy.data.objects.new("Place camera", bpy.data.cameras.new("Place camera"))
        scene.collection.objects.link(camera)
        scene.camera = camera
    out = ROOT / "qa" / "places"
    out.mkdir(parents=True, exist_ok=True)
    scene.render.engine = "CYCLES"
    from coaching_export import configure_cycles

    configure_cycles(scene, 24)
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    if isinstance(views, dict):
        views = [(name, *view) for name, view in views.items()]
    for name, at, target, lens in views:
        camera.location, camera.data.lens = at, lens
        camera.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out / f"{prefix}-{name}.jpg")
        bpy.ops.render.render(write_still=True)


def run_scene(mode, prefix):
    import runpy

    import bpy

    sys.path.insert(0, str(ROOT / "tools"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    script = ROOT / "tools" / "places" / f"{prefix}.py"
    namespace = runpy.run_path(str(script), run_name="__main__")
    if mode == "look":
        render_views(prefix, namespace["VIEWS"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for name in ("build", "look", "ship"):
        command = commands.add_parser(name)
        command.add_argument("prefix")
        if name == "ship":
            command.add_argument("size", type=int)
            command.add_argument("samples", type=int)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_-]*", args.prefix):
        parser.error("prefix must start with a lowercase letter and contain only lowercase letters, digits, hyphens or underscores")
    if args.mode == "ship":
        if args.size < 16 or args.samples < 1:
            parser.error("ship needs a texture size of at least 16 and positive samples")
        ship(args.prefix, args.size, args.samples)
    else:
        blender(Path(__file__).resolve(), args.mode, args.prefix)


if __name__ == "__main__":
    if "--" in sys.argv:
        run_scene(*sys.argv[sys.argv.index("--") + 1:])
    else:
        main()
