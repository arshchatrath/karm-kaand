import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { cameraClearance, shoulderView } from '../src/chase-camera.js'
import { canWalk, decodeExterior, places } from '../src/place.js'
import hall from '../tools/places/hall-effects.json' with { type: 'json' }

test('the exam hall entrance keeps the shoulder camera over the verandah facing the open aisle', () => {
  const metadata = JSON.parse(readFileSync(new URL('../public/hall.json', import.meta.url)))
  const bytes = readFileSync(new URL('../public/hall.bin', import.meta.url))
  const place = decodeExterior(metadata, bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
  const [x, y, z, yaw] = place.spawn
  const fromStudy = places['basti-night'].exits.find(exit => exit.to === 'hall')
  assert.deepEqual(fromStudy.spawn, [x, z, yaw])
  assert.ok(canWalk(x, z, place.walk, place.obstacles))

  let eye
  const view = { position: { set: (...point) => { eye = point } }, rotation: { set() {} } }
  const follow = shoulderView(view, place)
  const visible = follow({ position: { x, y, z }, rotation: { x: 0, y: yaw } },
    { height: 0, rise: 0, crouch: 0 }, 1 / 60)
  assert.ok(visible)
  assert.ok(canWalk(eye[0], eye[2], place.walk, place.obstacles), 'camera over a walkable surface')
  assert.deepEqual(places.hall.seat, hall.seat)
  const [seatX, seatZ] = hall.seat.approach
  const sightline = cameraClearance(place)(...eye, seatX - eye[0], 1.4 - eye[1], seatZ - eye[2])
  assert.equal(sightline, 1, 'line of sight through the doorway toward Seat 15')
  const distance = Math.hypot(seatX - x, seatZ - z)
  for (let d = 0; d <= distance; d += .1) {
    assert.ok(canWalk(x + Math.sin(yaw) * d, z + Math.cos(yaw) * d, place.walk, place.obstacles))
  }
  assert.ok(Math.hypot(x + Math.sin(yaw) * distance - seatX, z + Math.cos(yaw) * distance - seatZ) < .1)
})
