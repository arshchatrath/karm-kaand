import assert from 'node:assert/strict'
import test from 'node:test'
import {
  blocked, canSee, createStealth, normalizeLevel, readProgress, stepStealth, writeProgress
} from '../src/stealth.js'

const level = (extra = {}) => normalizeLevel({ spawn: [0, 2, -2, .8], routes: [[[0, 0], [0, 4]]], ...extra })
const frame = (config, state, at, input, dt = .05) => stepStealth(config, state, { at, ...input }, dt)

test('patrol pauses, moves, and turns back at the end of the route', () => {
  const config = level()
  let state = createStealth(config)
  const tick = () => { state = frame(config, state, [-10, -10]) }
  for (let i = 0; i < 15; i++) tick()
  assert.deepEqual(state.guards[0].at, [0, 0])
  for (let i = 0; i < 100; i++) tick()
  assert.ok(state.guards[0].at[1] > 3)
  for (let i = 0; i < 60; i++) tick()
  assert.ok(state.guards[0].at[1] < 3)
  assert.ok(Math.cos(state.guards[0].yaw) < -.9)
})

test('vision checks cone, range, and occlusion; walking slowly reduces hearing', () => {
  const config = level()
  let state = createStealth(config)
  const guard = state.guards[0]
  assert.equal(canSee(guard, [0, 4], []), true)
  assert.equal(canSee(guard, [0, 7], []), false)
  assert.equal(canSee(guard, [4, 0], []), false)
  assert.equal(canSee(guard, [0, 4], [[0, 2, 1, 1]]), false)
  assert.equal(blocked([1, 1], [4, 4], [[2, 2, 1, 1]]), true)
  assert.equal(blocked([1, 1], [4, 4], [[4, 1, 1, 1]]), false)
  state = frame(config, state, [0, -2], { moving: true, slow: true })
  assert.equal(state.guards[0].suspicion, 0)
  const beforeHearing = state
  state = frame(config, state, [0, -2], { moving: true })
  assert.equal(beforeHearing.guards[0].mode, 'patrol')
  assert.equal(state.guards[0].mode, 'suspicious')
  assert.deepEqual(state.guards[0].target, [0, -2])
  for (let i = 0; i < 20; i++) state = frame(config, state, [-10, -10])
  assert.equal(state.guards[0].mode, 'patrol')
})

test('unseen hiding prevents later sight, witnessed entry and contact can catch', () => {
  const config = level({ hides: [{ at: [0, 2], radius: 1, name: 'Alcove' }] })
  let hidden = createStealth(config)
  hidden.guards[0].yaw = Math.PI
  hidden = frame(config, hidden, [0, 2], { interact: true })
  assert.equal(hidden.hidden.name, 'Alcove')
  hidden.guards[0].yaw = 0
  hidden = frame(config, hidden, [0, 2])
  assert.equal(hidden.guards[0].suspicion, 0)
  hidden = frame(config, hidden, [0, 2], { interact: true })
  assert.equal(hidden.hidden, null)

  let seen = frame(config, createStealth(config), [0, 2], { interact: true })
  assert.equal(seen.guards[0].witnessed, true)
  for (let i = 0; i < 20; i++) seen = frame(config, seen, [0, 2])
  assert.equal(seen.caught, true)
  assert.equal(seen.guards[0].mode, 'alert')

  const contact = frame(config, createStealth(config), [0, -.3])
  assert.equal(contact.caught, true)
})

test('ordered objectives require continuous hold, make noise and save progress', () => {
  const config = level({
    objectives: [{ at: [0, -4], seconds: 0 }, { at: [0, -2], seconds: .2 }],
    checkpoints: [[0, -4, 0]]
  })
  let state = frame(config, createStealth(config), [0, -2], { interact: true, holding: true })
  assert.equal(state.progress, 0)
  state = frame(config, state, [0, -4], { interact: true })
  assert.equal(state.progress, 1)
  assert.equal(state.checkpoint, 0)
  state = frame(config, state, [0, -2], { holding: true })
  assert.ok(state.guards[0].suspicion > 0)
  state = frame(config, state, [0, -2], { holding: false })
  assert.equal(state.hold, 0)
  for (let i = 0; i < 4; i++) state = frame(config, state, [0, -2], { holding: true })
  assert.equal(state.progress, 2)

  const values = new Map()
  const storage = { getItem: key => values.get(key), setItem: (key, value) => values.set(key, value) }
  writeProgress(storage, 'mission', state)
  assert.deepEqual(readProgress(storage, 'mission', config), { version: 1, progress: 2, checkpoint: 0 })
  assert.deepEqual(config.spawn, [0, -2, .8])
  for (const invalid of [null, '{', '{"version":2}', '{"version":1,"progress":6,"checkpoint":0}']) {
    values.set('mission', invalid)
    assert.deepEqual(readProgress(storage, 'mission', config), { version: 1, progress: 0, checkpoint: -1 })
  }
  assert.doesNotThrow(() => writeProgress(null, 'mission', state))
  assert.equal(readProgress(null, 'mission', config).checkpoint, -1)
})

test('the copier wait requires remaining in the designated hiding spot', () => {
  const desk = { at: [0, -2], name: 'Desk' }
  const alcove = { at: [2, -2], name: 'Alcove' }
  const config = level({
    routes: [], hides: [desk, alcove],
    objectives: [{ at: desk.at, hide: desk.name, seconds: .2 }]
  })
  let state = frame(config, createStealth(config), alcove.at, { interact: true })
  for (let i = 0; i < 5; i++) state = frame(config, state, alcove.at, {})
  assert.equal(state.hold, 0)
  state = frame(config, state, alcove.at, { interact: true })
  state = frame(config, state, desk.at, { holding: true })
  assert.equal(state.hold, 0)
  state = frame(config, state, desk.at, { interact: true })
  assert.equal(state.hidden, desk)
  assert.equal(state.hold, .05)
  state = frame(config, state, desk.at, { interact: true })
  assert.equal(state.hold, 0)
  state = frame(config, state, desk.at, { interact: true })
  for (let i = 0; i < 3; i++) state = frame(config, state, desk.at, {})
  assert.equal(state.progress, 1)
})
