import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { buildKabadiRoad, carriageway, connections, crossings, gates, kabadiHeight, kabadiObstacles, sidewalks, stationChanges, stationOrigin, walk } from '../src/kabadi-road.js'
import { mover } from '../src/joins.js'
import { canWalk, decodeExterior } from '../src/place.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const meta = name => JSON.parse(read(name + '.json'))
const road = decodeExterior(meta('road'), new Uint8Array(read('road.bin')).buffer)
const every = ['upper', 'junkyard', 'site']
const built = { closed: buildKabadiRoad(road.parts), open: buildKabadiRoad(road.parts, every) }
const triangles = parts => parts.reduce((sum, part) => sum + part.indices.length / 3, 0)

// Walk a line of points in 5 cm steps, there and back. Kabir must fit, and no step may exceed a gate sill.
function stroll(points, open, where, height = kabadiHeight) {
  for (const line of [points, [...points].reverse()]) {
    let last = height(...line[0])
    line.slice(1).forEach(([x1, z1], i) => {
      const [x0, z0] = line[i], steps = Math.ceil(Math.hypot(x1 - x0, z1 - z0) / .05)
      for (let k = 0; k <= steps; k++) {
        const x = x0 + (x1 - x0) * k / steps, z = z0 + (z1 - z0) * k / steps, y = height(x, z)
        assert.ok(open(x, z), `${where}: blocked at ${x.toFixed(2)}, ${z.toFixed(2)}`)
        assert.ok(Math.abs(y - last) <= .21, `${where}: step of ${y - last} at ${x.toFixed(2)}, ${z.toFixed(2)}`)
        last = y
      }
    })
  }
}

// All triangles a ray meets, as distances along it.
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

function flood(open) {
  const boxes = kabadiObstacles(open), size = .25, seen = new Set(['0,0']), queue = [[0, 0]], out = []
  while (queue.length) {
    const [i, k] = queue.pop()
    out.push([i * size, 34 + k * size])
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const next = [i + a, k + b], key = next.join()
      if (seen.has(key) || !canWalk(next[0] * size, 34 + next[1] * size, walk, boxes)) continue
      seen.add(key)
      queue.push(next)
    }
  }
  return out
}

test('the road falls from Upper Lane to street level before the scrapyard gate', () => {
  assert.equal(kabadiHeight(-44, 34), 3.41)
  assert.equal(kabadiHeight(connections.upper.at[0], 28.2), 3.41)
  assert.equal(kabadiHeight(gates.junkyard.at[0] - 5.4, 34), 0)
  assert.equal(kabadiHeight(102, 34), 0)
  assert.equal(kabadiHeight(...connections.station.at), 0)
  assert.equal(kabadiHeight(97, 8.5), .105)
  assert.equal(kabadiHeight(107, 8.5), .105)
  for (let x = -46; x < 107; x += .1) assert.ok(kabadiHeight(x, 34) - kabadiHeight(x + .1, 34) <= .0155, 'steeper than 15.5% at ' + x)
})

test('both ways along the road, pavements, crossings and entrances are clear', () => {
  const shut = kabadiObstacles(), open = kabadiObstacles(every)
  const fits = boxes => (x, z) => canWalk(x, z, walk, boxes)
  stroll([[-44, 34], [102, 34], [102, 8.55]], fits(shut), 'road')
  stroll(carriageway.line, fits(shut), 'carriageway')
  for (const [name, line] of Object.entries(sidewalks)) stroll(line, fits(shut), name + ' pavement')
  for (const line of crossings) stroll(line, fits(shut), 'crossing')
  stroll([[-43.9, 28.12], [-43.9, 34], [-12, 34], gates.junkyard.at, gates.junkyard.inside], fits(open), 'lane to scrapyard')
  stroll([[102, 8.55], [102, 34], [21, 34], gates.site.at, gates.site.inside], fits(open), 'station to building site')
  for (const line of [sidewalks.north, sidewalks.south]) for (const [x, z] of line) assert.ok(kabadiHeight(x, z) - kabadiHeight(x, 34) > .1 || x > 96, 'pavement at ' + [x, z])
})

