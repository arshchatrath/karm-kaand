"""Test the street, then travel to every registered place and back, in the built game. Use --fixture before the exterior export exists."""
import argparse
from collections import deque
import json
import math
import struct
import subprocess
import threading
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from bake import expose_camera
from smoke import AssetServer, Handler, ROOT, changed, frames, open_room, shot


def fixture(folder):
    positions = [-12, 0, -24, -12, 0, 5, 8, 0, 5, 8, 0, -24]
    uvs = [0, 0, 0, 1, 1, 1, 1, 0]
    indices = [0, 1, 2, 0, 2, 3]
    (folder / 'exterior.bin').write_bytes(struct.pack('<20f6I', *positions, *uvs, *indices))
    (folder / 'exterior.json').write_text(json.dumps(dict(
        version=1, parts=[dict(name='ground', texture='exterior-fixture.webp', scale=2,
                               vertices=4, indices=6, positionsOffset=0, uvsOffset=48, indicesOffset=80)],
        spawn=[-1.4, 1.6, -15, 0], walk=[-11, 7, -23, 4], obstacles=[], entrance=[-1.4, -10.9],
        sky=dict(top=[.12, .2, .5], horizon=[.4, .45, .5]))), encoding='utf-8')
    texture = Image.new('RGB', (16, 16))
    texture.putdata([(125, 80, 60) if (x + y) % 2 else (45, 35, 20)
                     for y in range(16) for x in range(16)])
    texture.save(folder / 'exterior-fixture.webp')


def check(page, url, data):
    ready = page.locator('body[data-ready="1"]')
    prompt = page.locator('#door-prompt')
    expect(ready).to_be_visible(timeout=12000)
    expect(page.locator('canvas')).to_have_attribute('aria-label', 'Street camera. W A S D to move, arrow keys or drag to look, P for phone.')
    expect(prompt).to_be_empty()

    page.keyboard.press('g')
    expect(page).to_have_url(url + '?scene=street&quality=cinema')
    expect(ready).to_be_visible(timeout=12000)
    page.keyboard.press('t')
    expect(page.locator('body')).to_have_class('solid-panels')
    page.keyboard.press('t')

    x, _, z, yaw = data['spawn']
    dx, dz = data['entrance'][0] - x, data['entrance'][1] - z
    turn = (math.atan2(dx, dz) - yaw + math.pi) % (2 * math.pi) - math.pi
    frames(page, 5)
    if abs(turn) > .02:
        page.keyboard.press('ArrowRight' if turn > 0 else 'ArrowLeft', delay=1000 * abs(turn) / 1.6)
    before = shot(page)
    page.keyboard.down('w')
    try:
        expect(prompt).to_have_text('E Enter classroom', timeout=12000)
    finally:
        page.keyboard.up('w')
    difference = changed(before, shot(page))
    assert difference > .02, f'street movement changed only {difference:.3%} of pixels'
    assert float(prompt.evaluate("el => parseFloat(getComputedStyle(el).fontSize)")) >= 16

    street_url = page.url
    for key in ('p', 'Escape'):
        page.keyboard.press(key)
        expect(page.locator('dialog[open]')).to_have_count(1)
        expect(prompt).to_be_empty()
        page.keyboard.press('e')
        expect(page).to_have_url(street_url)
        page.keyboard.press('Escape')
        expect(prompt).to_have_text('E Enter classroom')

    page.keyboard.press('e')
    expect(page).to_have_url(url + '?scene=classroom&quality=cinema&via=street%3A0')
    expect(prompt).to_have_text('E Go outside', timeout=15000)
    page.keyboard.press('e')
    expect(page).to_have_url(street_url + '&via=classroom%3A0')
    expect(ready).to_be_visible(timeout=12000)
    return difference


