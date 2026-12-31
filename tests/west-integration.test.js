import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { cameraClearance } from '../src/chase-camera.js'
import { chapterAccess } from '../src/city-route.js'
import { coachingBounds, extendCoachingStreet } from '../src/coaching-interior.js'
import { extendCoachingStairs, openStairBounds, stairFloors } from '../src/coaching-stairs.js'
import { directions } from '../src/directions.js'
import { createInteractions } from '../src/interact.js'
import { joinFor, joins, mover } from '../src/joins.js'
import { createMotor } from '../src/locomotion.js'
import { canWalk, decodeExterior } from '../src/place.js'
import { extendStationRoad, openStationBounds } from '../src/station-kabadi.js'
import { crossingArrival, crossingAt, crossingURL } from '../src/upper-crossing.js'
import { extendUpperLane, extendUpperStreet, openUpperLaneBounds, upperLaneHeight } from '../src/upper-lane.js'
import { restoreVijayStairs } from '../src/vijay-stairs.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const load = name => decodeExterior(JSON.parse(read(name + '.json')), new Uint8Array(read(name + '.bin')).buffer)

// Both hosts, put together in the order installBakedPlace uses.
const join = { host: 'street', ...joins.street }, move = mover(join)
const lane = load('basti'), street = load('exterior')
restoreVijayStairs(lane)
for (const part of lane.parts) Object.assign(part, { positions: move.positions(part.positions), cuts: join.trim })
extendUpperLane(lane)
extendCoachingStreet(street)
extendCoachingStairs(street)
for (const part of street.parts) part.cuts = [...part.cuts ?? [], ...join.open]
extendUpperStreet(street)
street.join = join
street.walk = join.walk
street.obstacles = [...street.obstacles, ...lane.obstacles.map(move.box), ...join.blocks]
coachingBounds(street)
openStairBounds(street)
openUpperLaneBounds(street)
street.floors = stairFloors(street.walk)
street.parts = [...street.parts, ...lane.parts]
const road = load('road')
extendStationRoad(road)
openStationBounds(road)
const cities = { street, road }

const gates = (finished = [], extra = {}) => {
  const done = id => finished.includes(id)
  return { done, access: chapterAccess({}, done), ...extra }
}

function go(name, motor, position, to, radius) {
  const heading = directions(cities[name], to)
  let point, last
  for (let i = 0; i < 6000; i++) {
    const { x, z } = position
    if (Math.hypot(x - to[0], z - to[1]) < radius && !motor.busy) return
    if (!point || Math.hypot(x - last.x, z - last.z) > .12) { point = heading(x, z); last = { x, z } }
    motor.update(position, 1 / 30, { yaw: Math.atan2(point[0] - x, point[1] - z), forward: 1 })
  }
  assert.fail(`${name}: stuck at ${JSON.stringify(position)} on the way to ${to}`)
}

// What main.js does with the crossing on every frame and on E.
function press(name, motor, position, yaw, extra = gates()) {
  const here = () => ({ ...extra, scene: name, at: [position.x, position.z], floor: motor.state.floor, busy: motor.busy })
  const player = { get position() { return { x: position.x, y: 1.6 + motor.state.height, z: position.z } }, rotation: { x: 0, y: yaw } }
  const actions = createInteractions(player, cameraClearance(cities[name]))
  actions.add({ reach: 1.5, edge: .38, point: () => crossingAt(here()).point, available: () => Boolean(crossingAt(here())),
    run: () => crossingURL('http://game/?scene=' + name + '&levels=1&resume=a&meet=ira', { ...here(), yaw }) })
  return actions.pick()?.run()
}

test('one walk: Coaching Street, Upper Lane, E, Kabadi Road, the station crossing, and all the way back', () => {
  const position = { x: -9, z: -21 }
  let motor = createMotor('street', street)
  motor.reset(position, 0)
  go('street', motor, position, [-43.9, 27.2], .4)
  assert.equal(motor.state.floor, 0)
  assert.ok(Math.abs(motor.state.height - 3.41) < 1e-6)
  assert.equal(press('street', motor, position, Math.PI), undefined, 'not with the back turned')
  let url = new URL(press('street', motor, position, 0))
  assert.equal(url.searchParams.get('scene'), 'road')
  assert.equal(url.searchParams.get('levels'), '1')
  assert.equal(url.searchParams.has('resume') || url.searchParams.has('meet'), false)

  let [x, z, yaw] = crossingArrival(url.searchParams, 'road', gates())
  assert.ok(canWalk(x, z, road.walk, road.obstacles))
  Object.assign(position, { x, z })
  motor = createMotor('road', road)
  motor.reset(position, 0)
  assert.equal(motor.state.height, 3.41)
  assert.ok(Math.cos(yaw) > 0, 'faces Kabadi Road')
  go('road', motor, position, [0, 0], .5)
  assert.equal(motor.state.height, 0)
  go('road', motor, position, [-145.9, 49.9], .35)
  url = new URL(press('road', motor, position, Math.PI))
  assert.equal(url.searchParams.get('scene'), 'street')

  ;[x, z, yaw] = crossingArrival(url.searchParams, 'street', gates())
  assert.ok(canWalk(x, z, street.walk, street.obstacles))
  Object.assign(position, { x, z })
  motor = createMotor('street', street)
  motor.reset(position, 0)
  assert.equal(motor.state.height, 3.41)
  go('street', motor, position, [-9, -21], .5)
})

test('the game terrain has the lane and every step, from the pavement up', () => {
  const { terrain } = createMotor('street', street)
  assert.equal(terrain.heightAt(-43.9, -8.01), .15)
  for (let z = -8; z < 28; z += .05) assert.equal(terrain.heightAt(-43.9, z), upperLaneHeight(-43.9, z), 'at z ' + z)
  assert.ok(terrain.heightAt(-43.9, -7.99) > .3, 'the first step starts before the join does')
  assert.equal(terrain.heightAt(-35.6, 8.28).toFixed(2), '0.15')
})

test('no lane, prompt or arrival once Vijay Nagar is closed, and the demo keeps it', () => {
  const bare = { ...load('exterior') }
  assert.equal(openUpperLaneBounds(bare), false)
  assert.equal(createMotor('street', bare).terrain.heightAt(-43.9, 0), .15)
  const at = { x: -145.9, z: 49.7 }, motor = createMotor('road', road)
  motor.reset(at, 0)
  assert.ok(press('road', motor, at, Math.PI))
  assert.equal(press('road', motor, at, Math.PI, gates(['office'])), undefined)
  assert.ok(press('road', motor, at, Math.PI, gates(['office'], { demo: true })))
  assert.equal(joinFor('street', id => id === 'office', () => true), null)
  const via = new URLSearchParams({ via: 'upper-lane:street:0.00:0.000' })
  assert.equal(crossingArrival(via, 'road', gates(['office'])), undefined)
})
