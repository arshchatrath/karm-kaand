import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { mover } from '../src/joins.js'
import { interiors, moveBounds, sections } from '../src/world-layout.js'

test('the road backdrop is cut over every floor the player can walk indoors', () => {
  for (const [id, [left, right, back, front]] of Object.entries(interiors)) {
    const { walk } = JSON.parse(readFileSync(new URL('../public/' + id + '.json', import.meta.url)))
    const [a, b, c, d] = moveBounds(moveBounds(walk, mover(sections[id]).flat), mover(sections.road).local)
    assert.ok(a >= left - .01 && b <= right + .01 && c >= back - .01 && d <= front + .01, id)
  }
})
