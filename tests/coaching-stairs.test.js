import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { coachingBounds, extendCoachingStreet } from '../src/coaching-interior.js'
import { coachingHeight } from '../src/coaching-layout.js'
import { classroomDoors, extendCoachingStairs, nextStairFloor, openStairBounds, roofDoor, stairFloors, stairHeight } from '../src/coaching-stairs.js'
import { joins, mover } from '../src/joins.js'
import { createFloors } from '../src/levels3d.js'
import { decodeExterior } from '../src/place.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const triangles = parts => parts.reduce((sum, { indices }) => sum + indices.length / 3, 0)

const data = decodeExterior(JSON.parse(read('exterior.json')), read('exterior.bin').buffer)
const shipped = new Set(data.parts.map(part => part.texture))
extendCoachingStreet(data)
const before = triangles(data.parts)
extendCoachingStairs(data)
const after = triangles(data.parts)
const stairs = data.parts.filter(({ name }) => name.startsWith('stairs-'))
coachingBounds(data)
openStairBounds(data)
data.floors = stairFloors(data.walk)

const height = (x, z, floor) => stairHeight(x, z, floor) ?? coachingHeight(x, z)
const levels = createFloors(data)

// Triangles of the finished building near the route, honouring what each part cuts away.
// Kept in half-metre columns: the flood below casts tens of thousands of short rays.
const near = new Map(), CELL = .5
const cells = (x0, z0, x1, z1) => {
  const keys = []
  for (let x = Math.floor(x0 / CELL); x <= Math.floor(x1 / CELL); x++) for (let z = Math.floor(z0 / CELL); z <= Math.floor(z1 / CELL); z++) keys.push(x * 4096 + z)
  return keys
}
for (const { positions: p, indices, cuts } of data.parts) for (let i = 0; i < indices.length; i += 3) {
  const [a, b, c] = [0, 1, 2].map(k => Array.from(p.subarray(3 * indices[i + k], 3 * indices[i + k] + 3)))
  const lo = k => Math.min(a[k], b[k], c[k]), hi = k => Math.max(a[k], b[k], c[k])
  if (hi(0) > -2.5 && lo(0) < 9.5 && hi(2) > -7.5 && lo(2) < 10.5 && hi(1) > .5) {
    const triangle = [a, b, c, cuts, lo(1), hi(1)]
    for (const cell of cells(Math.max(lo(0), -3), Math.max(lo(2), -8), Math.min(hi(0), 10), Math.min(hi(2), 11))) {
      if (!near.has(cell)) near.set(cell, [])
      near.get(cell).push(triangle)
    }
  }
}
function ray(from, to) {
  const d = to.map((n, k) => n - from[k])
  const low = Math.min(from[1], to[1]), high = Math.max(from[1], to[1])
  let hit = Infinity
  for (const cell of cells(Math.min(from[0], to[0]), Math.min(from[2], to[2]), Math.max(from[0], to[0]), Math.max(from[2], to[2])))
  for (const [a, b, c, cuts, bottom, top] of near.get(cell) ?? []) {
    if (top < low || bottom > high) continue
    const e = b.map((n, k) => n - a[k]), f = c.map((n, k) => n - a[k])
    const h = [d[1]*f[2]-d[2]*f[1], d[2]*f[0]-d[0]*f[2], d[0]*f[1]-d[1]*f[0]]
    const det = e[0]*h[0] + e[1]*h[1] + e[2]*h[2]
    if (Math.abs(det) < 1e-9) continue
    const r = from.map((n, k) => n - a[k]), s = (r[0]*h[0] + r[1]*h[1] + r[2]*h[2]) / det
    if (s < 0 || s > 1) continue
    const q = [r[1]*e[2]-r[2]*e[1], r[2]*e[0]-r[0]*e[2], r[0]*e[1]-r[1]*e[0]]
    const t = (d[0]*q[0] + d[1]*q[1] + d[2]*q[2]) / det
    if (t < 0 || s + t > 1) continue
    const along = (f[0]*q[0] + f[1]*q[1] + f[2]*q[2]) / det
    if (along < 0 || along > 1 || along >= hit) continue
    const at = from.map((n, k) => n + d[k] * along)
    if (!cuts?.some(cut => at.every((n, k) => n > cut[k] && n < cut[k + 3]))) hit = along
  }
  return hit
}

