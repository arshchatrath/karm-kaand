import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { eastBendExit, eastBendHeight, eastBendRoute, eastBendWalk, extendEastBend, openEastBend } from '../src/east-bend.js'
import { extendStationRoad, openStationBounds } from '../src/station-kabadi.js'
import station from '../src/joins/station.js'
import { canWalk, decodeExterior, places } from '../src/place.js'
import { createTerrain } from '../src/terrain.js'
import { roadTrafficPose, ROAD_TRIP_METRES } from '../src/traffic.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const load = () => decodeExterior(JSON.parse(read('road.json')), new Uint8Array(read('road.bin')).buffer)
const shipped = load(), plain = load(), joined = load()
extendEastBend(plain)
openEastBend(plain)
// As street.js runs it: the platform is attached, then Kabadi Road, then the bend.
extendEastBend(joined)
extendStationRoad(joined)
joined.obstacles = [...joined.obstacles.filter(box => !station.remove.some(gone => gone.every((n, i) => n === box[i]))), ...station.blocks]
joined.walk = station.walk
openStationBounds(joined)
openEastBend(joined)

const roadHeight = createTerrain('road', shipped).heightAt
const height = (x, z) => eastBendHeight(x, z) ?? roadHeight(x, z)
const free = data => (x, z) => canWalk(x, z, data.walk, data.obstacles)
const kerb = 6.05
const lines = {
  middle: [...eastBendRoute, [-30, 0]],
  'north and west pavement': [[-66, -21.4 + kerb], [-54.5, -21.4 + kerb], [-54.5, kerb], [-41, kerb]],
  'south and east pavement': [[-66, -21.4 - kerb], [-46.8, -21.4 - kerb], [-46.8, -5.7], [-36, -5.6]]
}

/** All triangles a ray meets, as distances along it. */
function hits(parts, [ox, oy, oz], [dx, dy, dz]) {
  const found = []
  for (const { positions: p, indices } of parts) for (let i = 0; i < indices.length; i += 3) {
    const a = indices[i] * 3, b = indices[i + 1] * 3, c = indices[i + 2] * 3
    const ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2]
    const vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2]
    const px = dy * vz - dz * vy, py = dz * vx - dx * vz, pz = dx * vy - dy * vx
    const det = ux * px + uy * py + uz * pz
    if (Math.abs(det) < 1e-9) continue
    const tx = ox - p[a], ty = oy - p[a + 1], tz = oz - p[a + 2]
    const u = (tx * px + ty * py + tz * pz) / det
    if (u < -1e-4 || u > 1.0001) continue
    const qx = ty * uz - tz * uy, qy = tz * ux - tx * uz, qz = tx * uy - ty * ux
    const v = (dx * qx + dy * qy + dz * qz) / det
    if (v < -1e-4 || u + v > 1.0001) continue
    const t = (vx * qx + vy * qy + vz * qz) / det
    if (t > 0) found.push(t)
  }
  return found
}

function flood(data) {
  const open = free(data), size = .25, seen = new Set(['0,0']), queue = [[0, 0]], out = []
  while (queue.length) {
    const [i, k] = queue.pop()
    out.push([-50.7 + i * size, k * size])
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const next = [i + a, k + b], key = next.join()
      // Only the bend and the mouth of the station are of interest here.
      if (seen.has(key) || next[0] * size > 17 || !open(-50.7 + next[0] * size, next[1] * size)) continue
      seen.add(key)
      queue.push(next)
    }
  }
  return out
}

test('the road and both pavements are clear both ways, with only kerb steps', () => {
  for (const [where, data] of Object.entries({ plain, joined })) for (const [name, line] of Object.entries(lines)) {
    for (const points of [line, [...line].reverse()]) {
      let last = height(...points[0])
      points.slice(1).forEach(([x1, z1], i) => {
        const [x0, z0] = points[i], steps = Math.ceil(Math.hypot(x1 - x0, z1 - z0) / .05)
        for (let k = 0; k <= steps; k++) {
          const x = x0 + (x1 - x0) * k / steps, z = z0 + (z1 - z0) * k / steps, y = height(x, z)
          assert.ok(free(data)(x, z), `${where}, ${name}: blocked at ${x.toFixed(2)}, ${z.toFixed(2)}`)
          assert.ok(Math.abs(y - last) < .11, `${where}, ${name}: step at ${x.toFixed(2)}, ${z.toFixed(2)}`)
          if (name === 'middle') assert.equal(y, 0)
          last = y
        }
      })
    }
  }
})