test('each gate blocks the player until it is named open', () => {
  const reach = open => { const points = flood(open); return {
    junkyard: points.some(([x, z]) => z > 40.5 && Math.abs(x + 12) < 2),
    site: points.some(([x, z]) => z > 40.5 && Math.abs(x - 21) < 2),
    upper: points.some(([x, z]) => z < 28.4 && x < -42) } }
  assert.deepEqual(reach([]), { junkyard: false, site: false, upper: false })
  for (const name of every) assert.deepEqual(reach([name]), { junkyard: false, site: false, upper: false, [name]: true })
})

test('the yards\' own shipped floors carry on through the two gates', () => {
  for (const [name, gate] of Object.entries(gates)) {
    const yard = meta(name), move = mover(gate.place), entrance = move.flat(...yard.entrance)
    const [x0, z0] = move.flat(yard.walk[0], yard.walk[2]), [x1, z1] = move.flat(yard.walk[1], yard.walk[3])
    const mine = kabadiObstacles([name]), theirs = yard.obstacles.map(move.box)
    const fits = (x, z) => canWalk(x, z, walk, mine) || canWalk(x, z, [x0, x1, z0, z1], theirs)
    stroll([gate.at, gate.inside, entrance], fits, name, (x, z) => z > z0 ? gate.place.at[1] : kabadiHeight(x, z))
    assert.ok(z0 > 40.8, name + ' floor starts behind its gate front')
    const inTrim = ([x, y, z]) => gate.place.trim.some(cut => [x, y, z].every((n, k) => n > cut[k] && n < cut[k + 3]))
    const height = gate.place.at[1] + .01
    assert.ok(inTrim([gate.at[0], height, 38]) && !inTrim([entrance[0], height, entrance[1]]), name + ' ground is trimmed at the gate only')
  }
  const [left, right] = Object.entries(gates).map(([name, gate]) => meta(name).walk.slice(0, 2).map(x => x + gate.place.at[0]))
  assert.ok(right[0] - left[1] > 2.5, 'the yards do not overlap')
})

test('Station Road carries on into the link once its end block is removed', () => {
  const [ox, , oz] = stationOrigin, move = mover({ turn: 0, at: stationOrigin })
  for (const box of stationChanges.remove) assert.ok(road.obstacles.some(o => o.every((n, i) => n === box[i])), 'removes a shipped block')
  const theirs = road.obstacles.filter(o => !stationChanges.remove.some(box => box.every((n, i) => n === o[i]))).map(move.box)
  const mine = kabadiObstacles(), bounds = [road.walk[0] + ox, road.walk[1] + ox, road.walk[2] + oz, road.walk[3] + oz]
  // In the shared strip both sets of walls must agree that the way is clear.
  const fits = (x, z) => [[walk, mine], [bounds, theirs]].every(([[a, b, c, d], boxes]) => x <= a || x >= b || z <= c || z >= d || canWalk(x, z, [a, b, c, d], boxes))
  for (const x of [102, 97.1, 106.9]) for (let z = -8; z < 30; z += .05) {
    if (x !== 102 && z < 4) continue
    assert.ok(fits(x, z), `blocked at ${x}, ${z.toFixed(2)}`)
  }
})

