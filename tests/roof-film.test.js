import test from 'node:test'
import assert from 'node:assert/strict'
import { LANDING, ROOF } from '../src/rooftop-landing.js'

// The baked sun: towards it is minus the light's direction (tools/places/rooftop-effects.json).
const sun = [Math.sin(LANDING.facing) * .985, .175, Math.cos(LANDING.facing) * .985]
const dot = (a, b) => a.reduce((sum, n, i) => sum + n * b[i], 0)

test('every rooftop shot keeps the sun and the pair in the picture, clear of the bars', () => {
  for (const [spot, { two, near }] of Object.entries(ROOF)) for (const [name, shot] of Object.entries({ two, near })) {
    for (const at of [shot.at, shot.to]) {
      const { look, fov } = shot
      const ahead = look.map((n, i) => n - at[i]), size = Math.hypot(...ahead)
      const f = ahead.map(n => n / size), flat = Math.hypot(f[0], f[2])
      const right = [f[2] / flat, 0, -f[0] / flat]
      const up = [-f[1] * f[0] / flat, flat, -f[1] * f[2] / flat]
      const seen = v => [dot(v, right) / dot(v, f) / Math.tan(fov / 2) / (4 / 3), dot(v, up) / dot(v, f) / Math.tan(fov / 2)]
      const [x, y] = seen(sun)
      assert.ok(dot(sun, f) > 0 && Math.abs(x) < .9 && Math.abs(y) < .74, `${spot} ${name}: sun at ${x.toFixed(2)}, ${y.toFixed(2)}`)
      const her = ROOF[spot].ira, [hx, hy] = seen([her[0] - at[0], ROOF[spot].y + ROOF[spot].eyes - at[1], her[1] - at[2]])
      assert.ok(Math.abs(hx) < .9 && Math.abs(hy) < .74, `${spot} ${name}: Ira at ${hx.toFixed(2)}, ${hy.toFixed(2)}`)
    }
  }
})
