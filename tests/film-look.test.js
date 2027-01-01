import assert from 'node:assert/strict'
import test from 'node:test'
import { lampWays } from '../src/film-look.js'
import { pickLight } from '../src/people-shadow.js'

test('a shadow comes from the sun where it reaches, else from the lamp overhead, else from the moon', () => {
  const day = { to: [1, -1, 0], colour: [2.4, 1.2, .5] }, moon = { to: [.2, -1, 0], colour: [.4, .5, .8] }
  assert.deepEqual(pickLight({ sun: day }, [0, 0, 0]).to, day.to)
  const shaded = pickLight({ sun: day, lamps: [[2, 3, 0]], open: () => false }, [0, 0, 0])
  assert.ok(shaded.to[0] < 0 && shaded.to[1] < 0 && shaded.strength > .2, 'away from the lamp and down')
  assert.deepEqual(pickLight({ sun: moon, lamps: [[20, 3, 0]] }, [0, 0, 0]).to, moon.to)
  const far = pickLight({ lamps: [[5, 2, 0]] }, [0, 0, 0]).to
  assert.ok(-far[1] / Math.hypot(far[0], far[2]) >= .69, 'never a shadow across the whole yard')
})

test('the key light travels with the lens and the rim light against it', () => {
  for (const look of [[1, 0], [0, -1], [.6, .8]]) for (const side of [1, -1]) {
    const { key, rim } = lampWays(look, side), along = way => way[0] * look[0] + way[2] * look[1]
    assert.ok(along(key) > .5 && along(rim) < -.5 && key[1] < 0 && rim[1] < 0)
  }
})
