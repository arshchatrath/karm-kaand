import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { cameraClearance } from '../src/chase-camera.js'
import { chapterAccess } from '../src/city-route.js'
import { directions } from '../src/directions.js'
import { createInteractions } from '../src/interact.js'
import { framePart, joinFor, joins, mover } from '../src/joins.js'
import { createMotor } from '../src/locomotion.js'
import { arrivalSpawn, canWalk, decodeExterior, places } from '../src/place.js'
import { extendStationRoad, kabadiFloor, onKabadi, openStationBounds, southBarrier, stationArrival, stationExits, stationLight } from '../src/station-kabadi.js'
import { createTerrain } from '../src/terrain.js'
import { crossingAt, crossings } from '../src/upper-crossing.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const load = name => decodeExterior(JSON.parse(read(name + '.json')), new Uint8Array(read(name + '.bin')).buffer)

// The same steps, in the same order, as installBakedPlace in street.js.
function station(withPlatform) {
  const data = load('road'), old = { walk: data.walk, obstacles: data.obstacles }
  const originals = data.parts.slice()
  let guest
  if (withPlatform) {
    const join = data.join = { host: 'road', ...joins.road }, move = mover(join)
    guest = load('platform')
    for (const part of guest.parts) Object.assign(part, { positions: move.positions(part.positions), cuts: join.trim })
    const gateway = framePart(data.parts, join)
    for (const part of data.parts) part.cuts = join.open
    data.parts.push(gateway)
    old.walk = join.walk
    old.obstacles = [...data.obstacles.filter(box => !join.remove.some(gone => gone.every((n, i) => n === box[i]))), ...guest.obstacles.map(move.box), ...join.blocks]
  }
  extendStationRoad(data)
  data.walk = old.walk
  data.obstacles = old.obstacles
  openStationBounds(data)
  const host = data.parts
  if (guest) data.parts = [...host, ...guest.parts]
  return { data, old, host, originals, open: (x, z) => canWalk(x, z, data.walk, data.obstacles), terrain: createTerrain('road', data) }
}
const cities = { alone: station(false), joined: station(true) }
const exit = to => stationExits.find(one => one.to === to)

function walk(name, from, to, radius = .3) {
  const { data } = cities[name], position = { x: from[0], z: from[1] }, heading = directions(data, to)
  const motor = createMotor('road', data)
  motor.reset(position)
  let point, last, climbed = 0
  for (let i = 0; i < 6000; i++) {
    const { x, z } = position
    if (Math.hypot(x - to[0], z - to[1]) < radius && !motor.busy) return { position, motor, climbed }
    if (!point || Math.hypot(x - last.x, z - last.z) > .12) { point = heading(x, z); last = { x, z } }
    motor.update(position, 1 / 30, { yaw: Math.atan2(point[0] - x, point[1] - z), forward: 1 })
    if (motor.busy) climbed++
  }
  assert.fail(`${name}: stuck at ${JSON.stringify(position)} on the way to ${to}`)
}

