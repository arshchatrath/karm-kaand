import assert from 'node:assert/strict'
import test from 'node:test'
import { characterShadow } from '../src/atmosphere.js'
import { cameraClearance } from '../src/chase-camera.js'
import { createTerrain } from '../src/terrain.js'

const sun = { to: [3, -5, 4], colour: [2, 1, .5] }
const visible = (x, y, z) => ({ isEnabled: () => true, getAbsolutePosition: () => ({ x, y, z }) })
const clear = () => 1
const flat = () => 0

test('projection follows the travel of the sun and stays on the sidewalk', () => {
  const { heightAt } = createTerrain('road', {})
  const shadow = characterShadow(sun, heightAt, [], clear)
  const { foot, cast } = shadow.at(visible(8, .105, 6))
  assert.deepEqual(foot, [8, .105, 6, .42])
  assert.deepEqual(cast.slice(0, 2), [.6, .8])
  assert.ok(Math.abs(shadow.length - 1.62) < 1e-8)
  assert.ok(cast[3] > shadow.length)
  assert.equal(characterShadow({ ...sun, to: [3, 5, 4] }, heightAt, [], clear), null)
})

test('projection disappears for hidden characters and fades on takeoff', () => {
  const shadow = characterShadow(sun, flat, [], clear)
  assert.equal(shadow.at(null), null)
  assert.equal(shadow.at({ isEnabled: () => false }), null)
  assert.equal(shadow.at(visible(0, .4, 0)), null)
  const { foot } = shadow.at(visible(0, .06, 0))
  assert.equal(foot[1], 0)
  assert.equal(foot[3], .21)
})

test('collision walls clip the width of the shadow even beside the cast axis', () => {
  const east = { ...sun, to: [1, -1, 0] }
  const shadow = characterShadow(east, flat, [[1, .25, .2, .1]], clear)
  const { cast } = shadow.at(visible(0, 0, 0))
  assert.ok(Math.abs(cast[3] - .6) < 1e-8)
  assert.ok(cast[2] < 0)
  assert.equal(shadow.at(visible(.8, 0, 0)), null)
})

test('a wall in the baked mesh clips the projection even without a collision box', () => {
  const part = { name: 'wall', positions: [1, 0, -1, 1, 2, -1, 1, 0, 1, 1, 2, 1], indices: [0, 1, 2, 1, 3, 2] }
  const clearance = cameraClearance({ walk: [-4, 4, -4, 4], parts: [part] })
  const shadow = characterShadow({ ...sun, to: [1, -1, 0] }, flat, [], clearance)
  const { cast } = shadow.at(visible(0, 0, 0))
  assert.ok(cast[3] > .8 && cast[3] < 1)
})
