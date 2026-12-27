"""A/B benchmark of ?quality=base vs ?quality=cinema: python tools/compare.py [dir=dist].

Headless Edge, localhost only, writes qa/. Any page, console, HTTP or external-request error fails.
"""
import json
import sys
import threading
import time
from functools import partial
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

import smoke

WARM_FRAMES = 30
TURN_SECONDS = .6


class Problems(list):
    def append(self, problem):
        print(f"ERROR {problem}", file=sys.stderr, flush=True)
        super().append(problem)


def quality(url):
    return parse_qs(urlsplit(url).query).get("quality", [None])[0]


def ready(page):
    expect(page.locator("body[data-ready]")).to_be_attached(timeout=smoke.TIMEOUT_MS)
    smoke.frames(page, WARM_FRAMES)


def turn_left(page):
    page.keyboard.down("ArrowLeft")
    # sums the same clamped dt as src/main.js, so both variants turn alike at any frame rate
    page.evaluate("""seconds => new Promise(done => {
        let last = performance.now(), total = 0
        const tick = now => {
            total += Math.min(.05, Math.max(0, now - last) / 1000)
            last = now
            total < seconds ? requestAnimationFrame(tick) : done()
        }
        requestAnimationFrame(tick)
    })""", TURN_SECONDS)
    page.keyboard.up("ArrowLeft")
    smoke.frames(page, 2)


def run(browser, root, name, other, problems):
    context = browser.new_context(viewport=smoke.VIEWPORT)
    context.set_default_timeout(smoke.TIMEOUT_MS)

    def guard(route):
        if route.request.url.startswith((root, "data:", "blob:")):
            route.continue_()
        else:
            problems.append(f"external request: {route.request.url}")
            route.abort()

    context.route("**/*", guard)
    page = context.new_page()
    page.on("pageerror", lambda e: problems.append(f"{name} page error: {e}"))
    page.on("console", lambda m: m.type == "error" and problems.append(f"{name} console: {m.text}"))
    page.on("response", lambda r: r.status >= 400 and problems.append(f"{name} HTTP {r.status}: {r.url}"))
    page.on("requestfailed", lambda r: problems.append(f"{name} request failed: {r.url} ({r.failure})"))

    started = time.perf_counter()
    page.goto(f"{root}?quality={name}")
    expect(page.locator("body[data-ready]")).to_be_attached(timeout=smoke.TIMEOUT_MS)
    startup_ms = (time.perf_counter() - started) * 1000
    smoke.frames(page, WARM_FRAMES)

    metrics = smoke.measure(page)
    assert metrics, f"{name}: scene is not running on WebGL2"
    page.screenshot(path=smoke.QA / f"{name}.jpg", type="jpeg", quality=90)
    turn_left(page)
    page.screenshot(path=smoke.QA / f"{name}-window.jpg", type="jpeg", quality=90)

    with page.expect_navigation():
        page.keyboard.press("g")
    ready(page)
    switched = quality(page.url)
    if switched != other:
        problems.append(f"G from {name} gave quality={switched}, expected {other}")
    context.close()
    return {"startup_ms": startup_ms, "g_switches_to": switched, **metrics}


def main():
    directory = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else smoke.DIST
    assert (directory / "index.html").is_file(), f"{directory}: no index.html, build first"
    smoke.QA.mkdir(exist_ok=True)
    server = smoke.AssetServer(("127.0.0.1", 0), partial(smoke.Handler, directory=str(directory)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = f"http://127.0.0.1:{server.server_port}/"
    problems, results = Problems(), {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                channel="msedge", headless=True,
                args=["--force_high_performance_gpu"])
            for name, other in (("base", "cinema"), ("cinema", "base")):
                results[name] = run(browser, root, name, other, problems)
            browser.close()
    except Exception as error:
        problems.append(f"run aborted: {error}")
    finally:
        server.shutdown()
        report = {"directory": str(directory), **results, "errors": list(problems)}
        (smoke.QA / "comparison.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if problems:
        sys.exit(f"COMPARE FAILED: {len(problems)} error(s), see qa/comparison.json")
    print("COMPARE OK\n" + json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