for (const name of Object.keys(cities)) {
  const { data, old, open, terrain, host, originals } = cities[name]

  test(name + ': walks from the crossing to both yards and the west end, and back', () => {
    for (const to of [exit('site').at, exit('junkyard').at, [-145.9, 50]]) {
      const { position, motor } = walk(name, [0, 0], to, 1)
      assert.ok(Math.abs(motor.state.height - terrain.heightAt(position.x, position.z)) < .25)
      walk(name, [position.x, position.z], [0, 0])
    }
    assert.equal(terrain.heightAt(-145.9, 50), 3.41)
  })

  test(name + ': old ground is unchanged and nothing leaks past the new walls', () => {
    const seen = new Set(), queue = [[0, 0]], size = .2
    let north = 0
    while (queue.length) {
      const [i, k] = queue.pop(), key = i * 4096 + k, x = i * size, z = k * size
      if (seen.has(key) || !open(x, z)) continue
      seen.add(key)
      if (onKabadi(x, z)) {
        north++
        const link = Math.abs(x) < 5.6 && z < 61, road = x > -148 && x < 5.6 && z > 49.2 && z < 60.6
        assert.ok(link || road, 'leak at ' + [x, z])
      } else if (z < 28.7) assert.ok(canWalk(x, z, old.walk, old.obstacles), 'leak at ' + [x, z])
      queue.push([i + 1, k], [i - 1, k], [i, k + 1], [i, k - 1])
    }
    assert.ok(north > 30000, 'reached ' + north)
    const bz = southBarrier[1]
    for (let x = old.walk[0]; x < old.walk[1]; x += .23) for (let z = bz + .5; z < 28.7; z += .23)
      assert.equal(open(x, z), canWalk(x, z, old.walk, old.obstacles), 'changed at ' + [x, z])
    for (let x = -5.7; x < 5.7; x += .1) assert.equal(open(x, bz), false, 'barrier gap at ' + x)
  })

  test(name + ': a floor is drawn at every step from the station to the west end', () => {
    const cells = new Map()
    for (const { name: part, positions: p, indices, cuts } of data.parts) {
      if (!/ground|sidewalk/.test(part)) continue
      for (let i = 0; i < indices.length; i += 3) {
        const [a, b, c] = [0, 1, 2].map(k => indices[i + k] * 3)
        const x = [p[a], p[b], p[c]], y = [p[a + 1], p[b + 1], p[c + 1]], z = [p[a + 2], p[b + 2], p[c + 2]]
        const area = (x[1] - x[0]) * (z[2] - z[0]) - (x[2] - x[0]) * (z[1] - z[0])
        if (area < 1e-7) continue // the engine culls the back
        for (let u = Math.ceil(Math.min(...x) * 4); u <= Math.max(...x) * 4; u++) for (let v = Math.ceil(Math.min(...z) * 4); v <= Math.max(...z) * 4; v++) {
          const s = ((u / 4 - x[0]) * (z[2] - z[0]) - (x[2] - x[0]) * (v / 4 - z[0])) / area
          const t = ((x[1] - x[0]) * (v / 4 - z[0]) - (u / 4 - x[0]) * (z[1] - z[0])) / area
          if (s < -1e-4 || t < -1e-4 || s + t > 1.0001) continue
          const at = [u / 4, y[0] + (y[1] - y[0]) * s + (y[2] - y[0]) * t, v / 4]
          if (cuts?.some(cut => at.every((n, k) => n > cut[k] && n < cut[k + 3]))) continue
          const key = u + ',' + v
          cells.set(key, Math.max(cells.get(key) ?? -Infinity, at[1]))
        }
      }
    }
    for (let u = -592; u < 24; u++) for (let v = 80; v < 243; v++) {
      const x = u / 4, z = v / 4
      if (!open(x, z)) continue
      const drawn = cells.get(u + ',' + v)
      assert.ok(drawn > terrain.heightAt(x, z) - .3 && drawn < terrain.heightAt(x, z) + .11, `floor ${drawn} at ${[x, z]}`)
    }
  })

  test(name + ': E is offered at each solid gate, and the camera has room on the way back out', () => {
    const clearance = cameraClearance(data)
    for (const to of ['site', 'junkyard']) {
      const door = exit(to), [gx, gz] = door.at
      const player = { position: { x: gx, y: 1.6 + terrain.heightAt(gx, gz - .5), z: gz - .5 }, rotation: { x: 0, y: 0 } }
      const actions = createInteractions(player, clearance)
      const point = () => [gx, terrain.heightAt(gx, gz) + 1.45, gz]
      actions.add({ label: to, reach: 1.5, edge: .38, point })
      for (const dx of [-.8, 0, .8]) for (const dz of [-1.1, -.5, -.15]) {
        Object.assign(player.position, { x: gx + dx, z: gz + dz })
        player.rotation.y = Math.atan2(-dx, -dz)
        assert.ok(open(gx + dx, gz + dz))
        assert.equal(actions.pick()?.label, to, [to, dx, dz].join())
      }
      for (const dx of [-1, 0, 1]) {
        assert.equal(open(gx + dx, gz + .6), false, to + ' is solid')
        assert.ok(clearance(gx + dx, 1.6, gz - .6, 0, 0, 3) < 1, to + ' is drawn shut')
      }
      const [x, z, yaw] = door.arrival
      assert.ok(open(x, z))
      assert.equal(terrain.heightAt(x, z), .105)
      for (const right of [0, .54]) assert.equal(clearance(x, 1.7, z - right, -Math.sin(yaw) * 2.85, .6, -Math.cos(yaw) * 2.85), 1, to + ' camera')
      assert.ok(Math.hypot(x - gx, z - gz) > 1.5)
    }
    for (let x = -147; x < -122; x += 1.3) for (const [z, dz] of [[50.5, -4], [59.5, 4]]) if (open(x, z) && !(x < -143.5 && dz < 0))
      assert.ok(clearance(x, kabadiFloor(x, z) + 1.65, z, 0, .3, dz) < 1, 'camera passes the hill wall at ' + [x, z])
    for (let x = -147; x < -122; x += 1.3) assert.equal(clearance(x, kabadiFloor(x, 55) + 1.65, 55, -1, .4, 0) , 1)
  })

  test(name + ': only the station is clipped, and the hill does not read as a kerb', () => {
    for (const part of host) assert.equal(Boolean(part.cuts), !part.name.startsWith('kabadi-'), part.name)
    assert.deepEqual(originals.map(part => part.positions.length), load('road').parts.map(part => part.positions.length))
    for (let x = -147; x < -118; x += .7) for (const dx of [-1, 1]) assert.equal(terrain.actionAt(x, 55, dx, 0), null, 'hop at ' + x)
    assert.equal(terrain.actionAt(-130, 58.3, 0, 1)?.kind, 'climb')
  })

  test(name + ': the west end offers the lane at the height of the hill', () => {
    const done = () => false, access = chapterAccess({}, done), x = -145.9
    const stop = Array.from({ length: 200 }, (_, i) => 50.402 - i * .01).findLast(z => open(x, z))
    const offer = crossingAt({ scene: 'road', at: [x, stop], done, access })
    assert.equal(offer.label, crossings.road.label)
    assert.ok(Math.abs(offer.point[1] - 4.86) < 1e-9)
    const player = { position: { x, y: 1.6 + terrain.heightAt(x, stop), z: stop }, rotation: { x: 0, y: Math.PI } }
    const actions = createInteractions(player, cameraClearance(data))
    actions.add({ reach: 1.5, edge: .38, point: () => offer.point })
    assert.ok(actions.pick())
    player.position.y = 1.6
    assert.equal(actions.pick(), null, 'the eye must be on the hill')
  })
}

