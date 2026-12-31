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
from place import file_lock
from smoke import AssetServer, Handler, ROOT, TIMEOUT_MS, VIEWPORT, changed, frames, shot


READY_TIMEOUT = 90000
ACCOUNT_SDK = {
    f'https://www.gstatic.com/firebasejs/13.5.1/firebase-{name}.js' for name in ('app', 'auth')
}


def open_guest(browser, url, problems, blocked_account):
    context = browser.new_context(viewport=VIEWPORT)
    context.set_default_timeout(TIMEOUT_MS)

    def offline(route):
        target = route.request.url
        if target.startswith((url, 'data:', 'blob:')):
            route.continue_()
        else:
            if target in ACCOUNT_SDK:
                blocked_account.add(target)
            else:
                problems.append(f'external request: {target}')
            route.abort()

    context.route('**/*', offline)
    page = context.new_page()
    page.route(url + '**/*.js', expose_camera)
    page.on('pageerror', lambda error: problems.append(f'page error: {error}'))
    page.on('console', lambda message: message.type == 'error' and
            message.location['url'] not in ACCOUNT_SDK and problems.append(f'console: {message.text}'))
    return context, page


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


def check(page, url, data, evidence=None):
    ready = page.locator('body[data-ready="1"]')
    prompt = page.locator('#door-prompt')
    expect(ready).to_be_visible(timeout=READY_TIMEOUT)
    expect(page.locator('#room')).to_have_attribute('aria-label', 'Street camera. W A S D to move, arrow keys or drag to look, P for phone.')
    expect(prompt).to_be_empty()

    page.keyboard.press('g')
    expect(page).to_have_url(url + '?scene=street&quality=cinema', timeout=15000)
    expect(ready).to_be_visible(timeout=READY_TIMEOUT)
    page.keyboard.press('t')
    expect(page.locator('body')).to_have_class('solid-panels')
    page.keyboard.press('t')

    frames(page, 5)
    before = shot(page)
    places = registry()
    title = page.locator('#minimap b')
    entry, *more = [exit for exit in street_doors(page) if exit.get('to') == 'classroom']
    if entry.get('floor'):
        steer(page, data_on(page), [6.1, 5.4])
        expect(title).to_have_text('Coaching Centre')
        capture(page, evidence, 'stairs-foot')
    walk(page, data, entry)
    expect(title).to_have_text('Coaching · First floor' if entry.get('floor') else 'Coaching Centre')
    capture(page, evidence, 'hallway-entry')
    print(f"Walked through Coaching Centre to '{entry['label']}'")
    difference = changed(before, shot(page))
    assert difference > .02, f'street movement changed only {difference:.3%} of pixels'
    assert float(prompt.evaluate("el => parseFloat(getComputedStyle(el).fontSize)")) >= 16

    street_url = page.url
    for key in ('p', 'Escape'):
        page.keyboard.press(key)
        expect(page.locator('dialog[open]')).to_have_count(1, timeout=15000)
        expect(prompt).to_be_empty(timeout=15000)
        page.keyboard.press('e')
        expect(page).to_have_url(street_url, timeout=15000)
        page.keyboard.press('Escape')
        expect(prompt).to_have_text('E ' + entry['label'], timeout=15000)

    visit_classroom(page, url, street_url, entry, 0, evidence)
    if more:
        visit_classroom(page, url, street_url, more[0], 1, evidence)
        # The roof door is there, but the first chapter keeps it shut.
        climb(page, 10)
        expect(title).to_have_text('Roof landing')
        steer(page, data_on(page), [6, 7.475])
        page.evaluate('__cam.rotation.y = -Math.PI / 2')
        frames(page, 12)
        expect(prompt).to_be_empty()
        capture(page, evidence, 'roof-door')
        climb(page, 0)
        expect(title).to_have_text('Coaching Centre')
        print('Climbed to the locked roof door and back to the ground hall')
    return difference


