import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { HOME } from '../src/beacon.js'
import { cameraClearance, shoulderView } from '../src/chase-camera.js'
import { framePart, joins, mover } from '../src/joins.js'
import { canWalk, decodeExterior } from '../src/place.js'

function baked(prefix) {
  const meta = JSON.parse(readFileSync(new URL(`../public/${prefix}.json`, import.meta.url)))
  const bytes = readFileSync(new URL(`../public/${prefix}.bin`, import.meta.url))
  return decodeExterior(meta, bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
}

test('the shoulder boom stays inside Vijay Nagar across from Ghar', () => {
  const join = joins.street, move = mover(join)
  const street = baked('exterior'), lane = baked('basti')
  const gateway = framePart(street.parts, join)
  const parts = [
    ...street.parts.map(part => ({ ...part, cuts: join.open })),
    gateway,
    ...lane.parts.map(part => ({ ...part, positions: move.positions(part.positions), cuts: join.trim }))
  ]
  const place = { parts, walk: join.walk, join }
  const obstacles = [...street.obstacles, ...lane.obstacles.map(move.box), ...join.blocks]
  const canStand = (...at) => canWalk(...move.flat(...at), join.walk, obstacles)
  assert.ok(canStand(...HOME), 'Kabir can still reach his door')
  assert.ok(canStand(1.5, -.65), 'the lane path stays clear')
  assert.equal(canStand(1.6, -1.15), false, 'the drain is outside the walking boundary')

  const [x, z] = move.flat(1.5, -.65), yaw = 5.04, pitch = .19
  const boom = 2.85 * Math.cos(pitch)
  const dx = -Math.sin(yaw) * boom + .54 * Math.cos(yaw)
  const dz = -Math.cos(yaw) * boom - .54 * Math.sin(yaw)
  const dy = 2.85 * Math.sin(pitch) + .12 - .24
  assert.equal(cameraClearance(place)(x, 1.52, z, dx, dy, dz), 1, 'the grille admits this geometry ray')

  let eye
  const follow = shoulderView({ position: { set: (...p) => { eye = p } }, rotation: { set() {} } }, place)
  const anchor = { position: { x, y: 1.6, z }, rotation: { x: 0, y: yaw } }
  follow(anchor, { height: .15, rise: 0, crouch: 0 }, 1 / 60)
  assert.ok(eye[0] > x && eye[0] < -25.75, 'the boom shortens before crossing the facade')
})
