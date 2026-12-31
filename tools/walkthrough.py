"""Walk a camera through the game's own places and photograph every step for the website's scroll walkthrough.

Needs `npx vite --port 5199` running.
  python tools/walkthrough.py look  <leg> [step]       contact sheet in qa/walkthrough/<leg>.jpg
  python tools/walkthrough.py shoot <leg> [tall]       full frames in qa/walkthrough/<leg>[-tall]/
"""
import io
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "walkthrough"
# Each stop: frame, x, eye height, z, yaw, pitch, field of view. Yaw 0 looks along +z.
LEGS = {
    "street": dict(scene="street", frames=120, stops=[
        (0, -11.5, 2.6, -25.2, .42, -.07, .92), (26, -8.2, 1.9, -21.4, .5, -.07, .9), (50, -3.6, 1.6, -17.2, .62, -.03, .86),
        (70, -1.7, 1.58, -14.6, .7, .03, .82), (86, -2.3, 1.58, -13.4, .25, 0, .84), (102, -2.95, 1.6, -11.6, 0, 0, .86), (119, -2.95, 1.6, -9.2, 0, 0, .8)]),
    "class": dict(scene="classroom", frames=130, stops=[
        (0, 4.55, 1.6, 4.6, -1.5, 0, .95), (22, 3.5, 1.6, 4.4, -1.75, .03, .95), (44, 1.4, 1.58, 3.7, -2.7, .05, .95),
        (66, .1, 1.55, 1.2, -3.1, .02, .92), (84, .1, 1.55, -1.9, -3.1, 0, .82), (96, 0, 1.52, -2.4, -2.95, .04, .84), (112, -.9, 1.4, -2.8, -2.0, .14, .84), (129, -1.7, 1.3, -3.2, -1.45, .2, .72)]),
    "office": dict(scene="office", frames=70, stops=[
        (0, -13.4, 1.6, 0, 1.571, 0, .85), (35, -6, 1.58, 0, 1.571, 0, .85), (69, 2, 1.55, 0, 1.571, 0, .85)]),
}
# The newer cast stands in for the placeholder people. Their shirts are already their own, so no dye.
RECAST = {"guard": "corrupt-guard", "student-phone": "student-morning", "student-strap": "student-evening"}


def path(leg):
    """Smooth through every stop: monotone cubic, so the camera never swings past one."""
    import numpy as np
    stops = np.array(leg["stops"], float)
    t, v = stops[:, 0], stops[:, 1:]
    h = np.diff(t)[:, None]
    slope = np.diff(v, axis=0) / h
    m = np.vstack([slope[:1] * 0, np.where(slope[:-1] * slope[1:] > 0, 2 * slope[:-1] * slope[1:] / np.where(slope[:-1] + slope[1:] == 0, 1, slope[:-1] + slope[1:]), 0), slope[-1:]])
    m[0] = slope[0]
    out = []
    for f in range(leg["frames"]):
        i = min(int(np.searchsorted(t, f, side="right")) - 1, len(t) - 2)
        s = (f - t[i]) / (t[i + 1] - t[i])
        w = t[i + 1] - t[i]
        out.append(((2 * s**3 - 3 * s**2 + 1) * v[i] + (s**3 - 2 * s**2 + s) * w * m[i] + (3 * s**2 - 2 * s**3) * v[i + 1] + (s**3 - s**2) * w * m[i + 1]).tolist())
    return out


def game(route):
    reply = route.fetch()
    route.fulfill(response=reply, body=reply.text().replace("scene.executeWhenReady(", "window.__s={scene,engine,anchor:camera};scene.executeWhenReady("))


def cast(route):
    reply = route.fetch()
    text = reply.text()
    head, tail = text.split("const BUSY", 1) if "const BUSY" in text else (text, "")
    import re
    for old, new in RECAST.items():
        head = re.sub(r"\{ person: '%s'(?!, police)([^}]*)\}" % old, lambda m: "{ person: '%s'%s}" % (new, re.sub(r", (dye|build): \[[^\]]*\]", "", m[1])), head)
    head = head.replace("export const casts = {", "export const casts = { office: [{ person: 'office-guard', at: [5.5, .5], facing: [-6, 0], light: [.5, .56, .6] }],")
    route.fulfill(response=reply, body=head + ("const BUSY" + tail if tail else ""))


