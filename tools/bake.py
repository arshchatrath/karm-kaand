"""Path trace the bounced light of the static classroom into public/room-light.*

Usage: python tools/bake.py [size] [samples]   (2048 64 is a quick preview). Builds before and after.
Needs Blender; set BLENDER if it is not in the default folder.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
from functools import partial

from PIL import Image
from playwright.sync_api import sync_playwright

import smoke

ROOT = smoke.ROOT
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
SKIP = {"room-contact", "room-outside", "room-glow", "room-scribble", "room-street"}

EXPORT = """() => {
  const scene = window.__cam.getScene()
  const hash = p => { let h = 2166136261; for (let i = 0; i < p.length; i++) h = Math.imul(h ^ Math.round(p[i] * 1000), 16777619); return h >>> 0 }
  return scene.meshes.filter(m => m.name.startsWith('room-')).map(m => {
    const p = m.getVerticesData('position')
    return { name: m.name, signature: hash(p), positions: Array.from(p), normals: Array.from(m.getVerticesData('normal')),
      uvs: Array.from(m.getVerticesData('uv')), colors: Array.from(m.getVerticesData('color')), indices: Array.from(m.getIndices()),
      image: m.material.albedoTexture?.name ?? null }
  })
}"""


def expose_camera(route):
    response = route.fetch()
    body = re.sub(r"new ([\w$]+)\(([\"'`])scout\2", r"window.__cam=new \1(\2scout\2", response.text())
    route.fulfill(response=response, body=body)


def export_room() -> list[dict]:
    server = smoke.AssetServer(("127.0.0.1", 0), partial(smoke.Handler, directory=str(smoke.DIST)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True, args=["--force_high_performance_gpu"])
        page = browser.new_page()
        page.route("**/*.js", expose_camera)
        # An already baked room has split vertices; bake from the original mesh.
        page.route("**/room-light.json", lambda route: route.abort())
        page.goto(f"http://127.0.0.1:{server.server_port}/index.html?quality=base")
        page.wait_for_function("document.body.dataset.ready && window.__cam", timeout=60_000)
        meshes = page.evaluate(EXPORT)
        browser.close()
    server.shutdown()
    return meshes


def build():
    # The bake reads the built game, so a stale dist would bake the wrong room.
    subprocess.run("npm run build", shell=True, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)


def main():
    size, samples = (int(n) for n in (sys.argv[1:] + ["4096", "768"][len(sys.argv) - 1:]))
    build()
    meshes = export_room()
    for m in meshes:
        m["bake"] = m["name"] not in SKIP
        file = ROOT / "public" / Path(m["image"] or "none").name
        m["image"] = str(file) if file.is_file() else None
    with tempfile.TemporaryDirectory() as tmp:
        job = Path(tmp, "job.json")
        job.write_text(json.dumps({"meshes": meshes, "size": size, "samples": samples}))
        subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                        str(ROOT / "tools" / "bake_blender.py"), "--", tmp], check=True)
        image = Image.open(Path(tmp, "light.png")).convert("RGB")
        image.save(ROOT / "public" / "room-light.webp", quality=92, method=6)
        for name in ("room-light.json", "room-light.bin"):
            (ROOT / "public" / name).write_bytes(Path(tmp, name).read_bytes())
    data = (ROOT / "public" / "room-light.webp").read_bytes()
    manifest = ROOT / "docs" / "assets.json"
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    doc["assets"] = [a for a in doc["assets"] if a["path"] != "public/room-light.webp"] + [dict(
        name="room-light", channel="lightmap", authors={"Project": "Path traced with tools/bake.py"},
        source="tools/bake.py", license="project-original", underlyingLicense="CC0-1.0", attribution=False,
        redistribution=True, originalBytes=len(data), shippedBytes=len(data), resolution=f"{size}px", chapter="01",
        path="public/room-light.webp", modifications="none", sha256=hashlib.sha256(data).hexdigest())]
    manifest.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    build()
    print("BAKED", size, samples, len(data))


if __name__ == "__main__":
    main()
