import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'
import { canWalk, decodeExterior } from '../src/place.js'
import { cameraClearance, shoulderView } from '../src/chase-camera.js'
import { createMotor } from '../src/locomotion.js'
import { installLaundry } from '../src/laundry.js'
import { ALLEY, LANDING, PIGEON, TANKS, bakedPatch, installRooftopLanding, movedPieces, movedTanks, slabPatch } from '../src/rooftop-landing.js'

const file = name => readFileSync(new URL('../public/' + name, import.meta.url))
function load() {
  const bin = file('rooftop.bin')
  return decodeExterior(JSON.parse(file('rooftop.json')), bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.length))
}
function build() {
  const scene = new Scene(new NullEngine()), place = load()
  for (const part of place.parts) {
    const mesh = new Mesh(part.name, scene)
    Object.assign(new VertexData(), { positions: part.positions, uvs: part.uvs, indices: part.indices }).applyToMesh(mesh, true)
  }
  return { scene, place }
}
function installed() {
  const made = build()
  assert.equal(installRooftopLanding(made.scene, made.place), true)
  return made
}

// Distance along a ray to the first triangle of the real bake (sky left out).
function hit(parts, from, dir, far = 60) {
  let near = Infinity
  for (const { name, positions: p, indices } of parts) {
    if (name === 'sky') continue
    for (let i = 0; i < indices.length; i += 3) {
      const a = indices[i]*3, b = indices[i+1]*3, c = indices[i+2]*3
      const e1 = [p[b]-p[a], p[b+1]-p[a+1], p[b+2]-p[a+2]], e2 = [p[c]-p[a], p[c+1]-p[a+1], p[c+2]-p[a+2]]
      const h = [dir[1]*e2[2]-dir[2]*e2[1], dir[2]*e2[0]-dir[0]*e2[2], dir[0]*e2[1]-dir[1]*e2[0]]
      const det = e1[0]*h[0] + e1[1]*h[1] + e1[2]*h[2]
      if (Math.abs(det) < 1e-10) continue
      const s = [from[0]-p[a], from[1]-p[a+1], from[2]-p[a+2]]
      const u = (s[0]*h[0] + s[1]*h[1] + s[2]*h[2]) / det
      if (u < 0 || u > 1) continue
      const q = [s[1]*e1[2]-s[2]*e1[1], s[2]*e1[0]-s[0]*e1[2], s[0]*e1[1]-s[1]*e1[0]]
      const v = (dir[0]*q[0] + dir[1]*q[1] + dir[2]*q[2]) / det
      if (v < 0 || u + v > 1) continue
      const t = (e2[0]*q[0] + e2[1]*q[1] + e2[2]*q[2]) / det
      if (t > 1e-4 && t < near && t <= far) near = t
    }
  }
  return near
}
const around = [[0, 0], ...Array.from({ length: 8 }, (_, i) => [Math.cos(i*Math.PI/4) * .2, Math.sin(i*Math.PI/4) * .2])]

test('only the two tanks move, and a changed bake is refused', () => {
  const fixture = load().parts.find(part => part.name === 'fixtures')
  const moved = movedTanks(fixture)
  const tank = new Set()
  for (const { first, end } of TANKS) for (let i = first*3; i < end*3; i++) tank.add(fixture.indices[i])
  for (let v = 0; v < moved.length/3; v++) {
    if (!tank.has(v)) assert.deepEqual(moved.subarray(v*3, v*3+3), fixture.positions.subarray(v*3, v*3+3))
  }
  const west = [...fixture.indices.subarray(TANKS[0].first*3, TANKS[0].end*3)].map(v => moved[v*3])
  const east = [...fixture.indices.subarray(TANKS[1].first*3, TANKS[1].end*3)].map(v => moved[v*3])
  assert.ok(Math.min(...west) > LANDING.walk[1] - .2, 'standing end is clear of the west tank and its tap')
  assert.ok(Math.max(...east) <= 1.1001, 'east tank stays on the slab')
  assert.equal(movedTanks({ positions: moved, indices: fixture.indices }), null, 'never moves twice')
  assert.equal(movedTanks({ positions: fixture.positions, indices: fixture.indices.subarray(0, 300) }), null)
})

test('the patch lies on the slab and samples only the fixtures atlas', () => {
  const patch = slabPatch(load().parts.find(part => part.name === 'fixtures'))
  assert.equal(patch.indices.length, 3 * 5 * 6)
  assert.ok(patch.uvs.every(n => n >= 0 && n <= 1))
  assert.ok(patch.positions.every((n, i) => i % 3 !== 1 || Math.abs(n - 1.062) < 1e-9))
})

test('install leaves the floor, the meeting corner and the laundry alone', () => {
  const { scene, place } = installed()
  const before = load()
  assert.deepEqual(place.obstacles, before.obstacles)
  assert.deepEqual(place.walk, before.walk)
  assert.equal(place.climbs, undefined)
  assert.equal(installRooftopLanding(scene, place), false)
  const laundry = installLaundry(scene, place)
  assert.notDeepEqual(laundry.obstacles, place.obstacles, 'laundry still finds its cloth')
  const fixtures = scene.getMeshByName('fixtures').getVerticesData('position')
  const slid = movedTanks(before.parts.find(part => part.name === 'fixtures'))
  for (let i = TANKS[0].first*3; i < TANKS[1].end*3; i++) {
    const v = before.parts.find(part => part.name === 'fixtures').indices[i]
    assert.equal(fixtures[v*3], slid[v*3])
  }
})

