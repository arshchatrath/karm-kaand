import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera.js'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { Scene } from '@babylonjs/core/scene.js'
import { createRoadTraffic, installTraffic, ROAD_TRIP_METRES, roadTrafficPose } from '../src/traffic.js'

import { cityRide } from '../src/world-ride.js'

const read = path => readFileSync(new URL('../' + path, import.meta.url))
const road = JSON.parse(read('public/road.json'))
const auto = read('public/traffic/station-auto.babylon')
const far = { x: 100, z: 100 }

const drive = (traffic, seconds, position = far) => {
  for (let i = 0; i < seconds * 60; i++) traffic.advance(1 / 60, position)
}

test('the authored route stays on baked Station Road asphalt and clears parked objects', () => {
  const ground = road.parts.find(part => part.name === 'ground')
  const bin = Uint8Array.from(read('public/road.bin')).buffer
  const p = new Float32Array(bin, ground.positionsOffset, ground.vertices * 3)
  const indices = new Uint32Array(bin, ground.indicesOffset, ground.indices)
  const asphalt = []
  for (let i = 0; i < indices.length; i += 3) {
    const offsets = Array.from(indices.subarray(i, i + 3), index => index * 3)
    if (offsets.every(index => Math.abs(p[index + 1]) < .0001)) {
      asphalt.push(offsets.map(index => [p[index], p[index + 2]]))
    }
  }
  assert.ok(asphalt.length > 25)
  const onAsphalt = (x, z) => asphalt.some(points => {
    const turns = points.map(([a, b], i) => {
      const [c, d] = points[(i + 1) % 3]
      return (c - a) * (z - b) - (d - b) * (x - a)
    })
    return turns.every(turn => turn >= -1e-6) || turns.every(turn => turn <= 1e-6)
  })

  for (let distance = 0; distance <= ROAD_TRIP_METRES; distance += .05) {
    const { x, z, yaw } = roadTrafficPose(distance)
    for (const lateral of [-.68, 0, .68]) for (const longitudinal of [-1.3, 0, 1.3]) {
      const u = x + lateral * Math.cos(yaw) + longitudinal * Math.sin(yaw)
      const v = z - lateral * Math.sin(yaw) + longitudinal * Math.cos(yaw)
      assert.ok(onAsphalt(u, v), `Trip footprint leaves asphalt at ${u}, ${v}`)
    }
  }
  const main = roadTrafficPose(12), branch = roadTrafficPose(45)
  assert.ok(main.z > 0 && Math.sin(main.yaw) > .99)
  assert.ok(branch.x < 0 && Math.cos(branch.yaw) > .99)

  const obstacles = [...road.obstacles]
  const traffic = createRoadTraffic(obstacles)
  assert.equal(traffic.spawnClear(roadTrafficPose(0)), false)
  obstacles.push(traffic.footprint)
  drive(traffic, 30)
  assert.equal(traffic.distance, ROAD_TRIP_METRES)
  assert.equal(traffic.speed, 0)
  assert.ok(traffic.pose.x < -1.8 && traffic.pose.z < 27)
  assert.equal(traffic.advance(60, far), false)
  assert.equal(traffic.distance, ROAD_TRIP_METRES)
})

test('a crossing player makes the auto yield, then it accelerates again', () => {
  const traffic = createRoadTraffic([])
  drive(traffic, 3)
  const lastCruiseSpeed = traffic.speed
  const player = { x: traffic.pose.x + 4.6, z: 3.5 }
  traffic.advance(1 / 60, player)
  assert.ok(traffic.speed >= lastCruiseSpeed)
  player.z = 2.33
  drive(traffic, 3, player)
  assert.equal(traffic.speed, 0)
  assert.ok(player.x - traffic.pose.x > 2, 'the nose stops short of the player')
  const stopped = traffic.distance
  drive(traffic, 1, player)
  assert.equal(traffic.distance, stopped)
  player.z = 0
  drive(traffic, 2, player)
  assert.ok(traffic.distance > stopped + 1)
})

test('traffic respects live pedestrian boxes and clamps suspended-frame movement', () => {
  const obstacles = []
  const traffic = createRoadTraffic(obstacles)
  obstacles.push(traffic.footprint)
  drive(traffic, 3)
  const beforeSuspension = traffic.distance
  traffic.advance(15, far)
  assert.ok(traffic.distance - beforeSuspension < .53)

  const pedestrian = [traffic.pose.x + 3.8, traffic.pose.z, .4, .4]
  obstacles.push(pedestrian)
  drive(traffic, 2)
  assert.equal(traffic.speed, 0)
  assert.ok(pedestrian[0] - traffic.pose.x > 1.8)
  pedestrian[1] += 3
  drive(traffic, 2)
  assert.ok(traffic.speed > 1)
})

