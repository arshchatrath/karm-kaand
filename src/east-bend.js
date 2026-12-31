import { framePart } from './joins.js'

// The bend between Station Road and Coaching Street, in Station Road's own metres. Past the exam hall's
// block the road turns south, then west again to the "Coaching Street" gateway that used to close
// Station Road itself. The two inner corners are the crossroads' own, and every piece is set down
// without turning it, so the baked sun still falls the right way. It draws from the station's textures.
const X = -50.7, Z = -21.4        // centre lines of the leg south, and of the last stretch west
const SEAM = -39.3                // where the shipped road stops, just clear of the old gateway's shadow
const GATE = [-25.8, Z]           // how far the old west end moves
const WEST = -41.83 + GATE[0]     // the last place to stand, as the shipped walk had it at -41.83
const LANE = 4.55, ARM = 3.1, KERB = .61   // half widths to the drains, then the drain and kerb lip
const MIDDLE = Z / 2              // where the two corners meet along the leg
const EARTH = -.16                // the bake's bare ground lies below this

/** The way back to Coaching Street, to spread over the station exit whose `to` is 'street'. */
export const eastBendExit = { at: [-40.5 + GATE[0], Z], arrival: [-38.2 + GATE[0], Z, Math.PI / 2] }

/** A clear line on foot from the gateway to the shipped road, down the middle of the carriageway. */
export const eastBendRoute = [eastBendExit.at, [X, Z], [X, 0], [SEAM, 0]]

/** A walk or lit rectangle [x0, x1, z0, z1], widened to hold the bend. */
export const eastBendWalk = ([x0, ...rest]) => [Math.min(x0, WEST), ...rest]

/** Floor height, or undefined where the bend has no say. */
export function eastBendHeight(x, z) {
  if (x >= SEAM || x < X - 30 || z > 8.2 || z < Z - 8.2) return
  const street = LANE + KERB, arm = ARM + KERB
  const tar = (x > X - arm && Math.abs(z) < street) || (x < X + arm && Math.abs(z - Z) < street) ||
    (Math.abs(x - X) < arm && z < street && z > Z - street)
  return tar ? 0 : .105
}

// Outer corners: the drains meet on a diagonal. Positive is the side of the road that runs east and west.
const northWest = (x, z) => (z - LANE) + (x - X + ARM)
const southEast = (x, z) => (Z - LANE - z) + (X + ARM - x)
const flip = test => (x, z) => -test(x, z)

// Source box [x0, x1, z0, z1] and how far it moves.
const corner = [X, 0], second = [X, Z]
const tar = [
  [[-3.2, 11.5, -LANE, LANE], corner], [[-3.4, 3.4, MIDDLE, -LANE], corner],
  [[-16.3, 3.2, -LANE, LANE], second], [[-3.4, 3.4, LANE, MIDDLE - Z], second],
  [[-60, -41.1, -16, 16], GATE]
]
const paving = [
  [[ARM - .1, 11.5, -30, -LANE + .1], corner, southEast, true],
  [[-16.3, -ARM + .1, LANE - .1, 30], second, northWest, true],
  [[24.4, 41.75, LANE - .1, 7.95], [-81, 0], northWest],
  [[-33.65, -24.2, -7.95, -LANE + .1], [-33.25, Z], southEast],
  [[31.6, 41.7, -7.95, -LANE + .1], [-89.05, Z], southEast],
  [[17.85, 22.35, -7.95, -LANE + .1], [-65.2, Z], southEast],
  [[-60, -41.1, -16, 16], GATE]
]
export const buildings = [
  [[3.1, 10.75, -29.4, -6.6], corner], [[-16.2, -3.1, 6.6, 29.4], second],
  [[25.2, 41.15, 6.6, 16], [-81, 0]],
  [[-33.75, -24.2, -16, -6.6], [-33.25, Z]], [[31.5, 41.65, -16, -6.6], [-89.05, Z]], [[17.8, 22.4, -16, -6.6], [-65.2, Z]]
]
const things = ['sidewalk', 'overhead', 'fronts', 'props', 'signs']   // sidewalk has a few shop walls
// The last building down the first corner's arm is filed under the skyline.
const tail = [5, 14, -31, -17.7]
const gateway = [-60, -40.3, -16.5, 16.5]