test('the way back and the arrival are both on open floor at the gateway', () => {
  for (const data of [plain, joined]) for (const [x, z] of [eastBendExit.at, eastBendExit.arrival]) assert.ok(free(data)(x, z))
  assert.ok(Math.hypot(...eastBendExit.at.map((n, i) => n - eastBendExit.arrival[i])) > 1.5, 'arriving does not offer the way out again')
  assert.ok(!free(shipped)(...eastBendExit.at))
})

test('nobody can leave the bend except by the station', () => {
  for (const data of [plain, joined]) {
    const points = flood(data)
    assert.ok(points.length > 7000, 'floor: ' + points.length)
    for (const [x, z] of points) {
      assert.ok(x > -67.63 && z < 7.8 && z > -29.4, `out at ${x}, ${z}`)
      assert.ok(!(x > -44.6 && z < -7.8) && !(x < -56.8 && z > -13.6), `into a block at ${x}, ${z}`)
    }
    assert.ok(points.some(([x]) => x < -67.3) && points.some(([x]) => x > -34))
  }
})

test('there is one floor underfoot, where the height says', () => {
  const floors = plain.parts.filter(({ name }) => name === 'ground' || name === 'sidewalk')
  flood(plain).filter((_, i) => i % 7 === 0).forEach(([px, pz]) => {
    const x = px + .013, z = pz + .017, y = height(x, z)
    const under = hits(floors, [x, 1, z], [0, -1, 0]).map(t => 1 - t).filter(at => at < .3).sort((a, b) => b - a)
    // The open drain beside each kerb is walked over at road level.
    assert.ok(under.length && Math.abs(under[0] - y) < .29, `no floor at ${x}, ${z}: ${under[0]} for ${y}`)
    // Station Road's own drains are open to the earth in places, so only the rest must be covered.
    const kerbside = [[.7, .7], [-.7, .7], [.7, -.7], [-.7, -.7]].some(([dx, dz]) => height(x + dx, z + dz) !== y)
    assert.ok(kerbside || under[0] > -.05, `bare ground shows at ${x}, ${z}`)
  })
  for (const [x, z] of eastBendRoute.concat([[-50.7, -10.7], [-60, -19], [-46, 2], [-39.3, 1], [-47.4, 6.4], [-55.8, -2.2]])) {
    const under = hits(floors, [x + .013, 1, z + .017], [0, -1, 0]).map(t => 1 - t)
    assert.ok(Math.abs(under[0] === undefined ? 9 : Math.max(...under) - height(x, z)) < .02, `floor at ${x}, ${z}`)
    assert.equal(new Set(under.filter(at => at > -.1).map(at => at.toFixed(3))).size, 1)
  }
})