test('the CPU-converted auto has a textured, road-sized mesh facing its single front tyre', () => {
  assert.equal(read('public/traffic/station-auto.webp').toString('ascii', 8, 12), 'WEBP')
  const [mesh] = JSON.parse(auto).meshes
  const { positions, normals, indices, uvs } = mesh
  assert.equal(indices.length, 8128 * 3)
  assert.equal(positions.length, normals.length)
  assert.equal(positions.length / 3, uvs.length / 2)
  assert.ok(indices.every(index => index >= 0 && index < positions.length / 3))
  const vertices = [[], [], []]
  for (let i = 0; i < positions.length; i++) vertices[i % 3].push(positions[i])
  const [xs, ys, zs] = vertices
  assert.equal(Math.min(...ys), 0)
  assert.equal(Math.min(...zs), -1.3)
  assert.equal(Math.max(...zs), 1.3)
  assert.ok(Math.max(...ys) < 1.75)
  assert.ok(Math.max(...xs) < .68 && Math.min(...xs) > -.68)
  const frontAtGround = xs.filter((x, i) => ys[i] < .12 && zs[i] > .8)
  assert.ok(frontAtGround.length > 20 && frontAtGround.every(x => Math.abs(x) < .2))
})

test('CPU Babylon install follows the moving shadow and clears the collider on disposal', async t => {
  const engine = new NullEngine()
  const scene = new Scene(engine)
  scene.activeCamera = new FreeCamera('CPU traffic test', new Vector3(-38, 2, 0), scene)
  scene.activeCamera.setTarget(new Vector3(-33, 1, 2))
  t.after(() => { scene.dispose(); engine.dispose() })
  const fetch = t.mock.method(globalThis, 'fetch', async url => {
    if (url === './traffic/auto-detailed.babylon') return new Response(null, { status: 404 })
    assert.equal(url, './traffic/station-auto.babylon')
    return new Response(auto)
  })
  const place = { obstacles: [] }, player = { position: far }
  assert.equal(await installTraffic(scene, 'street', place, player), null)
  assert.equal(await installTraffic(scene, 'road', place, { position: roadTrafficPose(0) }), null)
  assert.equal(fetch.mock.callCount(), 0)

  const installed = await installTraffic(scene, 'road', place, player)
  assert.ok(installed)
  assert.equal(fetch.mock.callCount(), 2)
  assert.equal(installed.mesh.getTotalIndices(), 8128 * 3)
  assert.equal(place.obstacles.length, 1)
  t.mock.method(engine, 'getDeltaTime', () => 100)
  for (let i = 0; i < 20; i++) scene.render()
  assert.ok(installed.traffic.distance > 2)
  const shadow = scene.getMeshByName('contact shadow')
  assert.ok(shadow && !shadow.isPickable)
  assert.ok(Math.abs(shadow.position.x - installed.mesh.parent.position.x) < 1e-5)
  assert.equal(shadow.rotation.y, installed.mesh.parent.rotation.y)
  installed.dispose()
  assert.equal(place.obstacles.length, 0)
  assert.equal(scene.getMeshByName('contact shadow'), null)
  assert.equal(scene.getMeshByName('Station Road auto'), null)
  assert.equal(scene.lights.length, 0)
})