def visit_classroom(page, url, street_url, door, index, evidence):
    """Press E at a classroom door, look round, and come back out of the same door."""
    upstairs = door.get('floor')
    if index:
        walk(page, None, door)
    page.keyboard.press('e')
    via = door.get('via', 'street:0').replace(':', '%3A')
    expect(page).to_have_url(f'{url}?scene=classroom&quality=cinema&via={via}', timeout=15000)
    print(f"Entered classroom {'AB'[index]} via E")
    exit = registry()['classroom']['exits'][0]
    face_hallway(page, exit)
    expect(page.locator('#minimap b')).to_have_text('Classroom ' + 'AB'[index])
    capture(page, evidence, 'classroom-b-exit' if index else 'classroom-exit')
    page.keyboard.press('e')
    expect(page).to_have_url(f'{street_url}&via=classroom%3A{index}', timeout=15000)
    expect(page.locator('body[data-ready="1"]')).to_be_visible(timeout=READY_TIMEOUT)
    expect(page.locator('#minimap b')).to_have_text('Coaching · First floor' if upstairs else 'Coaching Centre')
    assert floor_now(page) == (upstairs or 0)
    x, z, yaw = page.evaluate('[__cam.position.x, __cam.position.z, __cam.rotation.y]')
    if upstairs:
        # src/coaching-access.js returns: in the corridor, looking along it, with the door still in reach.
        gap = math.dist((x, z), door['at'])
        assert gap < 1.5 and abs(yaw) < .01, f'Unexpected corridor landing: {x}, {z}, {yaw}'
    else:
        assert math.dist((x, z), exit['spawn'][:2]) < .05, f'Unexpected hallway landing: {x}, {z}'
    capture(page, evidence, 'classroom-b-return' if index else 'hallway-return')


def capture(page, evidence, stage):
    if evidence:
        page.screenshot(path=evidence.with_name(f'{evidence.name}-{stage}.png'))


def face_hallway(page, exit):
    page.wait_for_function('window.__cam && document.body.dataset.ready', timeout=READY_TIMEOUT)
    yaw = page.evaluate('([x, z]) => Math.atan2(x - __cam.position.x, z - __cam.position.z)', exit['at'])
    turn = page.evaluate('yaw => Math.sin(yaw - __cam.rotation.y)', yaw)
    key = 'ArrowRight' if turn >= 0 else 'ArrowLeft'
    page.keyboard.down(key)
    try:
        page.wait_for_function('yaw => Math.cos(yaw - __cam.rotation.y) > .98', arg=yaw, timeout=12000)
    finally:
        page.keyboard.up(key)
    expect(page.locator('#door-prompt')).to_have_text('E Return to coaching hallway', timeout=15000)


def registry():
    """Every place with its exits, from src/place.js. The auto's own exit goes to each place that has a ride."""
    # Station Road's doors moved with the joins: take them as src/main.js does.
    code = """import {places} from './src/place.js'
import {stationExits} from './src/station-kabadi.js'
import {eastBendExit} from './src/east-bend.js'
places.road.exits = stationExits.map(exit => exit.to === 'street' ? {...exit, ...eastBendExit} : exit)
console.log(JSON.stringify(places))"""
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], cwd=ROOT, capture_output=True, text=True,
                                     encoding='utf-8', check=True).stdout)


def floor_now(page):
    return page.evaluate('__cam.getScene().metadata.terrain?.currentFloor ?? 0')


def data_on(page):
    """Walls of the storey the player is on. The joined lane and arcade are assembled after the street is decoded."""
    return page.evaluate("""() => {
        const {place, terrain} = __cam.getScene().metadata, level = terrain?.currentFloor ?? 0
        const {walk, obstacles} = level ? place.floors[level] : place
        return {walk, obstacles} }""")


def street_doors(page):
    """The street's exits as a walker meets them: upstairs when the build has the stairs, on the ground otherwise."""
    page.wait_for_function('window.__cam && document.body.dataset.ready')
    floors = page.evaluate('__cam.getScene().metadata.place.floors ?? null')
    code = """import {walkingExits} from './src/coaching-access.js'
let floors = ''
for await (const part of process.stdin) floors += part
console.log(JSON.stringify(walkingExits('street', null, JSON.parse(floors))))"""
    return json.loads(subprocess.run(['node', '--input-type=module', '-e', code], input=json.dumps(floors), cwd=ROOT,
                                     capture_output=True, text=True, encoding='utf-8', check=True).stdout)


def steer(page, data, goal=None, exact=False):
    """Hold W along the shortest path. The script only turns the head, the game does the walking."""
    start = page.evaluate('[window.__cam.position.x, window.__cam.position.z]')
    path = route(data, start, goal) + ([goal] if exact else [])
    page.evaluate(STEER, path)
    page.keyboard.down('w')
    try:
        page.wait_for_function('window.__walked', timeout=8000 + len(path) * 400)
    finally:
        page.keyboard.up('w')
    return len(path) * .2


