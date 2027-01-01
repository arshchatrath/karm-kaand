import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { doorShot, residents } from '../src/resident-door.js'
import { readGlb } from '../src/props.js'

const file = who => readFileSync(new URL(`../public/props/resident-${who}.glb`, import.meta.url))

test('both women answer doors', () => {
  assert.equal(Object.keys(residents).length, 7)
  assert.deepEqual([...new Set(Object.values(residents))].sort(), ['brown', 'yellow'])
})

test('each woman stands on the floor with her arms down, and is the file the register names', () => {
  const register = JSON.parse(readFileSync(new URL('../docs/assets.json', import.meta.url), 'utf8'))
  for (const who of ['brown', 'yellow']) {
    const data = file(who)
    const pieces = readGlb(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength))
    const low = [9, 9, 9], high = [-9, -9, -9]
    for (const { positions } of pieces) positions.forEach((value, i) => {
      low[i % 3] = Math.min(low[i % 3], value)
      high[i % 3] = Math.max(high[i % 3], value)
    })
    assert.ok(Math.abs(low[1]) < .01 && Math.abs(high[1] - 1.58) < .01, `${who} is ${low[1]} to ${high[1]}`)
    assert.ok(high[0] - low[0] < .7, `${who} is ${high[0] - low[0]} wide; a door is .8`)
    assert.ok(pieces.every(piece => piece.albedo), who + ' has her picture')
    assert.ok(pieces.reduce((sum, piece) => sum + piece.indices.length / 3, 0) <= 45000)
    const row = register.assets.find(asset => asset.path === `public/props/resident-${who}.glb`)
    assert.equal(row.license, 'CC-BY-4.0')
    assert.equal(row.sha256, createHash('sha256').update(data).digest('hex'))
  }
})

test('the talking camera stands in the lane and holds her face in the upper half of the frame', () => {
  for (const key of Object.keys(residents)) {
    const { stand, camera, target, fov } = doorShot(key, [2, 3])
    const flat = (a, b) => Math.hypot(a[0] - b[0], a[2] - b[2])
    assert.ok(flat(camera, [2, 0, 3]) > flat(stand, [2, 0, 3]) + .8, key + ' camera is outside her')
    const distance = flat(camera, stand)
    const angle = y => Math.atan2(y - camera[1], distance)
    const face = (angle(1.47) - angle(target[1])) / (fov / 2)
    assert.ok(face > .2 && face < .8, `${key} face sits ${face} of the way up from the middle`)
  }
})
