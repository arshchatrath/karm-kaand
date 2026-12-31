import { framePart, mover } from './joins.js'

// Kabadi Road, from the top of Upper Lane to Station Road's north arm. Everything here is in the street
// frame (metres, y up, +z north). It is made only from pieces of the shipped Station Road mesh, so it
// draws from textures that place has already loaded. Subtract stationOrigin for Station Road's own frame.
export const stationOrigin = [102, 0, -21]

const CENTRE = 34, LINK = 102     // centre lines of the road and of the link south
const EDGE = 5.9, KERB = 3.71     // from a centre line to the frontages, and to the raised paving
const FACE = 5.74                 // the frontages' collision face, as on Station Road
const WEST = -46.1, LANE = [-45.6, -42.2], SEAM = 9.3
const TOP = 3.41, PAVING = .105, STEP = .2, LEVEL_AT = -19.9
const SOUTH = CENTRE - EDGE, NORTH = CENTRE + EDGE, INNER = LINK - EDGE, EAST = LINK + EDGE
const DOOR = 1.61                 // half the clear width between a gate's posts
const DEEP = 41.3                 // how far north the two gate passages run

/** at: where to prompt or arrive, on the pavement. inside: past the gate. yaw: facing the gate (0 is +z).
 * place: the join transform that puts the yard's own entrance behind this gate. Its trim removes the yard's
 * ground where that runs out over the road or under its neighbour. Leave the yard's own 'sky' part out too. */
export const gates = {
  junkyard: { at: [-12, 39.2], y: PAVING, yaw: 0, inside: [-12, 41.1], place: { turn: 0, at: [-12, PAVING, 52.95], trim: [[-90, -20, -40, 70, 80, 40.8], [3.8, -20, 40.8, 70, 80, 130]] } },
  site: { at: [21, 39.2], y: PAVING, yaw: 0, inside: [21, 41.1], place: { turn: 0, at: [15.04, PAVING, 48.85], trim: [[-90, -20, -40, 110, 80, 40.8]] } }
}

/** Where the road meets its neighbours. yaw faces out of Kabadi Road. Upper Lane's floor must reach z 28.1 at y 3.41. */
export const connections = {
  upper: { at: [-43.9, SOUTH], y: TOP, yaw: Math.PI, span: LANE },
  station: { at: [LINK, 8.5], y: 0, yaw: Math.PI, span: [INNER, EAST] }
}

export const walk = [WEST, EAST, 8.5, DEEP]

/** Lines for people on foot, clear of poles and gateposts, and the band vehicles keep to. */
export const sidewalks = {
  north: [[-44, 39.2], [106.9, 39.2], [106.9, 8.7]],
  south: [[-41.8, 28.8], [97.1, 28.8], [97.1, 8.7]]
}
// Each line runs over a painted zebra, just west or east of a gate.
export const crossings = [[[-13.55, 39.2], [-13.55, 28.8]], [[22.12, 39.2], [22.12, 28.8]]]
export const carriageway = { line: [[-40, CENTRE], [LINK, CENTRE], [LINK, 8.7]], half: 2.88 }

/** What Station Road must give up at its north end, in its own frame. */
export const stationChanges = {
  remove: [[0, 33.25, 10.7, 4.5]],
  cuts: [
    [-5.95, -.3, 30.3, 5.95, .11, 31.7],
    [-5.36, .11, 30.05, 5.36, 8, 31.7],
    [-14, -.3, 31.6, 14, 14, 36],
    [-150, -6, 40.5, 20, 20, 100]
  ]
}

const grade = x => TOP * Math.min(1, Math.max(0, (LEVEL_AT - x) / (LEVEL_AT - LANE[1])))

export function kabadiHeight(x, z, [LINK] = stationOrigin) {
  const across = Math.max(z - CENTRE, x - LINK)       // outward from the centre line, round the corner too
  const inner = z <= CENTRE - KERB && x >= LANE[1] && x <= LINK - KERB
  if (z > NORTH - .43 && Object.values(gates).some(({ at }) => Math.abs(x - at[0]) < 1.9)) return grade(x) + STEP
  return grade(x) + (across >= KERB || inner ? PAVING : 0)
}

const POLES = { from: -17.9, every: 11.6, count: 11, z: CENTRE + 4.55 }
const poleAt = i => POLES.from + i * POLES.every