// Left out of the copies: wires with no pole at the far end, and boards that point to the two yards.
const unwanted = (x, z, loop) => {
  const across = Math.abs(z), along = Math.abs(x)
  return (along > 5.9 && across < 7.4 && loop.every(v => v[1] > 5 && v[1] < 7)) || (along < 5.86 && across > 8.3 && across < 8.8)
}
const within = ([x0, x1, z0, z1], x, z) => x >= x0 && x <= x1 && z >= z0 && z <= z1

// Plain party walls where a copied row stops short: [x0, y0, z0, x1, y1, z1].
const caps = [
  [-57.2, -.1, 7.68, -55.6, 4.6, 13],
  [-68.3, -.1, Z + 7.95, -66.55, 4.6, Z + 13],
  [-68.3, -.1, Z - 13, -66.85, 4.6, Z - 7.95],
  [-40.2, -.1, -13, -39.8, 4.2, -8.1],
  [-40.1, -.1, 8.1, -39.4, 4.2, 12.9],
  // The yard seen through the gateway: its far side, then left and right.
  [-78, -.1, Z - 9.3, -77.3, 3.4, Z + 9.3], [-77.3, -.1, Z - 9.3, -68.4, 3.4, Z - 8.7], [-77.3, -.1, Z + 8.7, -68.4, 3.4, Z + 9.3]
]

/** Keep the side of a loop of [x, y, z, u, v] where test(x, z) >= 0. */
function trim(loop, test) {
  const out = []
  loop.forEach((a, i) => {
    const b = loop[(i + 1) % loop.length], s = test(a[0], a[2]), t = test(b[0], b[2])
    if (s >= 0) out.push(a)
    if ((s >= 0) !== (t >= 0)) out.push(a.map((n, k) => n + (b[k] - n) * s / (s - t)))
  })
  return out
}

/** Draws the bend. Run on the decoded station before its cuts and before Kabadi Road is added.
 * It rewrites data.parts in place under their own names, so nothing new is drawn or loaded. */