def climb(page, target):
    """Walk the coaching stairs, one flight at a time, to an even floor code: 0 ground, 2 first floor, 10 roof."""
    length = 0
    while (floor := floor_now(page)) != target:
        up = floor < target
        # Far enough past the middle of the flight that the floor has changed by the end.
        # The last flight is shorter, so its landing starts further back.
        turn = [6.1 if up else 8, 9.2] if floor % 2 == 0 else [8, 6.45 if floor == 9 else 5.4] if up else [6.1, 5.4]
        data = data_on(page)
        # The flights of one floor code meet at one end only. See storeyWalls in src/coaching-access.js.
        if floor not in (0, 10):
            data['obstacles'].append([7.085, 6.58, .07, 3.84] if floor % 2 else [7.085, 7.84, .07, 3.72])
        length += steer(page, data, turn, exact=True)
        page.wait_for_function('floor => __cam.getScene().metadata.terrain.currentFloor === floor',
                               arg=floor + (1 if up else -1), timeout=5000)
    return length


def route(data, start, goal=None, far=12, step=.2):
    """Shortest walk over a grid, with the same clearance as canWalk in src/place.js. No goal means far metres in."""
    x0, x1, z0, z1 = data['walk']

    # The joined road is hundreds of metres across, so mark the walls on the grid once instead of testing each cell.
    blocked = set()
    for a, b, w, d in data['obstacles']:
        rx, rz = w / 2 + .22, d / 2 + .22
        for i in range(math.ceil((a - rx - start[0]) / step), math.floor((a + rx - start[0]) / step) + 1):
            blocked.update((i, k) for k in range(math.ceil((b - rz - start[1]) / step),
                                                 math.floor((b + rz - start[1]) / step) + 1))

    def clear(cell):
        return cell not in blocked and x0 < start[0] + cell[0] * step < x1 and z0 < start[1] + cell[1] * step < z1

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
            if after not in came and clear(after):
                came[after], distance[after] = cell, distance[cell] + 1
                queue.append(after)
    raise AssertionError(f'no way from {start} to {goal}')


STEER = """path => { const c = window.__cam; let i = 0; window.__walked = false
  const f = () => { while (i < path.length && Math.hypot(path[i][0] - c.position.x, path[i][1] - c.position.z) < .25) i++
    if (i === path.length) { window.__walked = true; return }
    c.rotation.y = Math.atan2(path[i][0] - c.position.x, path[i][1] - c.position.z); requestAnimationFrame(f) }
  f() }"""


def walk(page, data, exit=None):
    """Walk to an exit, by the stairs if it is upstairs, or into the place."""
    length = 0
    if page.evaluate("new URLSearchParams(location.search).get('scene') === 'street'"):
        if exit:
            length = climb(page, exit.get('floor', 0))
    # Joined scenes move walls and bounds, so ask the running scene, not the exported JSON.
    data = data_on(page)
    # Crouched: walking upright at something low vaults it, and the grid path cannot follow back.
    page.keyboard.down('c')
    try:
        length += steer(page, data, exit and exit['at'])
    finally:
        page.keyboard.up('c')
    if exit:
        page.evaluate('([x, z]) => { __cam.rotation.y = Math.atan2(x - __cam.position.x, z - __cam.position.z) }',
                      exit['at'])
        expect(page.locator('#door-prompt')).to_have_text('E ' + exit['label'], timeout=2000)
    return length


def approach_story(page, build, name, goal):
    """Steer with the same W input as street travel. Include actors in the planned path."""
    prefix = registry()[name]['prefix']
    data = json.loads((build / f'{prefix}.json').read_text(encoding='utf-8'))
    page.wait_for_function('window.__cam && document.body.dataset.ready')
    actors = page.evaluate("""__cam.getScene().transformNodes
        .filter(a => ['ira','student-strap','student-phone','guard','shopkeeper'].includes(a.name))
        .map(a => [a.position.x, a.position.z, .54, .54])""")
    data['obstacles'].extend(actors)
    start = page.evaluate('[__cam.position.x, __cam.position.z]')
    path = route(data, start, goal)
    page.evaluate(STEER, path)
    page.keyboard.down('w')
    try:
        page.wait_for_function('window.__walked', timeout=8000 + len(path) * 400)
    finally:
        page.keyboard.up('w')
    frames(page, 12)