const start = [0, 6.1, 5.3]
function walk([floor, x, z], points) {
  let y = height(x, z, floor), steps = 0, worst = 0
  for (const [u, v] of points) {
    while (Math.hypot(u - x, v - z) > 1e-6) {
      const gap = Math.hypot(u - x, v - z), t = Math.min(1, .04 / gap)
      const a = x + (u - x) * t, b = z + (v - z) * t
      assert.ok(levels.clear(floor, a, b), `blocked on floor ${floor} at ${a.toFixed(2)}, ${b.toFixed(2)}`)
      const old = height(a, b, floor)
      floor = nextStairFloor(floor, a, b)
      assert.equal(height(a, b, floor), old, 'changing floor never moves the player')
      worst = Math.max(worst, Math.abs(old - y))
      ;[x, z, y] = [a, b, old]
      steps++
    }
  }
  assert.ok(worst < .2, 'largest step ' + worst)
  return { floor, x, z, y, metres: steps * .04 }
}

const storey = [[6.1, 9.2], [8, 9.2], [8, 5.4], [6.1, 5.4]]
const last = [[6.1, 9.22], [8, 9.22], [8, 6.45], [6.1, 6.45], roofDoor.stand]

test('the stair climbs from the book hall to the roof door and back down', () => {
  const up = [...Array(1)].flatMap(() => storey).concat(last)
  const top = walk(start, up)
  assert.deepEqual([top.floor, top.y], [4, 8.025])
  const down = walk([top.floor, top.x, top.z], [...up].reverse().slice(1).concat([[6.1, 5.3], [-3, 4.5]]))
  assert.equal(down.floor, 0)
  assert.equal(down.y, .6)
})

test('both classroom doors are reached from the first landing, and faced from a clear spot', () => {
  const [a, b] = classroomDoors
  let at = walk(start, [...storey, [0, 5.4], [0, 3.1], a.stand])
  assert.deepEqual([at.floor, at.y], [2, 4.2])
  at = walk([at.floor, at.x, at.z], [[0, 3.1], [0, -6.2], b.stand])
  walk([at.floor, at.x, at.z], [[0, -6.2], [0, 5.4], [8, 5.4], [8, 9.2], [6.1, 9.2], [6.1, 5.3]])
  for (const { floor, at, stand, yaw } of classroomDoors) {
    const reach = Math.hypot(at[0] - stand[0], at[1] - stand[1])
    assert.ok(reach < 1.5)
    assert.ok((at[0] - stand[0]) / reach * Math.sin(yaw) > .99, 'yaw faces the door')
    assert.ok(!levels.clear(floor, ...at), 'the closed leaf is solid')
    assert.ok(ray([stand[0], 5.6, stand[1]], [at[0] * 1.1, 5.6, at[1]]) <= 1, 'the leaf is drawn')
  }
})

