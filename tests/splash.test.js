import test from 'node:test'
import assert from 'node:assert/strict'
import { splashShape } from '../src/splash.js'

test('the splash starts with no hole and ends past the furthest corner, wherever it lands', () => {
  for (const at of [[.5, .5], [0, 0], [.9, .2]]) for (const aspect of [16 / 9, 9 / 19, 32 / 9]) {
    const start = splashShape(0, { at, aspect }), end = splashShape(1, { at, aspect })
    assert.equal(start.body, 0)
    assert.ok([...start.arms.map(arm => arm[3]), ...start.drops.map(drop => drop[2])].every(radius => radius === 0))
    const corners = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([x, y]) => Math.hypot((x - at[0]) * aspect, y - at[1]))
    assert.ok(end.body > Math.max(...corners) * 1.06) // the wobble moves the edge by up to 6%
  }
})

test('the splash only grows, and a seed always gives the same one', () => {
  let last = 0
  for (let t = 0; t <= 1; t += .05) {
    const { body } = splashShape(t)
    assert.ok(body >= last)
    last = body
  }
  assert.deepEqual(splashShape(.4, { seed: 3 }), splashShape(.4, { seed: 3 }))
  assert.notDeepEqual(splashShape(.4, { seed: 3 }), splashShape(.4, { seed: 4 }))
})