test('the moved doors keep their via ids, and coming back stands beside the same gate', () => {
  assert.equal(stationExits.length, places.road.exits.length)
  places.road.exits.forEach((old, i) => {
    const moved = stationExits[i], { at, arrival, via, ...rest } = moved
    if (!['site', 'junkyard'].includes(old.to)) return assert.equal(moved, old)
    assert.deepEqual(rest, (({ at, arrival, ...others }) => others)(old))
    assert.equal(via, 'road:' + i)
    assert.deepEqual(arrivalSpawn(new URLSearchParams({ via }), old.to), old.spawn)
    const back = places[old.to].exits.findIndex(one => one.to === 'street')
    assert.deepEqual(stationArrival(new URLSearchParams({ via: old.to + ':' + back })), arrival)
  })
  for (const to of ['house', 'office', 'hall', 'studio', 'platform', 'street']) {
    const back = places[to].exits.findIndex(one => one.to === 'road' || (to !== 'street' && one.to === 'street'))
    const params = new URLSearchParams({ via: to + ':' + back })
    assert.deepEqual(stationArrival(params), arrivalSpawn(params, 'road'))
  }
  for (const via of ['', 'road:2', 'site:99', '__proto__:0']) assert.equal(stationArrival(new URLSearchParams({ via })), undefined)
})

test('the chapters still lock both yards and the platform', () => {
  const at = (state, finished) => chapterAccess(state, id => finished.includes(id))
  assert.notEqual(at({}, []).site, true)
  assert.notEqual(at({}, []).junkyard, true)
  assert.equal(at({ guardCalled: true }, ['house']).junkyard, true)
  assert.equal(at({ guardCalled: true, job: true }, ['house']).site, true)
  assert.equal(joinFor('road', () => false, place => at({}, [])[place] === true), null)
})

test('people keep the station light, and the hill gives its own height', () => {
  const { data, old, originals } = cities.alone, calls = []
  const light = stationLight(data.parts, old.walk, (parts, walk) => {
    calls.push({ parts, walk })
    return () => ({ level: calls.length, height: .1 })
  })
  assert.deepEqual(calls[0].parts.slice(0, originals.length), originals)
  assert.equal(calls[0].walk, old.walk)
  const paving = calls[1].parts.find(part => part.name === 'kabadi-sidewalk').positions
  for (let i = 1; i < paving.length; i += 3) assert.ok(Math.abs(paving[i]) < .4, 'slope left in: ' + paving[i])
  assert.equal(light(0, 0).height, .1)
  assert.ok(Math.abs(light(-145.9, 55).height - 3.51) < 1e-9)
})
