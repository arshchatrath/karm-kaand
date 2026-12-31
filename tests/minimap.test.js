import test from 'node:test'
import assert from 'node:assert/strict'
import { marksFor, onMap, slosh } from '../src/minimap.js'
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`)

test('what the player faces is up on the map, whichever way they turn', () => {
  for (const yaw of [0, .7, Math.PI / 2, -2.4]) {
    const ahead = onMap([3 + Math.sin(yaw) * 5, 4 + Math.cos(yaw) * 5], [3, 4], yaw)
    near(ahead.x, 0); assert.ok(ahead.y < 0)
    const right = onMap([3 + Math.cos(yaw) * 5, 4 - Math.sin(yaw) * 5], [3, 4], yaw)
    near(right.y, 0); assert.ok(right.x > 0)
  }
})
test('a far place waits on the rim', () => {
  const spot = onMap([0, 500], [0, 0], 0, 70)
  near(spot.y, -70); assert.equal(spot.inside, false)
})
test('two exits at one door are one mark, and an auto is an auto', () => {
  const marks = marksFor([{ at: [6, -7], to: 'street' }, { at: [6, -7], to: 'junkyard', stairs: true }, { at: [1, 1], rides: true }])
  assert.deepEqual(marks.map(mark => mark.icon), ['door', 'auto'])
})
test('the liquid leans when the player turns, and comes to rest', () => {
  const wave = { lean: 0, speed: 0, time: 0 }
  let most = 0
  for (let i = 0; i < 20; i++) most = Math.max(most, Math.abs(slosh(wave, .05, 1 / 60).lean))
  assert.ok(most > .05 && most <= 1, String(most))
  for (let i = 0; i < 300; i++) slosh(wave, 0, 1 / 60)
  assert.ok(Math.abs(wave.lean) < .01)
})
