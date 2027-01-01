import test from 'node:test'
import assert from 'node:assert/strict'
import { atlasLocation, atlasMarkers, canTravel, spots } from '../src/city-atlas.js'
import { cityRoute } from '../src/city-route.js'
import { places, missionDone } from '../src/place.js'
import { register } from 'node:module'
import { chapterAccess, loadJourney } from '../src/city-route.js'
import { levels } from '../src/levels.js'
import { iraDestination, loadChoice, loadGuardCall } from '../src/story.js'
import { joinFor, mover } from '../src/joins.js'

const route = (next, open) => ({ next, destinations: [...new Set(spots.flatMap(spot => spot.ids))]
  .map(id => ({ id, label: id, note: 'why ' + id, locked: !open.includes(id) })) })
const find = (markers, key) => markers.find(marker => marker.key === key)

test('every guide destination has one spot on the map, and home is shared', () => {
  const ids = spots.flatMap(spot => spot.ids)
  const real = cityRoute('classroom', {}, () => false).destinations.map(place => place.id)
  assert.deepEqual([...ids].sort(), [...real].sort())
  assert.ok(real.every(id => places[id]))
  assert.equal(atlasMarkers(route(null, []), 'classroom').length, 12)
  assert.ok(spots.every(({ x, y }) => x > 0 && x < 100 && y > 0 && y < 100))
})

test('locked places stay on the map with their reason and never travel', () => {
  const markers = atlasMarkers(route('street', ['street']), 'classroom')
  const office = find(markers, 'office')
  assert.equal(office.reason, 'Locked. why office')
  assert.equal(office.travel, false)
  assert.equal(find(markers, 'street').travel, true)
  assert.equal(canTravel(route(null, []), 'office', 'classroom'), false)
})

test('the shared home marker never unlocks study night', () => {
  const day = find(atlasMarkers(route('basti-night', ['basti']), 'street'), 'home')
  assert.deepEqual([day.id, day.travel], ['basti', true])
  const night = find(atlasMarkers(route('basti-night', ['basti', 'basti-night']), 'basti'), 'home')
  assert.deepEqual([night.id, night.travel, night.next], ['basti-night', true, true])
  const here = find(atlasMarkers(route(null, ['basti', 'basti-night']), 'basti'), 'home')
  assert.deepEqual([here.id, here.current, here.travel], ['basti', true, false])
})

test('a joined street uses the given location, and read only blocks all travel', () => {
  const open = ['street', 'basti']
  const markers = atlasMarkers(route(null, open), 'basti')
  assert.equal(find(markers, 'home').current, true)
  assert.equal(find(markers, 'street').travel, true)
  assert.ok(atlasMarkers(route('street', open), 'basti', true).every(marker => !marker.travel))
})

// The exam reader and the guide both import CSS, which Node cannot load.
register('data:text/javascript,' + encodeURIComponent(`export const load = (url, context, next) =>
  url.endsWith('.css') ? { format: 'module', source: '', shortCircuit: true } : next(url, context)`))
const { epilogueBeat, loadStep, scripts } = await import('../src/exam-morning.js')
const { mountCityGuide } = await import('../src/city-guide.js')

// The state main.js hands to cityRoute, read from a level preset by the production loaders.
function play(entry) {
  const data = new Map(Object.entries(entry.save))
  const storage = { getItem: key => data.get(key) ?? null, setItem: (key, value) => data.set(key, value) }
  globalThis.localStorage = storage
  const finished = id => loadStep(storage, id) === scripts[id].lines.length
  const state = { ...loadJourney(storage), studied: finished('basti-night'), examOver: finished('hall'),
    endBeat: epilogueBeat(storage), choice: loadChoice(storage), ira: iraDestination(storage).scene,
    guardCalled: loadGuardCall(storage), oneWorld: true }
  return { state, data, route: (name = entry.scene) => cityRoute(name, state, missionDone) }
}

// What each preset may travel to, in chapter order.
const first = ['classroom', 'street', 'basti', 'road']
const afterDate = [...first, 'rooftop']
const home = [...afterDate, 'house']
const yard = [...home, 'junkyard']
const den = [...yard, 'site']
const desk = [...den, 'office']
const night = [...desk, 'basti-night']
const morning = [...night, 'hall']
const all = [...morning, 'platform', 'studio']
const expected = { dream: first, classroom: first, street: first, 'first-date': first, rooftop: afterDate, basti: home, house: home,
  'guard-first': yard, site: den, 'guard-second': den, 'house-night': den, office: desk, 'basti-night': night,
  hall: morning, road: all, platform: all, studio: all }

test('all five chapters draw one city map and lock it by their own saved progress', () => {
  assert.equal(levels.length, 17)
  assert.deepEqual([...new Set(levels.map(level => level.chapter))], [1, 2, 3, 4, 5])
  const before = JSON.stringify(levels)
  const layout = spots.map(({ key, x, y }) => [key, x, y])
  for (const entry of levels) {
    const { route, state, data } = play(entry)
    const now = route()
    assert.equal(now.chapter, entry.chapter, entry.id)
    const open = now.destinations.filter(place => !place.locked).map(place => place.id)
    assert.deepEqual([...open].sort(), [...expected[entry.id]].sort(), entry.id)
    const access = chapterAccess(state, missionDone)
    assert.deepEqual(open, now.destinations.map(p => p.id).filter(id => access[id] === true), entry.id)
    if (now.next) assert.ok(open.includes(now.next), entry.id + ' points at a locked stop')
    for (const here of open) {
      const markers = atlasMarkers(route(here), here)
      assert.deepEqual(markers.map(({ key, x, y }) => [key, x, y]), layout, entry.id)
      assert.equal(markers.filter(marker => marker.current).length, 1, entry.id + ' ' + here)
      for (const marker of markers) {
        if (marker.travel) assert.ok(open.includes(marker.id) && marker.id !== here, entry.id + ' ' + marker.id)
        if (marker.locked) assert.ok(!marker.travel && !marker.next && marker.reason.startsWith('Locked. '), entry.id)
      }
      assert.ok(atlasMarkers(route(here), here, true).every(marker => !marker.travel), entry.id)
    }
    assert.deepEqual(Object.fromEntries(data), entry.save, entry.id + ' changed the save')
  }
  assert.equal(JSON.stringify(levels), before)
})