// Kerbside pieces from the same Station Road bake. Keep the two zebras,
// gate approaches and the central vehicle lane clear. Source and target centres.
const streetProps = [
  ['vehicles', -16.2, 3.89, -5, 36.92, 1.86, 1],
  ['vehicles', 13.1, -3.73, 13, 31.1, 1.84, .91],
  ['vehicles', -33.9, 4.08, 39, 36.89, 2.04, 1.15],
  ['vehicles', 32, 3.51, 54.8, 31.28, 2.64, 1.4],
  ['props', -4.48, -26.2, -15.8, 38.8, .63, .44],
  ['props', -5.13, -18.65, -16.52, 38.94, .54, .5],
  ['props', 3.2, 29.1, 17.74, 39.06, .76, .56],
  ['props', -3.37, 29.43, 25.1, 38.94, 1.38, .9],
  ['props', -37.7, 6.91, 5.8, 28.84, 1.56, .32]
]

/** Collision boxes [x, z, width, depth]. open names what the player may pass: 'upper', 'junkyard', 'site'. */
export function kabadiObstacles(open = [], [LINK, , oz] = stationOrigin) {
  const EAST = LINK + EDGE, start = oz + 29
  const boxes = []
  const solid = (x0, z0, x1, z1) => boxes.push([(x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0])
  let west = WEST - .5
  for (const [name, { at: [x] }] of Object.entries(gates)) {
    for (const side of [-1, 1]) solid(x + side * 1.805 - .195, 39.59, x + side * 1.805 + .195, DEEP + .5)
    if (!open.includes(name)) continue
    solid(west, CENTRE + FACE, x - DOOR, DEEP + .5)
    west = x + DOOR
  }
  solid(west, CENTRE + FACE, EAST + .5, DEEP + .5)
  solid(WEST - .5, SOUTH - 2, WEST, DEEP + .5)
  solid(LINK + FACE, start, EAST + .5, DEEP + .5)
  solid(LANE[1], start, LINK - FACE, CENTRE - FACE)
  solid(WEST - .5, start, LANE[0], CENTRE - FACE)
  // The lane mouth lets the player's centre reach the seam, never past the last of this floor.
  solid(LANE[0], start, LANE[1], open.includes('upper') ? SOUTH - .22 : CENTRE - FACE)
  for (const x of [LINK - EDGE, EAST]) solid(x - .57, oz + 30.9, x + .57, oz + 31.6)
  for (let i = 0; i < POLES.count && poleAt(i) < EAST; i++) boxes.push([poleAt(i), POLES.z, .32, .32])
  if (LINK < stationOrigin[0]) boxes.push(...streetProps.map(row => row.slice(3)))
  return boxes
}

// ---------- geometry ----------

/** Keep the side of a vertex loop where test(vertex) >= 0. A vertex is [x, y, z, u, v]. */
function trim(loop, test) {
  const out = []
  loop.forEach((a, i) => {
    const b = loop[(i + 1) % loop.length], s = test(a), t = test(b)
    if (s >= 0) out.push(a)
    if ((s >= 0) !== (t >= 0)) out.push(a.map((n, k) => n + (b[k] - n) * s / (s - t)))
  })
  return out
}

const LOTS = {  // shop rows on the north arm: centre along it, side of the road, roof height
  a: { z: 20.7, side: -1, top: 6.4 }, b: { z: 26.2, side: 1, top: 8.4 }, c: { z: 15.1, side: -1, top: 6.4 },
  d: { z: 20.7, side: 1, top: 8.4 }, e: { z: 26.2, side: -1, top: 6.4 }, f: { z: 15.1, side: 1, top: 8.4 }
}
const PITCH = 5.7

/** Parts in the street frame, from Station Road's decoded parts (untouched). open as in kabadiObstacles. */
export function buildKabadiRoad(parts, open = [], [LINK, , oz] = stationOrigin, shopLots) {
  const INNER = LINK - EDGE, EAST = LINK + EDGE, SEAM = oz + 30.3
  const compact = LINK < stationOrigin[0]
  const made = new Map(), found = new Map()

  function find(name, [x0, x1, z0, z1], cut, low, high) {
    const { positions: p, uvs, indices } = parts.find(part => part.name === name)
    const edges = [v => v[0] - x0, v => x1 - v[0], v => v[2] - z0, v => z1 - v[2]], loops = []
    for (let i = 0; i < indices.length; i += 3) {
      const corners = [indices[i], indices[i + 1], indices[i + 2]]
      if (corners.every(n => p[n * 3] < x0) || corners.every(n => p[n * 3] > x1) ||
          corners.every(n => p[n * 3 + 2] < z0) || corners.every(n => p[n * 3 + 2] > z1)) continue
      let loop = corners.map(n => [p[n * 3], p[n * 3 + 1], p[n * 3 + 2], uvs[n * 2], uvs[n * 2 + 1]])
      if (loop.some(v => v[1] < low || v[1] > high) || edges.some(edge => loop.every(v => edge(v) <= 1e-4))) continue
      if (cut) for (const edge of edges) loop = trim(loop, edge)
      else if (edges.some(edge => loop.some(v => edge(v) < 0))) continue
      loops.push(loop)
    }
    return loops
  }

  // Copy the triangles of one source part inside [x0, x1, z0, z1], cutting at the edges if asked.
  function copy(name, [x0, x1, z0, z1], place, { cut = false, low = -Infinity, high = Infinity, keep, mitre } = {}) {
    if (!made.has(name)) made.set(name, { positions: [], uvs: [], indices: [] })
    const out = made.get(name), seen = new Map()
    const key = [name, x0, x1, z0, z1, cut, low, high].join()
    if (!found.has(key)) found.set(key, find(name, [x0, x1, z0, z1], cut, low, high))
    for (let loop of found.get(key)) {
      if (keep && !keep(loop)) continue
      loop = loop.map(([x, y, z, u, v]) => [...place(x, y, z), u, v])
      if (mitre) loop = trim(loop, mitre)
      if (loop.length < 3) continue
      const at = loop.map(([x, y, z, u, v]) => {
        const id = [x, y, z, u, v].map(n => Math.round(n * 1e5)).join()
        if (!seen.has(id)) {
          seen.set(id, out.positions.length / 3)
          out.positions.push(x, y + grade(x), z)
          out.uvs.push(u, v)
        }
        return seen.get(id)
      })
      for (let k = 2; k < at.length; k++) out.indices.push(at[0], at[k - 1], at[k])
    }
  }

  // ----- road surface: the north arm's own cross section, laid end to end -----
  // Its east side becomes this road's south side. The mitre joins the two runs at the north-east corner.
  const corner = v => (v[2] - CENTRE) - (v[0] - LINK)
  const along = { place: (at, l) => [at, CENTRE - l], mitre: corner }
  const down = { place: (at, l) => [LINK + l, at], mitre: v => -corner(v) }
  function paving(run, from, to, count, covered = () => false, box = [-EDGE, EDGE]) {
    const size = (to - from) / count
    for (let i = 0; i < count; i++) {
      // Blocks 3 to 10 repeat with the kerb paint and drains in step. 5 and 9 are open drains, 7 is covered.
      const start = from + i * size, block = 3 + i % 8, lo = 4.55 + 2.2 * (covered(start, start + size) ? 7 : block)
      copy('sidewalk', [...box, lo, lo + 2.2], (x, y, z) => {
        const [a, b] = run.place(start + (z - lo) / 2.2 * size, x)
        return [a, y, b]
      }, { cut: true, low: -.15, high: .2, mitre: run.mitre })
    }
  }
  function tar(run, from, to, count, east = 3.1) {
    const size = (to - from) / count, long = 29.45 / 8
    for (let i = 0; i < count; i++) {
      // The first stretch of the arm has the zebra. The others are those with no parked vehicle baked in.
      const zebra = crossings.some(([[x, z]]) => { const [a, b] = run.place(from + i * size, CENTRE - z); return b === z && x > a && x < a + size })
      const lo = zebra ? 4.55 : [22.96, -11.91, 26.64, -26.64, 8.23, -15.59][i % 6]
      copy('ground', [-3.6, 3.6, lo - .02, lo + long + .02], (x, y, z) => {
        const [a, b] = run.place(from + (i + (z > lo + long / 2 ? 1 : 0)) * size, x > 0 ? east : -3.1)
        return [a, y, b]
      }, { mitre: run.mitre })
    }
  }
  const atGate = (a, b) => Object.values(gates).some(({ at: [x] }) => b > x - 2.6 && a < x + 2.6)
  paving(along, LANE[1], INNER, compact ? 50 : 62, atGate)
  paving(along, INNER, EAST, 5, () => true)
  paving(along, WEST, LANE[1], 2, () => true, [-EDGE, 0])
  tar(along, WEST, LANE[1], 1, EDGE)                    // tar right up to Upper Lane's mouth
  tar(along, LANE[1], INNER, compact ? 25 : 31)
  tar(along, INNER, EAST, 3)
  paving(down, SEAM, SOUTH, compact ? 3 : 8)
  paving(down, SOUTH, NORTH, 5, () => true)
  tar(down, SEAM, SOUTH, compact ? 2 : 4)
  tar(down, SOUTH, NORTH, 3)

  // ----- frontages -----
  const move = (turn, x, z) => { const { point } = mover({ turn, at: [x, 0, z] }); return (...v) => point(v) }
  const caps = []
  // Panels no larger than the brick patch they are painted from, so the courses keep their size.
  function gable(x0, x1, z0, z1, top) {
    for (let x = x0; x < x1 - .01; x += 2.4) for (let z = z0; z < z1 - .01; z += 2.4) for (let y = -.2; y < top - .01; y += 1.9)
      caps.push([x, y, z, Math.min(x1, x + 2.4), Math.min(top, y + 1.9), Math.min(z1, z + 2.4)])
  }

  // One clean 2.8 m bay of an end wall, repeated. Brick comes from the site end, iron from the scrapyard end.
  function wall(facing, from, to, line, kind = 'brick', trees = true) {
    const count = Math.max(1, Math.round((to - from) / 2.8)), size = (to - from) / count
    const sign = kind === 'brick' ? 1 : -1, x0 = kind === 'brick' ? -13.92 : -13.89
    // s runs along the wall, t is depth behind its face. Turned, never mirrored.
    const lay = (s, y, t) => facing === 'south' ? [from + s, y, line + t] : facing === 'north' ? [to - s, y, line - t]
      : facing === 'west' ? [line + t, y, to - s] : [line - t, y, from + s]
    for (let i = 0; i < count; i++) copy('overhead', [x0, x0 + 2.8, ...(sign > 0 ? [30.95, 31.6] : [-31.6, -30.95])], (x, y, z) => {
      const s = (x - x0) / 2.8
      return lay((i + (sign > 0 ? s : 1 - s)) * size, y, sign * z - 31.06)
    }, { cut: true, high: 2.6 })
    if (trees) for (let s = 0; s + 5 <= to - from; s += 11) copy('overhead', [5.4, 11.4, 31.61, 34.5],
      (x, y, z) => lay(s + x - 5.9, y, z - 31.06))
  }

  function lots(facing, from, names) {
    const vertical = facing === 'east' || facing === 'west'
    names.split('').forEach((name, i) => {
      const { z, side } = LOTS[name], middle = from + (i + .5) * PITCH
      const box = [...(side > 0 ? [5, 16] : [-16, -5]), z - 2.92, z + 2.92]
      const turn = facing === 'south' ? (side > 0 ? 1 : 3) : side > 0 ? 3 : 1
      // On the link the road runs the way the source does, so each side takes its own shops as they stand.
      const place = vertical ? move(0, LINK, middle - z) : move(turn, middle + (turn === 1 ? z : -z), CENTRE)
      const [x, , b] = place(0, 0, 0)
      shopLots?.push([side, z, vertical ? 0 : turn, [x - LINK, 0, b - oz]])
      for (const part of ['overhead', 'fronts', 'props', 'signs']) copy(part, box, place)
    })
    // The bake has no light on party walls, so a plain gable closes each end of a row.
    const ends = [[from, names[0]], [from + names.length * PITCH, names.at(-1)]]
    for (const [at, name] of ends) {
      const { top } = LOTS[name], near = EDGE + .12, far = 13.2
      const [d0, d1] = facing === 'south' || facing === 'west' ? [near, far] : [-far, -near]
      if (vertical) gable(LINK + d0, LINK + d1, at - .08, at + .08, top)
      else gable(at - .08, at + .08, CENTRE + d0, CENTRE + d1, top)
    }
  }

  function gate(name, turn) {
    const { at: [x] } = gates[name], passage = open.includes(name)
    const sign = turn ? -1 : 1
    const keep = loop => {
      if (!passage && !compact) return true
      const inDoor = loop.every(([x, y]) => Math.abs(x) < 1.91 && y > .17 && y < 2.7) && loop.some(v => v[1] > .22)   // grille, not sill
      // In the city the real yard stands behind the grille even when locked.
      return (!passage || !inDoor) && loop.some(v => v[2] * sign < 31.92)
    }
    const box = [-5.36, 5.36, ...(sign > 0 ? [30, 35.4] : [-35.4, -30])]
    for (const part of ['overhead', 'fronts', 'signs']) copy(part, box, move(turn, x, NORTH - 31.06), { keep })
  }

  wall('south', WEST, LANE[1], NORTH, 'iron', false)
  wall('south', LANE[1], LEVEL_AT, NORTH, 'iron')
  wall('south', LEVEL_AT, -17.32, NORTH, 'iron', false)
  gate('junkyard', 2)
  wall('south', -6.68, 3, NORTH, 'iron', false)
  wall('south', 3, 15.65, NORTH, 'brick', false)
  gate('site', 0)
  wall('south', 26.35, 29, NORTH, 'brick', false)
  lots('south', 29, 'abce')
  wall('south', 51.8, 63.2, NORTH)
  lots('south', 63.2, compact ? 'dc' : 'dcfea')
  wall('south', compact ? 74.6 : 91.7, EAST, NORTH)

  wall('east', SOUTH, NORTH, WEST)
  if (!open.includes('upper')) wall('north', WEST, LANE[1], SOUTH, 'brick', false)
  wall('north', LANE[1], LEVEL_AT, SOUTH)
  wall('north', LEVEL_AT, -8.5, SOUTH)
  lots('north', -8.5, 'cba')
  wall('north', 8.6, 25.7, SOUTH)
  lots('north', 25.7, 'eafc')
  wall('north', 48.5, 60, SOUTH)
  lots('north', 60, compact ? 'd' : 'dae')
  wall('north', compact ? 65.7 : 77.1, INNER, SOUTH)

  const firstLot = SEAM + 1.35
  if (!compact) lots('east', firstLot, 'ce')
  wall('east', compact ? firstLot - .1 : 22.05, SOUTH, INNER)
  lots('west', firstLot, compact ? 'fd' : 'fdbf')
  wall('west', compact ? firstLot + 2 * PITCH : 33.45, NORTH, EAST)

  if (compact) for (const [part, x, z, a, b, w, d] of streetProps) {
    copy(part, [x-w/2-.05, x+w/2+.05, z-d/2-.05, z+d/2+.05], move(0, a-x, b-z), { high: 2 })
  }

  // Two shallow west-facing shopfronts cap the exposed sides of the bend.
  // Stop at the window reveals so their rear walls never intrude on the turn.
  if (compact) for (const [z, centre, face] of [[15.1, -12.3, 6.06], [20.7, -29.15, 5.92]]) {
    const x = 22.09 - face, dz = centre - z
    shopLots?.push([1, z, 0, [x - LINK, 0, dz - oz]])
    for (const part of ['overhead', 'fronts', 'props', 'signs', 'sidewalk'])
      copy(part, [5, face + .3, z - 2.72, z + 2.72], move(0, x, dz), { cut: true, low: .06 })
  }

  // ----- poles and their wires -----
  for (let i = 0; i < POLES.count && poleAt(i) < EAST; i++) {
    const place = move(3, poleAt(i) - 14.6, CENTRE)
    copy('overhead', [-5, -4.1, 14.2, 15], place, { high: 7.2 })
    if (i < POLES.count - 1 && poleAt(i + 1) < EAST) copy('overhead', [-4.62, -4.2, 15, 26.5], place, { low: 5 })
  }

  // ----- bare earth under the drains and behind the frontages, seen over the walls from the hilltop -----
  function earth(x0, z0, x1, z1) {
    const wide = Math.ceil((x1 - x0) / 22), deep = Math.ceil((z1 - z0) / 16)
    for (let i = 0; i < wide; i++) for (let k = 0; k < deep; k++) copy('sidewalk', [16, 26, 37.5, 45.5], (x, y, z) => [
      x0 + (i + (x - 16) / 10) * (x1 - x0) / wide, -.25, z0 + (k + (z - 37.5) / 8) * (z1 - z0) / deep
    ], { cut: true, high: -.16 })
  }
  for (const [z0, z1] of [[11, SOUTH], [NORTH, 72]]) {
    earth(WEST - 22, z0, LANE[1], z1)
    earth(LANE[1], z0, LEVEL_AT, z1)
    earth(LEVEL_AT, z0, z0 === 11 ? INNER : 130, z1)
  }
  for (const [x0, x1] of [[WEST - 22, LANE[1]], [LANE[1], LEVEL_AT], [LEVEL_AT, EAST]]) earth(x0, SOUTH, x1, NORTH)
  earth(INNER, SEAM, EAST, SOUTH)
  earth(EAST, 11, 130, NORTH)

  const result = [...made].map(([name, { positions, uvs, indices }]) => {
    const { texture, scale } = parts.find(part => part.name === name)
    return { name: 'kabadi-' + name, texture, scale, positions: Float32Array.from(positions), uvs: Float32Array.from(uvs), indices: Uint32Array.from(indices) }
  })
  // The pillar beside the lane mouth stands on the hill, so it carries its own height.
  caps.push([WEST, TOP - .2, SOUTH - .3, LANE[0], TOP + 2.58, SOUTH])
  const ends = framePart(parts, { frame: caps, patch: { part: 'fronts', wall: [43.08, .12, -5.6, 46.45, 6.6, -5.6] } })
  if (ends) result.push({ ...ends, name: 'kabadi-gables' })
  return result
}