test('the detailed auto switches mesh at distance while keeping one road collider', async t => {
  const engine = new NullEngine()
  const scene = new Scene(engine)
  const at = roadTrafficPose(0)
  const camera = scene.activeCamera = new FreeCamera('auto LOD test', new Vector3(at.x, 2, at.z - 4), scene)
  camera.setTarget(new Vector3(at.x, .8, at.z))
  t.after(() => { scene.dispose(); engine.dispose() })
  const asset = read('public/traffic/auto-detailed.babylon')
  const [nearAsset, farAsset] = JSON.parse(asset).meshes
  assert.ok(nearAsset.indices.length / 3 <= 25000)
  assert.ok(farAsset.indices.length / 3 < 8128)
  for (const data of [nearAsset, farAsset]) {
    assert.equal(data.positions.length, data.normals.length)
    assert.equal(data.positions.length / 3, data.uvs.length / 2)
    assert.ok(data.indices.every(index => index >= 0 && index < data.positions.length / 3))
  }
  for (const map of ['colour', 'normal', 'surface']) {
    assert.equal(read(`public/traffic/auto-${map}.webp`).toString('ascii', 8, 12), 'WEBP')
  }
  const fetch = t.mock.method(globalThis, 'fetch', async url => {
    assert.equal(url, './traffic/auto-detailed.babylon')
    return new Response(asset)
  })
  const place = { obstacles: [] }
  const installed = await installTraffic(scene, 'road', place, { position: far })
  assert.ok(installed)
  assert.equal(fetch.mock.callCount(), 1)
  const { mesh, dispose, traffic } = installed
  const distant = scene.getMeshByName('Station Road auto far')
  assert.equal(mesh.parent, distant.parent)
  assert.equal(mesh.material.albedoTexture, distant.material.albedoTexture)
  assert.ok(mesh.material.bumpTexture)
  assert.ok(!distant.material.bumpTexture)
  assert.equal(place.obstacles[0], traffic.footprint)
  scene.render()
  assert.equal(mesh.getLOD(camera), mesh)
  camera.position.z -= 12
  scene.render()
  assert.equal(mesh.getLOD(camera), distant)
  t.mock.method(engine, 'getDeltaTime', () => 100)
  for (let frame = 0; frame < 15; frame++) scene.render()
  camera.position.set(traffic.pose.x, 2, traffic.pose.z - 4)
  scene.render()
  assert.ok(traffic.speed > .5)
  assert.equal(mesh.getLOD(camera), distant, 'traffic uses the cheaper mesh while driving')
  dispose()
  assert.equal(place.obstacles.length, 0)
  assert.equal(scene.getMeshByName('Station Road auto far'), null)
})

test('a city ride carries its passenger seat through translation and a turn', async t => {
  const engine = new NullEngine()
  const scene = new Scene(engine)
  scene.activeCamera = new FreeCamera('ride test', new Vector3(10, 2, 5), scene)
  t.after(() => { scene.dispose(); engine.dispose() })
  t.mock.method(globalThis, 'fetch', async () => new Response(auto))
  const trip = cityRide({ terrain: { heightAt: () => .2 }, loaded: new Map() }, scene.activeCamera,
    [[10, 10], [10, 11], [20, 11]], () => {})
  const car = await installTraffic(scene, 'road', { obstacles: [] }, scene.activeCamera, trip)
  const seat = () => car.passengerSeat?.getAbsolutePosition().asArray()
  assert.ok(seat(), 'the ride exposes a seat attached to the auto')
  t.mock.method(engine, 'getDeltaTime', () => 50)

  scene.render()
  const straight = seat()
  assert.ok(straight[2] < trip.pose.z - .45, 'seat trails the centre heading north')
  for (let frame = 0; frame < 35; frame++) scene.render()
  const turned = seat()
  assert.ok(turned[0] < trip.pose.x - .45, 'seat trails the centre heading east')
  assert.ok(Math.abs(turned[1] - straight[1]) < 1e-6, 'seat stays at the same height above the vehicle')
  assert.ok(Math.abs((turned[2] - trip.pose.z) + (straight[0] - 10)) < .015)
})

test('nobody is seated until the auto around them can be drawn', async t => {
  const engine = new NullEngine()
  const scene = new Scene(engine)
  scene.activeCamera = new FreeCamera('ride test', new Vector3(10, 2, 5), scene)
  t.after(() => { scene.dispose(); engine.dispose() })
  t.mock.method(globalThis, 'fetch', async () => new Response(auto))
  let drawn = false, seated = false
  t.mock.method(PBRMaterial.prototype, 'isReadyForSubMesh', () => drawn)
  const trip = cityRide({ terrain: { heightAt: () => .2 }, loaded: new Map() }, scene.activeCamera, [[10, 10], [10, 11]], () => {})
  const riding = installTraffic(scene, 'road', { obstacles: [] }, scene.activeCamera, trip).then(car => { seated = true; return car })
  await new Promise(done => setTimeout(done, 200))
  assert.equal(seated, false, 'the ride waits for its textures and shaders')
  assert.ok(!scene.getMeshByName('Station Road auto')?.isEnabled(), 'and no half-loaded auto shows')
  drawn = true
  const car = await riding
  assert.ok(car.mesh.isEnabled())
  assert.ok(car.passengerSeat)
})
