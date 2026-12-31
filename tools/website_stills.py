"""Retake the website's three stills that show people, masks on. Needs `npx vite --port 5199` running.

  python tools/website_stills.py          pictures in qa/website-stills/
  python tools/website_stills.py ship     also writes website/assets/*.webp
  Add a name (street, basti, first-date) to take only that one.
"""
import io
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

import walkthrough as walk

OUT = walk.ROOT / "qa/website-stills"
# name: scene, size, camera (x, y, z, yaw, pitch, field of view), first pattern, own patterns
SHOTS = {
    "street": ("street", (1120, 630), [-0.04, 1.6, -17.78, 0.461, 0.085, 0.8], 0, {}),
    "basti": ("basti", (1120, 630), [-27.05, 1.75, -4.42, -.07, 0, .95], 8, {}),
    "first-date": ("street&meet=ira", (784, 510), [4.87, 1.58, -14.0, -.2, .1, .47], 0, {"ira": "cheeks"}),
}


def game(route):
    reply = route.fetch()
    text = reply.text().replace("scene.executeWhenReady(", "window.__s={scene,engine,anchor:camera};scene.executeWhenReady(")
    route.fulfill(response=reply, body=text.replace("params.delete('meet')", "void 0"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True, args=["--force_high_performance_gpu"])
        for name, (scene, (w, h), view, first, own) in SHOTS.items():
            if set(sys.argv) & set(SHOTS) and name not in sys.argv:
                continue
            page = browser.new_page(viewport=dict(width=w, height=h))
            page.on("pageerror", lambda e: print("ERR", str(e)[:300]))
            page.route("**/src/main.js*", game)
            page.goto(f"http://localhost:5199/index.html?scene={scene}")
            page.wait_for_function("document.body.dataset.ready&&window.__s", timeout=60_000)
            walk.settled(page)
            page.add_style_tag(content="body>*:not(canvas){display:none!important}")
            page.evaluate(walk.SETUP)
            page.add_script_tag(path=str(walk.ROOT / "tools/masks.js"))
            page.evaluate("v=>window.__view=v", view)
            print(name, page.evaluate("([first,own])=>__maskEveryone(__s.scene,first,own)", [first, own]))
            page.evaluate("p=>__go(p,45)", view)
            shot = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
            shot.save(OUT / f"{name}.png")
            if "ship" in sys.argv:
                shot.save(walk.ROOT / f"website/assets/{name}.webp", quality=82, method=6)
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