test('nobody can walk off the floor, and closed gates leave no gap to see through', () => {
  const points = flood([])
  assert.ok(points.length > 20000, 'the whole road was reached')
  // South of z 9.3 the player stands on Station Road's own paving.
  for (const [x, z] of points.filter(([, z], i) => i % 61 === 0 && z > 9.35)) {
    const y = kabadiHeight(x, z), down = hits(built.closed, [x, y + 1, z], [0, -1, 0])
    const floor = y + 1 - Math.min(...down)
    const beside = z > 34 || x > 102 ? Math.max(z - 34, x - 102) : Math.min(34 - z, Math.abs(102 - x))
    // The drains beside the kerb are up to 13 cm deep, as on Station Road.
    const drain = beside > 2.85 && beside < 3.9
    assert.ok(Math.abs(floor - y) < (drain ? .26 : .03), `floor ${floor.toFixed(3)} for ${y.toFixed(3)} at ${x}, ${z}`)
  }
  for (const [x, z] of points.filter(([, z], i) => i % 211 === 0 && z > 10.7)) for (let k = 0; k < 8; k++) {
    const dx = Math.cos(k * Math.PI / 4 + .1), dz = Math.sin(k * Math.PI / 4 + .1), y = kabadiHeight(x, z) + .9
    if (dz < 0 && Math.abs(x - dx / dz * (z - 10.65) - 102) < 5.95) continue // out to Station Road
    // Follow the hill: look level, unless the ground rises or falls that way.
    const far = Math.min(...[dx > 0 ? (107.9 - x) / dx : (-46.1 - x) / dx, dz > 0 ? (39.9 - z) / dz : (28.1 - z) / dz].map(n => n > 0 ? n : 1e9))
    const slope = far < 1e8 ? (kabadiHeight(x + dx * far * .99, z + dz * far * .99) + .9 - y) / far : 0
    assert.ok(hits(built.closed, [x, y, z], [dx, slope, dz]).length, `open view from ${x}, ${z} toward ${dx.toFixed(2)}, ${dz.toFixed(2)}`)
  }
})

test('the pavements and open doorways are clear at body height', () => {
  const lines = [...Object.values(sidewalks), [gates.junkyard.at, gates.junkyard.inside], [gates.site.at, gates.site.inside], [[-43.9, 28.15], [-43.9, 33]]]
  for (const line of lines) line.slice(1).forEach(([x1, z1], i) => {
    const [x0, z0] = line[i], cuts = [0, ...[-42.2, -19.9].map(x => (x - x0) / (x1 - x0)).filter(t => t > 0 && t < 1), 1]
    for (const up of [.5, .82, 1.2, 1.6, 2.1]) cuts.slice(1).forEach((t1, k) => {
      const at = t => [x0 + (x1 - x0) * t, kabadiHeight(x0 + (x1 - x0) * t, z0) + up, z0 + (z1 - z0) * t]
      const a = at(cuts[k]), b = at(t1)
      const blocked = hits(built.open, a, b.map((n, j) => n - a[j])).filter(t => t < 1)
      assert.deepEqual(blocked, [], `something across ${a} to ${b}`)
    })
  })
})

test('an open gate loses its whole grille and keeps its sill', () => {
  for (const { at: [x] } of Object.values(gates)) {
    for (const side of [-1.2, 0, 1.2]) {
      const up = hits(built.open, [x + side, .21, 40.39], [0, 1, 0]).filter(t => t < 2.4)
      assert.deepEqual(up, [], 'rail left across the doorway at ' + (x + side))
      assert.ok(hits(built.closed, [x + side, .21, 40.39], [0, 1, 0]).some(t => t < 2.4), 'the shut gate has its rails')
      assert.ok(hits(built.open, [x + side, 1, 40.2], [0, -1, 0]).some(t => Math.abs(1 - t - .2) < .01), 'sill')
    }
  }
})

test('it uses only Station Road\'s textures and stays inside the place budget', () => {
  const before = decodeExterior(meta('road'), new Uint8Array(read('road.bin')).buffer)
  before.parts.forEach((part, i) => assert.deepEqual(part.positions, road.parts[i].positions, 'source left untouched'))
  const loaded = new Set(road.parts.map(part => part.texture))
  for (const parts of Object.values(built)) {
    assert.ok(triangles(parts) < 65000, 'triangles: ' + triangles(parts))
    assert.ok(parts.length <= 8)
    for (const { name, texture, scale, positions, uvs, indices } of parts) {
      assert.ok(loaded.has(texture) && scale > 0, name)
      assert.ok(indices.length && indices.every(n => n * 3 < positions.length) && uvs.length / 2 === positions.length / 3, name)
      assert.ok(positions.every(Number.isFinite) && uvs.every(n => n >= 0 && n <= 1), name)
    }
  }
})
