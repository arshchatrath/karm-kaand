import test from 'node:test'
import assert from 'node:assert/strict'
import { places } from '../src/place.js'

test('the yard stairs and the building stairs lead to each other', () => {
  const up = places.junkyard.exits[1], down = places.site.exits[1]
  assert.deepEqual([up.to, up.stairs, up.afterOffer], ['site', true, true])
  assert.deepEqual([down.to, down.stairs], ['junkyard', true])
  // Saved addresses name exits by number, so the ways to the street stay first.
  assert.equal(places.junkyard.exits[0].to, 'street')
  assert.equal(places.site.exits[0].to, 'street')
  // Each trip ends beside the door that leads back.
  assert.ok(Math.hypot(up.spawn[0] - down.at[0], up.spawn[1] - down.at[1]) < 1.5)
  assert.ok(Math.hypot(down.spawn[0] - up.at[0], down.spawn[1] - up.at[1]) < 1.5)
})
