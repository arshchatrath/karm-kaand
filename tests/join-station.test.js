import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import roadSpec from '../tools/places/road-effects.json' with { type: 'json' }
import platformSpec from '../tools/places/platform-effects.json' with { type: 'json' }
import { cameraClearance } from '../src/chase-camera.js'
import { chapterAccess } from '../src/city-route.js'
import { framePart, joinFor, mover } from '../src/joins.js'
import station from '../src/joins/station.js'
import { canWalk, decodeExterior } from '../src/place.js'

function baked(prefix) {
  const metadata = JSON.parse(readFileSync(new URL(`../public/${prefix}.json`, import.meta.url)))
  const bytes = readFileSync(new URL(`../public/${prefix}.bin`, import.meta.url))
  return decodeExterior(metadata, bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
}

function floorAt(parts, x, z) {
  let top = -Infinity
  for (const { positions, indices, cuts } of parts) {
    for (let i = 0; i < indices.length; i += 3) {
      const a = indices[i] * 3, b = indices[i + 1] * 3, c = indices[i + 2] * 3
      const ax = positions[a], ay = positions[a + 1], az = positions[a + 2]
      const bx = positions[b] - ax, bz = positions[b + 2] - az
      const cx = positions[c] - ax, cz = positions[c + 2] - az
      const det = bx * cz - bz * cx
      if (Math.abs(det) < 1e-8) continue
      const u = ((x - ax) * cz - (z - az) * cx) / det
      const v = (bx * (z - az) - bz * (x - ax)) / det
      if (u < -1e-6 || v < -1e-6 || u + v > 1.000001) continue
      const y = ay + u * (positions[b + 1] - ay) + v * (positions[c + 1] - ay)
      if (y > .3 || cuts?.some(cut => [x, y, z].every((value, axis) =>
        value > cut[axis] && value < cut[axis + 3]))) continue
      top = Math.max(top, y)
    }
  }
  return top
}

test('station shares the road scene after the exam and aligns the two entrances', () => {
  const done = name => name === 'office'
  const open = examOver => name => chapterAccess({ examOver }, done)[name] === true
  assert.equal(joinFor('road', done, open(false)), null)
  assert.equal(joinFor('platform', done, open(false)), null)
  assert.equal(joinFor('road', done, open(true)).to, 'platform')
  assert.equal(joinFor('platform', done, open(true)).host, 'road')

  const roadExit = roadSpec.exits.find(exit => exit.to === 'platform')
  const move = mover(station)
  const [x, z] = move.flat(...platformSpec.exits[0].at)
  assert.ok(Math.abs(x - 42.25) < .001, 'entrance plane in the road bake')
  assert.ok(Math.abs(x - roadExit.at[0] - 1.75) < .001 && z === roadExit.at[1])
  assert.deepEqual(move.aim([0, 0, 1]), [1, 0, -0])
})

test('the station opening has a solid walkable floor and clear headroom both ways', () => {
  const road = baked('road'), platform = baked('platform'), move = mover(station)
  const gateway = framePart(road.parts, station)
  assert.ok(gateway, 'gateway samples a wall in the road bake')
  assert.ok(station.remove.every(removed => road.obstacles.some(box =>
    removed.every((value, i) => value === box[i]))), 'replaced obstacle exists in the road bake')
  const obstacles = road.obstacles.filter(box => !station.remove.some(removed =>
    removed.every((value, i) => value === box[i])))
  obstacles.push(...platform.obstacles.map(move.box), ...station.blocks)
  const host = road.parts.map(part => ({ ...part, cuts: station.open }))
  const guest = platform.parts.map(part => ({ ...part, positions: move.positions(part.positions), cuts: station.trim }))
  const clearance = cameraClearance({ parts: [...host, ...guest, gateway], walk: station.walk })
  const floors = [...host, ...guest].filter(part => ['ground', 'sidewalk'].includes(part.name))

  for (const z of [-1.25, 0, 1.25]) {
    const far = z === 0 ? 52 : 48
    for (const direction of [-1, 1]) {
      const start = direction === 1 ? 39 : far
      for (let step = 0; step <= (far - 39) * 10; step++) {
        const x = start + direction * step / 10
        assert.ok(canWalk(x, z, station.walk, obstacles), `clear walk at ${x}, ${z}`)
      }
      assert.equal(clearance(start, 1.65, z, direction * (far - 39), 0, 0), 1, 'no wall across the gateway')
    }
    for (let x = 39; x <= 50; x += .2) {
      const expected = station.inside(x, z) ? .105 : 0
      assert.ok(Math.abs(floorAt(floors, x, z) - expected) < .01, `floor at ${x}, ${z}`)
    }
  }
  for (const z of [-6, -2.3, 2.3, 6]) assert.equal(canWalk(43, z, station.walk, obstacles), false)
  assert.equal(canWalk(52, -3.1, station.walk, obstacles), false, 'cannot step onto the tracks')
  assert.ok(clearance(50, 1.65, -4, -8, 0, 0) < .5, 'the rear wall closes the track side of the gateway')
})
