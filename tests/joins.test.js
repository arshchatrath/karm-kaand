import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { joinFor, joins, mover, moveEffects } from '../src/joins.js'
import { canWalk, decodeExterior, places } from '../src/place.js'
import { createTerrain } from '../src/terrain.js'
import { createMotor } from '../src/locomotion.js'
import { cameraClearance } from '../src/chase-camera.js'
import { restoreVijayStairs } from '../src/vijay-stairs.js'

const bake = prefix => JSON.parse(readFileSync(new URL(`../public/${prefix}.json`, import.meta.url)))
const reach = (join, host, from) => {
  const guest = bake(places[join.to].prefix), move = mover(join)
  const boxes = [...bake(places[host].prefix).obstacles, ...guest.obstacles.map(move.box), ...join.blocks]
  const step = .2, seen = new Set(), queue = [from.map(n => Math.round(n / step))]
  for (const cell of queue) {
    const key = cell.join()
    if (seen.has(key) || !canWalk(cell[0] * step, cell[1] * step, join.walk, boxes)) continue
    seen.add(key)
    for (const [x, z] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) queue.push([cell[0] + x, cell[1] + z])
  }
  return (x, z) => seen.has([Math.round(x / step), Math.round(z / step)].join())
}

test('the lane can be walked into from the street, and nothing else opened up', () => {
  const join = joins.street, move = mover(join)
  const there = reach(join, 'street', [-9, -21])
  assert.ok(there(...move.flat(...join.arrive)), 'lane')
  assert.ok(there(...move.flat(2, 6)), 'far end of the lane')
  assert.ok(there(...move.flat(2.1, 16.65)), 'upper landing by the pink door')
  assert.ok(!there(...move.flat(3.36, 13.5)), 'behind the yellow handrail')
  assert.ok(!there(...move.flat(.5, 13.5)), 'behind the wall on the left')
  assert.ok(!there(-42, -20), 'no path behind the street facade')
  assert.ok(there(20, -18.6), 'Station Road end of the street')
  assert.ok(!there(-31, -5), 'the bookshop stays shut')
  assert.ok(!there(0, -5) && !there(10, 5), 'behind the coaching centre')
})

test('the blue-chair stair has a rendered tread under each step and a walkable return route', () => {
  const join = joins.street, move = mover(join)
  const bytes = readFileSync(new URL('../public/basti.bin', import.meta.url))
  const lane = decodeExterior(bake('basti'), bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
  restoreVijayStairs(lane)
  const street = bake('exterior')
  const place = {
    walk: join.walk, join,
    obstacles: [...street.obstacles, ...lane.obstacles.map(move.box), ...join.blocks],
    parts: lane.parts.map(part => ({ ...part, positions: move.positions(part.positions) }))
  }
  const motor = createMotor('street', place)
  const ray = cameraClearance(place)
  const height = z => motor.terrain.heightAt(...move.flat(2.1, z))
  assert.equal(height(8.8), .15)
  for (const flight of [0, 1]) {
    for (let step = 1; step <= 8; step++) {
      const along = 9 + flight * 3 + (step - .5) * .28
      const y = height(along)
      assert.ok(Math.abs(y - (.15 + 1.63 * flight + .19 * step)) < .001)
      for (const across of [1.6, 2.1, 2.65]) {
        const [x, z] = move.flat(across, along)
        assert.ok(motor.clear(x, z))
        // The camera ignores triangles below .65 m and keeps .13 m clearance.
        if (y < .65) continue
        const hit = ray(x, y + .4, z, 0, -1, 0)
        assert.ok(Math.abs(hit - .27) < .03, 'missing tread at ' + [across, along])
      }
    }
  }
  const [x, z] = move.flat(2.1, 16)
  assert.ok(Math.abs(ray(x, 3.81, z, 0, -1, 0) - .27) < .03, 'upper slab')
  const pos = { x: -35.2, z }
  for (let trip = 0; trip < 10; trip++) {
    const fast = trip % 2 === 1
    motor.reset(pos)
    for (let i = 0; i < 240; i++) motor.update(pos, 1 / 60, { forward: 1, yaw: -Math.PI / 2, fast })
    assert.ok(pos.x < -43.9 && pos.x > -44.05)
    assert.ok(Math.abs(motor.state.height - 3.41) < .03)
    for (let i = 0; i < 240 && pos.x < -35.2; i++) motor.update(pos, 1 / 60, { forward: -1, yaw: -Math.PI / 2, fast })
    assert.ok(pos.x >= -35.2)
    assert.ok(Math.abs(motor.state.height - .15) < .03)
  }
})

test('the lane is level with the pavement', () => {
  const ground = createTerrain('street', bake('exterior'))
  for (const z of [-12, -8, -5, 5]) assert.equal(ground.heightAt(-27, z), joins.street.at[1])
  assert.equal(ground.heightAt(-27, -14), 0)
})

test('a join holds only while the story allows both places', () => {
  assert.equal(joinFor('basti', () => false).host, 'street')
  assert.equal(joinFor('street', done => done === 'office'), null)
  assert.equal(joinFor('street', () => false, place => place !== 'basti'), null)
  assert.equal(joinFor('classroom', () => false), null)
})

test('effects move with their place', () => {
  const join = { turn: 1, at: [10, 1, 20] }
  const out = moveEffects({ sky: {}, sun: { to: [1, -1, 0] }, water: { height: 0, pools: [[1, 2, 3, 4]] },
    sway: [{ part: 'a', from: [0, 0, 0], to: [1, 1, 2], hold: 'top', amount: 1 }] }, mover(join), 1)
  assert.equal(out.sky, undefined)
  assert.deepEqual(out.sun.to.map(n => n + 0), [0, -1, 1])
  assert.deepEqual(out.water, { height: 1, pools: [[8, 21, 4, 3]] })
  assert.deepEqual([out.sway[0].from, out.sway[0].to], [[8, 1, 20], [10, 2, 21]])
})
