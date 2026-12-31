import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { cameraClearance } from '../src/chase-camera.js'
import { coachingBounds, extendCoachingStreet } from '../src/coaching-interior.js'
import { extendCoachingStairs, openStairBounds } from '../src/coaching-stairs.js'
import { joinFor, joins, mover } from '../src/joins.js'
import { canWalk, decodeExterior } from '../src/place.js'
import { createTerrain } from '../src/terrain.js'
import { extendUpperLane, extendUpperStreet, kabadiSeam, openUpperLaneBounds, upperLaneHeight } from '../src/upper-lane.js'
import { restoreVijayStairs } from '../src/vijay-stairs.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const load = name => {
  const bytes = read(name + '.bin')
  return decodeExterior(JSON.parse(read(name + '.json')), bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length))
}

// The same steps, in the same order, as installBakedPlace in street.js.
const join = { host: 'street', ...joins.street }, move = mover(join)
const lane = load('basti')
restoreVijayStairs(lane)
for (const part of lane.parts) Object.assign(part, { positions: move.positions(part.positions), cuts: join.trim })
const street = load('exterior')
extendCoachingStreet(street)
extendCoachingStairs(street)
for (const part of street.parts) part.cuts = [...part.cuts ?? [], ...join.open]
const shipped = new Set([...street.parts, ...lane.parts].map(part => part.texture))
const added = [...extendUpperLane(lane), ...extendUpperStreet(street)]
const data = { ...street, join, walk: join.walk, obstacles: [...street.obstacles, ...lane.obstacles.map(move.box), ...join.blocks] }
coachingBounds(data)
openStairBounds(data)
const before = { walk: data.walk, obstacles: data.obstacles }
assert.equal(openUpperLaneBounds(data), true)
const open = (x, z) => canWalk(x, z, data.walk, data.obstacles)
const terrain = createTerrain('street', data)
const height = (x, z) => upperLaneHeight(x, z) ?? terrain.heightAt(x, z)

const step = .1, spot = (i, j) => [i * step, j * step]
const reached = new Map()
{
  const queue = [[-90, -210]]
  while (queue.length) {
    const [i, j] = queue.pop(), key = i + ',' + j
    if (reached.has(key) || !open(...spot(i, j))) continue
    reached.set(key, spot(i, j))
    queue.push([i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1])
  }
}

function walk(points) {
  let last
  for (let k = 1; k < points.length; k++) {
    const [a, b] = [points[k - 1], points[k]], n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / .02)
    for (let i = 0; i <= n; i++) {
      const x = a[0] + (b[0] - a[0]) * i / n, z = a[1] + (b[1] - a[1]) * i / n, y = height(x, z)
      assert.ok(open(x, z), 'blocked at ' + [x, z])
      // The shipped blue-chair stair already has one 30 cm rise, at its middle landing.
      assert.ok(last === undefined || Math.abs(y - last) <= .301, 'jump at ' + [x, z])
      last = y
    }
  }
  return last
}

test('the small loop and the way to Kabadi Road walk both ways', () => {
  const down = [[-9, -21], [-40, -20], [-43.9, -10], [-43.7, 0], [-43.5, 8.28]]
  assert.equal(walk(down), 3.41)
  assert.equal(walk(down.toReversed()), 0)
  const chair = [[-35.6, 8.28], [-43.5, 8.28], [-43.5, 12], [-43.9, 27.5]]
  assert.equal(walk(chair), kabadiSeam.y)
  assert.ok(Math.abs(walk(chair.toReversed()) - .15) < 1e-9)
})

test('the steps meet the pavement and the lane', () => {
  assert.equal(upperLaneHeight(-43.9, -8.01), undefined)
  assert.equal(terrain.heightAt(-43.9, -8.01), .15)
  assert.ok(Math.abs(upperLaneHeight(-43.9, -8) - .34) < 1e-9)
  assert.equal(upperLaneHeight(-43.9, -2), 3.41)
  assert.ok(Math.abs(upperLaneHeight(-43.9, 8.28) - terrain.heightAt(-43.9, 8.28)) < 1e-9, 'lane and blue-chair landing are level')
  assert.equal(upperLaneHeight(-41, 0), undefined)
})

test('nothing leaks round the houses, and old ground is unchanged', () => {
  for (const [x, z] of reached.values()) {
    if (z < -8.2 || (x > -45.2 && x < -42.4)) continue
    assert.ok(canWalk(x, z, before.walk, before.obstacles), 'leak at ' + [x, z])
  }
  for (let x = -28; x < 22; x += .1) for (let z = -32.3; z < 10.7; z += .1)
    assert.equal(open(x, z), canWalk(x, z, before.walk, before.obstacles), 'changed at ' + [x, z])
  assert.equal(open(-43.9, 27.6), false, 'the lane ends at a house until Kabadi Road is there')
  const joined = { ...data, ...before, join }
  openUpperLaneBounds(joined, { kabadi: true })
  const [x, z] = kabadiSeam.at
  assert.ok(canWalk(x, z - .01, joined.walk, joined.obstacles))
  assert.equal(upperLaneHeight(x, z), kabadiSeam.y)
})

