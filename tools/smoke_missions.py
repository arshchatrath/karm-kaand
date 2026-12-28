"""Play the junkyard and office missions in the built game: python tools/smoke_missions.py <build>

The player follows tests/mission-routes.json with real key events. Each frame counts as 50 ms, as in the tests,
so guards and player meet the same way on a fast or a slow machine. Pictures go to qa/graphics/missions-*.jpg.
"""
import argparse
import json
import math
import threading
from functools import partial
from pathlib import Path

from playwright.sync_api import sync_playwright

from bake import expose_camera
import smoke

OUT = smoke.ROOT / 'qa' / 'graphics'
ROUTES = json.loads((smoke.ROOT / 'tests' / 'mission-routes.json').read_text(encoding='utf-8'))
PLAY = """legs => {
  const c = window.__cam, scene = c.getScene(), held = new Set()
  scene.getEngine().getDeltaTime = () => window.__freeze ? 0 : 50
  const key = (code, down) => { if (held.has(code) === down) return; down ? held.add(code) : held.delete(code)
    dispatchEvent(new KeyboardEvent(down ? 'keydown' : 'keyup', { code })) }
  const eye = document.querySelector('.mission-status'), text = document.querySelector('.mission-objective strong')
  const log = window.__log = { caught: false, seen: 0, cart: [] }
  let leg = 0, point = 0, wait = legs[0][2] ?? 0, goal = '', acted = 0
  scene.onBeforeRenderObservable.add(() => {
    if (window.__freeze || leg >= legs.length || log.caught) return
    log.caught = !document.querySelector('.mission-fail').hidden
    log.seen = Math.max(log.seen, document.querySelector('.mission-eye meter').value)
    log.leg = leg; log.hidden = eye.textContent === 'Hidden'
    const cart = scene.getTransformNodeByName('handcart')
    if (cart) log.cart.push([cart.position.x, cart.position.z])
    const [id, path, , slow = true] = legs[leg]
    if (wait > 0) { wait -= .05; return }
    if (point < path.length) {
      if (log.hidden) { key('KeyE', !held.has('KeyE')); return }
      key('KeyE', false)
      const [x, z] = path[point], dx = x - c.position.x, dz = z - c.position.z
      if (Math.hypot(dx, dz) < .07) { point++; key('KeyW', false); return }
      c.rotation.y = Math.atan2(dx, dz)
      key('ShiftLeft', slow); key('KeyW', true)
      return
    }
    key('KeyW', false)
    if (id && !goal) { goal = text.textContent; key('KeyE', true); return }
    if (id && text.textContent === goal) return
    key('KeyE', false); goal = ''; point = 0; leg++; wait = legs[leg]?.[2] ?? 0
  }, undefined, true)
}"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path, nargs='?', default=smoke.DIST)
    build = parser.parse_args().build
    server = smoke.AssetServer(('127.0.0.1', 0), partial(smoke.Handler, directory=str(build)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True, args=['--force_high_performance_gpu'])
        for place, legs in ROUTES.items():
            page = browser.new_context(viewport={'width': 1280, 'height': 720}).new_page()
            page.on('pageerror', lambda e: problems.append(f'page error: {e}'))
            page.on('console', lambda m: m.type in ('error', 'warning') and problems.append(m.text[:300]))
            page.route('**/*.js', expose_camera)

            def shot(name):
                page.screenshot(path=str(OUT / f'missions-{place}-{name}.jpg'), type='jpeg', quality=88)

            def load():
                page.goto(f'http://127.0.0.1:{server.server_port}/index.html?scene={place}')
                page.wait_for_function("document.body.dataset.ready && window.__cam", timeout=60_000)
            load()
            page.wait_for_timeout(700)
            shot('start')
            # Stand in a guard's way, then retry with Enter.
            page.evaluate("""() => { const c = window.__cam, g = c.getScene().transformNodes.find(n => ['guard', 'shopkeeper'].includes(n.name))
              const d = [Math.sin(g.rotation.y + Math.PI), Math.cos(g.rotation.y + Math.PI)]
              c.position.set(g.position.x + d[0] * 2.4, 1.6, g.position.z + d[1] * 2.4); c.rotation.set(.08, g.rotation.y, 0) }""")
            page.wait_for_function("document.querySelector('.mission-eye meter').value > .3", timeout=15_000)
            shot('noticed')
            page.wait_for_selector('.mission-fail:not([hidden])', timeout=15_000)
            page.wait_for_timeout(400)
            shot('caught')
            page.keyboard.press('Enter', delay=300)
            page.wait_for_selector('.mission-fail', state='hidden')
            page.evaluate("localStorage.clear()")
            load()
            page.evaluate(PLAY, legs)
            for index, (goal, *_) in enumerate(legs):
                if index:
                    page.wait_for_function("n => window.__log.leg >= n || window.__log.caught", arg=index, timeout=60_000, polling=30)
                    page.evaluate("window.__freeze = true")
                    shot(f'leg{index:02}')
                    page.evaluate("window.__freeze = false")
                assert not page.evaluate("window.__log.caught"), f'{place}: caught in leg {index}'
                if goal == 'wait':
                    page.wait_for_function("window.__log.hidden || window.__log.caught", timeout=60_000, polling=30)
                    shot('hidden')
                if index == len(legs) - 1:
                    log = page.evaluate("window.__log")
            page.wait_for_function("new URLSearchParams(location.search).get('scene') === 'street'", timeout=60_000)
            page.wait_for_function("document.body.dataset.ready && window.__cam", timeout=60_000)
            shot('street')
            print(f"{place}: finished unseen by the stamp, most suspicion {log['seen']:.2f}", flush=True)
            load()  # a later visit is an ordinary place
            assert page.locator('.mission-ui').count() == 0
            before = page.evaluate("[__cam.position.x, __cam.position.z]")
            page.keyboard.press('w', delay=600)
            assert math.dist(before, page.evaluate("[__cam.position.x, __cam.position.z]")) > .5
            print(f'{place}: walks freely on the next visit', flush=True)
            page.context.close()
        browser.close()
    server.shutdown()
    assert not problems, '\n'.join(problems)
    print('MISSION SMOKE OK')


if __name__ == '__main__':
    main()
