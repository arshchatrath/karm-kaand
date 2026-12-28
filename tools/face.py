"""Prepare and photograph the local face study. Run from any directory."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import random
import struct
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "face"
SOURCE = Path("C:/dev/karm-assets/head-bearded/head-bearded.glb")
BASE = "http://127.0.0.1:5199"
SCALE = 0.027
DRAW = """async () => {
    const { scene, camera, engine } = window.faceStudy;
    engine.stopRenderLoop();
    const gl = document.querySelector('canvas').getContext('webgl2');
    const pixel = new Uint8Array(4), samples = [], angle = camera.alpha;
    for (let i = 0; i < 120; i++) {
        camera.alpha = angle + 0.018 * Math.sin(i / 12);
        const start = performance.now();
        scene.render();
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
        samples.push(performance.now() - start);
        if (i % 10 === 9) await new Promise(resolve => setTimeout(resolve));
    }
    samples.sort((a, b) => a - b);
    const renderer = gl.getExtension('WEBGL_debug_renderer_info');
    return { size: [gl.drawingBufferWidth, gl.drawingBufferHeight],
        renderer: renderer && gl.getParameter(renderer.UNMASKED_RENDERER_WEBGL),
        median: samples[60], p95: samples[114] };
}"""


def read_glb(path):
    data = path.read_bytes()
    assert struct.unpack_from("<4sII", data) == (b"glTF", 2, len(data))
    length, kind = struct.unpack_from("<I4s", data, 12)
    assert kind == b"JSON" and length % 4 == 0
    binary_length, kind = struct.unpack_from("<I4s", data, 20 + length)
    binary = data[28 + length:]
    assert kind == b"BIN\0" and binary_length == len(binary) and binary_length % 4 == 0
    model = json.loads(data[20:20 + length])
    assert len(model["buffers"]) == 1
    assert all(v.get("byteOffset", 0) + v["byteLength"] <= len(binary)
               for v in model["bufferViews"])
    return model, binary


def prepare():
    import numpy as np
    from PIL import Image

    OUT.mkdir(parents=True, exist_ok=True)
    model, original = read_glb(SOURCE)
    # Scale the supplied head to about 29 cm, including its neck crop.
    # Its two source root rotations cancel apart from floating point noise.
    root = model["nodes"][model["scenes"][model.get("scene", 0)]["nodes"][0]]
    root["matrix"] = [value * SCALE if index < 12 else value
                      for index, value in enumerate(root["matrix"])]
    binary = bytearray()

    for view in model["bufferViews"]:
        start = view.get("byteOffset", 0)
        chunk = original[start:start + view["byteLength"]]
        image = next((entry for entry in model["images"]
                      if model["bufferViews"][entry["bufferView"]] is view), None)
        if image is not None:
            bitmap = Image.open(io.BytesIO(chunk))
            bitmap.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
            stream = io.BytesIO()
            if bitmap.mode == "RGBA" and bitmap.getchannel("A").getextrema()[0] < 255:
                # Preserve card coverage and the original transparent-edge RGB.
                bitmap.save(stream, "PNG", optimize=True)
            elif "normal" in view["name"] or "metallicRoughness" in view["name"]:
                bitmap.save(stream, "PNG", optimize=True)
            else:
                bitmap.convert("RGB").save(stream, "JPEG", quality=93, subsampling=0)
                image["mimeType"] = "image/jpeg"
            chunk = stream.getvalue()
        view.update(byteOffset=len(binary), byteLength=len(chunk))
        binary.extend(chunk)
        binary.extend(b"\0" * (-len(binary) % 4))

    model["buffers"][0]["byteLength"] = len(binary)
    metadata = json.dumps(model, separators=(",", ":")).encode()
    metadata += b" " * (-len(metadata) % 4)
    target = OUT / "head.glb"
    target.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, len(metadata) + len(binary) + 28,
                                   len(metadata), b"JSON") + metadata
                       + struct.pack("<I4s", len(binary), b"BIN\0") + binary)
    read_glb(target)

    # Packed Babylon detail texture: luma R, normal Y G, roughness B, normal X A.
    rng = random.Random(120)
    height = np.zeros((256, 256))
    for _ in range(1250):
        x, y = rng.randrange(256), rng.randrange(256)
        spread = rng.uniform(0.65, 1.7)
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                height[(y + dy) % 256, (x + dx) % 256] -= (
                    np.exp(-(dx * dx + dy * dy) / (2 * spread ** 2)) * rng.uniform(0.7, 1.0)
                )
    gx = np.roll(height, 1, axis=1) - np.roll(height, -1, axis=1)
    gy = np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)
    channels = (128 + 13 * height, 128 + 34 * gy, 128 - 22 * height, 128 + 34 * gx)
    detail = np.clip(np.stack(channels, axis=-1), 0, 255).astype(np.uint8)
    Image.fromarray(detail).save(OUT / "pores.webp", lossless=True, exact=True)
    credit = json.loads(SOURCE.with_name("source.json").read_text())
    credit.update(sourceSha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                  preparedSha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                  edits="Scaled to metres; optimized image storage; browser shader and lighting overrides.")
    (OUT / "source.json").write_text(json.dumps(credit, indent=2) + "\n")
    print(f"GLB container valid, {target.stat().st_size:,} bytes")


def capture(views, prefix):
    from PIL import Image
    from playwright.sync_api import sync_playwright

    server = subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                               "--port", "5199", "--strictPort"], cwd=ROOT)
    try:
        for _ in range(40):
            if server.poll() is not None:
                raise RuntimeError("Face study Vite server exited")
            try:
                with urlopen(f"{BASE}/face.html", timeout=0.3):
                    break
            except OSError:
                time.sleep(0.2)
        else:
            raise RuntimeError("Face study Vite server did not start")

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True,
                                                  args=["--force_high_performance_gpu"])
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            for view in views:
                if view == "timing":
                    page.set_viewport_size({"width": 1920, "height": 1080})
                page.goto(f"{BASE}/face.html?view={'close' if view == 'timing' else view}",
                          wait_until="domcontentloaded")
                page.wait_for_function("document.body.dataset.ready || document.body.dataset.error",
                                       timeout=23000)
                failure = page.locator("body").get_attribute("data-error")
                if failure or errors:
                    raise RuntimeError(f"Page smoke failed: {failure}, {errors}")
                page.wait_for_timeout(600)
                state = page.evaluate("window.faceStudy.status()")
                print(f"Page smoke passed ({view}): {state}", flush=True)
                if view == "timing":
                    result = page.evaluate(DRAW)
                    (OUT / "timing.json").write_text(json.dumps(result, indent=2) + "\n")
                    print(result, flush=True)
                else:
                    for _ in range(5):
                        jpg = page.screenshot(type="jpeg", quality=96, timeout=12000)
                        image = Image.open(io.BytesIO(jpg)).convert("RGB")
                        if max(high - low for low, high in image.getextrema()) > 40:
                            (OUT / f"{prefix}{view}.jpg").write_bytes(jpg)
                            break
                        page.wait_for_timeout(350)
                    else:
                        raise RuntimeError("Captured only a background after shader warm-up")
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)


def blender_check():
    sys.path.insert(0, str(ROOT / "tools"))
    from bake import BLENDER

    code = (
        "import bpy; "
        "bpy.ops.wm.read_factory_settings(use_empty=True); "
        "bpy.context.preferences.filepaths.save_version=0; "
        f"assert bpy.ops.import_scene.gltf(filepath={str(OUT / 'head.glb')!r}) == {{'FINISHED'}}; "
        "meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; "
        "assert len(meshes)==5; "
        "[(o.data.calc_loop_triangles()) for o in meshes]; "
        "print('blend-open PASS',[(o.name,len(o.data.loop_triangles),"
        "tuple(round(v,3) for v in o.dimensions)) for o in meshes]); "
        f"bpy.ops.wm.save_as_mainfile(filepath={str(OUT / 'inspection.blend')!r}); "
        f"assert bpy.ops.wm.open_mainfile(filepath={str(OUT / 'inspection.blend')!r}) == {{'FINISHED'}}"
    )
    subprocess.run([BLENDER, "--background", "--factory-startup", "--disable-autoexec",
                    "--python-exit-code", "1", "--python-expr", code], check=True, timeout=45)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--blender-check", action="store_true")
    parser.add_argument("--view", choices=("close", "three-quarter", "profile"), action="append")
    parser.add_argument("--prefix", default="")
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args()
    if args.prepare:
        prepare()
    if args.blender_check:
        blender_check()
    views = args.view or ([] if any((args.prepare, args.blender_check, args.timing))
                          else ["close", "three-quarter", "profile"])
    if args.timing:
        views.append("timing")
    if views:
        capture(views, args.prefix)
