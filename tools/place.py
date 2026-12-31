"""Build, inspect and bake places through a shared Blender process lock."""
import argparse
from contextlib import contextmanager, nullcontext, suppress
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


def graphics_room(limit=3200, patience=900):
    """Wait until the other lane leaves room on the 6 GB card: Windows crashed when it filled up."""
    end = time.time() + patience
    while time.time() < end:
        try:
            used = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20)
            if used.returncode or int(used.stdout.split()[0]) < limit:
                return
        except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
            return  # no such card here
        time.sleep(3)
    raise RuntimeError(f"The graphics card stayed above {limit} MB for {patience} s")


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
            if name in ("blender", "build", "bake"):
                graphics_room()
            yield
    finally:
        leave()


def blender(script, *args, blend=None):
    command = [BLENDER, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1"]
    if blend is not None:
        command.append(str(blend))
    command.extend(("--python", str(script), "--", *map(str, args)))
    # Three lanes: one long bake, one build, and "blender" for pictures and game checks started by other scripts.
    with fair_lock("bake" if Path(script).name == "coaching_export.py" else "build"):
        subprocess.run(command, check=True, cwd=ROOT)


def publish_bake(targets):
    """Stage every file on the target drive. Restore prior files on a failed replacement."""
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".bake-") as folder:
        base = Path(folder)
        staged, backups = {}, {}
        for i, (path, data) in enumerate(targets.items()):
            if path.exists():
                backup = base / f"{i}.before"
                backup.write_bytes(path.read_bytes())
                backups[path] = backup
            if data is not None:
                draft = base / f"{i}.after"
                draft.write_bytes(data)
                staged[path] = draft
        changed = []
        try:
            for path in targets:
                if path in staged:
                    staged[path].replace(path)
                else:
                    path.unlink(missing_ok=True)
                changed.append(path)
        except OSError:
            for path in reversed(changed):
                if path in backups:
                    backups[path].replace(path)
                else:
                    path.unlink(missing_ok=True)
            raise


def ship(prefix, size, samples, *, blend=None, source=None, chapter=""):
    """Bake a saved scene and write its version 1 files and texture credits."""
    from PIL import Image

    blend = blend or SRC / "places" / f"{prefix}.blend"
    source = source or f"tools/places/{prefix}.py"
    persistent = os.environ.get("KARM_BAKE_STAGE")
    parent = Path(persistent) if persistent else None
    if parent:
        parent.mkdir(parents=True, exist_ok=True)
    stage = nullcontext(parent / prefix) if parent else tempfile.TemporaryDirectory()
    with stage as folder:
        tmp = Path(folder)
        tmp.mkdir(parents=True, exist_ok=True)
        blender(ROOT / "tools" / "coaching_export.py", tmp, size, samples, prefix, blend=blend)
        info = json.loads((tmp / f"{prefix}.json").read_text(encoding="utf-8"))
        sources_file = tmp / "sources.json"
        credits = json.loads(sources_file.read_text(encoding="utf-8")) if sources_file.exists() else {}
        sources = credits.get("sources", [])
        chapter = chapter or credits.get("chapter", "")
        licenses = ", ".join(sorted({item["license"] for item in sources}))
        shipped_names = [f"{prefix}.bin", *(entry["texture"] for entry in info["parts"]), f"{prefix}.json"]
        widths = {}
        budget = 23_000_000 if prefix.removesuffix("-night") == "junkyard" else 12_600_000
        for quality in (90, 86, 82, 78, 74):  # a bake is too slow to throw away over a few hundred kilobytes
            for entry in info["parts"]:
                with Image.open(tmp / f"{entry['name']}.png") as image:
                    widths[entry["name"]] = image.width
                    image.convert("RGB").save(tmp / entry["texture"], quality=quality, method=5)
            size_bytes = sum((tmp / name).stat().st_size for name in shipped_names)
            print("QUALITY", quality, f"{size_bytes:,} bytes", flush=True)
            if prefix.removesuffix("-night") == "exterior" or size_bytes <= budget:
                break
        else:
            raise ValueError(f"{prefix}: bake exceeds {budget:,} bytes ({size_bytes:,} bytes)")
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
            doc["assets"] = [asset for asset in doc["assets"] if asset not in old] + rows
            targets = {ROOT / "public" / name: (tmp / name).read_bytes() for name in shipped_names}
            targets[manifest] = (json.dumps(doc, indent=2) + "\n").replace("\n", os.linesep).encode("utf-8")
            new_paths = {row["path"] for row in rows}
            for asset in old:
                if asset["path"] not in new_paths:
                    targets[ROOT / asset["path"]] = None
            publish_bake(targets)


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