test('every place the player can reach has a drawn floor, headroom and an edge to stop at', () => {
  const G = .1, seen = new Set(), queue = [[start[0], 61, 53]]
  const key = s => s.join()
  seen.add(key(queue[0]))
  let headroom = Infinity
  while (queue.length) {
    const [floor, i, j] = queue.pop(), x = i * G, z = j * G, y = height(x, z, floor)
    // A foot exactly on a step edge may read either tread, so look just beside it.
    const floors = [-.012, .012].map(o => y + .1 - .3 * ray([x + .003, y + .1, z + o], [x + .003, y - .2, z + o]))
    assert.ok(floors.some(n => Math.abs(n - y) < .011), `floor ${floor} at ${x.toFixed(1)}, ${z.toFixed(1)}: ${y} drawn at ${floors}`)
    headroom = Math.min(headroom, .1 + 4 * ray([x + .003, y + .1, z + .012], [x + .003, y + 4.1, z + .012]))
    for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const u = (i + di) * G, v = (j + dj) * G
      if (floor === 0 && (u < 5.3 || v < 4)) continue // the ground hall has its own tests
      if (!levels.clear(floor, u, v)) {
        if (floor === 4 && u < 5.4) continue // the roof doorway
        // Clearance is square, so a corner may stop the player from the diagonal.
        const stop = [-1, -.75, -.5, -.25, 0, .25, .5, .75, 1].some(side => [.2, .48, .9, 1.2].some(h =>
          ray([x, y + h, z], [x + (di + dj * side) * .5, y + h, z + (dj + di * side) * .5]) <= 1))
        assert.ok(stop, `nothing drawn at the edge of floor ${floor}: ${x.toFixed(1)}, ${z.toFixed(1)} towards ${[di, dj]}`)
        continue
      }
      assert.ok(Math.abs(height(u, v, floor) - y) < .4, `no drop beside floor ${floor} at ${u.toFixed(1)}, ${v.toFixed(1)}`)
      const next = [nextStairFloor(floor, u, v), i + di, j + dj]
      if (!seen.has(key(next))) { seen.add(key(next)); queue.push(next) }
    }
  }
  for (let floor = 0; floor <= 4; floor++) assert.ok([...seen].some(s => s.startsWith(floor + ',')), 'reaches floor ' + floor)
  assert.ok(headroom >= 2, 'lowest headroom ' + headroom)
  console.log(`reachable cells ${seen.size}, lowest headroom ${headroom.toFixed(2)} m`)
})

test('ground bounds open only the stairwell, with and without the lane', () => {
  const street = JSON.parse(read('exterior.json')), lane = JSON.parse(read('basti.json')), join = joins.street
  for (const place of [{ walk: street.walk, obstacles: street.obstacles },
    { walk: join.walk, obstacles: [...street.obstacles, ...lane.obstacles.map(mover(join).box), ...join.blocks] }]) {
    coachingBounds(place)
    openStairBounds(place)
    const { clear } = createFloors({ ...place, floors: stairFloors(place.walk) })
    for (const at of [[6.1, 6.5], [6.1, 9.2], [8, 9.2], [-3, 4.5], [8, 5.4]]) assert.ok(clear(0, ...at), 'open ' + at)
    for (const at of [[8, 7], [4, 7], [5.2, 8], [7.09, 7], [6, 9.6], [10, 8], [-8, 8], [0, 9]]) assert.ok(!clear(0, ...at), 'solid ' + at)
  }
})

test('the stair costs little and stays on loaded textures', () => {
  assert.equal(stairs.length, 7)
  for (const part of stairs) {
    // The paint and the door picture are files of their own (tools/coaching_wall.py, tools/stair_door.py).
    assert.ok(shipped.has(part.texture) || ['coaching-wall.webp', 'stairs-door.webp'].includes(part.texture), part.name)
    assert.ok(part.indices.length && part.indices.every(i => i * 3 < part.positions.length), part.name)
    assert.ok(part.positions.every(Number.isFinite) && part.uvs.every(n => n >= 0 && n <= 1), part.name)
  }
  console.log(`stair ${triangles(stairs)} triangles, placeholder removed ${before + triangles(stairs) - after}, net ${after - before}`,
    stairs.map(part => part.name + ' ' + part.indices.length / 3).join(', '))
  assert.ok(after - before < 8000)
})

test('the ground-only fixture is left alone', () => {
  const bare = { parts: [{ name: 'ground' }] }
  extendCoachingStairs(bare)
  assert.equal(bare.parts.length, 1)
})
