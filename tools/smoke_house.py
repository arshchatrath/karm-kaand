"""Play mission 1 in Ira's house in the built game: python tools/smoke_house.py <build>

A guest is left alone, the study gets him caught, and a second visit plants the microphone, hides from the father,
sits down again and leaves. Every step is real keys. Pictures go to qa/graphics/missions-house-*.jpg.
"""
import json
import math
import subprocess
import sys
import threading
from functools import partial

from playwright.sync_api import sync_playwright

from bake import expose_camera
from place import file_lock
from smoke_missions import GUARD, HOLD, OUT, PLAY
import smoke

# The careful route is the one in the level's own test, so the two cannot drift apart.
LEGS = json.loads(subprocess.run(['node', '-e', """
const text = require('fs').readFileSync('tests/house-level.test.js', 'utf8')
console.log(JSON.stringify(Function(text.match(/const careful = \\[[^]*?\\n\\]/)[0] + '; return careful')()))"""],
                                 cwd=smoke.ROOT, capture_output=True, text=True, check=True).stdout)
AFTER = [leg[0] for leg in LEGS].index('mic') + 1
# With the microphone in place this player also hides behind the study door, which is reached round its open leaf.
IN = [*LEGS[:AFTER], [None, [[7, 1.75], [7, 2.6], [6.15, 2.72]]]]
OUT_AGAIN = [[None, [[7, 2.6], [7, 1.75]]], *LEGS[AFTER:]]
HIM = 'window.__cam.getScene().transformNodes.find(' + GUARD + ')'
METER = "document.querySelector('.mission-eye meter').value"


