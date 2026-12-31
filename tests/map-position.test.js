import test from 'node:test'
import assert from 'node:assert/strict'
import { MAP, mapPosition } from '../src/map-position.js'

test('the guide arrow sits on the true spot, north up, on a picture with the same shape', () => {
  assert.deepEqual(mapPosition(MAP.left, MAP.top), { x: 0, y: 0 })
  assert.deepEqual(mapPosition(MAP.right, MAP.bottom), { x: 100, y: 100 })
  assert.ok(mapPosition(0, 34).y < mapPosition(0, -21).y)
  assert.equal((MAP.right - MAP.left) / (MAP.top - MAP.bottom), 1.5) // 1536 x 1024
})
