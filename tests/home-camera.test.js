import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { HOME } from '../src/beacon.js'
import { shoulderView } from '../src/chase-camera.js'
import { eyeDrop, homeRoom } from '../src/home-camera.js'
import { joins, mover } from '../src/joins.js'
import { createMotor } from '../src/locomotion.js'
import { canWalk, decodeExterior } from '../src/place.js'
import { extendUpperLane, extendUpperStreet, openUpperLaneBounds } from '../src/upper-lane.js'
import { restoreVijayStairs } from '../src/vijay-stairs.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const load = name => decodeExterior(JSON.parse(read(name + '.json')), new Uint8Array(read(name + '.bin')).buffer)
const join = { host: 'street', ...joins.street }, move = mover(join)

// Lane metres. None of these is Kabir's room.
const outside = {
  'outside his door': HOME,
  'the sill': [.075, 1.35],
  'the window, from the lane': [-1.8, 1.3],
  'the railing side of the lane': [1.5, -.65],
  'the lane shop': [-7.2, .75],
  'the stair foot': [2.5, 8.35],
  'behind the room': [-.5, 5.2],
}
const inside = { 'the doorway': [.075, 1.5], 'the room': [-.5, 2.7], 'the desk': [-.6, 3.9], 'the bed': [-1.55, 3.4] }

function joined() {
  const lane = load('basti'), street = load('exterior')
  restoreVijayStairs(lane)
  for (const part of lane.parts) part.positions = move.positions(part.positions)
  extendUpperLane(lane)
  extendUpperStreet(street)
  return { ...street, join, walk: [...join.walk],
    obstacles: [...street.obstacles, ...lane.obstacles.map(move.box), ...join.blocks] }
}

const scenes = [
  ['joined daytime', () => { const place = joined(); openUpperLaneBounds(place); return ['street', place, move.flat] }],
  ['standalone day', () => ['basti', load('basti'), (x, z) => [x, z]]],
  ['study night', () => ['basti-night', load('basti-night'), (x, z) => [x, z]]],
]

for (const [label, build] of scenes) test(`${label}: walking through Ghar's door changes the view both ways`, () => {
  const [name, place, host] = build()
  const inRoom = () => homeRoom(name, place.join, place.join && move)
  for (const [where, at] of Object.entries(outside)) assert.equal(inRoom()(...host(...at)), false, where)
  // A fresh test is a save or an arrival: it is right on its first look.
  for (const [where, at] of Object.entries(inside)) assert.equal(inRoom()(...host(...at)), true, where)

  const motor = createMotor(name, place), home = inRoom(), at = host(.075, .72)
  const position = { x: at[0], y: 1.6, z: at[1] }
  motor.reset(position)
  const walk = to => {
    const [x, z] = host(...to), seen = []
    for (let i = 0; i < 300 && Math.hypot(x - position.x, z - position.z) > .1; i++) {
      motor.update(position, 1 / 30, { yaw: Math.atan2(x - position.x, z - position.z), forward: 1 })
      const now = home(position.x, position.z)
      if (now !== seen.at(-1)?.now) seen.push({ now, x: position.x, z: position.z })
    }
    assert.ok(Math.hypot(x - position.x, z - position.z) <= .1, 'reached ' + to)
    return seen
  }
  assert.deepEqual(walk([.075, 1.9]).map(step => step.now), [false, true])
  assert.deepEqual(walk([-.5, 2.7]).map(step => step.now), [true])
  assert.deepEqual(walk([.075, 1.9]).map(step => step.now), [true])
  assert.deepEqual(walk([.075, .72]).map(step => step.now), [true, false])
})

test('the sill does not flicker and other places have no such room', () => {
  const home = homeRoom('basti')
  assert.equal(home(.075, 1.35), false)
  assert.equal(home(.075, 1.41), true)
  assert.equal(home(.075, 1.35), true)
  assert.equal(home(.075, 1.29), false)
  for (const name of ['classroom', 'office', 'road', 'street']) assert.equal(homeRoom(name), null)
  const street = homeRoom('street', join, move)
  assert.equal(street(0, -12), false, 'coaching street')
  assert.ok(canWalk(...move.flat(...HOME), join.walk, []))
})

test('C lowers the eye once: not for Shift, and not again on an anchor a mission lowered', () => {
  const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} != ${b}`)
  near(eyeDrop(0, 1.6, 1.6), 0)
  near(eyeDrop(.55, 1.6, 1.6), 0)
  near(eyeDrop(1, 1.6, 1.6), .32)
  near(eyeDrop(1, 1.6, 1.28), 0) // crouched mission anchor
  near(eyeDrop(1, 1.6, 1.05), 0) // hidden mission anchor
})

// A camera that looked back in through the door had the curtain over half of him.
for (const [label, build] of scenes) test(`${label}: stepping out, the shoulder boom stays on the lane side of the facade`, () => {
  const [name, place, host] = build()
  const home = homeRoom(name, place.join, place.join && move)
  const view = { position: new Vector3(), rotation: new Vector3() }
  const follow = shoulderView(view, place, [home.wall])
  const [x, z] = host(.08, .4), [ox, oz] = host(.08, -.6)
  const anchor = { position: { x, y: 1.6, z }, rotation: { x: 0, y: Math.atan2(ox - x, oz - z) } }
  for (let i = 0; i < 90; i++) follow(anchor, { height: 0, rise: 0, crouch: 0 }, 1 / 30)
  const [a, b] = [home.wall.slice(0, 2), home.wall.slice(2)]
  const side = (px, pz) => Math.sign((b[0] - a[0]) * (pz - a[1]) - (b[1] - a[1]) * (px - a[0]))
  assert.equal(side(view.position.x, view.position.z), side(x, z))
  assert.ok(follow(anchor, { height: 0, rise: 0, crouch: 0 }, 1 / 30), 'Kabir is still shown')
})
