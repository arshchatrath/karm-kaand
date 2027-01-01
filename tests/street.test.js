import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { CHAPTERS, PARTS } from '../src/chapters.js'
import { arrivalSpawn, canWalk, decodeExterior, leadsTo, isOpen, nearestExit, places, ridesFrom, sceneName } from '../src/place.js'
import { along, casts } from '../src/cast.js'
import { readGlb } from '../src/props.js'
import { createTerrain } from '../src/terrain.js'
import { coachingBounds } from '../src/coaching-interior.js'
import { eastBendExit, extendEastBend, openEastBend } from '../src/east-bend.js'

// Station Road with its east bend, which src/street.js draws and opens at run time.
function bentRoad() {
  const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
  const data = decodeExterior(JSON.parse(read('road.json')), new Uint8Array(read('road.bin')).buffer)
  extendEastBend(data)
  openEastBend(data)
  return data
}
const roadDoors = places.road.exits.map(exit => exit.to === 'street' ? { ...exit, ...eastBendExit } : exit)

test('each Station Road doorway returns to the correct side of the crossing', () => {
  const road = bentRoad()
  assert.equal(places.road.exits.length,8)
  for (const gate of roadDoors) {
    const exits = places[gate.to].exits
    const index = exits.findIndex(exit=>exit.to==='road' || (gate.to!=='street' && exit.to==='street'))
    assert.ok(index>=0, gate.to)
    const params = new URLSearchParams({via:gate.to+':'+index})
    const arrival = arrivalSpawn(params,'road')
    assert.deepEqual(arrival,gate.arrival,gate.to)
    const [x,z,yaw] = arrival
    assert.ok(canWalk(x,z,road.walk,road.obstacles),gate.to)
    assert.equal(nearestExit(roadDoors,x,z),null)
    const facing = (x-gate.at[0])*Math.sin(yaw)+(z-gate.at[1])*Math.cos(yaw)
    assert.ok(facing>0,gate.to)
  }
})

test('Station Road, the newsroom and platform keep pedestrian paths away from walls and doors', () => {
  for (const name of ['road', 'platform', 'studio']) {
    const place = JSON.parse(readFileSync(new URL('../public/' + name + '.json', import.meta.url)))
    for (const {person, at, walk} of casts[name]) {
      const length = walk?.reduce((sum, [x,z], i) => {
        const [u,v] = walk[(i + 1) % walk.length]
        return sum + Math.hypot(x-u, z-v)
      }, 0) ?? 0
      for (let d = 0; d <= length; d += .05) {
        const [x,z] = at ?? along(walk, d)
        const message = name + ' ' + person + ' at ' + [x,z]
        assert.ok(canWalk(x,z,place.walk,place.obstacles), message)
        assert.ok(places[name].exits.every(({at:[u,v]}) => Math.hypot(x-u,z-v) >= 1.3), message)
      }
    }
  }
})

function fixture() {
  const buffer = new ArrayBuffer(72)
  new Uint32Array(buffer, 60).set([0, 1, 2])
  const data = {
    version: 1, spawn: [0, 0, -3, 0], walk: [-5, 5, -6, 6], entrance: [0, 0],
    obstacles: [[0, 2, 1, 1]], sky: { top: [.2, .3, .6], horizon: [.5, .5, .5] },
    parts: [{ name: 'building', texture: 'exterior-building.webp', scale: 4,
      vertices: 3, indices: 3, positionsOffset: 0, uvsOffset: 36, indicesOffset: 60 }]
  }
  return { data, buffer }
}

test('scene selection accepts registered names and falls back to classroom', () => {
  assert.equal(sceneName('?quality=base&scene=street'), 'street')
  for (const search of ['', '?scene=classroom', '?scene=unknown', '?scene=Street', '?scene=constructor', '?scene=cinema']) {
    assert.equal(sceneName(search), 'classroom')
  }
})

test('nearest exit determines the spawn for its destination', () => {
  const close = { at: [0, 0], label: 'Go downstairs', to: 'street', spawn: [3, 5, 0] }
  const far = { at: [1, 0], label: 'Go inside', to: 'classroom', spawn: [2, 3, 1] }
  const registry = { ...places, rooftop: { prefix: 'rooftop', exposure: 2, exits: [far, close] } }
  const search = new URLSearchParams('?scene=street&via=rooftop:1')

  assert.equal(sceneName('?scene=rooftop', registry), 'rooftop')
  assert.equal(nearestExit(registry.rooftop.exits, .2, 0), close)
  assert.equal(nearestExit(registry.rooftop.exits, .8, 0), far)
  assert.equal(nearestExit(registry.rooftop.exits, 0, 1.5), null)
  assert.deepEqual(arrivalSpawn(search, 'street', registry), close.spawn)
  assert.equal(arrivalSpawn(search, 'classroom', registry), undefined)
  for (const via of ['', '&via=rooftop:9', '&via=constructor:0', '&via=rooftop:']) {
    assert.equal(arrivalSpawn(new URLSearchParams('?scene=street' + via), 'street', registry), undefined)
  }
})