test('every walkable spot of the new route has a floor drawn at its height', () => {
  const cells = new Map()
  for (const part of [...street.parts, ...lane.parts]) {
    const { positions: p, indices } = part
    for (let i = 0; i < indices.length; i += 3) {
      const [a, b, c] = [0, 1, 2].map(k => indices[i + k] * 3)
      const x = [p[a], p[b], p[c]], z = [p[a + 2], p[b + 2], p[c + 2]]
      if (Math.max(...x) < -52 || Math.min(...x) > -28) continue
      // The engine culls the back, so only faces that look up count. Babylon winds them this way round.
      const area = (x[1] - x[0]) * (z[2] - z[0]) - (x[2] - x[0]) * (z[1] - z[0])
      if (area < 1e-7) continue
      const y = [p[a + 1], p[b + 1], p[c + 1]]
      if (Math.max(...y) - Math.min(...y) > .05 || y[0] > 3.6) continue
      for (let u = Math.floor(Math.max(-52, Math.min(...x))); u <= Math.min(-28, Math.max(...x)); u++)
        for (let v = Math.floor(Math.max(-34, Math.min(...z))); v <= Math.min(29, Math.max(...z)); v++) {
          const key = u + ',' + v
          if (!cells.has(key)) cells.set(key, [])
          cells.get(key).push([x, y, z, area])
        }
    }
  }
  let checked = 0
  for (const [x0, z0] of reached.values()) {
    if (x0 > -28.6 || (z0 > -8.2 && x0 > -42.4)) continue
    const x = x0 + .0137, z = z0 + .0171, y = height(x, z)
    const drawn = cells.get(Math.floor(x) + ',' + Math.floor(z))?.some(([a, b, c, area]) => {
      const s = ((x - a[0]) * (c[2] - c[0]) - (a[2] - a[0]) * (z - c[0])) / area
      const t = ((a[1] - a[0]) * (z - c[0]) - (x - a[0]) * (c[1] - c[0])) / area
      return s >= -1e-4 && t >= -1e-4 && s + t <= 1.0001 && Math.abs(b[0] + (b[1] - b[0]) * s + (b[2] - b[0]) * t - y) < .035
    })
    assert.ok(drawn, 'no floor at ' + [x, y, z])
    checked++
  }
  assert.ok(checked > 35000, 'checked ' + checked)
})

test('walls stand behind both edges of the lane and the camera stops at them', () => {
  const clearance = cameraClearance({ ...data, parts: [...street.parts, ...lane.parts] })
  for (let z = -7.8; z < 27.5; z += .23) {
    const y = upperLaneHeight(-43.9, z) + 1.5
    assert.ok(clearance(-43.9, y, z, -3, 0, 0) < 1, 'west side at ' + z)
    // Between the two walls the landing looks out over the blue-chair stair, past its low return wall.
    if (!(z > 7.2 && z < 10.4)) assert.ok(clearance(-43.9, y, z, 3, 0, 0) < 1, 'east side at ' + z)
  }
  for (let x = -45.3; x < -42.3; x += .2) assert.ok(clearance(x, 4.9, 26, 0, 0, 3) < 1, 'north end at ' + x)
  for (let x = -44.2; x < -42.3; x += .2) assert.equal(clearance(x, 4.9, 5.5, 0, 0, 7), 1, 'open past the landing at ' + x)
})

test('story gates are left to the join', () => {
  assert.equal(joinFor('street', mission => mission === 'office'), null)
  for (const held of [undefined, null, { to: 'station' }]) {
    const plain = { join: held, walk: street.walk, obstacles: street.obstacles }
    assert.equal(openUpperLaneBounds(plain), false)
    assert.equal(plain.walk, street.walk)
    assert.equal(plain.obstacles, street.obstacles)
  }
  assert.deepEqual(joins.street.walk, [-44.05, 22, -32.35, 10.58])
  assert.equal(joins.street.cameraWalls[1][2], -44.4, 'the registry is not edited')
  assert.throws(() => openUpperLaneBounds({ join, walk: join.walk, obstacles: [] }), /join has changed/)
})

test('the lane reuses shipped textures within its budget', () => {
  let triangles = 0
  for (const part of added) {
    assert.ok(shipped.has(part.texture), part.name)
    assert.ok(part.positions.every(Number.isFinite) && part.uvs.every(n => n >= 0 && n <= 1), part.name)
    assert.ok(part.indices.every(i => i * 3 < part.positions.length), part.name)
    triangles += part.indices.length / 3
  }
  assert.ok(triangles < 30000, triangles + ' triangles')
  assert.ok(added.length <= 10, added.length + ' draw calls')
  assert.equal(new Set(added.map(part => part.name)).size, added.length)
})
