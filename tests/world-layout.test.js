import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { cityRoute, chapterAccess } from '../src/city-route.js'
import { mover } from '../src/joins.js'
import { canWalk, decodeExterior } from '../src/place.js'
import { extendStationRoad, openStationBounds } from '../src/station-kabadi.js'
import { openKabadi, openWorldRoad, trimWorldGuest } from '../src/world-geometry.js'
import { eastApproach, eastLink, houseNight, houseTraverse, roadDoors, sections, streamSections, within, yardPassage } from '../src/world-layout.js'
import { rideRoute } from '../src/world-ride.js'
import { shopOpenings, shutterMatrices } from '../src/shutters.js'

function fixture(id) {
  const base = new URL('../public/' + id, import.meta.url)
  const bin = readFileSync(base.href.startsWith('file:') ? new URL(base.href + '.bin') : base)
  const meta = JSON.parse(readFileSync(new URL(base.href + '.json')))
  return decodeExterior(meta, bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength))
}

test('the four road fronts only get a passage when the story unlocks them', () => {
  const access = { house: true, office: true, hall: true, studio: false }
  const place = fixture('road'), move = mover(sections.road)
  extendStationRoad(place, openKabadi(access), sections.road.at)
  openStationBounds(place, openKabadi(access))
  openWorldRoad(place, access, 'day', fixture('bend'))
  assert.ok(place.parts.some(part => part.name === 'bend-ground'))
  assert.equal(place.bendObstacles.length, 7)
  assert.ok(!place.parts.some(part => part.name === 'studio-entry'))
  for (const [id, { mouth }] of roadDoors(access)) {
    const [x, z] = move.local(...mouth)
    assert.ok(canWalk(x, z, place.walk, place.obstacles), id + ' mouth')
    const interior = fixture(id)
    trimWorldGuest(interior, id, access)
    const [a, , b] = interior.spawn
    assert.ok(canWalk(a, b, interior.walk, interior.obstacles), id + ' arrival')
    const world = mover(sections[id])
    const [u, v] = world.local(...world.flat(a, b))
    assert.ok(Math.abs(u - a) + Math.abs(v - b) < 1e-8)
  }
})

test('the night route has two reversible crossings and a shut front door', () => {
  const access = { house: true }
  const road = fixture('road-night'), house = fixture('house-night')
  const street = mover(sections.road), room = mover(sections.house)
  extendStationRoad(road, openKabadi(access), sections.road.at)
  openStationBounds(road, openKabadi(access))
  openWorldRoad(road, access, 'night', fixture('bend-night'))
  trimWorldGuest(house, 'house', access, 'night')
  assert.ok(road.parts.some(part => part.name === 'house-court-brick'))
  assert.ok(house.obstacles.includes(houseNight.door))
  const { wall, window, spawn } = houseNight
  for (const [x, z] of [spawn, [63.8, 6], [wall.x - .7, wall.z], [window.x, window.z + .64]]) {
    assert.ok(canWalk(...street.local(x, z), road.walk, road.obstacles), x + ', ' + z)
  }
  assert.ok(!canWalk(...street.local(wall.x, wall.z), road.walk, road.obstacles))
  for (const [x, z, dx, dz, label] of [
    [...spawn, -1, 0, 'Climb'], [wall.x - .66, wall.z, 1, 0, 'Climb'],
    [window.x, window.z + .62, 0, -1, 'Roll inside'], [window.x, window.z - .62, 0, 1, 'Roll outside']
  ]) {
    const { a, b, action } = houseTraverse(x, z, dx, dz)
    assert.equal(action.label, label)
    const clear = (x, z) => z < window.z ? canWalk(...room.local(x, z), house.walk, house.obstacles)
      : canWalk(...street.local(x, z), road.walk, road.obstacles)
    if (label !== 'Climb') assert.ok(clear(a, b) && clear(action.x, action.z), label)
    assert.equal(houseTraverse(x, z, -dx, -dz), null)
  }
  assert.equal(houseTraverse(49, .15, 0, 1), null)
})

test('the side passage reaches the usable aisle on both sides, clear of the den stair', () => {
  const access = { site: true, junkyard: true }
  const [left, right, back, front] = yardPassage
  const z = (back + front) / 2
  for (const id of ['junkyard', 'site']) {
    const place = fixture(id), move = mover(sections[id])
    trimWorldGuest(place, id, access)
    const [a, b] = id === 'site' ? [right, 13.9] : [-12, left]
    const floor = place.floors?.[0] ?? place
    for (let x = a; x <= b; x += .05)
      assert.ok(canWalk(...move.local(x, z), floor.walk, floor.obstacles), id + ' at ' + x)
  }
})

