import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { VertexBuffer } from '@babylonjs/core/Buffers/buffer.js'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'
import { Scene } from '@babylonjs/core/scene.js'
import { installLaundry } from '../src/laundry.js'
import { cameraClearance } from '../src/chase-camera.js'
import { canWalk, decodeExterior, swayWeights } from '../src/place.js'
import rooftop from '../tools/places/rooftop-effects.json' with { type: 'json' }

const metadata = JSON.parse(readFileSync(new URL('../public/rooftop.json', import.meta.url), 'utf8'))
const binary = readFileSync(new URL('../public/rooftop.bin', import.meta.url))
const place = decodeExterior(metadata, binary.buffer.slice(binary.byteOffset, binary.byteOffset + binary.byteLength))
const fixture = place.parts.find(part => part.name === 'fixtures')
const wind = swayWeights(fixture.positions, rooftop.effects.sway)

function sceneWithRoof(t) {
  const engine = new NullEngine()
  t.after(() => engine.dispose())
  const scene = new Scene(engine)
  const mesh = new Mesh(fixture.name, scene)
  const data = new VertexData()
  Object.assign(data, { positions: fixture.positions, indices: fixture.indices, uvs: fixture.uvs })
  data.applyToMesh(mesh)
  mesh.setVerticesBuffer(new VertexBuffer(engine, wind, 'sway', false, false, 1))
  return { scene, mesh }
}

function pointsBetween(first, end) {
  return new Set(fixture.indices.slice(first * 3, end * 3))
}

test('the camera can follow through the opened sheet before it falls back', t => {
  const { scene } = sceneWithRoof(t)
  const { update } = installLaundry(scene, place)
  const clear = cameraClearance(place)
  const through = () => clear(.5,1.34,-.8,1.7,0,0)
  assert.ok(through() < .6)
  for (let frame=0;frame<=50;frame++) update(2.25-frame*.035,-.8,-Math.PI/2,1/60,-Math.PI/2)
  assert.equal(through(),1)
  for (let frame=0;frame<100;frame++) update(.1,-.8,-Math.PI/2,1/60,0)
  assert.ok(through() < .6)
})

test('opens both collision strips and retains every unrelated blocker and post foot', t => {
  const { scene } = sceneWithRoof(t)
  const { obstacles } = installLaundry(scene, place)
  assert.equal(obstacles.length, place.obstacles.length + 2)
  const removed = place.obstacles.filter(blocker => !obstacles.includes(blocker))
  assert.deepEqual(removed, [[1.3, -.95, .32, 4.94], [3.2, .625, .32, 3.49]])
  for (const [x, z] of [[1.3, -3.3], [1.3, 1.4], [3.2, -1], [3.2, 2.25], [2.2, -1.4], [7.1, 4.45]]) {
    assert.equal(canWalk(x, z, place.walk, obstacles), false, `fixture at ${x}, ${z}`)
  }
  for (let x = 4.15; x >= .35; x -= .025) {
    assert.equal(canWalk(x, .35, place.walk, obstacles), true, `aisle at x=${x}`)
  }
  for (let z = 3.75; z >= .35; z -= .025) {
    assert.equal(canWalk(4.15, z, place.walk, obstacles), true, `approach at z=${z}`)
  }
})