export function extendEastBend(data) {
  for (const part of data.parts) {
    const { name, positions: p, uvs, indices } = part
    const kept = []
    const out = { positions: [], uvs: [], indices: [] }, ids = new Map()
    const corners = three => three.map(n => [p[n * 3], p[n * 3 + 1], p[n * 3 + 2], uvs[n * 2], uvs[n * 2 + 1]])
    const add = (loop, [dx, dz] = [0, 0], lift = 0) => {
      if (loop.length < 3) return
      const at = loop.map(([x, y, z, u, v]) => {
        const key = [x + dx, y + lift, z + dz, u, v].map(n => Math.round(n * 1e5)).join()
        if (!ids.has(key)) {
          ids.set(key, (p.length + out.positions.length) / 3)
          out.positions.push(x + dx, y + lift, z + dz)
          out.uvs.push(u, v)
        }
        return ids.get(key)
      })
      for (let k = 2; k < at.length; k++) out.indices.push(at[0], at[k - 1], at[k])
    }
    const clip = (loop, [x0, x1, z0, z1]) => [x => x - x0, x => x1 - x, (x, z) => z - z0, (x, z) => z1 - z].reduce(trim, loop)

    for (let i = 0; i < indices.length; i += 3) {
      const three = [indices[i], indices[i + 1], indices[i + 2]]
      const [a, b, c] = three.map(n => n * 3)
      const x = (p[a] + p[b] + p[c]) / 3, z = (p[a + 2] + p[b + 2] + p[c + 2]) / 3
      const stay = () => kept.push(...three)
      // Most of the station is neither moved nor copied.
      if (name !== 'ground' && name !== 'sidewalk' && name !== 'skyline' && !within(gateway, x, z) && !buildings.some(([box]) => within(box, x, z))) {
        stay()
        continue
      }
      const loop = corners(three)
      if (name === 'skyline') {
        // The far houses standing where the new rows go step back behind them.
        if (z < -15 && z > -45 && (x < -37.1 || (x < -36 && z < -29.2))) add(loop, [0, -22])
        else stay()
        if (within(tail, x, z)) add(loop, corner)
      } else if (name === 'ground' || (name === 'sidewalk' && loop.every(v => v[1] < .25))) {
        if (loop.every(v => v[1] < EARTH)) {
          stay()
          continue
        }
        for (const [box, by, mitre, inner] of name === 'ground' ? tar : paving) {
          let piece = clip(loop, box)
          // An inner corner's own kerbs lie across the drains from the diagonal, so only its far side is cut.
          if (mitre) piece = trim(piece, (a, b) => (inner ? flip(mitre) : mitre)(a + by[0], b + by[1]))
          add(piece, by)
        }
        if (loop.every(v => v[0] >= SEAM)) stay()
        else add(trim(loop, x => x - SEAM))
      } else {
        if (within(gateway, x, z)) add(loop, GATE)
        else stay()
        if (!things.includes(name) || unwanted(x, z, loop)) continue
        for (const [box, by] of buildings) if (within(box, x, z)) add(loop, by)
      }
    }
    if (name === 'sidewalk') {
      const bare = [16, 26, 37.5, 45.5]
      for (const [x0, z0, x1, z1] of [[-96, -46, -52, 32], [-96, -70, -30, -46]]) {
        const wide = Math.ceil((x1 - x0) / 22), deep = Math.ceil((z1 - z0) / 16)
        for (let i = 0; i < indices.length; i += 3) {
          const loop = clip(corners([indices[i], indices[i + 1], indices[i + 2]]), bare)
          if (loop.length < 3 || loop.some(v => v[1] > EARTH)) continue
          for (let a = 0; a < wide; a++) for (let b = 0; b < deep; b++) add(loop.map(([x, y, z, u, v]) => [
            x0 + (a + (x - bare[0]) / 10) * (x1 - x0) / wide, y, z0 + (b + (z - bare[2]) / 8) * (z1 - z0) / deep, u, v]))
        }
      }
    }
    if (name === 'fronts') {
      const plain = framePart([part], { frame: caps, patch: { part: 'fronts', wall: [43.08, .12, -5.6, 46.45, 6.6, -5.6] } })
      if (!plain) throw new Error('East bend: the plain wall patch has moved')
      const first = (p.length + out.positions.length) / 3
      for (const n of plain.positions) out.positions.push(n)
      for (const n of plain.uvs) out.uvs.push(n)
      for (const n of plain.indices) out.indices.push(first + n)
    }
    const joined = (Kind, a, b) => { const all = new Kind(a.length + b.length); all.set(a); all.set(b, a.length); return all }
    part.positions = joined(Float32Array, p, out.positions)
    part.uvs = joined(Float32Array, uvs, out.uvs)
    part.indices = joined(Uint32Array, kept, out.indices)
  }
}

/** Opens the bend to walkers. Run last on the joined floor, after a guest and openStationBounds. */
export function openEastBend(data) {
  const end = [-44.4, 0, 4.5, 9.8], same = box => end.every((n, i) => n === box[i])
  if (!data.obstacles.some(same)) throw new Error('East bend: the station\'s west end has changed')
  const solid = (x0, z0, x1, z1) => [(x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0]
  const [x0, x1, z0, z1] = [WEST - .22, -41.9, Z - 7.95, 7.95]
  const boxes = []
  for (const box of data.obstacles) {
    if (same(box)) continue
    const [x, z, w, d] = box, [a, b, c, e] = [x - w / 2, x + w / 2, z - d / 2, z + d / 2]
    // Kabadi Road fills the block west of the station. Leave what lies round the bend.
    if (a <= x0 && b >= -42.1 && b < SEAM && c <= z0 && e >= z1) boxes.push(solid(a, c, x0, e), solid(x0, z1, b, e), solid(x0, c, b, z0))
    else boxes.push(box)
    if (w > 10 && d > 10) continue
    if (Math.abs(x) < 5.86 && Math.abs(z) > 8.3 && Math.abs(z) < 8.8) continue
    for (const [from, [dx, dz]] of buildings) if (within(from, x, z)) boxes.push([x + dx, z + dz, w, d])
  }
  data.obstacles = [...boxes,
    solid(x0 - 1, z0 - 2, x0, z1 + 2),                          // the gateway
    solid(-57.2, 7.68, -55.6, 9),                               // the pier in the north-west corner
    solid(x0, z1, -39.5, z1 + 6), solid(x0, z0 - 6, -39.5, z0),   // behind the outer rows
    solid(x0, Z + 7.95, X - 6.3, z1), solid(X + 6.3, z0, -41.9, -7.95)  // and the two inner blocks
  ]
  data.walk = eastBendWalk(data.walk)
}
