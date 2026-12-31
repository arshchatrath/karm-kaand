"""Walk the joined city in a built game: Upper Lane, Kabadi Road, the yard gates and the east bend. Edge WebGL.

Movement is real W input with E on the game's own prompts. The script turns the head, and where a line says
"setup" it also picks the start by URL or seeds finished missions. Failures are collected, not fatal.
"""
import argparse, json, math, sys, threading
from functools import partial
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from place import file_lock
from smoke import ROOT, AssetServer, Handler, frames, shot
from smoke_street import DONE, data_on, open_guest, steer

FRAMES = """() => new Promise(done => { const t = []; let last
  const f = now => { if (last) t.push(now - last); last = now; t.length < 180 ? requestAnimationFrame(f) : done(t) }
  requestAnimationFrame(f) })"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path, nargs='?', default=ROOT / 'dist')
    parser.add_argument('--evidence', type=Path, default=ROOT / 'qa/city-loop/evidence')
    args = parser.parse_args()
    assert (args.build / 'index.html').is_file(), 'Build folder is missing index.html'
    args.evidence.mkdir(parents=True, exist_ok=True)
    server = AssetServer(('127.0.0.1', 0), partial(Handler, directory=str(args.build)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    results, problems, blocked, times = [], [], set(), {}

    def check(name, ok, detail=''):
        results.append([name, bool(ok), str(detail)])
        print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail != '' else ''), flush=True)

    def missing(response):
        if response.status >= 400:
            problems.append(f'HTTP {response.status} {response.url.replace(url, "")}')

    def here():
        return [round(n, 2) for n in page.evaluate('[__cam.position.x, __cam.position.z]')]

    def scene():
        return page.evaluate("new URLSearchParams(location.search).get('scene')")

    def ready():
        expect(page.locator('body[data-ready="1"]')).to_be_visible(timeout=60000)
        page.wait_for_function('window.__cam')
        frames(page, 20)

    def capture(name):
        page.screenshot(path=str(args.evidence / f'{name}.png'))

    def label():
        return page.locator('#minimap b').text_content()

    def turn(yaw):
        page.evaluate('yaw => { __cam.rotation.y = yaw; __cam.rotation.x = 0 }', yaw)
        frames(page, 20)

    def walk(goal):
        start = here()
        try:
            steer(page, data_on(page), goal)
        except Exception as error:
            capture('failure-walk')
            raise AssertionError(f'walk in {scene()} from {start} to {goal} stopped at {here()}: {str(error)[:200]}')

    def face(point):
        turn(math.atan2(point[0] - here()[0], point[1] - here()[1]))

    def prompt(at, text):
        walk(at)
        face(at)
        expect(page.locator('#door-prompt')).to_have_text('E ' + text, timeout=3000)

    def use(to):
        page.keyboard.press('e')
        page.wait_for_function("to => new URLSearchParams(location.search).get('scene') === to", arg=to, timeout=15000)
        ready()

    def near(name, expected, tolerance=1):
        check(name, math.dist(here(), expected) < tolerance, f'at {here()}, expected {expected}')

    def timing(name):
        t = sorted(page.evaluate(FRAMES))
        times[name] = {'median_ms': round(t[90], 1), 'p95_ms': round(t[171], 1), 'max_ms': round(t[-1], 1)}

    def section(name, run):
        print(f'== {name}', flush=True)
        try:
            run()
        except Exception as error:
            capture('failure-' + name)
            check(name + ' completed', False, str(error)[:300])

    def go(query):
        page.goto(url + query)
        ready()

    def height():
        return round(page.evaluate('__cam.getScene().metadata.terrain.heightAt(__cam.position.x, __cam.position.z)'), 2)

    def stairs():
        go('?scene=street')
        timing('street')
        walk([-36, 8.3])
        check('blue-chair stair foot height', abs(height() - .15) < .1, height())
        face([-44, 8.3]); capture('01-blue-chair-foot')
        walk([-43.2, 8.3])
        check('blue-chair stairs climb to Upper Lane', abs(height() - 3.41) < .1, f'{here()} y {height()}')
        turn(math.pi / 2); capture('02-blue-chair-top-looking-down')
        walk([-44, -10])
        check('Upper Lane south stairs down', abs(height() - .15) < .1, f'{here()} y {height()}')
        turn(0); capture('03-south-stairs-foot')
        walk([-43.9, 0])
        check('Upper Lane south stairs up', abs(height() - 3.41) < .1, f'{here()} y {height()}')
        check('lane minimap label', label() == 'Upper Lane', label())

    def crossing():
        walk([-43.9, 22]); turn(0); capture('04-street-kabadi-sign-far')
        walk([-43.9, 27.3]); turn(0)
        expect(page.locator('#door-prompt')).to_have_text('E Go up to Kabadi Road', timeout=3000)
        capture('05-street-kabadi-sign-near')
        use('road')
        near('Upper Lane to Kabadi Road arrival', [-145.9, 50.8])
        capture('06-road-arrival')
        check('Kabadi minimap label', label() == 'Kabadi Road', label())
        timing('kabadi road')
        walk([-145.9, 55.8]); turn(math.pi); capture('07-road-upper-lane-sign-far')
        walk([-145.9, 49.5]); turn(math.pi)  # the walk stops up to .6 m short, and E reaches only z 50.4
        expect(page.locator('#door-prompt')).to_have_text('E Go down Upper Lane', timeout=3000)
        capture('08-road-upper-lane-sign-near')
        use('street')
        near('Kabadi Road back to Upper Lane arrival', [-43.9, 26.3])
        check('lane minimap label after return', label() == 'Upper Lane', label())
        capture('09-street-return')

    def locks():
        if scene() == 'street':
            walk([-43.9, 27.3]); face([-43.9, 28]); use('road')
        for place, gate in (('junkyard', [-114, 60.6]), ('site', [-81, 60.6])):
            walk(gate); face(gate)
            check(f'fresh guest: {place} gate offers no E', not page.locator('#door-prompt').is_visible(), here())
            capture(f'10-locked-{place}-gate')
        for asked in ('junkyard', 'site', 'office', 'platform', 'studio', 'hall'):
            page.goto(url + '?scene=' + asked)
            page.wait_for_function("a => new URLSearchParams(location.search).get('scene') !== a", arg=asked, timeout=30000)
            ready()
            check(f'fresh guest: ?scene={asked} is redirected', scene() != asked, 'to ' + scene())

    def east_bend():
        go('?scene=street')  # setup: fresh load at the street spawn
        prompt([21.1, -18.6], 'Continue to Station Road'); capture('11-street-east-door')
        use('road')
        near('east bend: street to Station Road arrival', [-64, -21.4])
        capture('12-road-east-bend-arrival')
        turn(-math.pi / 2); capture('13-road-coaching-door')
        prompt([-66.3, -21.4], 'Walk to Coaching Street')
        use('street')
        near('east bend: Station Road back to Coaching Street door', [19.5, -18.6])
        check('east bend return URL names its door', 'via=road%3A-1' not in page.url, page.url.split('?')[1])
        capture('14-street-after-east-bend-return')

    def gates():
        go('?scene=road&via=junkyard:0')  # setup: stand at the junkyard gate
        near('junkyard gate arrival (setup)', [-112.4, 59.6])
        face([-114, 60.6]); capture('15-junkyard-gate')
        prompt([-114, 60.6], 'Enter the junkyard'); use('junkyard')
        capture('16-inside-junkyard'); timing('junkyard')
        prompt([0, -11.25], 'Return to Station Road'); use('road')
        near('junkyard returns to its gate', [-112.4, 59.6])
        capture('17-junkyard-return')
        prompt([-81, 60.6], 'Enter the construction site'); capture('18-site-gate'); use('site')
        capture('19-inside-site'); timing('site')
        prompt([5.96, -7.36], 'Return to Station Road'); use('road')
        near('site returns to its gate', [-79.4, 59.6])
        capture('20-site-return')

    def autos():
        # Finished missions (setup): the office is done, so the lane to Vijay Nagar is shut by day.
        for query, name in (('?scene=street', 'after office'), ('?scene=street&levels=1', 'after office, levels=1')):
            go(query)
            for at in ([6.6, -14.6], [6.6, -12.2]):
                walk(at); face(at); frames(page, 20)
                text = page.locator('#door-prompt').text_content()
                check(f'{name}: auto at {at} offers E', 'Take an auto' in text, repr(text))
                capture(f'25-auto-{len(results)}')

    def station():
        go('?scene=road&via=platform:0')  # setup: stand at the station door
        near('station door arrival (setup)', [38.2, 0])
        check('station minimap label', bool(label()), label())
        capture('21-station-road'); timing('station road')
        # The platform is joined to Station Road: walk through the station front, with no door and no load.
        walk([55, 0]); face([70, 0]); capture('22-platform')
        check('walk from Station Road onto the platform', here()[0] > 54 and scene() == 'road', f'{scene()} {here()}')
        check('platform minimap label', bool(label()), label())
        timing('platform')
        walk([38.2, 0])
        near('walk back from the platform to Station Road', [38.2, 0])
        go('?scene=road&via=platform:0')  # setup: back to the station door
        walk([0, -26]); turn(math.pi); capture('23-south-barrier')
        page.keyboard.down('w'); page.wait_for_timeout(3000); page.keyboard.up('w')
        check('southern barrier stops Kabir', -28.2 < here()[1] < -26, here())
        capture('24-south-barrier-pressed')

    try:
        with file_lock('browser'), sync_playwright() as p:
            browser = p.chromium.launch(channel='msedge', headless=True, args=['--force_high_performance_gpu'])
            context, page = open_guest(browser, url, problems, blocked)
            context.on('response', missing)
            go('?scene=street')
            renderer = page.evaluate("""() => { const gl = __cam.getScene().getEngine()._gl
                const info = gl.getExtension('WEBGL_debug_renderer_info')
                return gl.getParameter(info?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER) }""")
            print('Renderer:', renderer, flush=True)
            for name, run in (('stairs', stairs), ('crossing', crossing), ('locks', locks), ('east-bend', east_bend)):
                section(name, run)
            context.close()
            context, page = open_guest(browser, url, problems, blocked)
            context.on('response', missing)
            page.add_init_script(DONE)  # setup: finished missions in this throwaway guest save
            for name, run in (('gates', gates), ('station', station), ('autos', autos)):
                section(name, run)
            context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    check('no page errors or external requests', not problems, '\n'.join(problems[:8]))
    report = {'renderer': renderer, 'frame_times': times, 'results': results, 'blocked_account': sorted(blocked)}
    (args.evidence / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(times))
    sys.exit(any(not ok for _, ok, _ in results))


if __name__ == '__main__':
    main()