def registry():
    """Every place with its exits, from src/place.js. The auto's own exit goes to each place that has a ride."""
    code = "import('./src/place.js').then(m => console.log(JSON.stringify(m.places)))"
    return json.loads(subprocess.run(['node', '-e', code], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', check=True).stdout)


def route(data, start, goal=None, far=12, step=.2):
    """Shortest walk over a grid, with the same clearance as canWalk in src/place.js. No goal means far metres in."""
    x0, x1, z0, z1 = data['walk']

    def clear(x, z):
        return x0 < x < x1 and z0 < z < z1 and all(
            abs(x - a) > w / 2 + .22 or abs(z - b) > d / 2 + .22 for a, b, w, d in data['obstacles'])

    came, distance, queue = {(0, 0): None}, {(0, 0): 0}, deque([(0, 0)])
    while queue:
        cell = queue.popleft()
        x, z = start[0] + cell[0] * step, start[1] + cell[1] * step
        if math.dist((x, z), goal) < .6 if goal else distance[cell] * step >= far:
            path = []
            while cell:
                path.append([start[0] + cell[0] * step, start[1] + cell[1] * step])
                cell = came[cell]
            return path[::-1]
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            after = cell[0] + dx, cell[1] + dz
            if after not in came and clear(start[0] + after[0] * step, start[1] + after[1] * step):
                came[after], distance[after] = cell, distance[cell] + 1
                queue.append(after)
    raise AssertionError(f'no way from {start} to {goal}')


STEER = """path => { const c = window.__cam; let i = 0; window.__walked = false
  const f = () => { while (i < path.length && Math.hypot(path[i][0] - c.position.x, path[i][1] - c.position.z) < .25) i++
    if (i === path.length) { window.__walked = true; return }
    c.rotation.y = Math.atan2(path[i][0] - c.position.x, path[i][1] - c.position.z); requestAnimationFrame(f) }
  f() }"""


def walk(page, data, exit=None):
    """Hold W along the path to an exit, or into the place. The script only turns the head, the game does the walking."""
    start = page.evaluate('[window.__cam.position.x, window.__cam.position.z]')
    path = route(data, start, exit and exit['at'])
    page.evaluate(STEER, path)
    page.keyboard.down('w')
    try:
        page.wait_for_function('window.__walked', timeout=8000 + len(path) * 400)
    finally:
        page.keyboard.up('w')
    if exit:
        expect(page.locator('#door-prompt')).to_have_text('E ' + exit['label'], timeout=2000)
    return len(path) * .2


def travel(page, build):
    """Go to every registered place and back: on foot through its door, or from the auto's list by keys and by mouse."""
    places = registry()
    data = {name: json.loads((build / f"{place['prefix']}.json").read_text(encoding='utf-8'))
            for name, place in places.items() if place['prefix'] and not place.get('soon')}
    ready = page.locator('body[data-ready="1"]')
    menu = page.locator('#ride-menu')
    street = places['street']['exits']
    auto = next(exit for exit in street if exit.get('rides'))
    rides = [name for name, place in places.items() if name in data and place.get('ride')]

    def arrive(name):
        page.wait_for_function("name => new URLSearchParams(location.search).get('scene') === name", arg=name)
        expect(ready).to_be_visible(timeout=30000)
        page.wait_for_function('window.__cam')

    def leave(name):
        print(f'  {name}: walked {walk(page, data[name]):.0f} m in')
        for exit in places[name]['exits']:
            length = walk(page, data[name], exit)
            print(f"  {name}: walked {length:.0f} m to '{exit['label']}'")
        page.keyboard.press('e')
        arrive('street')

    for index, name in enumerate(rides):
        walk(page, data['street'], auto)
        page.keyboard.press('e')
        expect(menu).to_be_visible()
        expect(menu.locator('button[data-to]')).to_have_count(len(rides))
        page.keyboard.press('p')
        expect(page.locator('dialog[open]')).to_have_count(1)
        page.keyboard.press('Escape')
        expect(menu).to_be_hidden()
        expect(page.locator('#door-prompt')).to_have_text('E ' + auto['label'])
        page.keyboard.press('e')
        if index % 2:
            menu.locator(f'button[data-to="{name}"]').click()
        else:
            expect(menu.locator('button').first).to_be_focused()
            for _ in range(index):
                page.keyboard.press('ArrowDown')
            page.keyboard.press('Enter')
        arrive(name)
        leave(name)
    for exit in street:
        if exit.get('to') in data:
            walk(page, data['street'], exit)
            page.keyboard.press('e')
            arrive(exit['to'])
            leave(exit['to'])
    visited = {'street', *rides, *(exit['to'] for exit in street if exit.get('to'))}
    assert visited >= set(data), f'no way to {set(data) - visited}'
    print(f'TRAVEL SMOKE OK ({len(visited)} places)')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path, nargs='?', default=ROOT / 'node_modules/.margin-street')
    parser.add_argument('--fixture', action='store_true')
    parser.add_argument('--part', choices=('street', 'travel'), help='run one half only, so both can run side by side')
    args = parser.parse_args()
    assert (args.build / 'index.html').is_file(), 'Build folder is missing index.html'

    with TemporaryDirectory() as temp:
        folder = Path(temp)
        if args.fixture:
            fixture(folder)
        else:
            folder = args.build
        data = json.loads((folder / 'exterior.json').read_text(encoding='utf-8'))

        class StreetHandler(Handler):
            def translate_path(self, path):
                name = Path(urlsplit(path).path).name
                if args.fixture and name.startswith('exterior') and (folder / name).is_file():
                    return str(folder / name)
                return super().translate_path(path)

        server = AssetServer(('127.0.0.1', 0), partial(StreetHandler, directory=str(args.build)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/'
        problems = []
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(channel='msedge', headless=True, args=['--force_high_performance_gpu'])
                context, page, _ = open_room(browser, url, problems)
                if args.part != 'travel':
                    page.goto(url + '?scene=street&quality=base', timeout=12000)
                    difference = check(page, url, data)
                    assert not problems, '\n'.join(problems)
                    print(f'STREET SMOKE OK ({difference:.1%} of pixels changed while walking; round trip, phone, pause, G and T)')
                    page.goto(url + '?scene=street&quality=base')
                    for file in ('exterior.bin', data['parts'][0]['texture']):
                        pattern = '**/' + file
                        page.route(pattern, lambda route: route.fulfill(status=404, body='Missing'))
                        page.reload()
                        expect(page.locator('#fallback')).to_contain_text('The 3D street could not start', timeout=8000)
                        page.unroute(pattern)
                        print(f'STREET FALLBACK OK (missing {file})')
                if args.part != 'street' and not args.fixture:
                    problems.clear()
                    page.route('**/*.js', expose_camera)
                    page.goto(url + '?scene=street&quality=cinema')
                    expect(page.locator('body[data-ready="1"]')).to_be_visible()
                    page.wait_for_function('window.__cam')
                    travel(page, args.build)
                    assert not problems, '\n'.join(problems)
                context.close()
                browser.close()
        finally:
            server.shutdown()


if __name__ == '__main__':
    main()
