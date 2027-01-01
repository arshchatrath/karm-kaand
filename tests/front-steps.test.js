import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))

for (const street of ['exterior', 'exterior-night']) test(street + ': the front steps do not share the pavement’s plane, and the middle kerb has no holes', () => {
  const { buffer, byteOffset } = read(street + '.bin')
  const rows = JSON.parse(read(street + '.json')).parts.find(part => part.name === 'rows')
  const at = new Float32Array(buffer.slice(byteOffset + rows.positionsOffset, byteOffset + rows.positionsOffset + rows.vertices * 12))
  const index = new Uint32Array(buffer.slice(byteOffset + rows.indicesOffset, byteOffset + rows.indicesOffset + rows.indices * 4))
  const faces = Array.from({ length: index.length / 3 }, (_, f) => [0, 1, 2].map(i => [...at.subarray(index[3 * f + i] * 3, index[3 * f + i] * 3 + 3)]))
  const on = (axis, value, face) => face.every(point => Math.abs(point[axis] - value) < .002)
  const steps = faces.filter(face => face.every(([x, y, z]) => Math.abs(x) < 6.3 && y < .7 && z > -10.5 && z < -9))
  assert.equal(steps.filter(face => on(1, .15, face)).length, 0)
  const kerb = steps.filter(face => face.every(([x]) => Math.abs(x) < .11))
  for (const x of [-.1, .1]) assert.equal(kerb.filter(face => on(0, x, face)).length, 4, 'side ' + x)
  assert.equal(kerb.filter(face => on(2, -10.49, face)).length, 2, 'front')
})