# A finished mission leaves an ordinary place. An unfinished one is played by tools/smoke_missions.py.
DONE = """if (!sessionStorage.getItem('fresh')) {
  for (const [place, progress] of [['junkyard', 3], ['office', 6], ['house', 5]])
    localStorage.setItem('margin.mission.' + place, JSON.stringify({ version: 1, progress, checkpoint: -1, done: true }))
  localStorage.setItem('karm-kaand:journey', JSON.stringify({v:1, job:true, deal:true}))
  localStorage.setItem('karm-kaand:exam-morning', JSON.stringify({v:1, steps:{'basti-night':11,hall:8}}))
}"""


def travel(page, build):
    """Go to every registered place and back: on foot through its door, or from the auto's list by keys and by mouse."""
    places = registry()
    data = {name: json.loads((build / f"{place['prefix']}.json").read_text(encoding='utf-8'))
            for name, place in places.items() if place['prefix'] and not place.get('soon')}
    ready = page.locator('body[data-ready="1"]')
    menu = page.locator('#ride-menu')
    street = street_doors(page)
    auto = next(exit for exit in street if exit.get('rides'))
    query = """import {rideDestinations} from './src/rides.js'
import {places} from './src/place.js'
console.log(JSON.stringify([true,false].map(office =>
    rideDestinations(null, places, id => id !== 'office' || office).map(ride => ride.to))))"""
    rides, fresh_rides = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '-e', query], cwd=ROOT, encoding='utf-8'))

    lane = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '-e', """import {joins, mover} from './src/joins.js'
const [x, z] = joins.street.arrive
console.log(JSON.stringify(mover(joins.street).flat(x, z)))"""], cwd=ROOT, encoding='utf-8'))

    def arrive(name):
        page.wait_for_function("name => new URLSearchParams(location.search).get('scene') === name", arg=name)
        expect(ready).to_be_visible(timeout=30000)
        page.wait_for_function('window.__cam')
        # The card for the phone message belongs to the classroom chapter only.
        story_prompt = expect(page.locator('#story-prompt'))
        if name == 'classroom':
            story_prompt.to_be_visible()
        else:
            story_prompt.to_be_hidden()

    def leads(exit):
        # Every mission is done here, so a door with a later place leads there.
        return next((to for to in exit.get('after', {}).values() if to in data), exit.get('to'))

    def cross(name, exit, returning=False):
        if returning and exit['to'] == 'street':
            exit = dict(exit, label='Return to Station Road', to='road')
        length = walk(page, data[name], exit)
        print(f"  {name}: walked {length:.0f} m to '{exit['label']}'")
        page.keyboard.press('e')
        arrive(leads(exit))

    road_stops = set()

    def leave(name):
        if name == 'street':  # home: its own doors are walked below
            return
        if name == 'road':
            # Station Road is a hub. Check each back door once, then return to coaching.
            gates = places[name]['exits']
            for gate in gates:
                stop = gate['to']
                # The platform is joined to Station Road, so it has no door there.
                if stop in ('street', 'platform') or stop in road_stops:
                    continue
                cross(name, gate)
                back = next(e for e in places[stop]['exits'] if e.get('to') in ('street', 'road'))
                cross(stop, back, returning=True)
                road_stops.add(stop)
            cross(name, next(g for g in gates if g['to'] == 'street'))
            return
        if name == 'platform':
            walk(page, None)
            steer(page, data_on(page), [38.2, 0])
            road_stops.add(name)
            leave('road')
            return
        if name == 'classroom':
            face_hallway(page, places[name]['exits'][0])
            page.keyboard.press('e')
            arrive('street')
            return
        print(f'  {name}: walked {walk(page, data[name]):.0f} m in')
        exits = places[name]['exits']
        home = next((e for e in exits if e.get('to') == 'street'), exits[-1])
        for exit in exits:
            # The stairs down from the site are only there for somebody who climbed up.
            if exit is home or (name == 'site' and exit.get('stairs')):
                continue
            here = page.url
            cross(name, exit)
            if exit.get('stairs'):
                cross(exit['to'], next(e for e in places[exit['to']]['exits'] if e.get('stairs')))
            else:
                leave(exit['to'])
            page.goto(here)
            arrive(name)
        cross(name, home)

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
        if leads(exit) in data:
            walk(page, data['street'], exit)
            page.keyboard.press('e')
            arrive(leads(exit))
            leave(leads(exit))
    visited = {'street', *rides, *road_stops, *(leads(exit) for exit in street if exit.get('to'))}
    # Before the office mission, a door with a later place still leads to the first one.
    page.evaluate("sessionStorage.setItem('fresh', 1); localStorage.removeItem('margin.mission.office')")
    page.reload()
    arrive('street')
    walk(page, data['street'], auto)
    page.keyboard.press('e')
    expect(menu).to_be_visible()
    assert menu.locator('button[data-to]').evaluate_all('items => items.map(b => b.dataset.to)') == fresh_rides
    page.keyboard.press('Escape')
    for exit in street:
        if exit.get('after'):
            # Before the office mission the lane is part of the street: walk in, with no door and no load.
            assert exit['to'] == 'basti', exit
            page.keyboard.down('c')
            steer(page, data_on(page), lane)
            page.keyboard.up('c')
            expect(page.locator('#minimap b')).to_have_text('Vijay Nagar')
            expect(page.locator('#door-prompt')).not_to_have_text('E ' + exit['label'])
            arrive('street')
            visited.add(exit['to'])
    assert visited >= set(data), f'no way to {set(data) - visited}'
    print(f'TRAVEL SMOKE OK ({len(visited)} places)')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path, nargs='?', default=ROOT / 'node_modules/.margin-street')
    parser.add_argument('--fixture', action='store_true')
    parser.add_argument('--part', choices=('street', 'travel'), help='run one half only, so both can run side by side')
    parser.add_argument('--url', help='use an existing local server for the build')
    parser.add_argument('--evidence', type=Path, help='path prefix for round-trip screenshots')
    args = parser.parse_args()
    assert (args.build / 'index.html').is_file(), 'Build folder is missing index.html'
    if args.fixture and args.url:
        parser.error('--fixture requires the script to serve the fixture')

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

        server = None
        if args.url:
            url = args.url.rstrip('/') + '/'
        else:
            server = AssetServer(('127.0.0.1', 0), partial(StreetHandler, directory=str(args.build)))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            url = f'http://127.0.0.1:{server.server_port}/'
        problems = []
        blocked_account = set()
        try:
            with file_lock('browser'), sync_playwright() as p:
                browser = p.chromium.launch(channel='msedge', headless=True, args=['--force_high_performance_gpu'])
                context, page = open_guest(browser, url, problems, blocked_account)
                if args.part != 'travel':
                    page.goto(url + '?scene=street&quality=base')
                    try:
                        difference = check(page, url, data, args.evidence)
                    except Exception:
                        print(f'Street smoke stopped at {page.url}\n' + '\n'.join(problems))
                        capture(page, args.evidence, 'failure')
                        raise
                    renderer = page.evaluate('''() => {
                        const gl = __cam.getScene().getEngine()._gl
                        const info = gl.getExtension('WEBGL_debug_renderer_info')
                        return gl.getParameter(info?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER)
                    }''')
                    assert not problems, '\n'.join(problems)
                    print(f'STREET SMOKE OK ({difference:.1%} of pixels changed while walking; round trip, phone, pause, G and T)')
                    print(f'Edge WebGL renderer: {renderer}')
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
                    page.add_init_script(DONE)
                    page.goto(url + '?scene=street&quality=cinema')
                    expect(page.locator('body[data-ready="1"]')).to_be_visible()
                    page.wait_for_function('window.__cam')
                    travel(page, args.build)
                    page.route('**/basti-night*', lambda route: route.fulfill(status=404, body='Missing'))
                    problems.clear()
                    page.goto(url + '?scene=basti-night')
                    page.wait_for_function("new URLSearchParams(location.search).get('scene') === 'basti'")
                    expect(page.locator('body[data-ready="1"]')).to_be_visible(timeout=30000)
                    expect(page.locator('#story-prompt')).to_be_hidden()
                    problems[:] = [problem for problem in problems if '404' not in problem]
                    print('NIGHT LANE FALLBACK OK (the day lane opens instead)')
                    assert not problems, '\n'.join(problems)
                if blocked_account:
                    print('Blocked guest startup requests: ' + ', '.join(sorted(blocked_account)))
                context.close()
                browser.close()
        finally:
            if server:
                server.shutdown()


if __name__ == '__main__':
    main()