test('exterior geometry decodes aligned, bounded positions, UVs and indices', () => {
  const { data, buffer } = fixture()
  const { parts: [part] } = decodeExterior(data, buffer)
  assert.equal(part.positions.length, 9)
  assert.equal(part.uvs.length, 6)
  assert.deepEqual([...part.indices], [0, 1, 2])
})

test('exterior rejects incompatible, malformed and truncated assets', () => {
  for (const corrupt of [
    data => { data.version = 2 },
    data => { data.walk = [1, -1, -5, 5] },
    data => { data.parts[0].positionsOffset = 1 },
    data => { data.parts[0].uvsOffset = 0 },
    data => { data.parts[0].indicesOffset = 64 },
    data => { data.parts[0].texture = '../file.webp' },
    (_, buffer) => { new Uint32Array(buffer, 60)[0] = 3 },
    (_, buffer) => { new Float32Array(buffer)[0] = NaN }
  ]) {
    const { data, buffer } = fixture()
    corrupt(data, buffer)
    assert.throws(() => decodeExterior(data, buffer), /exterior/)
  }
})

test('walking respects bounds and clearance around rectangular obstacles', () => {
  const { data: { walk, obstacles } } = fixture()
  assert.ok(canWalk(0, -3, walk, obstacles))
  assert.ok(canWalk(.73, 2, walk, obstacles))
  assert.ok(!canWalk(.71, 2, walk, obstacles))
  assert.ok(!canWalk(0, 2, walk, obstacles))
  assert.ok(!canWalk(-5, 0, walk, obstacles))
  assert.ok(!canWalk(0, 6, walk, obstacles))
})

const file = path => readFileSync(new URL('../' + path, import.meta.url))
const baked = Object.entries(places).filter(([, place]) => place.prefix && !place.soon)
  .map(([name, place]) => [name, place, JSON.parse(file(`public/${place.prefix}.json`))])

test('the open route crosses Coaching Street and reaches the opposite storefronts', () => {
  const [, , street] = baked.find(([name]) => name === 'street')
  const ground = createTerrain('street', street)
  // Cross by Sharma Medical, then follow the pavement to the neighbouring shops.
  for (let z = -24.5; z >= -32.3; z -= .1) assert.ok(canWalk(13.4, z, street.walk, street.obstacles), z)
  for (let x = -21; x <= 21; x += .1) assert.ok(canWalk(x, -31.5, street.walk, street.obstacles), x)
  assert.ok(!canWalk(13.4, -32.5, street.walk, street.obstacles))
  assert.ok(!canWalk(-13.51, -29.18, street.walk, street.obstacles), 'the covered auto blocks travel')
  assert.ok(!canWalk(9.48, -29.4, street.walk, street.obstacles), 'the parked motorcycle blocks travel')
  const up = ground.actionAt(13.4, -29.85, 0, -1)
  assert.equal(up?.kind, 'climb')
  assert.equal(ground.heightAt(up.x, up.z), .15)
  const down = ground.actionAt(up.x, up.z, 0, 1)
  assert.equal(down?.kind, 'hop')
  assert.equal(ground.heightAt(down.x, down.z), 0)
})

test('a player can walk from every way in to every way out', () => {
  for (const [name, registered, metadata] of baked) {
    const exits = name === 'road' ? roadDoors : registered.exits
    const place = name === 'road' ? bentRoad() : { ...metadata }
    if (name === 'street') coachingBounds(place)
    const { spawn, walk, obstacles } = place
    const arrivals = Object.values(places).flatMap(place => place.exits).filter(exit => exit.to === name && exit.spawn)
    const starts = [[spawn[0], spawn[2]], ...arrivals.map(exit => exit.spawn)]
    for (const [x, z] of starts) assert.ok(canWalk(x, z, walk, obstacles), `${name}: stuck at ${x}, ${z}`)
    const seen = new Set(['0,0']), queue = [[0, 0]]
    for (const [i, j] of queue) for (const [a, b] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]]) {
      if (seen.has(a + ',' + b) || !canWalk(spawn[0] + a * .2, spawn[2] + b * .2, walk, obstacles)) continue
      seen.add(a + ',' + b)
      queue.push([a, b])
    }
    const near = ([x, z], reach) => queue.some(([i, j]) => Math.hypot(spawn[0] + i * .2 - x, spawn[2] + j * .2 - z) < reach)
    for (const start of starts) assert.ok(near(start, .3), `${name}: cut off at ${start}`)
    for (const exit of exits) assert.ok(near(exit.at, .6), `${name}: ${exit.label}`)
  }
})

