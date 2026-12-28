import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { arrivalSpawn, canWalk, decodeExterior, nearestExit, places, ridesFrom, sceneName } from '../src/place.js'
import { readGlb } from '../src/props.js'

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

test('a player can walk from every way in to every way out', () => {
  for (const [name, { exits }, { spawn, walk, obstacles }] of baked) {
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
  const story = file('docs/STORY_DRAFT.md').toString()
  for (const [number, title] of Object.entries(chapters)) assert.ok(story.includes(`| 0${number} ${title} |`), title)
  for (const [name, place] of Object.entries(places)) {
    const doors = Object.values(places).some(({ exits }) => exits.some(exit => exit.to === name))
    assert.ok(doors || place.ride || place.soon, name)
    for (const exit of place.exits) assert.ok(exit.rides || Object.hasOwn(places, exit.to), exit.label)
    const [word, chapter, line, later = {}] = scenes[name]
    assert.ok(word && line && chapters[chapter], name)
    for (const [mission, next] of Object.entries(later)) assert.ok(places[mission] && chapters[next], name)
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