def main():
    build = sys.argv[1] if len(sys.argv) > 1 else str(smoke.DIST)
    server = smoke.AssetServer(('127.0.0.1', 0), partial(smoke.Handler, directory=build))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    problems = []
    with file_lock('browser'), sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True, args=['--force_high_performance_gpu'])
        page = browser.new_context(viewport={'width': 1280, 'height': 720}).new_page()
        page.on('pageerror', lambda e: problems.append(f'page error: {e}'))
        page.on('console', lambda m: m.type in ('error', 'warning') and problems.append(m.text[:300]))
        page.route('**/*.js', expose_camera)
        page.add_init_script(HOLD)

        def shot(name):
            page.screenshot(path=str(OUT / f'missions-house-{name}.jpg'), type='jpeg', quality=88)

        def load():
            page.goto(f'http://127.0.0.1:{server.server_port}/index.html?scene=house')
            page.wait_for_function('document.body.dataset.ready && window.__cam', timeout=60_000)

        def play(legs):
            """Walks the legs, picturing the end of each one, and stops at once if he catches the player."""
            page.evaluate(PLAY, legs)
            for index, (goal, way, *_) in enumerate(legs, 1):
                if goal == 'leave':  # the page moves on to the street
                    return
                # The last leg has none after it to count to, so it is over where it ends.
                over = '__log.leg >= n' if index < len(legs) else 'Math.hypot(__cam.position.x - x, __cam.position.z - z) < .01'
                page.wait_for_function(f'([n, x, z]) => {over} || __log.caught', arg=[index, *way[-1]], timeout=60_000, polling=30)
                assert not page.evaluate('__log.caught'), '\n'.join([f'caught on the way to {goal}', *page.evaluate('__log.trace')])
                page.evaluate('window.__freeze = true')
                shot(goal or f'way{index}')
                print(f"  {goal or 'on the way'}: most suspicion {page.evaluate('__log.seen'):.2f}", flush=True)
                page.evaluate('window.__freeze = false')

        load()
        page.wait_for_timeout(700)
        shot('start')
        assert page.evaluate(f'!!{HIM}'), 'the father did not load'

        # A guest in the living room may stand right in front of him.
        page.evaluate(f"""() => {{ const c = __cam, g = {HIM}, a = g.rotation.y + Math.PI
          c.position.set(g.position.x + Math.sin(a) * 1.5, 1.6, g.position.z + Math.cos(a) * 1.5); c.rotation.set(.05, g.rotation.y, 0) }}""")
        page.wait_for_timeout(100)
        shot('guest')
        page.wait_for_timeout(1500)
        assert page.evaluate(METER) == 0 and page.locator('.mission-fail').is_hidden(), 'a guest was suspected'
        print('guest: left alone in the living room', flush=True)

        # The passage is off limits: he sees the player there, and Enter tries again.
        page.evaluate('() => { __cam.position.set(4.5, 1.6, 1.4) }')
        page.wait_for_timeout(100)
        page.evaluate('() => { __cam.position.set(5.9, 1.6, 1.6); __cam.rotation.set(.03, -Math.PI / 2, 0) }')
        page.wait_for_function(METER + ' > .3', timeout=40_000, polling=30)
        shot('noticed')
        page.wait_for_selector('.mission-fail:not([hidden])', timeout=15_000)
        page.wait_for_timeout(400)
        shot('caught')
        page.keyboard.press('Enter', delay=300)
        page.wait_for_selector('.mission-fail', state='hidden')
        at = page.evaluate('[__cam.position.x, __cam.position.z]')
        assert math.dist(at, [4.5, 1.4]) < .1, f'started again at {at}'
        print('caught in the passage, then back at its checkpoint', flush=True)

        # He stops at the far end of his round and sets his glasses straight.
        page.evaluate('() => { __cam.position.set(-2, 1.6, -2) }')
        habit = f"(() => {{ const s = {HIM}.getChildMeshes().find(m => m.skeleton).skeleton, r = s.getAnimationRange('habit'), a = __cam.getScene().getAnimatableByTarget(s)?.getAnimations()[0]; return a && a.currentFrame > r.from + 70 && a.currentFrame < r.to }})()"
        page.wait_for_function(habit, timeout=60_000, polling=30)
        page.evaluate(f"""() => {{ const c = __cam, g = {HIM}; c.position.set(1.3, 1.6, -2.3)
          c.rotation.set(.05, Math.atan2(g.position.x - 1.3, g.position.z + 2.3), 0) }}""")
        page.wait_for_timeout(120)
        shot('habit')
        print('habit: plays at the end of his round', flush=True)

        # The whole mission, hiding behind the study door while he looks in.
        page.evaluate('sessionStorage.hold = 1')
        load()
        page.evaluate('sessionStorage.clear()')
        play(IN)
        page.wait_for_timeout(100)
        page.keyboard.press('e', delay=60)
        page.wait_for_function("document.querySelector('.mission-status').textContent === 'Hidden'", timeout=5000)
        near = f'(g => Math.hypot(g.position.x - 5.2, g.position.z - 1.55) < .3)({HIM})'
        page.wait_for_function(near, timeout=60_000, polling=30)
        page.evaluate(f"""() => {{ window.__freeze = true; const c = __cam, g = {HIM}
          c.rotation.set(.05, Math.atan2(g.position.x - c.position.x, g.position.z - c.position.z), 0) }}""")
        page.wait_for_timeout(100)
        shot('hidden')
        assert page.evaluate(METER) < .3 and page.locator('.mission-fail').is_hidden(), 'found behind the study door'
        page.evaluate('window.__freeze = false')
        page.wait_for_function(f'{HIM}.position.z < .2', timeout=60_000, polling=30)
        page.wait_for_timeout(100)
        assert page.locator('.mission-fail').is_hidden(), 'found behind the study door'
        print('hidden: he came to the study door and went back', flush=True)
        page.keyboard.press('e', delay=60)
        play(OUT_AGAIN)
        page.wait_for_function("new URLSearchParams(location.search).get('scene') === 'street'", timeout=60_000)
        page.wait_for_function('document.body.dataset.ready && window.__cam', timeout=60_000)
        shot('street')
        saved = page.evaluate("JSON.parse(localStorage.getItem('margin.mission.house'))")
        assert saved['done'], saved
        load()
        assert page.locator('.mission-ui').count() == 0
        page.keyboard.press('w', delay=600)
        assert math.dist([-2.9, -2.85], page.evaluate('[__cam.position.x, __cam.position.z]')) > .5
        print('left by the door to the street, and the next visit is an ordinary one', flush=True)
        browser.close()
    server.shutdown()
    assert not problems, '\n'.join(problems)
    print('HOUSE SMOKE OK')


if __name__ == '__main__':
    main()
