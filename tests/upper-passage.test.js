import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import '@babylonjs/core/Engines/Extensions/engine.dynamicTexture.js'
import { joins, mover } from '../src/joins.js'
import { buildKabadiRoad, stationOrigin } from '../src/kabadi-road.js'
import { decodeExterior } from '../src/place.js'
import { crossings } from '../src/upper-crossing.js'
import { extendUpperLane, extendUpperStreet } from '../src/upper-lane.js'
import { installUpperPassage, passages, size } from '../src/upper-passage.js'
import { restoreVijayStairs } from '../src/vijay-stairs.js'

// Node has no canvas. This one only remembers what was written on it.
const written = []
globalThis.OffscreenCanvas = class {
  constructor(width, height) { Object.assign(this, { width, height }) }
  getContext() {
    return new Proxy({ canvas: this, fillText: text => written.push(text) }, { get: (o, k) => k in o ? o[k] : () => {} })
  }
}

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const load = name => decodeExterior(JSON.parse(read(name + '.json')), new Uint8Array(read(name + '.bin')).buffer)

// The closed ends as the game builds them.
const move = mover({ host: 'street', ...joins.street })
const lane = load('basti')
restoreVijayStairs(lane)
for (const part of lane.parts) part.positions = move.positions(part.positions)
const street = load('exterior')
extendUpperLane(lane)
extendUpperStreet(street)
const [ox, , oz] = stationOrigin
const station = mover({ turn: 0, at: [-ox, 0, -oz] })
const walls = {
  street: [...lane.parts, ...street.parts],
  road: buildKabadiRoad(load('road').parts).map(part => ({ ...part, positions: station.positions(part.positions) }))
}

function open(name, exposure = 2.3) {
  const scene = new Scene(new NullEngine())
  scene.imageProcessingConfiguration.exposure = exposure
  written.length = 0
  return { scene, passage: installUpperPassage(scene, name) }
}

const bounds = mesh => mesh.getBoundingInfo().boundingBox
// +1 when the player stands on the +z side of the wall.
const towards = name => name === 'street' ? -1 : 1

test('only the two hosts get a passage', () => {
  const { scene, passage } = open('basti')
  assert.equal(passage, null)
  assert.equal(installUpperPassage(scene, 'toString'), null)
  assert.equal(scene.meshes.length + scene.materials.length, 0)
})

test('each side is signed for the other, in Hindi and English', () => {
  open('street')
  assert.deepEqual(written, ['कबाड़ी रोड', 'KABADI ROAD  ↑'])
  open('road')
  assert.deepEqual(written, ['अपर लेन', 'UPPER LANE  ↑'])
})

test('the road passage is the lane passage turned round and moved into the station frame', () => {
  const a = open('street').passage, b = open('road').passage
  a.meshes.forEach((mesh, i) => {
    const s = bounds(mesh), r = bounds(b.meshes[i])
    const mirrored = [-145.9 - (s.maximumWorld.x + 43.9), s.minimumWorld.y, 49.1 - (s.maximumWorld.z - 28.1)]
    mirrored.forEach((v, k) => assert.ok(Math.abs(v - r.minimumWorld.asArray()[k]) < 1e-4, mesh.name))
  })
})

test('signs and doorway read the right way round to someone facing the wall', () => {
  for (const name of ['street', 'road']) {
    const { passage } = open(name)
    for (const mesh of passage.meshes.filter(m => !m.name.endsWith('gate'))) {
      const world = mesh.getWorldMatrix(), p = mesh.getVerticesData('position'), uv = mesh.getVerticesData('uv')
      const at = i => Vector3.TransformCoordinates(Vector3.FromArray(p, i * 3), world)
      const u = [0, 1, 2, 3].map(i => uv[i * 2])
      const left = at(u.indexOf(Math.min(...u))), right = at(u.indexOf(Math.max(...u)))
      // The player's right is +x on the lane, facing +z, and -x on the road, facing -z.
      assert.equal(Math.sign(right.x - left.x), -towards(name), mesh.name)
      const normal = Vector3.TransformNormal(Vector3.FromArray(mesh.getVerticesData('normal')), world)
      assert.equal(Math.sign(normal.z), towards(name), mesh.name)
    }
  }
})

