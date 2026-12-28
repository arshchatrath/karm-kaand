"""Photograph the built classroom from fixed viewpoints into qa/angles/. Usage: python tools/angles.py [view ...]"""
from functools import partial
import math
import sys
import threading

from playwright.sync_api import sync_playwright

from bake import expose_camera
import smoke

OUT = smoke.ROOT / "qa" / "angles"
VIEWS = {  # x, y, z, yaw, pitch
    "front": (-.4, 1.56, -4.6, .06, .06),
    "back": (.3, 1.6, 4.3, math.pi, .08),
    "windows": (3.9, 1.65, -1.0, -math.pi / 2 + .35, .08),
    "door": (-3.9, 1.65, -1.5, math.pi / 2 - .5, .08),
    "corner": (4.2, 2.7, -5.2, -.65, .3),
    "desk": (0, 1.35, -1.6, -.45, .42),
    "bench": (-.55, 1.2, -1.15, -1.15, .42),
    "benchside": (0, .95, .1, -.95, .3),
    "outside": (-3.3, 1.6, -1.3, -1.5, -.04),
    "almirah": (2.2, 1.5, -2.9, 2.55, .1),
    "wall": (-2.6, 1.5, -4.4, -2.2, 0),
}
STREET = {
    "street": (-15, 1.6, -25, .55, -.2),
    "street-gate": (6.5, 1.6, -18.5, -.7, -.13),
    "street-spawn": (-9, 1.6, -21, .42, -.08),
    "street-across": (3, 1.6, -12, math.pi + .55, -.1),
    "street-left": (6, 1.6, -20, -math.pi / 2, -.04),
    "street-right": (-6, 1.6, -20, math.pi / 2, -.04),
    "street-bikes": (-2.2, 1.6, -17, -.45, .12),
    "street-masala": (-15.6, 1.6, -14.8, -.42, .1),
    "street-pots": (14.2, 1.6, -14.6, .48, .1),
    "street-chai": (.4, 1.6, -13.6, .55, .1),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    server = smoke.AssetServer(("127.0.0.1", 0), partial(smoke.Handler, directory=str(smoke.DIST)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True, args=["--force_high_performance_gpu"])
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.on("console", lambda m: m.type in ("error", "warning") and print("CONSOLE", m.text[:600]))
        page.route("**/*.js", expose_camera)
        wanted = sys.argv[1:] or [*VIEWS, *STREET]
        for views, query in ((VIEWS, ""), (STREET, "?scene=street")):
            names = [n for n in wanted if n in views]
            if not names:
                continue
            page.goto(f"http://127.0.0.1:{server.server_port}/index.html{query}")
            page.wait_for_function("document.body.dataset.ready && window.__cam", timeout=60_000)
            for name in names:
                page.evaluate("([x,y,z,yaw,pitch])=>{const c=window.__cam;c.position.set(x,y,z);c.rotation.set(pitch,yaw,0)}", views[name])
                smoke.frames(page, 30)
                page.screenshot(path=str(OUT / f"{name}.jpg"), type="jpeg", quality=90)
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
