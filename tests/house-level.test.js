import assert from 'node:assert/strict'
import test from 'node:test'
import house from '../public/house.json' with { type: 'json' }
import { houseCameras, houseLit } from '../src/house-story.js'
import { houseNight, sections } from '../src/world-layout.js'
import { mover } from '../src/joins.js'
import { missionWalk } from './mission-walk.js'
import { missionLevel } from '../src/missions.js'
import { canWalk } from '../src/place.js'
import { bearing, createStealth, normalizeLevel, stepStealth } from '../src/stealth.js'

const level = normalizeLevel(missionLevel('house', house))
const dt = .05
const toWindow = [[7.13, 1.65], [7.13, 3.08], [7.76, 3.08]]
const fromWindow = [[7.13, 3.08], [7.13, 1.65]]
// Each leg: objective, waypoints, wait before it, sneaking or not, as in tests/mission-routes.json.
const careful = [
  ['enter', [[-2.4, -2.45], [-1.45, -2.4], [-.8, -.75], [-.8, 1.3]]],
  ['study', [[-.8, -.75], [.7, -.75], [1.05, -.3], [2.8, 1.2], [4.4, 1.6], [6.45, 1.75], ...toWindow]],
  ['mic', [...fromWindow, [8.3, 1.45]]],
  ['return', [[7.76, 1.62], ...toWindow]],
  ['leave', [...fromWindow, [6.6, 1.75], [4.4, 1.6], [2.8, 1.2],
    [1.05, -.3], [.7, -.75], [-.8, -.75], [-.8, -1.9], [-2.6, -2.35]]]
]
const careless = [[-1.45, -2.4], [.95, -1.9], [1.05, -.2], [2.8, 1.3], [6.45, 1.75], [8.3, 1.45]]

/** Plays the legs and says how far the player got. */
function play(legs, startWait = 0, saved) {
  let at = (level.checkpoints[saved?.checkpoint] ?? level.spawn).slice(0, 2)
  const walk=missionWalk('house',level,at)
  let state = createStealth(level, saved)
  const frame = input => { state = stepStealth(level, state, { at, ...input }, dt) }
  for (let t = 0; t < startWait; t += dt) frame({})
  for (const [id, waypoints, wait = 0, slow = true] of legs) {
    for (let t = 0; t < wait && !state.caught; t += dt) frame({})
    for (const [x, z] of waypoints) {
      if (state.hidden) frame({ interact: true })
      while (!state.caught && Math.hypot(x - at[0], z - at[1]) > 1e-6) {
        const next = walk(at,x,z,dt,slow)
        assert.notDeepEqual(next, at, `Blocked on the way to ${x}, ${z}`)
        at = next
        frame({ moving: true, slow, crouch: slow })
      }
    }
    if (state.caught) return state
    if (!id) continue
    const goal = level.objectives[state.progress]
    assert.equal(goal.id, id)
    if (id === 'enter') {
      const books = [-1.75, .95]
      for (let i = 0; i < 61; i++) frame({ alternate: true, yaw: bearing(at, books), pitch: .9 })
    }
    if (id === 'study') while (!state.house.snoring) frame({})
    for (let t = 0; t <= goal.seconds + dt && level.objectives[state.progress] === goal; t += dt) {
      frame({ interact: t === 0, holding: true })
    }
    if (state.caught) return state
    assert.notEqual(level.objectives[state.progress], goal, `Could not finish ${id}`)
  }
  return state
}

test('a careful guest marks the books by day and plants the microphone at night', () => {
  const end = play(careful)
  assert.equal(end.caught, false)
  assert.equal(end.progress, level.objectives.length)
})

test('a careless dash for the desk is caught, at once or a few seconds later', () => {
  const run = [[null, careless, 0, false]]
  assert.equal(play(run, 4, { progress: 1 }).caught, true)
})

test('every goal, hide, checkpoint and patrol point stands on floor joined to the door', () => {
  const key = (x, z) => `${x},${z}`
  const queue = [[Math.round(level.spawn[0] * 10), Math.round(level.spawn[1] * 10)]]
  const seen = new Set([key(...queue[0])])
  for (const [x, z] of queue) {
    for (const cell of [[x + 1, z], [x - 1, z], [x, z + 1], [x, z - 1]]) {
      if (seen.has(key(...cell)) || !canWalk(cell[0] / 10, cell[1] / 10, level.walk, level.obstacles)) continue
      seen.add(key(...cell))
      queue.push(cell)
    }
  }
  const points = [...level.objectives.map(o => o.at), ...level.hides.map(h => h.at), ...level.checkpoints, ...level.routes.flat()]
  for (const [x, z] of points) assert.ok(queue.some(c => Math.hypot(c[0] / 10 - x, c[1] / 10 - z) < .15), `Cut off: ${x}, ${z}`)
})

test('a retry starts outside the study door, away from the father, and can still be won', () => {
  const saved = { progress: 1, checkpoint: 1 }
  const [x, z] = level.checkpoints[1]
  assert.ok(x > 4.04 && x < 5.67, 'The second checkpoint belongs in the passage')
  assert.ok(Math.hypot(7.76 - x, 3.08 - z) > .7 + level.objectives[1].radius, 'It is saved before the study is reached')
  const [father] = createStealth(level, saved).guards
  assert.ok(Math.hypot(father.at[0] - x, father.at[1] - z) > 2)
  const retry = [
    ['study', [[6.45, 1.75], ...toWindow]],
    ...careful.slice(2)
  ]
  const end = play(retry, 0, saved)
  assert.equal(end.caught, false)
  assert.equal(end.progress, level.objectives.length)
})


test('night detection resets the sweep and only a grounded escape completes the mic mission', () => {
  const night = normalizeLevel(missionLevel('house', house, true))
  const local = mover(sections.house).local
  const { wall, window, spawn, exit } = houseNight
  const caughtAt = local(wall.x, wall.z)
  const aimed = Array.from({ length: 190 }, (_, i) => i * dt).find(time => houseLit(houseCameras(time), caughtAt))
  assert.ok(aimed > 0)
  const start = createStealth(night)
  let caught = stepStealth(night, start, { at: caughtAt }, aimed)
  assert.ok(caught.caught)
  assert.equal(stepStealth(night, caught, { at: local(...spawn) }, dt), caught)
  const retry = stepStealth(night, createStealth(night), { at: local(...spawn) }, dt)
  assert.deepEqual(retry.house.beams, houseCameras(dt))
  assert.equal(retry.progress, 0)
  assert.ok(!retry.caught)
  let state = retry
  const step = (at, input = {}) => { state = stepStealth(night, state, { at, noCatch: true, ...input }, dt) }
  step(local(wall.x - .66, wall.z))
  step(local(window.x, window.z - .625), { traversing: true })
  assert.equal(state.progress, 1)
  step(local(window.x, window.z - .625))
  for (let i = 0; i < 28; i++) step(night.objectives[2].at, { holding: true })
  assert.equal(state.progress, 3)
  step(local(...exit))
  assert.equal(state.progress, 3, 'exit requires returning through the study window')
  step(local(window.x, window.z + .625))
  step(local(...exit), { traversing: true })
  assert.equal(state.progress, 4)
  step(local(...exit))
  assert.equal(state.progress, 5)
})
