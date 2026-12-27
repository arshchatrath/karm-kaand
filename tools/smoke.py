"""Browser smoke test of the built app: python tools/smoke.py (after npm run build).

Serves dist/ on an ephemeral localhost port, drives headless Edge, writes qa/.
Every other network request is blocked and fails the run.
"""
import io
import json
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST, QA = ROOT / "dist", ROOT / "qa"
TIMEOUT_MS = 240_000  # software GL can take minutes to compile shaders and draw
VIEWPORT = {"width": 1280, "height": 720}
MOVE_FRAMES = 20
expect.set_options(timeout=TIMEOUT_MS)


class AssetServer(ThreadingHTTPServer):
    # Babylon requests many independent shader chunks on the first frame.
    request_queue_size = 128


class Handler(SimpleHTTPRequestHandler):
    # Windows registry can map .js to text/plain, which blocks module scripts
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def log_message(self, *args):
        pass


def frames(page, count):
    page.evaluate("""n => new Promise(done => {
        const tick = () => n-- > 0 ? requestAnimationFrame(tick) : done()
        tick()
    })""", count)


def shot(page):
    return Image.open(io.BytesIO(page.screenshot())).convert("L")


def changed(a, b):
    """Fraction of pixels that differ visibly."""
    histogram = ImageChops.difference(a, b).histogram()
    return sum(histogram[16:]) / (a.width * a.height)


def open_room(browser, url, problems):
    context = browser.new_context(viewport=VIEWPORT)
    context.set_default_timeout(TIMEOUT_MS)

    def guard(route):
        if route.request.url.startswith((url, "data:", "blob:")):
            route.continue_()
        else:
            problems.append(f"external request: {route.request.url}")
            route.abort()

    context.route("**/*", guard)
    page = context.new_page()
    page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
    page.on("console", lambda m: m.type == "error" and problems.append(f"console: {m.text}"))
    started = time.perf_counter()
    page.goto(url)
    expect(page.locator("body > footer")).to_contain_text("Move")
    return context, page, (time.perf_counter() - started) * 1000


def check_movement(page):
    frames(page, 5)
    diffs = {}
    before = shot(page)
    frames(page, MOVE_FRAMES)
    idle = changed(before, shot(page))  # ceiling fans keep turning, so idle is not zero
    for key in "wsad":
        before = shot(page)
        page.keyboard.down(key)
        frames(page, MOVE_FRAMES)
        page.keyboard.up(key)
        frames(page, 2)
        diffs[key] = changed(before, shot(page))
        assert diffs[key] > max(idle * 1.5, idle + .02), f"{key}: {diffs[key]:.3f} vs idle {idle:.3f}"
    return {"idle": idle, **diffs}


def measure(page):
    return page.evaluate("""async () => {
        const canvas = document.querySelector('canvas')
        const gl = canvas.getContext('webgl2')  // same context Babylon created, null if it fell back
        if (!gl) return null
        const info = gl.getExtension('WEBGL_debug_renderer_info')
        const deltas = []
        const start = performance.now()
        let last = await new Promise(requestAnimationFrame)
        while (deltas.length < 120 && performance.now() - start < 180000) {
            const now = await new Promise(requestAnimationFrame)
            deltas.push(now - last)
            last = now
        }
        deltas.sort((a, b) => a - b)
        const pct = p => deltas[Math.ceil(p * deltas.length) - 1]
        return {
            renderer: gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER),
            resolution: {canvas: [canvas.width, canvas.height], viewport: [innerWidth, innerHeight],
                         devicePixelRatio},
            frames: deltas.length, p50_ms: pct(.5), p95_ms: pct(.95),
            heap_bytes: performance.memory?.usedJSHeapSize ?? null,
        }
    }""")


def choose(page, choice, snippet):
    phone = page.locator("#story-phone")
    page.keyboard.press("p")
    expect(phone).to_have_attribute("open", "")
    page.keyboard.press("p")
    expect(phone).not_to_have_attribute("open", "")
    page.keyboard.press("p")
    expect(page.locator("#story-reply")).to_be_hidden()
    page.click(f'[data-choice="{choice}"]')
    expect(page.locator("#story-reply")).to_contain_text(snippet)


def check_persisted(page, snippet):
    page.reload()
    expect(page.locator("body > footer")).to_contain_text("Move")
    page.keyboard.press("p")
    expect(page.locator("#story-reply")).to_be_visible()
    expect(page.locator("#story-reply")).to_contain_text(snippet)


def check_pause(page):
    page.keyboard.press("Escape")
    menu = page.locator("dialog[open]:not(#story-phone)")
    expect(menu).to_be_visible(timeout=4000)
    page.screenshot(path=QA / "pause.jpg", animations="disabled", quality=92)
    page.keyboard.press("Escape")
    expect(menu).not_to_be_visible(timeout=4000)
    page.keyboard.press("p")
    expect(page.locator("#story-phone")).to_be_visible(timeout=4000)
    page.keyboard.press("Escape")
    expect(page.locator("dialog[open]")).to_have_count(0, timeout=4000)


def main():
    assert (DIST / "index.html").is_file(), "dist/ missing: run npm run build first"
    QA.mkdir(exist_ok=True)
    server = AssetServer(("127.0.0.1", 0), partial(Handler, directory=str(DIST)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    problems = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                channel="msedge", headless=True,
                args=["--force_high_performance_gpu"])

            context, page, startup_ms = open_room(browser, url, problems)
            metrics = measure(page)
            assert metrics, "scene is not running on WebGL2"
            metrics = {"startup_ms": startup_ms, **metrics}
            page.screenshot(path=QA / "room.jpg", type="jpeg", quality=90)
            metrics["movement_changed_fraction"] = check_movement(page)
            (QA / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

            check_pause(page)
            choose(page, "truth", "38? Theek hai")
            page.evaluate("""Promise.allSettled(document.getAnimations()
                .filter(a => Number.isFinite(a.effect.getComputedTiming().endTime))
                .map(a => a.finished))""")
            expect(page.locator("#story-prompt")).to_be_hidden()
            expect(page.locator("#story-toast")).to_be_visible()
            if not page.evaluate("matchMedia('(prefers-contrast: more), (forced-colors: active)').matches"):
                phone = page.locator("#story-phone")
                assert "blur" in phone.evaluate("el => getComputedStyle(el).backdropFilter")
                page.keyboard.press("t")
                expect(phone).to_have_css("backdrop-filter", "none")
                page.keyboard.press("t")
                frames(page, 3)
            page.screenshot(path=QA / "phone.jpg", type="jpeg", quality=90)
            check_persisted(page, "38? Theek hai")
            context.close()

            context, page, _ = open_room(browser, url, problems)  # fresh storage
            choose(page, "lie", "topper")
            check_persisted(page, "topper")
            context.close()
            browser.close()
    finally:
        server.shutdown()
    assert not problems, "\n".join(problems)
    print("SMOKE OK\n" + json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
