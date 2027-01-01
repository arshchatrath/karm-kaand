import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'vite'
import { cameraClearance, shoulderView } from '../src/chase-camera.js'
import { chapterAccess } from '../src/city-route.js'
import * as access from '../src/coaching-access.js'
import { coachingBounds, extendCoachingStreet } from '../src/coaching-interior.js'
import { classroomDoors, extendCoachingStairs, openStairBounds, roofDoor, stairFloors } from '../src/coaching-stairs.js'
import { directions } from '../src/directions.js'
import { createInteractions } from '../src/interact.js'
import { joinFor, joins, mover } from '../src/joins.js'
import { createMotor } from '../src/locomotion.js'
import { storeyMap } from '../src/minimap.js'
import { canWalk, decodeExterior, nearestExit, places } from '../src/place.js'
import { build } from './room-variant.test.js'
import { createTerrain } from '../src/terrain.js'

const [a, b] = classroomDoors
const raw = name => readFileSync(new URL('../public/' + name, import.meta.url))
const bytes = raw('exterior.bin')
const data = decodeExterior(JSON.parse(raw('exterior.json')), bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
const lane = joins.street
data.join = lane
data.walk = lane.walk
data.obstacles = [...data.obstacles, ...JSON.parse(raw('basti.json')).obstacles.map(mover(lane).box), ...lane.blocks]
extendCoachingStreet(data)
extendCoachingStairs(data)
coachingBounds(data)
openStairBounds(data)
data.floors = stairFloors(data.walk)
const map = { walk: data.walk, obstacles: data.obstacles.slice() }

const floors = access.coachingFloors('street', data)
const storeys = access.storeyWalls(floors)
const doors = access.walkingExits('street', null, floors)
const via = text => new URLSearchParams({ via: text })
const open = { rooftop: true }
const arrive = (from, name = 'street', has = floors, gates = open) => access.walkingArrival(via(from), name, has, gates)

test('each upstairs door leads to its own room and brings the player back to it, facing the stairs', () => {
  assert.equal(floors, data.floors)
  const upstairs = doors.filter(door => door.floor)
  assert.deepEqual(upstairs.map(door => [door.to, door.via, door.floor, door.label]), [
    ['classroom', 'street:0', 2, 'Enter Classroom A'],
    ['rooftop', 'street:4', 4, 'Step onto the roof'],
    ['classroom', 'street:6', 2, 'Enter Classroom B']
  ])
  assert.equal(new Set(doors.map((door, i) => door.via ?? 'street:' + i)).size, doors.length)
  assert.equal(places.street.exits[6], undefined, 'street:6 stays reserved for Classroom B')
  assert.equal(places.classroom.exits[1], undefined, 'classroom:1 stays reserved for Classroom B')
  for (const [enter, door, leave] of [['street:0', a, 'classroom:0'], ['street:6', b, 'classroom:1']]) {
    const variant = access.classroomVariant(via(enter))
    assert.equal(variant, door.name)
    const [exit] = access.walkingExits('classroom', variant)
    assert.equal(exit.via ?? 'classroom:0', leave)
    assert.deepEqual(arrive(enter, 'classroom'), arrive('street:0', 'classroom'))
    const { spawn: [x, z, yaw], floor } = arrive(leave)
    assert.deepEqual([x, floor, yaw], [door.stand[0], door.floor, 0])
    assert.ok(Math.hypot(door.at[0] - x, door.at[1] - z) < 1.5, 'still beside its door')
  }
  assert.equal(access.classroomVariant(new URLSearchParams()), 'A')
  const roof = arrive('rooftop:0')
  assert.deepEqual(roof, { spawn: [...roofDoor.stand, Math.PI / 2], floor: 4 })
})

test('without the stairs every door stays on the ground, and a locked roof cannot be reached by link', () => {
  assert.equal(access.coachingFloors('street', {}), undefined)
  assert.equal(access.coachingFloors('site', data), undefined)
  assert.equal(access.storeyWalls(undefined), undefined)
  assert.equal(access.walkingExits('street', null, undefined), places.street.exits)
  const ground = places.classroom.exits[0].spawn
  for (const from of ['classroom:0', 'classroom:1', 'rooftop:0']) assert.deepEqual(arrive(from, 'street', null), { spawn: ground })
  const gates = chapterAccess({}, () => false)
  assert.notEqual(gates.rooftop, true)
  assert.equal(arrive('rooftop:0', 'street', floors, gates).floor, undefined)
  assert.equal(access.walkingArrival(new URLSearchParams(), 'street', floors, open).spawn, undefined)
})

test('E is offered at every upstairs door through the real walls, and only on its own floor', () => {
  const motor = createMotor('street', data), player = { position: {}, rotation: { x: 0 } }
  const actions = createInteractions(player, cameraClearance(data))
  for (const door of doors.filter(door => door.floor)) actions.add({
    label: door.label, reach: 1.5, edge: .38, available: () => motor.state.floor === door.floor,
    point: () => [door.at[0], motor.terrain.heightAt(...door.at, door.floor) + 1.45, door.at[1]]
  })
  for (const { name, floor, stand: [x, z], yaw } of [a, b, roofDoor]) {
    motor.reset({ x, z }, floor)
    Object.assign(player.position, { x, y: 1.6 + motor.state.height, z })
    player.rotation.y = yaw
    assert.equal(actions.pick()?.label, name ? 'Enter Classroom ' + name : 'Step onto the roof')
    player.rotation.y = -yaw
    assert.equal(actions.pick(), null)
  }
})

test('E is offered at every upstairs door in the joined city, which numbers its floors differently', async t => {
  const server = await createServer({ configFile: false, optimizeDeps: { noDiscovery: true, entries: [] }, server: { middlewareMode: true, hmr: false, watch: null }, logLevel: 'error' })
  t.after(() => server.close())
  const { cityHeights, floorFor, indexOf } = await server.ssrLoadModule('/src/world.js')
  // The city's terrain over Coaching Street alone, as world.js builds it.
  const part = { id: 'street', lift: 0, forward: { local: (x, z) => [x, z], flat: (x, z) => [x, z] }, terrain: createTerrain('street', data) }
  const heights = cityHeights(() => part, () => undefined, () => part, indexOf, (_, floor) => floorFor('street', floor), () => null)
  const motor = createMotor('street', data), player = { position: {}, rotation: { x: 0 } }
  for (const door of [a, b, roofDoor]) {
    const exit = doors.find(one => one.floor === door.floor && one.at === door.at)
    const actions = createInteractions(player, cameraClearance(data))
    actions.add({ label: exit.label, reach: 1.5, edge: .38, point: () => access.doorPoint(exit, heights, floorFor) })
    const [x, z] = door.stand
    motor.reset({ x, z }, door.floor)
    Object.assign(player.position, { x, y: 1.6 + motor.state.height, z })
    player.rotation.y = door.yaw
    assert.equal(actions.pick()?.label, exit.label)
    // A place on its own passes no floorFor and keeps the coaching numbers.
    assert.deepEqual(access.doorPoint(exit, motor.terrain), access.doorPoint(exit, motor.terrain, undefined))
    assert.equal(access.doorPoint(exit, motor.terrain)[1], motor.state.height + 1.45)
  }
})

test('both classroom returns open on a clear shoulder view, and turning to the door offers E', () => {
  const motor = createMotor('street', data)
  for (const [from, door] of [['classroom:0', a], ['classroom:1', b]]) {
    const { spawn: [x, z, yaw], floor } = arrive(from)
    motor.reset({ x, z }, floor)
    assert.ok(motor.clear(x, z))
    const position = { x, y: 1.6 + motor.state.height, z }
    let eye
    const follow = shoulderView({ position: { set: (...p) => { eye = p } }, rotation: { set() {} } }, data)
    follow({ position, rotation: { x: 0, y: yaw } }, { height: 0, rise: 0, crouch: 0 }, 1 / 60)
    assert.ok(Math.hypot(eye[0] - x, eye[2] - z) > 2, 'boom is not squeezed to a wall')
    const player = { position, rotation: { x: 0, y: Math.atan2(door.at[0] - x, door.at[1] - z) } }
    const actions = createInteractions(player, cameraClearance(data))
    actions.add({ label: door.name, reach: 1.5, edge: .38, point: () => [door.at[0], motor.state.height + 1.45, door.at[1]] })
    assert.equal(actions.pick()?.label, door.name)
  }
})

test('both classroom entries stand clear of the desks with an open view, and E leaves', async () => {
  const server = await createServer({ configFile: false, optimizeDeps: { noDiscovery: true, entries: [] }, server: { middlewareMode: true, hmr: false, watch: null }, logLevel: 'error' })
  const walk = [-4.62, 4.62, -5.62, 5.62] // installClassroom in src/main.js
  const boards = [[4.74, 1.42, 3.72]]
  try {
    for (const [enter, variant] of [['street:0', 'A'], ['street:6', 'B']]) {
      const { obstacles } = await build(id => server.ssrLoadModule(id), variant)
      const [x, z, yaw] = arrive(enter, 'classroom').spawn
      assert.ok(canWalk(x, z, walk, obstacles), 'not inside a desk or wall')
      const position = { x, y: 1.56, z }
      let eye
      const view = shoulderView({ position: { set: (...p) => { eye = p } }, rotation: { set() {} } }, { walk })
      view({ position, rotation: { x: 0, y: yaw } }, { height: 0, rise: 0, crouch: 0 }, 1 / 60)
      assert.ok(Math.hypot(eye[0] - x, eye[2] - z) > 1.6, 'boom is not squeezed to a wall')
      assert.ok(canWalk(x + Math.sin(yaw), z + Math.cos(yaw), walk, obstacles), 'a metre of floor ahead')
      const [exit] = access.walkingExits('classroom', variant)
      const player = { position, rotation: { x: 0, y: Math.atan2(exit.at[0] - x, exit.at[1] - z) } }
      const actions = createInteractions(player, cameraClearance({ walk }))
      actions.add({ label: exit.label, reach: 1.5, edge: .38, point: () => [exit.at[0], 1.45, exit.at[1]] })
      const [light] = boards // the switch beside the door, at src/switches.js
      actions.add({ label: 'light', reach: 1.6, edge: .34, point: () => light })
      assert.equal(actions.pick()?.label, exit.label, 'facing the door, E leaves instead of switching the lights')
    }
  } finally { await server.close() }
  assert.equal(arrive(null, 'classroom').spawn, undefined, 'the direct default spawn is the room\'s own')
})

// Only what the card shows: walk where the arrow points, one frame at a time.
function follow(motor, pos, next, point) {
  const visits = [motor.state.floor], texts = new Set()
  let floor, goal, guide
  for (let frame = 0; frame < 60 * 90; frame++) {
    if (floor !== motor.state.floor) {
      floor = motor.state.floor
      if (visits.at(-1) !== floor) visits.push(floor)
      const local = access.coachingGoal(next, point, floor)
      goal = local?.at ?? point
      if (local) texts.add(local.text)
      guide = directions(floor ? storeys[floor] : map, goal)
      const glow = access.coachingGlow(goal, floor)
      if (glow && floor) assert.ok(motor.clear(...glow), 'glow stands clear of the walls')
      if (floor % 2) assert.equal(glow, null, 'no light column on a flight')
    }
    const final = !access.coachingGoal(next, point, floor)?.near
    if (final && Math.hypot(goal[0] - pos.x, goal[1] - pos.z) < .4) return { visits, texts: [...texts] }
    const [x, z] = guide(pos.x, pos.z)
    motor.update(pos, 1 / 60, { yaw: Math.atan2(x - pos.x, z - pos.z), forward: 1 })
  }
  assert.fail(`lost on floor ${floor} at ${pos.x.toFixed(2)}, ${pos.z.toFixed(2)} going to ${goal}`)
}

test('following the arrow walks from the street to Classroom A, the roof and back down', () => {
  const motor = createMotor('street', data), pos = { x: -3, z: -11.5 }
  motor.reset(pos)
  const point = to => doors.find(door => door.to === to).at
  let trip = follow(motor, pos, 'classroom', point('classroom'))
  assert.deepEqual(trip.visits, [0, 1, 2])
  assert.deepEqual(trip.texts, ['Take the stairs up to Classroom A on the first floor.', 'Enter Classroom A.'])
  trip = follow(motor, pos, 'rooftop', point('rooftop'))
  assert.deepEqual(trip.visits, [2, 3, 4])
  assert.ok(Math.abs(motor.state.height - 8.025) < .001)
  trip = follow(motor, pos, 'classroom', point('classroom'))
  assert.deepEqual(trip.visits, [4, 3, 2])
  trip = follow(motor, pos, 'house', [-3, -11.5])
  assert.deepEqual(trip.visits, [2, 1, 0])
  assert.deepEqual(trip.texts, ['Take the stairs down to the street.'])
})

test('the small map shows one storey at a time, with its own doors and name', () => {
  const exits = [...doors, ...access.stairMarks(floors)], home = [1, 1]
  const names = level => storeyMap({ map, exits, home, floors }, level).marks.map(mark => mark.name)
  assert.ok(names(0).includes('Ghar') && names(0).includes('Stairs') && names(0).includes('Auto'))
  assert.ok(!names(0).some(name => /Class|Roof/.test(name)))
  assert.deepEqual(names(1), [])
  assert.deepEqual(names(2).sort(), ['Class A', 'Class B', 'Stairs'])
  assert.deepEqual(names(4).sort(), ['Roof', 'Stairs'])
  assert.equal(storeyMap({ map, exits, home, floors }, 2).bounds, floors[2])
  assert.deepEqual(access.stairMarks(undefined), [])
  assert.deepEqual([1, 2, 4].map(access.coachingTitle), ['Coaching stairs', 'Coaching · First floor', 'Roof landing'])
  assert.ok(access.insideCentre(6.1, 9) && access.insideCentre(-3, 4.5) && !access.insideCentre(-3, -14))
})

test('both autos keep their prompt with the lane joined or not', () => {
  const autos = [[6.6, -14.6], [6.6, -12.2]]
  // The demo keeps the lane open; finishing the office ends the join.
  const lane = joinFor('street', () => false), afterOffice = joinFor('street', id => id === 'office')
  assert.equal(lane?.to, 'basti')
  assert.equal(afterOffice, null)
  for (const join of [lane, afterOffice, null]) {
    const open = doors.filter(access.beyondJoin(join))
    for (const at of autos) assert.equal(nearestExit(open, ...at)?.label, 'Take an auto', `${join?.to} ${at}`)
    assert.equal(open.some(exit => exit.to === 'basti'), !join && doors.some(exit => exit.to === 'basti'))
    assert.equal(open.length, doors.filter(exit => !join || exit.to !== 'basti').length)
  }
  assert.ok(doors.some(exit => exit.to === 'basti'), 'the lane has its old door once unjoined')
})
