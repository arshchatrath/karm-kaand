import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { cameraClearance, shoulderView } from '../src/chase-camera.js'
import { denLevel } from '../src/den.js'
import { createMotor } from '../src/locomotion.js'
import { decodeExterior } from '../src/place.js'

const asset = path => readFileSync(new URL(`../public/${path}`, import.meta.url))
const bytes = asset('site.bin')
const site = decodeExterior(JSON.parse(asset('site.json')),
  bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
const [{ metadata: { traversal } }] = JSON.parse(asset('people/kabir.babylon')).skeletons
const standing = site.spawn[1]
const dt = 1 / 60
const roof = site.floors[2].y
const clearance = cameraClearance(site)

function siteView(x, z, yaw, floor = 0) {
  const position = { x, y: standing + site.floors[floor].y, z }
  const rotation = { x: 0, y: yaw }
  const motor = createMotor('site', site)
  motor.reset(position, floor)
  motor.setTraversal(traversal)
  let eye, aim
  const view = {
    position: { set: (...point) => { eye = point } },
    rotation: { set: (...angles) => { aim = angles } }
  }
  const follow = shoulderView(view, site)
  return { motor, position, rotation, update(input = {}) {
    const motion = motor.update(position, dt, { yaw: rotation.y, mission: true, ...input })
    // The mission smooths its input camera toward the absolute eye height.
    const target = motion.height + motion.rise + standing - (input.crouch ? .32 : 0)
    position.y += (target - position.y) * dt * 7
    const visible = follow({ position, rotation }, motion, dt)
    return { eye, visible, aim, fov: view.fov }
  } }
}

function canSeeBody({ eye, visible, aim: [pitch, yaw], fov }, { position: { x, z }, motor: { state } }, mark) {
  assert.ok(visible, `the camera hides Kabir at ${mark}`)
  assert.ok(eye[1] < roof, `the camera reached the roof at ${mark}: ${eye}`)
  const torso = [x, state.height + state.rise + 1.05 - state.crouch * .3, z]
  const [dx, dy, dz] = torso.map((value, i) => value - eye[i])
  assert.equal(clearance(...eye, dx, dy, dz), 1, `geometry hides Kabir's torso at ${mark}`)
  const along = dx * Math.sin(yaw) + dz * Math.cos(yaw)
  const depth = along * Math.cos(pitch) - dy * Math.sin(pitch)
  const vertical = along * Math.sin(pitch) + dy * Math.cos(pitch)
  const horizontal = dx * Math.cos(yaw) - dz * Math.sin(yaw)
  const halfHeight = depth * Math.tan(fov / 2)
  assert.ok(depth > .04 && Math.abs(vertical) < halfHeight && Math.abs(horizontal) < halfHeight * 16 / 9,
    `Kabir's torso leaves the frame at ${mark}`)
}

test('the Find the handcart camera follows the scaffold and pull-up to the first floor', () => {
  assert.equal(denLevel(site).objectives[0].label, 'Find the handcart')
  const { foot, top, yaw } = site.climbs[0]
  const takeoff = siteView(3.72, foot[1], -Math.PI / 2)
  for (let step = 0; step < 55; step++) {
    canSeeBody(takeoff.update({ forward: 1 }), takeoff, `scaffold step ${step}`)
  }
  assert.ok(takeoff.motor.state.height > 1)
  takeoff.rotation.y = yaw
  takeoff.update()
  assert.equal(takeoff.motor.state.hint, 'Space  Climb')
  takeoff.motor.jump()
  let frame = 0
  do {
    canSeeBody(takeoff.update(), takeoff, `climb frame ${frame}`)
    frame++
  } while (takeoff.motor.busy && frame < 300)
  assert.equal(takeoff.motor.state.floor, 1)
  assert.deepEqual([takeoff.position.x, takeoff.position.z], top)
})

test('the first-floor shoulder view clears the roof while standing, walking and crouching', () => {
  const { top, yaw } = site.climbs[0]
  for (const crouch of [false, true]) {
    const walk = siteView(...top, yaw, 1)
    for (let frame = 0; frame < 25; frame++) {
      canSeeBody(walk.update({ crouch }), walk, `landing frame ${frame}, crouch ${crouch}`)
    }
    walk.rotation.x = .55
    for (let frame = 0; frame < 55; frame++) {
      canSeeBody(walk.update({ forward: 1, crouch }), walk, `walking frame ${frame}, crouch ${crouch}`)
    }
    assert.ok(walk.position.z < top[1] - .7)
    assert.equal(walk.motor.state.floor, 1)
  }
})
