import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { coachingBounds, extendCoachingStreet } from '../src/coaching-interior.js'
import { coachingHeight, insideCoaching } from '../src/coaching-layout.js'
import { joins, mover } from '../src/joins.js'
import { cameraClearance } from '../src/chase-camera.js'
import { casts } from '../src/cast.js'
import { createInteractions } from '../src/interact.js'
import { canWalk, decodeExterior, places } from '../src/place.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const street = JSON.parse(read('exterior.json'))

test('turning toward the classroom door from the hallway arrival makes it usable', () => {
  const [x, z, yaw] = places.street.exits.find(exit => exit.to === 'classroom').spawn
  const player = { position: { x, y: 1.56, z }, rotation: { x: 0, y: yaw } }
  const interactions = createInteractions(player, cameraClearance({ walk: [-4.62, 4.62, -5.62, 5.62] }))
  const exit = places.classroom.exits.find(exit => exit.to === 'street')
  const action = { reach: 1.5, edge: .38, point: () => [exit.at[0], 1.45, exit.at[1]] }
  interactions.add(action)
  assert.equal(interactions.pick(), null)
  player.rotation.y += Math.PI
  assert.equal(interactions.pick(), action)
})

test('the coaching rooftop has no background cast', () => {
  assert.deepEqual(casts.rooftop, [])
})

test('the Copy entrance and arcade reach both upper-floor transfers with and without the lane', () => {
  const join = joins.street
  const lane = JSON.parse(read('basti.json'))
  const obstacles = [...street.obstacles, ...lane.obstacles.map(mover(join).box), ...join.blocks]
  for (const data of [{ ...street }, { walk: join.walk, obstacles }]) {
    coachingBounds(data)
    const open = (x, z) => canWalk(x, z, data.walk, data.obstacles)
    for (let z = -12; z <= 4.5; z += .05) assert.ok(open(-3, z), 'entrance and hallway at ' + z)
    for (let x = -3; x <= 7; x += .05) assert.ok(open(x, 4.5), 'rear passage at ' + x)
    for (const exit of places.street.exits.filter(exit => ['classroom', 'rooftop'].includes(exit.to))) {
      assert.ok(open(...exit.at), exit.to)
    }
    for (const [x, z] of [[-1, -7.37], [-4.9, -3], [-1.2, 1], [1, 2], [7, 6.5], [10, 5]]) {
      assert.equal(open(x, z), false, 'blocked at ' + [x, z])
    }
  }
  assert.ok(join.blocks.some(([x]) => x === -1.85), 'base street block remains available to other callers')
})

test('entrance steps meet the existing paving and the interior stops at the staircase', () => {
  assert.deepEqual([-10.2, -10, -9.7, -9.4, -7, 4].map(z => coachingHeight(-3, z)),
    [undefined, .3, .45, .6, .6, .6])
  assert.equal(coachingHeight(7, 5), .6)
  assert.equal(insideCoaching(-3, -8), false)
  assert.equal(insideCoaching(-3, -7), true)
  assert.equal(insideCoaching(-27, 2), false)
  assert.equal(insideCoaching(7, 7), false)
})

test('shipped geometry opens through the shutter and both central door leaves', () => {
  const data = decodeExterior(street, read('exterior.bin').buffer)
  extendCoachingStreet(data)
  coachingBounds(data)
  const clearance = cameraClearance(data)
  for (const x of [-3.65, -3.08, -2.92, -2.35]) {
    for (const y of [1.4, 2.25, 2.85]) {
      assert.equal(clearance(x, y, -9, 0, 0, 4), 1, 'door at ' + [x, y])
    }
  }
  assert.ok(clearance(-3, 2, 4.5, 0, 0, 2) < 1, 'camera stops at rear wall')
  const textures = new Set(street.parts.map(part => part.texture))
  for (const part of data.parts.slice(street.parts.length)) {
    assert.ok(textures.has(part.texture) || part.texture === 'coaching-wall.webp', part.name)
    assert.ok(part.indices.length && part.indices.every(i => i * 3 < part.positions.length), part.name)
    assert.ok(part.uvs.every(n => n >= 0 && n <= 1), part.name)
  }
})
