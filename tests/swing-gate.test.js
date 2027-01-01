import test from 'node:test'
import assert from 'node:assert/strict'
import { firstOpening, gateStops } from '../src/swing-gate.js'
import { houseGate } from '../src/world-layout.js'

test('the shut gate at Ira’s house closes the whole way in, and nothing else', () => {
  for (let x = 48.7; x < 49.4; x += .05) assert.ok(gateStops(houseGate, x, houseGate.at[2]), 'a gap at ' + x)
  assert.equal(gateStops(houseGate, 49, -1.6), false) // standing at it
  assert.equal(gateStops(houseGate, 49, -.5), false) // already in
  assert.equal(gateStops(houseGate, 50.5, houseGate.at[2]), false)
})

test('a gate can stand any way round', () => {
  const east = { at: [0, 0, 0], yaw: -Math.PI / 2, width: 1 } // its leaf runs towards +z
  assert.ok(gateStops(east, 0, .5))
  assert.equal(gateStops(east, .5, .5), false)
  assert.equal(gateStops(east, 0, -.5), false)
})

test('opening the gate starts the visit once, and only when it is due', () => {
  let due = false, visits = 0
  const opened = firstOpening(() => due, () => { visits++ })
  opened()
  assert.equal(visits, 0) // not his visit yet
  due = true
  opened()
  assert.equal(visits, 1)
  opened()
  assert.equal(visits, 1) // no replay, even if he left the scene early
})
