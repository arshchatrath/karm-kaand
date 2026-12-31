import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { createCheckpoints, HISTORY, validCheckpoint } from '../src/checkpoints.js'
import { classroomVariant } from '../src/coaching-access.js'
import { coachingBounds } from '../src/coaching-interior.js'
import { classroomDoors, openStairBounds, roofDoor, stairFloors } from '../src/coaching-stairs.js'
import { createMotor } from '../src/locomotion.js'

function device() {
  const mem = new Map()
  return { getItem:k => mem.get(k) ?? null, setItem:(k,v) => mem.set(k,v), removeItem:k => mem.delete(k) }
}
const pose = [-.85, 3.1, 1.2, .1]
const open = (storage, scene, options = {}) => createCheckpoints({storage, scene, navigate:()=>{}, pose:()=>pose, ...options})

test('Continue keeps the classroom when history holds both', () => {
  const storage = device()
  open(storage, 'classroom', {room:'A'}).save()
  open(storage, 'classroom', {room:'B'}).save()
  let went
  const menu = open(storage, 'classroom', {navigate: entry => { went = entry }})
  const [b, a] = menu.list()
  assert.equal(b.room, 'B')
  assert.equal('room' in a, false)
  assert.equal(a.label, 'Morning batch')
  assert.equal(b.label, 'Room B · Evening batch')
  assert.ok(menu.restore(b.id))
  assert.equal(went.room, 'B')
  assert.ok(open(storage, 'classroom', {navigate: entry => { went = entry }}).restore(a.id))
  assert.equal(went.room, undefined)
  // main.js sends a B save back through this door.
  assert.equal(classroomVariant(new URLSearchParams('via=street:6')), 'B')
  assert.match(readFileSync(new URL('../src/main.js', import.meta.url), 'utf8'), /entry\.room === 'B'.*'street:6'/)
})

test('an upstairs checkpoint keeps its storey, position, heading and stair height', () => {
  const data = JSON.parse(readFileSync(new URL('../public/exterior.json', import.meta.url)))
  coachingBounds(data)
  openStairBounds(data)
  data.floors = stairFloors(data.walk)
  const motor = createMotor('street', data)
  for (const [floor, [x,z]] of [[classroomDoors[0].floor, classroomDoors[0].stand],
    [1, [8, 8.9]], [roofDoor.floor, roofDoor.stand]]) {
    const storage = device()
    open(storage, 'street', {pose:()=>[x,z,1.2,.1], floor:()=>floor}).save()
    const [saved] = open(storage, 'street').list()
    assert.equal(saved.floor, floor)
    assert.deepEqual(saved.pose, [x,z,1.2,.1])
    assert.ok(motor.clear(x, z, saved.floor))
    motor.reset({x,z}, saved.floor)
    assert.equal(motor.state.floor, floor)
    assert.ok(motor.state.height > .5)
  }
  assert.equal(motor.clear(40, 40, 2), false)
})

test('ground and old saves stay as they were, and bad metadata is refused', () => {
  const storage = device()
  const street = open(storage, 'street', {floor:()=>0})
  street.save()
  const [ground] = street.list()
  assert.equal('floor' in ground || 'room' in ground, false)
  assert.ok(validCheckpoint({...ground, v:1}))
  // No pose, no storey: there is nothing to stand on it.
  open(storage, 'street', {pose:()=>null, floor:()=>2}).save()
  assert.equal(street.list()[0].floor, undefined)
  for (const bad of [{floor:11}, {floor:-1}, {floor:1.5}, {floor:'2'}, {floor:0}, {floor:2, pose:null},
    {floor:2, scene:'rooftop'}, {room:'B'}, {room:'C', scene:'classroom'}, {room:'A', scene:'classroom'}]) {
    assert.equal(validCheckpoint({...ground, ...bad}), false, JSON.stringify(bad))
    assert.equal(street.importSave({...ground, ...bad}), false)
  }
  storage.setItem(HISTORY, JSON.stringify({v:1, entries:[{...ground, floor:99}, ground]}))
  assert.deepEqual(street.list(), [ground])
})

test('Room B keeps its progress label, and old B saves keep the label they were written with', () => {
  const storage = device()
  const room = open(storage, 'classroom', {room:'B'})
  room.storage.setItem('karm-kaand:story', JSON.stringify({v:1, choice:'truth'}))
  assert.equal(room.list()[0].label, 'Room B · Evening batch · Manu · Mock result')
  const old = {...room.list()[0], id:'old', label:'Morning batch'}
  storage.setItem(HISTORY, JSON.stringify({v:1, entries:[old]}))
  assert.deepEqual(room.list(), [old])
})