test('moves the baked cloth and clips while preserving ropes, posts, UVs and sway', t => {
  const { scene, mesh } = sceneWithRoof(t)
  const { update } = installLaundry(scene, place)
  const woven = pointsBetween(7541, 9613)
  const otherLine = pointsBetween(9613, 11862)
  const clips = pointsBetween(11862, 11982)
  assert.deepEqual(mesh.getVerticesData('position'), fixture.positions)

  const hands = []
  for (let frame = 0; frame < 38; frame++) {
    hands.push(update(.1 + frame * 2.6 / 60, -.8, Math.PI / 2, 1 / 60))
  }
  const shifted = mesh.getVerticesData('position')
  assert.ok([...woven].some(index => Math.abs(shifted[index * 3 + 2] - fixture.positions[index * 3 + 2]) > .5))
  assert.ok([...clips].some(index => Math.abs(shifted[index * 3 + 2] - fixture.positions[index * 3 + 2]) > .2))
  assert.ok(hands.some(({ side, amount }) => side === -1 && amount > .5))
  assert.ok(hands.every(({ side, amount }) => Math.abs(side) === 1 && amount >= 0 && amount <= 1))
  for (let i = 0; i < shifted.length; i++) {
    const index = Math.floor(i / 3)
    if (i % 3 !== 0 && (woven.has(index) || clips.has(index))) continue
    assert.equal(shifted[i], fixture.positions[i], `static coordinate ${i}`)
  }
  for (const index of otherLine) assert.equal(shifted[index * 3 + 2], fixture.positions[index * 3 + 2])
  assert.deepEqual(mesh.getVerticesData('uv'), fixture.uvs)
  assert.deepEqual(mesh.getVerticesData('sway'), wind)
  assert.deepEqual(mesh.getIndices(), fixture.indices)

  const contactOffset = Math.max(...[...woven].map(i => Math.abs(shifted[i * 3 + 2] - fixture.positions[i * 3 + 2])))
  const hand = update(4.8, -.8, Math.PI / 2, 1 / 60)
  const easing = mesh.getVerticesData('position')
  const releaseOffset = Math.max(...[...woven].map(i => Math.abs(easing[i * 3 + 2] - fixture.positions[i * 3 + 2])))
  assert.ok(hand.amount > 0)
  assert.ok(releaseOffset > .1 && releaseOffset < contactOffset)
  for (let frame = 0; frame < 100; frame++) update(4.8, -.8, Math.PI / 2, 1 / 60)
  assert.deepEqual(mesh.getVerticesData('position'), fixture.positions)
  assert.equal(update(4.8, -.8, Math.PI / 2, 1 / 60).amount, 0)
})

test('leaves room around Kabir on both lines and both headings at walking speed', t => {
  const { scene, mesh } = sceneWithRoof(t)
  const { update, obstacles } = installLaundry(scene, place)
  const west = pointsBetween(7541, 9613)
  const east = new Set([...pointsBetween(9613, 10621), ...pointsBetween(10685, 11862)])
  for (const crossing of [
    { line: 1.3, points: west, z: .35 },
    { line: 1.3, points: west, z: -.8 },
    { line: 1.3, points: west, z: -2.15 },
    { line: 3.2, points: east, z: .35 },
    { line: 3.2, points: east, z: 1.3 },
    { line: 3.2, points: east, z: -.55 }
  ]) {
    const { line, points, z } = crossing
    for (const direction of [-1, 1]) {
      update(-5, -5, 0, 2)
      let strongest = { amount: 0 }
      for (let step = -30; step <= 30; step++) {
        const x = line + direction * step * 2.6 / 60
        const yaw = direction * Math.PI / 2
        assert.ok(canWalk(x, z, place.walk, obstacles), `crossing at ${x}, ${z}`)
        const hand = update(x, z, yaw, 1 / 60)
        if (hand.amount > strongest.amount) strongest = hand
        const moved = mesh.getVerticesData('position')
        for (const index of points) {
          const i = index * 3
          // Test a conservative horizontal envelope for every live wind phase.
          const dx = Math.max(0, Math.abs(moved[i] - x) - .45 * 1.35 * wind[index])
          const dz = Math.max(0, Math.abs(moved[i + 2] - z) - .9 * 1.35 * wind[index])
          assert.ok(Math.hypot(dx, dz) >= .28, `cloth clearance at ${x}, ${z} for vertex ${index}`)
        }
      }
      assert.ok(strongest.amount > .18, `pose at line ${line}, z ${z}`)
    }
  }
})

test('fails closed on a mismatched bake and preserves an already passable obstacle array', t => {
  const { scene, mesh } = sceneWithRoof(t)
  const passable = { ...place, obstacles: place.obstacles.filter(row => row[2] !== .32) }
  assert.equal(installLaundry(scene, passable).obstacles, passable.obstacles)
  const positions = fixture.positions.slice()
  positions[fixture.indices[7541 * 3] * 3] = 9
  mesh.setVerticesData('position', positions)
  const rejected = installLaundry(scene, place)
  assert.equal(rejected.obstacles, place.obstacles)
  assert.deepEqual(rejected.update(1.3, .35, 1.6, .02), { side: 1, amount: 0 })
  assert.equal(installLaundry(scene, { obstacles: passable.obstacles }).obstacles, passable.obstacles)
})
