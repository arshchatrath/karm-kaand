import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { characterShadow } from '../src/atmosphere.js'
import { cameraClearance } from '../src/chase-camera.js'
import { coachingBounds, extendCoachingStreet } from '../src/coaching-interior.js'
import { classroomDoors, extendCoachingStairs, openStairBounds, roofDoor, stairFloors } from '../src/coaching-stairs.js'
import { joins, mover } from '../src/joins.js'
import { createMotor } from '../src/locomotion.js'
import { decodeExterior, places } from '../src/place.js'

const read = name => JSON.parse(readFileSync(new URL('../public/' + name + '.json', import.meta.url)))
function street(join) {
  const data = read('exterior')
  if (join) {
    data.join = join
    data.walk = join.walk
    data.obstacles.push(...read('basti').obstacles.map(mover(join).box), ...join.blocks)
  }
  coachingBounds(data)
  openStairBounds(data)
  data.floors = stairFloors(data.walk)
  return data
}

// Only steer and release the controls at the corners. Keep inertia, wall slides,
// floor selection and height smoothing under the motor's control throughout.
function walker(data, [x,z], floor, fast, hz) {
  const motor = createMotor('street', data), pos = {x,z}
  motor.reset(pos, floor)
  const visits = [floor], speed = fast ? 4.4 : 2.6
  function tick(yaw, forward) {
    const {x,z} = pos, {height,floor} = motor.state
    const state = motor.update(pos, 1/hz, {yaw, forward, fast})
    const where = [state.floor,pos.x,pos.z].join(', ')
    assert.equal(state.kind, null, where)
    assert.equal(state.rise, 0)
    assert.equal(motor.terrain.currentFloor, state.floor)
    assert.ok(motor.clear(pos.x,pos.z), 'blocked at ' + where)
    assert.ok(Math.hypot(pos.x-x,pos.z-z) <= speed/hz + 1e-6, 'teleport at ' + where)
    assert.ok(Math.abs(state.height-height) < .2, 'height jump at ' + where)
    const y = motor.terrain.heightAt(pos.x,pos.z,state.floor)
    assert.ok(Math.abs(y-state.height) < .24, 'off tread at ' + where)
    if (floor !== state.floor) visits.push(state.floor)
  }
  function go([u,v]) {
    let frames = 0
    while (Math.hypot(pos.x-u,pos.z-v) > speed * (.04 + .45/hz)) {
      assert.ok(++frames < hz*10, 'stuck at ' + [motor.state.floor,pos.x,pos.z] + ' going to ' + [u,v])
      tick(Math.atan2(u-pos.x,v-pos.z),1)
    }
    for (let i=0; i<hz*.4; i++) tick(0,0)
    assert.ok(Math.hypot(pos.x-u,pos.z-v) < .2)
  }
  return {motor, go, visits}
}

const front = [6.1,5.4]
const storey = [[6.1,9.2], [8,9.2], [8,5.4], front]
const top = [[6.1,9.2], [8,9.2], [8,6.45], [6.1,6.45], roofDoor.stand]
const hall = [[-3,-11.5], [-3,4.5], [6.1,4.5], front]
const route = [...hall, ...Array(1).fill(storey).flat(), ...top]
const floors = Array.from({length:5}, (_,i) => i)

for (const join of [null, joins.street]) for (const fast of [false,true]) {
  const mode = (fast ? 'sprint' : 'walk') + (join ? ' with lane' : ' without lane')
  test(mode + ' from the pavement to the roof and back over all four flights', () => {
    const {motor,go,visits} = walker(street(join), route[0], 0, fast, fast ? 20 : 60)
    route.slice(1).forEach(go)
    assert.deepEqual(visits, floors)
    assert.ok(Math.abs(motor.state.height-8.025) < .001)
    route.slice(0,-1).reverse().forEach(go)
    assert.deepEqual(visits, [...floors,...floors.slice(0,-1).reverse()])
    assert.ok(Math.abs(motor.state.height-.15) < .001)
  })
}