test('it stands on the paving, in front of the real wall, with nothing between it and the player', () => {
  for (const name of ['street', 'road']) {
    const { passage } = open(name), [cx, floor, cz] = passages[name].at, out = towards(name)
    const depth = z => (z - cz) * out // metres towards the player from the seam
    const all = passage.meshes.map(bounds)
    assert.ok(Math.abs(Math.min(...all.map(b => b.minimumWorld.y)) - floor) < 1e-3, 'on the floor')
    assert.ok(Math.max(...all.map(b => b.maximumWorld.y)) <= floor + size.top + 1e-3)
    const proud = Math.max(...all.flatMap(b => [depth(b.minimumWorld.z), depth(b.maximumWorld.z)]))
    assert.ok(proud < .3, 'shallow')
    assert.ok(Math.abs(crossings[name].stand - (name === 'street' ? cz : cz + oz)) > proud + .3, 'clear of where Kabir arrives')

    // Rays at the wall over the whole footprint: its frontmost surface within 2 m of the seam.
    const triangles = walls[name].flatMap(({ positions: p, indices }) => {
      const found = []
      for (let i = 0; i < indices.length; i += 3) {
        const t = [0, 1, 2].map(k => [...p.subarray(indices[i + k] * 3, indices[i + k] * 3 + 3)])
        if (t.every(v => v[0] < cx - 1.1) || t.every(v => v[0] > cx + 1.1) || t.every(v => depth(v[2]) > 2 || depth(v[2]) < -.5)) continue
        found.push(t)
      }
      return found
    })
    for (let x = cx - 1; x <= cx + 1; x += .1) for (let y = floor + .07; y < floor + size.top; y += .1) {
      let front = -Infinity
      for (const [a, b, c] of triangles) {
        const side = (s, t) => (t[0] - s[0]) * (y - s[1]) - (t[1] - s[1]) * (x - s[0])
        const u = side(a, b), v = side(b, c), w = side(c, a), n = u + v + w
        if (n && ((u >= 0 && v >= 0 && w >= 0) || (u <= 0 && v <= 0 && w <= 0))) front = Math.max(front, depth((v * a[2] + w * b[2] + u * c[2]) / n))
      }
      const where = `${name} x ${x.toFixed(2)} y ${y.toFixed(2)}: ${front.toFixed(3)}`
      assert.ok(front > -.3, 'wall behind, ' + where)
      assert.ok(front < size.face - .015, 'no z-fighting, ' + where)
    }
  }
})

test('it takes no picks, changes no cameras and leaves nothing behind', () => {
  const { scene, passage } = open('street')
  assert.equal(passage.meshes.length, 3)
  assert.ok(passage.meshes.every(m => !m.isPickable && !m.checkCollisions && m.material.disableLighting))
  assert.equal(scene.cameras.length + scene.lights.length, 0)
  assert.ok(Math.abs(passage.meshes[0].material.emissiveColor.r - 2.3 ** (-1 / 2.2)) < 1e-6)
  passage.dispose()
  assert.equal(scene.meshes.length + scene.transformNodes.length + scene.materials.length + scene.textures.length, 0)
})

test('nothing of either scene runs through or across a sign', () => {
  for (const name of ['street', 'road']) {
    const { at, yaw } = passages[name], f = Math.cos(yaw), [w, h] = size.sign
    const inBox = (p, part) => part.cuts?.some(cut => p.every((n, k) => n > cut[k] && n < cut[k + 3]))
    // straight out from the sign's face, 1.5 m into the lane, on a 5 cm grid (1 cm up and down, for thin ledges)
    for (const part of walls[name]) {
      const P = part.positions, I = part.indices
      for (let i = 0; i < I.length; i += 3) {
        const [a, b, c] = [0, 1, 2].map(k => [0, 1, 2].map(j => P[I[i + k] * 3 + j] - at[j]))
        const tri = [a, b, c].map(([x, y, z]) => [x * f, y, z * f]) // sign frame: -z faces the player
        const lo = j => Math.min(...tri.map(v => v[j])), hi = j => Math.max(...tri.map(v => v[j]))
        if (hi(0) < -w / 2 || lo(0) > w / 2 || hi(1) < size.top - h || lo(1) > size.top || hi(2) < -1.5 || lo(2) > -size.face) continue
        const [A, B, C] = tri
        for (let s = 0; s <= 1; s += .02) for (let t = 0; t <= 1 - s; t += .02) {
          const [x, y, z] = [0, 1, 2].map(j => A[j] + (B[j] - A[j]) * s + (C[j] - A[j]) * t)
          if (Math.abs(x) > w / 2 - .02 || y < size.top - h + .02 || y > size.top - .02 || z < -1.5 || z > -size.face - .001) continue
          const world = [at[0] + x * f, at[1] + y, at[2] + z * f]
          assert.ok(inBox(world, part), `${name}: ${part.name} crosses the sign at ${world.map(n => n.toFixed(2))}`)
        }
      }
    }
  }
})