test('one shutter atlas fits the closed bays without covering through exits or changing collisions', () => {
  assert.equal(fixture('shutter').parts.length, 1)
  const street = shopOpenings('exterior', { join: true }, true)
  for (const [x, , z, w] of street) if (Math.abs(z + 8) < .4) {
    for (const door of [-27.15, -3]) assert.ok(Math.abs(door - x) > w / 2 + .5)
  }
  for (const light of ['', '-night']) {
    const road = fixture('road' + light), access = { site: true, junkyard: true }
    extendStationRoad(road, openKabadi(access), sections.road.at)
    openStationBounds(road, openKabadi(access))
    openWorldRoad(road, access, light ? 'night' : 'day', fixture('bend' + light))
    const before = structuredClone(road.obstacles)
    const matrices = shutterMatrices(shopOpenings('road', road, true))
    assert.ok(matrices.length >= 50 * 16 && matrices.every(Number.isFinite))
    assert.deepEqual(road.obstacles, before)
    for (const [x, z] of [[28,-21], [28,-15], [28,-9], [34,-9]]) {
      assert.ok(canWalk(...mover(sections.road).local(x, z), [-60,0,-30,20], road.bendObstacles))
    }
  }
})

test('streaming keeps an occupied place and releases a late load that is no longer needed', async () => {
  const released = []
  let complete
  const registry = {
    road: { centre: [0, 0], preload: 10, retain: 15 },
    house: { centre: [18, 0], preload: 10, retain: 15 }
  }
  const stream = streamSections(registry, id => id === 'house' ? new Promise(resolve => { complete = resolve })
    : { id, dispose: () => released.push(id) })
  const access = { road: true, house: true }
  await stream.load('road')
  stream.update(9, 0, 'road', access)
  await Promise.resolve()
  const pending = stream.load('house')
  stream.update(-5, 0, 'road', access)
  complete({ id: 'house', dispose: () => released.push('house') })
  assert.equal(await pending, null)
  stream.update(40, 0, 'road', access)
  assert.equal(stream.get('road').id, 'road')
  stream.dispose()
  assert.deepEqual(released, ['house', 'road'])
})

test('both northern exteriors stream into view before their missions unlock', async () => {
  const stream = streamSections(sections, id => ({ id, dispose() {} }))
  stream.update(4, 34, 'road', { road: true, junkyard: 'locked', site: 'locked' })
  await new Promise(resolve => setImmediate(resolve))
  assert.deepEqual(stream.loaded().map(p => p.id), ['road', 'junkyard', 'site'])
  stream.dispose()
})

test('returning from Station Road reloads Coaching Street before the bridge in both lanes', async () => {
  const [, end, back, front] = eastLink.at(-1)
  for (const z of [back + .1, front - .1]) {
    const access = { street: true, road: true }
    const stream = streamSections(sections, id => ({ id, dispose() {} }))
    await stream.load('street')
    stream.update(76, -9, 'road', access)
    assert.equal(stream.get('street'), undefined)
    for (let x = 76; x >= end; x--) stream.update(x, z, 'road', access)
    await new Promise(resolve => setImmediate(resolve))
    assert.ok(stream.get('street'), 'street must be requested while still on Station Road')
    stream.dispose()
  }
})

test('the city trip follows the paved street connection and north arm to the guard', () => {
  const path = rideRoute('street', 'junkyard', [6.6, -14.6])
  assert.ok(path.some(([x, z]) => within(x, z, eastApproach, .01)))
  assert.ok(path.some(([x, z]) => x === 76 && z === 34))
  assert.deepEqual(path.slice(1, 4), [[6.6, -21], [28, -21], [28, -9]])
  for (const [i, [west, east, south, north]] of eastLink.entries())
    assert.ok(Math.abs((i === 1 ? east - west : north - south) - 8.72) < .001)
  assert.deepEqual(path.at(-1), [-12, 38.2])
})

test('the new story leads to the bag before the mic, then the office map', () => {
  const done = id => id === 'site'
  const state = { oneWorld: true, ira: 'house', visited: true, job: true }
  assert.equal(cityRoute('site', state, done).next, 'junkyard')
  state.micOffer = true
  assert.equal(cityRoute('junkyard', state, done).next, 'house')
  assert.notEqual(chapterAccess(state, done).office, true)
  assert.equal(cityRoute('house', state, id => ['site', 'house'].includes(id)).next, 'junkyard')
  state.deal = true
  assert.equal(cityRoute('junkyard', state, done).next, 'office')
})

test('the house threshold is at most four metres from its street entrance', () => {
  const house = sections.house
  const threshold = mover(house).flat(-2.95, -3.54)
  assert.ok(Math.hypot(threshold[0] - house.mouth[0], threshold[1] - house.mouth[1]) <= 4)
})