const roofsOf = place => place.parts.find(part => part.name === 'roofs')

test('looking down from the seat over the north parapet meets a roof, not the sky', () => {
  const scene = installed().scene
  const alley = scene.getMeshByName('rooftop-alley-roof')
  assert.equal(alley.material, scene.getMeshByName('roofs').material)
  const data = bakedPatch(roofsOf(load()), ALLEY)
  assert.ok(data.uvs.every(n => n >= 0 && n <= 1))
  const parts = [...installed().place.parts, { name: 'alley', positions: data.positions, indices: data.indices }]
  const yaw = LANDING.facing, pitch = .9, tan = Math.tan(.97 / 2)
  const forward = [Math.sin(yaw)*Math.cos(pitch), -Math.sin(pitch), Math.cos(yaw)*Math.cos(pitch)]
  const right = [Math.cos(yaw), 0, -Math.sin(yaw)]
  const up = [Math.sin(yaw)*Math.sin(pitch), Math.cos(pitch), Math.cos(yaw)*Math.sin(pitch)]
  for (const [x, z] of Object.values(LANDING.stand)) {
    for (let px = 0; px <= 16; px++) for (let py = 0; py <= 9; py++) {
      const sx = (px/8 - 1)*tan*16/9, sy = (1 - py/4.5)*tan
      const ray = [0, 1, 2].map(k => forward[k] + right[k]*sx + up[k]*sy)
      const dir = ray.map(n => n / Math.hypot(...ray))
      assert.notEqual(hit(parts, [x, LANDING.y+1.55, z], dir, 200), Infinity, `sky at pixel ${px},${py} from ${[x, z]}`)
    }
  }
})

test('the pigeon rests on the slid tank, and a changed roofs bake is left alone', () => {
  const { place } = installed()
  const roofs = roofsOf(load()), seated = roofsOf(place)
  const feet = Math.min(...[...roofs.indices.subarray(PIGEON[0].first*3, PIGEON[0].end*3)].map(v => seated.positions[v*3+1]))
  const lid = feet + .3 - hit(place.parts.filter(part => part.name === 'fixtures'), [-1, feet+.3, 5.75], [0, -1, 0])
  assert.ok(Math.abs(feet - lid) < .012, `pigeon at ${feet}, lid at ${lid}`)
  assert.equal(movedPieces(seated, PIGEON), null, 'never moves twice')
  assert.equal(bakedPatch({ ...roofs, indices: roofs.indices.subarray(0, 300) }, ALLEY), null)
})

test('two people have footing, clearance and headroom', () => {
  const { place } = installed()
  const { kabir, ira } = LANDING.stand
  for (const spot of [kabir, ira]) {
    assert.ok(canWalk(...spot, LANDING.walk, LANDING.obstacles))
    for (const [dx, dz] of around) {
      const from = [spot[0]+dx, LANDING.y+.3, spot[1]+dz]
      assert.ok(Math.abs(hit(place.parts, from, [0, -1, 0]) - .3) < .01, `solid footing at ${from}`)
      assert.equal(hit(place.parts, from, [0, 1, 0], 1.6), Infinity, `headroom at ${from}`)
    }
  }
  assert.ok(Math.hypot(kabir[0]-ira[0], kabir[1]-ira[1]) >= .6)
  assert.ok(canWalk(...kabir, LANDING.walk, [...LANDING.obstacles, [...ira, .4, .4]]))
})

test('both see the sunset over everything on the roof and beyond', () => {
  const { place } = installed()
  const flat = Math.hypot(.92, .27)
  for (const [x, z] of Object.values(LANDING.stand)) {
    for (const turn of [-.26, 0, .26]) for (const rise of [.08, Math.atan2(.17, flat)]) {
      const yaw = LANDING.facing + turn
      const dir = [Math.sin(yaw)*Math.cos(rise), Math.sin(rise), Math.cos(yaw)*Math.cos(rise)]
      assert.equal(hit(place.parts, [x, LANDING.y+1.55, z], dir), Infinity, `view from ${[x, z]} turned ${turn}`)
    }
  }
})