test('there is no void to look into, and nothing across the pavements', () => {
  // Biggest faces first, and only their drawn side: the game culls the back of a wall.
  const faces = plain.parts.flatMap(({ positions: p, indices }) => Array.from({ length: indices.length / 3 }, (_, i) => {
    const [a, b, c] = [0, 1, 2].map(k => indices[i * 3 + k] * 3)
    const e = [p[b] - p[a], p[b + 1] - p[a + 1], p[b + 2] - p[a + 2]], f = [p[c] - p[a], p[c + 1] - p[a + 1], p[c + 2] - p[a + 2]]
    const n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]]
    return { o: [p[a], p[a + 1], p[a + 2]], e, f, n, size: Math.hypot(...n) }
  })).filter(face => face.size > 1e-4).sort((a, b) => b.size - a.size)
  const floor = faces.find(({ o, n }) => Math.abs(o[1]) < .001 && Math.abs(n[0]) + Math.abs(n[2]) < 1e-6)
  const front = Math.sign(floor.n[1]) // the road is drawn from above
  const seen = ([x, y, z], [dx, dy, dz]) => faces.some(({ o, e, f, n }) => {
    const det = -(dx * n[0] + dy * n[1] + dz * n[2])
    if (det * front < 1e-9) return false
    const tx = x - o[0], ty = y - o[1], tz = z - o[2]
    if ((tx * n[0] + ty * n[1] + tz * n[2]) / det <= 0) return false
    const cx = ty * dz - tz * dy, cy = tz * dx - tx * dz, cz = tx * dy - ty * dx
    const u = (f[0] * cx + f[1] * cy + f[2] * cz) / det, v = -(e[0] * cx + e[1] * cy + e[2] * cz) / det
    return u > -1e-3 && v > -1e-3 && u + v < 1.001
  })
  assert.ok(seen([-50, 1, 0], [0, -1, 0]) && !seen([-50, 200, 0], [0, 1, 0]) && !seen([-50, -9, 0], [.01, 1, 0]))
  const open = []
  for (const [x, z] of flood(plain).filter(([x], i) => i % 97 === 0 && x < -41)) for (let k = 0; k < 24; k++) {
    const turn = k * Math.PI / 12 + .07
    for (const slope of [-.02, 0]) if (!seen([x, 1.6, z], [Math.cos(turn), slope, Math.sin(turn)])) open.push([x, z, turn.toFixed(2), slope].join(' '))
  }
  assert.deepEqual(open, [])
  for (const [name, line] of Object.entries(lines)) line.slice(1).forEach(([x1, z1], i) => {
    const [x0, z0] = line[i]
    for (const up of [.5, 1.2, 1.7]) assert.deepEqual(hits(plain.parts, [x0, up, z0], [x1 - x0, 0, z1 - z0]).filter(t => t < 1), [], `${name}: something across leg ${i} at ${up}`)
  })
})

test('station traffic, doors and floor east of the bend stay as they were', () => {
  const near = data => data.obstacles.filter(([x, , w]) => x + w / 2 > -36 && x < 42).map(box => box.join())
  const had = new Set(near(shipped))
  const fresh = near(plain).filter(box => !had.has(box)).map(box => box.split(',').map(Number))
  assert.ok([...had].every(box => near(plain).includes(box)))
  for (const [x, z, w, d] of fresh) for (let at = 0; at <= ROAD_TRIP_METRES; at += .5) {
    const pose = roadTrafficPose(at)
    assert.ok(Math.abs(pose.x - x) > w / 2 + 1.5 || Math.abs(pose.z - z) > d / 2 + 1.5, 'in the way of the auto')
  }
  for (const exit of places.road.exits) if (exit.to !== 'street') {
    assert.ok(free(plain)(...exit.arrival.slice(0, 2)), exit.to)
    assert.equal(eastBendHeight(...exit.at), undefined)
  }
  for (let x = -37; x < 42; x += .5) for (let z = -7.5; z <= 7.5; z += .5) assert.equal(free(plain)(x, z), free(shipped)(x, z), `${x}, ${z}`)
  assert.deepEqual(eastBendWalk(station.lit), [-67.63, 41.78, -30.83, 30.83])
})

test('it adds no part or texture and little weight', t => {
  const count = data => data.parts.reduce((sum, part) => sum + part.indices.length / 3, 0)
  assert.deepEqual(plain.parts.map(({ name, texture, scale }) => [name, texture, scale]), shipped.parts.map(({ name, texture, scale }) => [name, texture, scale]))
  for (const { name, positions, uvs, indices } of plain.parts) {
    assert.ok(indices.every(n => n * 3 < positions.length) && uvs.length / 2 === positions.length / 3, name)
    assert.ok(positions.every(Number.isFinite) && uvs.every(n => n >= -1e-6 && n <= 1 + 1e-6), name)
  }
  const added = count(plain) - count(shipped), data = load(), start = performance.now()
  extendEastBend(data)
  t.diagnostic(`${added} triangles added, built in ${Math.round(performance.now() - start)} ms`)
  assert.ok(added < 30000, 'triangles: ' + added)
})
