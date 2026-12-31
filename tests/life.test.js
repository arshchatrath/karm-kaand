import assert from 'node:assert/strict'
import test from 'node:test'
import { createInteractions, LIFE_KEY, loadLife } from '../src/interact.js'
import { doorMood } from '../src/doors.js'
import { boxHit, nextStep } from '../src/brains.js'
import { controlBakedLamps } from '../src/live-light.js'

test('one interaction wins and unavailable, occluded, high and rear targets are skipped', () => {
  const player = { position: { x: 0, y: 1.5, z: 0 }, rotation: { x: 0, y: 0 } }
  const actions = createInteractions(player, (x, y, z, dx) => dx > .2 ? .1 : 1)
  for (const [label, point, available] of [
    ['back', [0, 1.5, -1]],
    ['locked', [0, 1.5, .5], () => false],
    ['wall', [.3, 1.5, .7]],
    ['upstairs', [0, 4, .5]],
    ['far', [0, 1.5, 2]],
    ['near', [0, 1.5, 1]],
  ]) actions.add({ label, point: () => point, available, reach: 2.5 })
  assert.equal(actions.pick().label, 'near')
  player.rotation.y = Math.PI
  assert.equal(actions.pick().label, 'back')
  player.position.z = -8
  assert.equal(actions.pick(), null)
})

test('life state persists three kinds of records and survives corrupt and blocked storage', () => {
  const map = new Map()
  const storage = { getItem: k => map.get(k), setItem: (k, v) => map.set(k, v) }
  const state = loadLife(storage)
  state.doors.door = { at: 10, level: 4 }
  state.switches.desk = false
  state.talk.friend = { line: 'hi' }
  state.save()
  assert.equal(JSON.parse(map.get(LIFE_KEY)).v, 1)
  assert.deepEqual(loadLife(storage).doors.door, state.doors.door)
  assert.equal(loadLife(storage).switches.desk, false)
  assert.equal(loadLife(storage).talk.friend.line, 'hi')
  map.set(LIFE_KEY, '{ broken')
  assert.equal(loadLife(storage).doors.door, undefined)
  map.set(LIFE_KEY, JSON.stringify({ v: 2, switches: { desk: false } }))
  assert.equal(loadLife(storage).switches.desk, undefined)
  const blocked = loadLife({ getItem() { throw Error() }, setItem() { throw Error() } })
  assert.doesNotThrow(() => blocked.save())
})

test('door cooldown steps back down, including after loading and time away', () => {
  const mood = { at: 100, level: 4 }
  assert.equal(doorMood(mood, 100), 4)
  assert.equal(doorMood(mood, 45100), 3)
  assert.equal(doorMood(mood, 180101), 0)
  assert.equal(doorMood(mood, 0), 0)
  assert.equal(doorMood({ at: 100, level: 45 }, 101), 0)
})

test('a walker can detour around a wall and a player without leaving the walk area', () => {
  const own = [0, 0, .4, .4]
  own.y = 0
  const box = [1.6, 0, 1, .6]
  const bounded = [-1, 5, -2, 2]
  let [x, z] = nextStep(0, 0, 3, 0, bounded, [own, box], own)
  assert.equal(boxHit(0, 0, x, z, box), Infinity)
  for (let i = 0; i < 3; i++) {
    const [u,v] = nextStep(x, z, 3, 0, bounded, [own, box], own)
    assert.equal(boxHit(x, z, u, v, box), Infinity)
    x = u; z = v
  }
  assert.deepEqual([x,z], [3,0])
  assert.notEqual(nextStep(0, 0, 3, 0, bounded, [own], own, { x: 1.6, y: 1.6, z: 0 })[1], 0)
  assert.equal(nextStep(0, 0, 3, 0, [-1, 5, -.5, .5], [own, box], own), null)
})

test('baked controls affect only their lamp and restore ordinary flicker when switched on', () => {
  const material = {
    options: { uniforms: ['lampAt'] },
    setArray4(name, values) { this.at = values },
    setFloats(name, values) { this.dim = values },
  }
  let on = false
  controlBakedLamps({ materials: [material] }, [{ at: [1, 2, 3], isOn: () => on }])
  const glow = [1, 2, 3, .008, 5, 6, 7, .01]
  const dim = [.03, .1]
  material.setArray4('lampAt', glow)
  material.setFloats('lampDim', dim)
  assert.deepEqual(material.at, [1, 2, 3, 0, 5, 6, 7, .01])
  assert.deepEqual(material.dim, [.56, .1])
  on = true
  material.setArray4('lampAt', glow)
  material.setFloats('lampDim', dim)
  assert.deepEqual(material.at, [1, 2, 3, .008, 5, 6, 7, .01])
  assert.deepEqual(material.dim, [.03, .1])
})
