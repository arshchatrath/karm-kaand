import assert from 'node:assert/strict'
import test from 'node:test'
import { END, PICTURE, heave, lensAt } from '../src/dream-push.js'

test('the pushed picture starts where the screen is, only moves one way, and leaves the screen at any shape', () => {
  for (const still of [false, true]) {
    let last = 0
    for (let u = 0; u <= END; u += .05) {
      const { shift } = heave(u, still)
      assert.ok(shift >= last - 1e-9, `the picture slid back at ${u}s`)
      last = shift
    }
    assert.equal(heave(0, still).shift, 0)
    const start = lensAt(0, 16 / 9, still)
    assert.ok(Math.abs(start.x) + Math.abs(start.z) < 1e-9, 'the lens moved before the picture appeared')
    for (const aspect of [4 / 3, 16 / 9, 1920 / 820]) {
      const lens = lensAt(END, aspect, still), half = PICTURE.depth * lens.across
      const leftEdge = -half + heave(END, still).shift * 2 * half
      const screenRight = lens.x + (PICTURE.depth - lens.z) * lens.across
      assert.ok(leftEdge > screenRight + .2, `the picture is still on screen at ${aspect.toFixed(2)}`)
    }
  }
})