test('the guard sequence moves the next marker between the yard, the den and the office', () => {
  const at = id => play(levels.find(level => level.id === id))
  const next = (id, here) => atlasMarkers(at(id).route(here), here).filter(marker => marker.next).map(marker => marker.id)
  assert.deepEqual(next('guard-first', 'street'), ['junkyard'])
  assert.deepEqual(next('site', 'junkyard'), ['site'])
  assert.deepEqual(next('guard-second', 'site'), ['junkyard'])
  assert.deepEqual(next('office', 'junkyard'), ['office'])
  assert.deepEqual(next('basti-night', 'office'), ['basti-night'])
  assert.deepEqual(next('hall', 'basti-night'), ['hall'])
})

test('the home point shows the player and the study night together, only once the office is done', () => {
  const marker = (id, here) => find(atlasMarkers(play(levels.find(level => level.id === id)).route(here), here), 'home')
  const early = marker('office', 'basti')
  assert.deepEqual([early.id, early.current, early.next, early.travel], ['basti', true, false, false])
  const both = marker('basti-night', 'basti')
  assert.deepEqual([both.id, both.current, both.next, both.travel], ['basti-night', true, true, true])
  assert.equal(both.reason, 'You are here. Next stop. Travel here')
  const inside = marker('basti-night', 'basti-night')
  assert.deepEqual([inside.id, inside.current, inside.travel], ['basti-night', true, false])
})

test('joined scenes report the district the player is standing in', () => {
  play(levels[0])
  const lane = joinFor('basti', () => false), station = joinFor('platform', () => false)
  const move = mover(lane), [ax, az] = move.flat(...lane.arrive)
  assert.equal(atlasLocation('street', lane, ax, az), 'basti')
  assert.equal(atlasLocation('street', lane, ...move.flat(-9.4, -.1)), 'basti')
  assert.equal(atlasLocation('street', lane, 0, -5), 'street')
  for (const z of [-7, 0, 9, 27]) assert.equal(atlasLocation('street', lane, -44, z), 'street', 'Upper Lane ' + z)
  assert.equal(atlasLocation('road', station, ...mover(station).flat(station.arrive[0], station.arrive[1])), 'platform')
  assert.equal(atlasLocation('road', station, 0, 0), 'road')
  assert.equal(atlasLocation('road', station, -30, 28), 'road', 'Kabadi Road')
  assert.equal(atlasLocation('basti-night', null, ax, az), 'basti-night')
  assert.equal(atlasLocation('classroom', lane, ax, az), 'classroom')
})

// Just enough DOM to mount the real guide and press its real buttons.
function element() {
  const found = new Map(), handlers = {}, attributes = {}
  const node = { children: [], dataset: {}, style: {}, handlers, attributes, open: false, hidden: false,
    classList: { toggle() {}, add() {}, contains: () => false },
    querySelector: selector => found.get(selector) ?? found.set(selector, element()).get(selector),
    get firstElementChild() { return node.querySelector('first') },
    get nextElementSibling() { return node.querySelector('sibling') },
    addEventListener: (type, run) => { handlers[type] = run },
    setAttribute: (key, value) => { attributes[key] = value },
    append: (...more) => node.children.push(...more),
    replaceChildren: (...more) => { node.children = more },
    insertAdjacentHTML() {}, remove() {}, focus() {},
    showModal: () => { node.open = true }, close: () => { node.open = false },
    click: () => handlers.click?.() }
  return node
}

test('pressing locked markers and cards, or any of them during a mission, never travels', () => {
  const saved = [globalThis.document, globalThis.addEventListener, globalThis.setInterval]
  try {
    for (const readOnly of [false, true]) for (const entry of levels) {
      const { route } = play(entry)
      const page = element()
      page.body = element()
      globalThis.document = { body: page.body, hidden: true, createElement: element,
        querySelector: selector => selector.includes('[open]') ? null : page.querySelector(selector) }
      globalThis.addEventListener = () => {}
      globalThis.setInterval = () => 0
      const went = []
      mountCityGuide({ name: entry.scene, getRoute: route, go: id => went.push(id), busy: () => false,
        readOnly: () => readOnly })
      const dialog = page.querySelector('#city-guide')
      const press = button => { dialog.open = true; button.click() }
      page.querySelector('#city-guide-trigger').click()
      const markers = dialog.querySelector('.guide-markers').children
      const cards = dialog.querySelector('.guide-destinations').children
      assert.equal(markers.length, 12)
      assert.equal(cards.length, 13)
      markers.forEach(press)
      // A real disabled button swallows the click; press it anyway to prove the guide's own gate holds.
      cards.forEach(card => press(card.firstElementChild))
      const open = route().destinations.filter(p => !p.locked && p.id !== entry.scene).map(p => p.id)
      if (readOnly) assert.deepEqual(went, [], entry.id)
      else assert.deepEqual([...new Set(went)].sort(), open.sort(), entry.id)
    }
  } finally {
    [globalThis.document, globalThis.addEventListener, globalThis.setInterval] = saved
  }
})
