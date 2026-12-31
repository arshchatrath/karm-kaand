import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { canWalk, decodeExterior } from '../src/place.js'
import { createTerrain } from '../src/terrain.js'
import { cameraClearance } from '../src/chase-camera.js'
import { restoreVijayStairs } from '../src/vijay-stairs.js'

function baked(prefix) {
  const asset = extension => new URL(`../public/${prefix}.${extension}`, import.meta.url)
  return { place: JSON.parse(readFileSync(asset('json'))), bytes: readFileSync(asset('bin')) }
}

test('Vijay Nagar stair walls and the riser above the landing close the gaps to the sky', () => {
  const { place, bytes } = baked('basti')
  const lane = decodeExterior(place, bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
  restoreVijayStairs(lane)
  const ray = cameraClearance(lane)
  for (const x of [1.4, 1.9, 2.3, 2.7]) {
    assert.ok(ray(x, 1.56, 11.75, 0, 0, .45) < 1, 'second flight riser')
  }
  assert.ok(ray(2.1, 1.1, 10.95, -3, 0, 0) < 1, 'gap beside the brick wall')
  assert.ok(ray(2.1, 2.8, 13.25, 3, 0, 0) < 1, 'opening above the side plinth')
})

test('Station Road steps clear the drain in both directions on the main road and side lanes', () => {
  const road = baked('road')
  const ground = createTerrain('road', road.place)
  const paving = triangles(road, ['sidewalk'], [-30,30,-16,16])
  for (const [x,z,dx,dz] of [[-27,4.8,0,1],[27,-4.8,0,-1],[3.4,12,1,0],[-3.4,-12,-1,0]]) {
    const up = ground.actionAt(x,z,dx,dz)
    assert.equal(up?.kind, 'climb', [x,z].join(','))
    assert.ok(Math.abs(surfaceAt(paving,up.x,up.z,.2) - ground.heightAt(up.x,up.z)) < .01)
    const down = ground.actionAt(up.x,up.z,-dx,-dz)
    assert.equal(down?.kind,'hop')
    assert.equal(ground.heightAt(down.x,down.z),0)
  }
})

function triangles({ place, bytes }, names, [minX, maxX, minZ, maxZ]) {
  return place.parts.filter(part => names.includes(part.name)).flatMap(part => {
    const result = []
    for (let i = 0; i < part.indices; i += 3) {
      const vertices = [0, 1, 2].map(offset => {
        const index = bytes.readUInt32LE(part.indicesOffset + (i + offset) * 4)
        const at = part.positionsOffset + index * 12
        return [bytes.readFloatLE(at), bytes.readFloatLE(at + 4), bytes.readFloatLE(at + 8)]
      })
      if (vertices.every(([x]) => x < minX) || vertices.every(([x]) => x > maxX) ||
          vertices.every(([, , z]) => z < minZ) || vertices.every(([, , z]) => z > maxZ)) continue
      result.push(vertices)
    }
    return result
  })
}

function surfaceAt(mesh, x, z, ceiling = Infinity) {
  let highest = 0
  for (const [a, b, c] of mesh) {
    const bx = b[0] - a[0], bz = b[2] - a[2]
    const cx = c[0] - a[0], cz = c[2] - a[2]
    const det = bx * cz - bz * cx
    if (Math.abs(det) < 1e-8) continue
    const u = ((x - a[0]) * cz - (z - a[2]) * cx) / det
    const v = (bx * (z - a[2]) - bz * (x - a[0])) / det
    if (u < -1e-6 || v < -1e-6 || u + v > 1.000001) continue
    const y = a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
    if (y < ceiling) highest = Math.max(highest, y)
  }
  return highest
}

test('terrain heights agree with the baked site planks, den floor and street curb', () => {
  for (const [name, prefix, parts, points, tolerance] of [
    ['site', 'site', ['ground', 'stock'], [[-.8, 6.4], [1.5, 3.3], [0, 2]], .001],
    ['junkyard', 'junkyard', ['ground'], [[0, 0], [1, 5], [9, 5]], .001],
    ['street', 'exterior', ['ground'], [[0, -12.6], [0, -12.12], [0, -11.8]], .02]
  ]) {
    const data = baked(prefix)
    const terrain = createTerrain(name, data.place)
    const ground = triangles(data, parts, data.place.walk)
    assert.equal(terrain.obstacles, data.place.obstacles)
    for (const [x, z] of points) {
      assert.ok(Math.abs(terrain.heightAt(x, z) - surfaceAt(ground, x, z)) < tolerance, `${name} ${x},${z}`)
    }
  }
  const flat = createTerrain('classroom', { walk: [-5, 5, -5, 5] })
  assert.equal(flat.heightAt(0, 0), 0)
  assert.equal(flat.actionAt(0, 0, 0, 1), null)
})

for (const [name, parts, from, to] of [
  ['site', ['stock', 'fittings', 'infill'], [-9.24, 1.46], [-7.06, 1.46]],
  ['site', ['stock', 'fittings', 'infill'], [6.77, 3.03], [7.29, 4.91]],
  ['junkyard', ['fixtures', 'den'], [-.85, 6.08], [-.85, 7.42]]
]) {
  test(`${name} hop from ${from.join(', ')} clears the baked prop in both directions`, () => {
    const data = baked(name)
    const terrain = createTerrain(name, data.place)
    const [ax, az] = from, [bx, bz] = to
    const mesh = triangles(data, parts, [
      Math.min(ax, bx) - .27, Math.max(ax, bx) + .27,
      Math.min(az, bz) - .27, Math.max(az, bz) + .27
    ])
    let highest = 0
    for (const [[sx, sz], [ex, ez]] of [[from, to], [to, from]]) {
      const length = Math.hypot(ex - sx, ez - sz)
      const dx = (ex - sx) / length, dz = (ez - sz) / length
      assert.equal(terrain.actionAt(sx, sz, -dx, -dz), null)
      assert.equal(terrain.actionAt(sx - dx * .3, sz - dz * .3, dx, dz), null)
      for (const [ox, oz] of [[0, 0], [.039, 0], [-.039, 0], [0, .039], [0, -.039]]) {
        const x = sx + ox, z = sz + oz
        if (!canWalk(x, z, data.place.walk, terrain.obstacles)) continue
        const action = terrain.actionAt(x, z, dx, dz)
        assert.equal(action?.kind, 'hop')
        assert.deepEqual([action.x, action.z], [ex, ez])
        assert.ok(canWalk(ex, ez, data.place.walk, terrain.obstacles))
        const ground = terrain.heightAt(x, z)
        for (let i = 0; i <= 60; i++) {
          const t = i / 60
          for (const fx of [-.22, -.11, 0, .11, .22]) {
            for (const fz of [-.22, -.11, 0, .11, .22]) {
              const top = surfaceAt(mesh, x + (ex - x) * t + fx, z + (ez - z) * t + fz, 1.2)
              highest = Math.max(highest, top)
              assert.ok(top <= ground + 4 * t * (1 - t) * action.height + .02,
                `clearance at ${t}, starting from ${x}, ${z}`)
            }
          }
        }
      }
      const walls = { ...data.place, obstacles: [...terrain.obstacles, [(sx + ex) / 2, (sz + ez) / 2, .02, .02]] }
      assert.equal(createTerrain(name, walls).actionAt(sx, sz, dx, dz), null)
    }
    assert.ok(highest > .2)
  })
}

test('street steps require approaching the curb and a legal swept path', () => {
  const { place } = baked('exterior')
  const terrain = createTerrain('street', place)
  const climb = terrain.actionAt(0, -12.58, 0, 1)
  assert.equal(climb.kind, 'climb')
  assert.equal(terrain.heightAt(climb.x, climb.z), .15)
  const down = terrain.actionAt(climb.x, climb.z, 0, -1)
  assert.equal(down.kind, 'hop')
  assert.equal(terrain.heightAt(down.x, down.z), 0)
  assert.equal(terrain.actionAt(0, -12.58, 1, 0), null)
  assert.equal(terrain.actionAt(0, -13, 0, 1), null)
  assert.equal(terrain.actionAt(2.6, -12.58, 0, 1), null)
  assert.equal(terrain.actionAt(22, -12.58, 0, 1), null)
})