test('the approach is open floor and the climb line misses the bulb wire', () => {
  const { place } = installed()
  const { foot, top, walk } = LANDING
  assert.ok(canWalk(...foot, place.walk, place.obstacles))
  // From the door, straight down the open middle of the roof to the foot.
  const route = [[4.15, 3.75], [2.25, 3.75], [-.5, 3.9], foot]
  for (let i = 1; i < route.length; i++) for (let t = 0; t <= 1; t += .02) {
    const x = route[i-1][0] + (route[i][0]-route[i-1][0])*t, z = route[i-1][1] + (route[i][1]-route[i-1][1])*t
    assert.ok(canWalk(x, z, place.walk, place.obstacles), `path blocked at ${x.toFixed(2)}, ${z.toFixed(2)}`)
  }
  // Head and hands on the way up: rays along the climb at rising heights.
  for (let t = 0; t <= 1; t += .1) {
    const z = foot[1] + (top[1]-foot[1])*t, floor = z < walk[2] ? 0 : LANDING.y
    for (const dx of [-.2, 0, .2]) {
      assert.equal(hit(place.parts, [foot[0]+dx, Math.max(floor, LANDING.y*t)+1.2, z], [0, 1, 0], .7), Infinity, `wire at z ${z}`)
    }
  }
})

const run = (motor, pos, seconds, step) => { for (let i = 0; i < seconds*60; i++) motor.update(pos, 1/60, step) }

test('the game motor stands on the slab, stays off the tank and walks off the front', () => {
  const { place } = installed()
  const motor = createMotor('rooftop', place)
  const pos = { x: LANDING.top[0], z: LANDING.top[1] }
  motor.reset(pos, 1)
  assert.equal(motor.state.height, LANDING.y)
  const walk = (x, z, seconds) => run(motor, pos, seconds, { right: x, forward: z, yaw: 0 })
  walk(1, 0, 2)
  assert.ok(pos.x < -1.5 && motor.state.floor === 1, `tank stops the player at ${pos.x}`)
  walk(-1, 0, 2); walk(0, 1, 2)
  assert.ok(pos.x >= LANDING.walk[0] && pos.z <= LANDING.walk[3] && motor.state.floor === 1, 'west and back edges hold')
  pos.x = LANDING.top[0]; pos.z = LANDING.top[1]; motor.reset(pos, 1)
  walk(0, -1, .7); run(motor, pos, 2, { yaw: 0 })
  assert.equal(motor.state.floor, 0)
  assert.ok(Math.abs(motor.state.height) < 1e-6 && canWalk(pos.x, pos.z, place.walk, place.obstacles), `landed at ${pos.x}, ${pos.z}`)
})

test('with the climb enabled the motor gets up from the approach, and freehang would sink the feet', () => {
  const clip = JSON.parse(file('people/kabir.babylon')).skeletons[0].metadata.traversal.freehang
  const lowest = traversal => {
    const { place } = installed()
    place.climbs = [LANDING.climb]
    const motor = createMotor('rooftop', place)
    motor.setTraversal(traversal)
    const pos = { x: LANDING.foot[0], z: LANDING.foot[1] }
    motor.reset(pos)
    motor.update(pos, 1/60, { yaw: 0 })
    motor.jump()
    let low = 0
    for (let i = 0; i < 360; i++) { motor.update(pos, 1/60, { yaw: 0 }); low = Math.min(low, motor.state.height) }
    assert.equal(motor.state.floor, 1)
    assert.ok(Math.hypot(pos.x-LANDING.top[0], pos.z-LANDING.top[1]) < .05, `ended at ${pos.x}, ${pos.z}`)
    return low
  }
  assert.ok(lowest({}) >= 0, 'route and collision are good')
  assert.ok(lowest({ freehang: clip }) < -.5, 'the shipped clip needs a taller ledge')
})

test('the game installs it on the rooftop only, ahead of the laundry and the motor', () => {
  const main = readFileSync(new URL('../src/main.js', import.meta.url), 'utf8')
  const at = text => main.indexOf(text)
  const call = at("if (name === 'rooftop') installRooftopLanding(scene, place)")
  assert.ok(call > 0 && call < at('installLaundry(scene, place)') && call < at('createMotor(name,place)'))
})

test('Kabir stays in view on the slab whichever way the player turns', () => {
  const { scene, place } = build()
  cameraClearance(place) // street.js asks for the shadow rays before the tanks move
  assert.equal(installRooftopLanding(scene, place), true)
  place.obstacles = installLaundry(scene, place).obstacles
  const [x, z] = LANDING.top
  for (let turn = 0; turn < 24; turn++) {
    const view = { position: { set() {} }, rotation: { set() {} } }
    const visible = shoulderView(view, place)({ position: { x, y: 1.6, z }, rotation: { x: 0, y: turn * Math.PI / 12 } },
      { height: LANDING.y, rise: 0, crouch: 0, kind: null }, 1 / 60, true)
    assert.ok(visible, `the camera hides him at ${turn * 15} degrees`)
  }
})

test('the camera meets the tank where it stands now, also for callers from before the move', () => {
  const { scene, place } = build()
  const early = cameraClearance(place)
  const [x, z] = LANDING.stand.kabir
  assert.ok(early(x, 1.9, z - 1, 0, 0, 1) < 1, 'the baked tank is in the way')
  installRooftopLanding(scene, place)
  assert.equal(cameraClearance(place), early, 'one function per place')
  assert.equal(early(x, 1.9, z - 1, 0, 0, 1), 1, 'nothing is left where it stood')
  assert.ok(early(x, 1.9, z, 1.5, 0, 0) < 1, 'it blocks from its new spot')
})