test('walk to both classroom leaves and return to the hall', () => {
  const {go,motor,visits} = walker(street(joins.street), front, 0, false, 60)
  storey.forEach(go)
  go([0,5.4])
  for (const {stand,at} of classroomDoors) {
    go([0,stand[1]])
    go(stand)
    assert.equal(motor.state.floor, 2)
    assert.ok(Math.abs(motor.state.height-4.2) < .001)
    assert.ok(!motor.clear(...at))
    go([0,stand[1]])
  }
  ;[[0,5.4], ...storey.slice().reverse(), front].forEach(go)
  assert.deepEqual(visits,[0,1,2,1,0])
})

test('reset selects the arrival floor and ground cast boxes stay on the ground', () => {
  const data = street(joins.street), motor = createMotor('street',data)
  for (const {stand:[x,z],floor} of [...classroomDoors,roofDoor,{stand:front,floor:0}]) {
    motor.reset({x,z},floor)
    assert.equal(motor.state.floor,floor)
    assert.equal(motor.state.height, floor === 0 ? .6 : floor === 2 ? 4.2 : 8.025)
    assert.ok(motor.clear(x,z))
  }
  data.obstacles.push([...front,.4,.4])
  assert.ok(!motor.clear(...front,0))
  assert.ok(motor.clear(...front,2))
})

test('the roof wall stops the motor at the narrower end of the last flight', () => {
  const motor = createMotor('street',street(null)), pos = {x:8.7,z:8}
  motor.reset(pos,3)
  for (let i=0;i<40;i++) {
    motor.update(pos,.05,{yaw:Math.PI,forward:1,fast:true})
    assert.ok(motor.clear(pos.x,pos.z))
  }
  assert.equal(motor.state.floor,3)
  assert.ok(pos.z >= 7.24 && pos.z < 7.47)
})

test('a manual jump across mid-flight lands on the correct tread in either direction', () => {
  const motor = createMotor('street',street(null))
  for (const [floor,z,forward] of [[0,6.65,1],[1,7.93,-1]]) {
    const pos = {x:6.1,z}
    motor.reset(pos,floor)
    motor.jump()
    let peak = 0
    for (let i=0;i<40;i++) {
      const state = motor.update(pos,1/60,{yaw:0,forward})
      peak = Math.max(peak,state.rise)
      if (!motor.busy) break
    }
    assert.ok(peak > .31)
    assert.equal(motor.state.floor,1-floor)
    assert.equal(motor.state.rise,0)
    assert.equal(motor.state.height,motor.terrain.heightAt(pos.x,pos.z,1-floor))
  }
})

test('the clearance grid and shadow projection see the upper door landings', () => {
  const data = street(null)
  const bytes = readFileSync(new URL('../public/exterior.bin',import.meta.url))
  data.parts = decodeExterior(read('exterior'), bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength)).parts
  extendCoachingStreet(data)
  extendCoachingStairs(data)
  const ray = cameraClearance(data), motor = createMotor('street',data)
  for (const {stand:[x,z],floor} of [...classroomDoors,roofDoor]) {
    motor.reset({x,z},floor)
    const y = motor.state.height
    // The boom leaves 13 cm between the camera and the slab.
    assert.ok(Math.abs(ray(x,y+1,z,0,-2,0)*2-.87) < .001)
    assert.ok(ray(x,y+1,z,0,5,0) < 1)
    const {currentFloor,heightAt,levels} = motor.terrain
    const shadow = characterShadow(places.street.effects.sun,(u,v) => heightAt(u,v,currentFloor),levels.obstaclesAt(currentFloor),ray)
    const cast = shadow.at({isEnabled:()=>true,getAbsolutePosition:()=>({x,y,z})})
    assert.deepEqual(cast.foot.slice(0,3),[x,y,z])
  }
})

test('the joined Vijay Nagar stair remains on the street floor', () => {
  const join = joins.street, move = mover(join)
  const start = move.flat(2.1,8.4)
  const {go,motor,visits} = walker(street(join),start,0,true,60)
  go(move.flat(2.1,16))
  assert.ok(Math.abs(motor.state.height-3.41) < .001)
  go(start)
  assert.deepEqual(visits,[0])
  assert.ok(Math.abs(motor.state.height-.15) < .001)
})