test('every place can be reached, and shows its own chapter from the story while it loads', () => {
  const page = file('index.html').toString().replaceAll('\r', '')
  const words = name => new Function(`return ${page.match(new RegExp(`const ${name} = (\\{[^]*?\\})\n(?:const|//)`))[1]}`)()
  const chapters = words('chapters'), scenes = words('scenes')
  // One title card name for each chapter in the script's table.
  assert.deepEqual(Object.values(chapters), CHAPTERS)
  assert.deepEqual(words('parts'), PARTS)
  assert.equal(file('docs/story/SCRIPT.md').toString().match(/^\| \d\. /gm).length, CHAPTERS.length)
  for (const [name, place] of Object.entries(places)) {
    const doors = Object.values(places).some(({ exits }) => exits.some(exit => [exit.to, ...Object.values(exit.after ?? {})].includes(name)))
    assert.ok(doors || place.ride || place.soon, name)
    for (const exit of place.exits) assert.ok(exit.rides || Object.hasOwn(places, exit.to), exit.label)
    const [word, chapter, line, later = {}] = scenes[name]
    assert.ok(word && line && chapters[chapter], name)
    for (const [mission, next] of Object.entries(later)) assert.ok(places[mission] && chapters[next], name)
  }
})

test('a door leads to the later place only after the mission, and only when that place is baked', () => {
  const door = { to: 'day', after: { job: 'night' } }
  assert.equal(leadsTo(door, () => false, { night: {} }), 'day')
  assert.equal(leadsTo(door, name => name === 'job', { night: {} }), 'night')
  assert.equal(leadsTo(door, () => true, { night: { soon: true } }), 'day')
  assert.equal(leadsTo({ to: 'day' }, () => true, {}), 'day')
  for (const [name, { instead, exits }] of Object.entries(places)) {
    if (instead) assert.ok(places[instead].prefix && !places[instead].soon && !places[instead].instead, name)
    for (const { after = {} } of exits) for (const [job, next] of Object.entries(after)) assert.ok(places[job] && places[next], name)
  }
})

test('the exam hall opens only after the office mission', () => {
  const after = name => name === 'office', before = () => false
  for (const [done, open] of [[before, false], [after, true]]) {
    assert.equal(isOpen(places.hall, done), open)
    assert.equal(ridesFrom(null, places, done).some(ride => ride.to === 'hall'), open)
  }
  assert.ok(places['basti-night'].exits.some(exit => exit.to === 'hall'))
  for (const [name, { needs }] of Object.entries(places)) assert.ok(!needs || places[needs], name)
})

test('nobody in the exam hall stands in a desk, by a door or on the way to seat 15', () => {
  const [, , { walk, obstacles, spawn }] = baked.find(([name]) => name === 'hall')
  const way = [[spawn[0], spawn[2]], [0, spawn[2]], [0, 1.8], [-.42, 1.8]]
  for (const { at, walk: round } of casts.hall) {
    const length = round?.reduce((sum, [x, z], i) => sum + Math.hypot(x - round.at(i - 1)[0], z - round.at(i - 1)[1]), 0) ?? 0
    for (let gone = 0; gone <= length; gone += .1) {
      const [x, z] = at ?? along(round, gone)
      assert.ok(canWalk(x, z, walk, obstacles), `in the furniture at ${x}, ${z}`)
      for (const door of [[0, -10.11], ...places.hall.exits.map(exit => exit.at)]) assert.ok(Math.hypot(x - door[0], z - door[1]) > 1, `by the door at ${x}, ${z}`)
      for (let step = 0; step < 15.5; step += .1) {
        const [u, v] = along(way, step)
        assert.ok(Math.hypot(x - u, z - v) > 1, `in the way at ${x}, ${z}`)
      }
    }
  }
})

test('a mission can limit where the auto goes', () => {
  const all = ridesFrom().map(ride => ride.to)
  assert.ok(all.includes('office') && !all.includes('street'))
  assert.deepEqual(ridesFrom(['office', 'nowhere']).map(ride => ride.to), ['office'])
  assert.deepEqual(ridesFrom([]), [])
  for (const ride of ridesFrom()) assert.ok(ride.label && ride.note && !places[ride.to].soon)
})

test('loose models are readable and stand inside their place', () => {
  for (const [name, { props = [] }, { walk: [x0, x1, z0, z1] }] of baked) for (const prop of props) {
    const { buffer, byteOffset, byteLength } = file('public/' + prop.file)
    const parts = readGlb(buffer.slice(byteOffset, byteOffset + byteLength))
    assert.ok(parts.length, prop.name)
    for (const part of parts) assert.ok(part.positions.length && Math.max(...part.indices) < part.positions.length / 3, prop.name)
    const [x, , z] = prop.at
    assert.ok(x > x0 && x < x1 && z > z0 && z < z1, `${name}: ${prop.name}`)
  }
  assert.throws(() => readGlb(new ArrayBuffer(40)))
})