def settled(page):
    """People arrive after the place, some late: wait until nobody new has come for six seconds."""
    page.wait_for_function("()=>{const n=__s.scene.skeletons.length,t=performance.now();if(n!==window.__n){window.__n=n;window.__t=t}return n&&t-window.__t>6000}", timeout=60_000, polling=250)


SETUP = """()=>{
  const {scene,engine,anchor}=__s
  engine.stopRenderLoop(); engine.getDeltaTime=()=>1000/30; scene.useConstantAnimationDeltaTime=true
  const view=scene.activeCamera; let now
  scene.onBeforeRenderObservable.add(()=>{ if(!now) return
    const [x,y,z,yaw,pitch,fov]=now
    scene.getTransformNodeByName('Kabir')?.setEnabled(false)
    view.position.set(x,y,z); view.rotation.set(pitch,yaw,0); view.fov=innerHeight>innerWidth?fov*1.12:fov })
  engine.setHardwareScalingLevel(.5); engine.resize()
  window.__go=async(p,n)=>{ now=p; anchor.position.set(p[0],1.6,p[2]); anchor.rotation.set(p[4],p[3],0)
    for(let i=0;i<n;i++) scene.render()
    await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))); scene.render() }
}"""


def main():
    mode, name, *rest = sys.argv[1:]
    leg = LEGS[name]
    points = path(leg)
    tall = "tall" in rest
    size = dict(width=1280, height=720) if mode == "look" else dict(width=720, height=1280) if tall else dict(width=1600, height=900)
    step = int(rest[0]) if mode == "look" and rest else 10 if mode == "look" else 2 if tall else 1
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True, args=["--force_high_performance_gpu"])
        page = browser.new_page(viewport=size)
        page.on("pageerror", lambda e: print("ERR", str(e)[:300]))
        page.on("console", lambda m: "left out" in m.text and print(m.text[:300]))
        page.add_init_script("for(const [m,progress] of [['house',5],['junkyard',3],['office',6]])localStorage.setItem('margin.mission.'+m,JSON.stringify({version:1,progress,checkpoint:-1,done:true}))")
        page.route("**/src/main.js*", game)
        page.route("**/src/cast.js*", cast)
        page.goto(f"http://localhost:5199/index.html?scene={leg['scene']}")
        page.wait_for_function("document.body.dataset.ready&&window.__s", timeout=60_000)
        settled(page) if name != "class" else page.wait_for_timeout(6000)
        page.add_style_tag(content="body>*:not(canvas){display:none!important}")
        page.evaluate(SETUP)
        page.add_script_tag(path=str(ROOT / "tools/masks.js"))
        print(page.evaluate("first=>__maskEveryone(__s.scene,first)", 7 if name == "office" else 0), flush=True)  # no pattern worn twice
        page.evaluate("p=>__go(p,45)", points[0])
        folder = OUT / (name + ("-tall" if tall else ""))
        folder.mkdir(parents=True, exist_ok=True)
        chosen = [*range(0, len(points), step)]
        if chosen[-1] != len(points) - 1:
            chosen.append(len(points) - 1)
        sheet = Image.new("RGB", (1600, 226 * ((len(chosen) + 3) // 4)))
        started = time.time()
        for i, f in enumerate(chosen):
            page.evaluate("([p,n])=>__go(p,n)", [points[f], 3 if mode == "look" else 1])
            shot = page.screenshot(type="png")
            if mode == "look":
                sheet.paste(Image.open(io.BytesIO(shot)).convert("RGB").resize((400, 225)), (i % 4 * 400, i // 4 * 226))
                ImageDraw.Draw(sheet).text((i % 4 * 400 + 5, i // 4 * 226 + 4), str(f), fill="yellow")
            else:
                (folder / f"{i:03d}.png").write_bytes(shot)
        if mode == "look":
            sheet.save(OUT / f"{name}.jpg", quality=90)
        print(name, len(chosen), "frames in", round(time.time() - started), "s")
        browser.close()


if __name__ == "__main__":
    main()
