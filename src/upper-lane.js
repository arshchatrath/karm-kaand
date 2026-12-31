import { framePart } from './joins.js'
import { vijayStairHeight } from './vijay-stairs.js'

// Upper Lane, the western link of the connected city, in Coaching Street's own metres.
// It passes the pink door at the head of the blue-chair stair. South of it two flights go down
// to the pavement at the street's west end; north of it the lane runs up to Kabadi Road.
// Everything is cut from the two daytime bakes, so it needs no texture of its own.
const WEST = -45.6, EAST = -42.2 // wall faces
const FOOT = -8, HEAD = -2 // the flights down to Coaching Street
const PINK = [6.9, 10.92] // outer faces of the two walls beside the landing
const END = 28.1 // south edge of Kabadi Road, which owns the corner at (-44, 34)
const PAVING = .15, LEVEL = 3.41, LIFT = LEVEL - PAVING
const STREET_WEST = -51.5

/** The edge shared with kabadi-road.js, as its connections.upper gives it. yaw faces out of the lane. */
export const kabadiSeam = { at: [(WEST + EAST) / 2, END], y: LEVEL, yaw: 0, span: [WEST, EAST] }

/** Height of the lane and its steps. Undefined where Upper Lane has no say. */
export function upperLaneHeight(x, z) {
  if (x < WEST || x > EAST || z < FOOT || z > END) return undefined
  return z >= HEAD ? LEVEL : PAVING + vijayStairHeight(9 + z - FOOT)
}

const solid = (x0, z0, x1, z1) => [(x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0]
const same = (a, b) => a.every((n, i) => n === b[i])
// The join's own blocks that stand across the new route.
const replaced = [[-32.3, -15.9, 7.5, 20.2], [-40.4, -12.5, 8.7, 39.7], [-43.2, 10.52, 2.2, .48]]

/** Opens the street's west end and the lane. Run on the joined floor, after coachingBounds and openStairBounds
 * and before stairFloors. Does nothing without the daytime Vijay Nagar join, so its story gate still decides.
 * kabadi: Kabadi Road is there to walk on to. Otherwise the lane ends at a house. */
export function openUpperLaneBounds(data, { kabadi = false } = {}) {
  if (data.join?.to !== 'basti') return false
  if (!replaced.every(box => data.obstacles.some(other => same(box, other)))) throw new Error('Upper Lane: the street join has changed')
  const [, east, south, north] = data.walk, back = north + .22 // canWalk pads obstacles, not the walk rectangle
  data.obstacles = data.obstacles.filter(box => !replaced.some(gone => same(gone, box)))
  data.obstacles.push(
    solid(-36.05, -8.2, -28.55, -5.8), // shops along the pavement
    solid(EAST - .25, -8.2, -36.05, 7.35), // houses between the lane and Vijay Nagar
    solid(STREET_WEST - 1, -8.2, WEST + .25, END), // houses on the lane's west side
    solid(WEST, PINK[0], -44.4, PINK[1]), // the pink house
    solid(EAST - .25, PINK[1], EAST, END), // doorsteps on the east side
    solid(EAST, back, east + 1, END) // everything behind them
  )
  data.walk = [STREET_WEST, east, south, kabadi ? END : END - .55]
  data.join = { ...data.join, cameraWalls: upperLaneCameraWalls(data.join.cameraWalls) }
  return true
}

/** The join's camera lines, with the two beside the landing stopped short of the lane. */
export function upperLaneCameraWalls(walls) {
  return walls.map(([x0, z0, x1, z1]) => z0 === z1 && x1 < EAST ? [x0, z0, EAST, z1] : [x0, z0, x1, z1])
}

// Both walls beside the landing, from the paving up. The jambs below cover their hollow ends.
const openings = [[-44.3, LEVEL + .002, 6.8, EAST - .05, 6.6, 7.4], [-44.3, LEVEL + .002, 10.3, EAST - .05, 6.6, 11]]

/** Triangles of `names` clipped to a box and set down by `place`, which must not mirror them.
 * least: triangles smaller than this every way are left out. */
function carve(out, parts, names, box, place, least = 0) {
  for (const name of names) {
    const part = parts.find(part => part.name === name)
    if (!part) throw new Error('Upper Lane: no part called ' + name)
    const { positions: p, uvs, indices } = part
    const target = out.get(part.texture) ?? { name: 'upper-lane-' + name, texture: part.texture, scale: part.scale, positions: [], uvs: [], indices: [] }
    out.set(part.texture, target)
    const kept = new Map()
    const add = v => {
      target.positions.push(...place(v[0], v[1], v[2]))
      target.uvs.push(v[3], v[4])
      return target.positions.length / 3 - 1
    }
    for (let i = 0; i < indices.length; i += 3) {
      let outside = false
      for (let a = 0; a < 3 && !outside; a++) {
        const u = p[indices[i] * 3 + a], v = p[indices[i + 1] * 3 + a], w = p[indices[i + 2] * 3 + a]
        outside = (u <= box[a] && v <= box[a] && w <= box[a]) || (u >= box[a + 3] && v >= box[a + 3] && w >= box[a + 3])
      }
      if (outside) continue
      const ids = [indices[i], indices[i + 1], indices[i + 2]]
      let shape = ids.map(v => [p[v * 3], p[v * 3 + 1], p[v * 3 + 2], uvs[v * 2], uvs[v * 2 + 1]])
      if ([0, 1, 2].every(a => Math.max(...shape.map(v => v[a])) - Math.min(...shape.map(v => v[a])) < least)) continue
      if (shape.every(v => [0, 1, 2].every(a => v[a] >= box[a] && v[a] <= box[a + 3]))) {
        for (const [k, id] of ids.entries()) {
          if (!kept.has(id)) kept.set(id, add(shape[k]))
          target.indices.push(kept.get(id))
        }
        continue
      }
      for (let a = 0; a < 3; a++) for (const [edge, sign] of [[box[a], 1], [box[a + 3], -1]]) {
        shape = shape.flatMap((v, k) => {
          const next = shape[(k + 1) % shape.length], d = (v[a] - edge) * sign, e = (next[a] - edge) * sign
          const cross = d * e < 0 ? [v.map((n, j) => n + (next[j] - n) * d / (d - e))] : []
          return d >= 0 ? [v, ...cross] : cross
        })
      }
      if (shape.length < 3) continue
      const first = shape.map(add)[0]
      for (let k = 1; k + 1 < shape.length; k++) target.indices.push(first, first + k, first + k + 1)
    }
  }
}

const finish = out => [...out.values()].map(part => ({ ...part, positions: Float32Array.from(part.positions),
  uvs: Float32Array.from(part.uvs), indices: Uint32Array.from(part.indices) }))

// House fronts of Vijay Nagar, once moved into the street: [wall face x, which way it looks, z from, z to].
const houses = {
  white: [-28.53, 1, -5.78, -2.78], yellow: [-28.53, 1, .22, 3.22],
  blue: [-25.75, -1, -10.42, -7.42], tin: [-25.75, -1, -4.42, -1.42], grey: [-25.75, -1, -1.42, 1.58],
  low: [-25.75, -1, 1.58, 4.58], pink: [-25.75, -1, 4.58, 7.58], brick: [-25.75, -1, 7.58, 10.58]
}

/** Adds the lane, its houses and the steps to Vijay Nagar's parts, and opens the walls beside the landing.
 * Run on the guest after its positions are moved and its trim is set, and after restoreVijayStairs. Give kabadi the same value as above. */
export function extendUpperLane(data, { kabadi = false } = {}) {
  const out = new Map(), { parts } = data
  function row(names, face, look, from, to) {
    const long = (to - from) / names.length
    names.forEach((name, i) => {
      const [wall, looks, z0, z1] = houses[name], turn = looks === look ? 1 : -1, stretch = long / (z1 - z0)
      const start = from + i * long
      const box = looks > 0 ? [wall - .3, .16, z0, wall + .33, 9, z1] : [wall - .33, .16, z0, wall + .3, 9, z1]
      carve(out, parts, ['east', looks > 0 ? 'north' : 'south', 'lane'], box,
        (x, y, z) => [face + turn * (x - wall), y + LIFT, start + (turn > 0 ? z - z0 : z1 - z) * stretch], .1)
    })
  }
  row(['pink', 'white', 'brick'], WEST, 1, HEAD, PINK[0])
  row(['brick', 'yellow', 'blue', 'grey', 'white', 'pink'], WEST, 1, PINK[1], END)
  row(['blue', 'low', 'pink'], EAST, -1, HEAD, PINK[0])
  row(['pink', 'grey', 'brick', 'blue', 'tin', 'blue'], EAST, -1, PINK[1], END)

  // Side walls of the pink house, and the house at the end of a closed lane.
  const [wall, , z0] = houses.pink
  const wide = -44.5 - WEST
  carve(out, parts, ['east', 'south'], [wall - .05, .16, z0, wall + .3, 7, z0 + wide], (x, y, z) => [WEST + z0 + wide - z, y + LIFT, PINK[0] + x - wall])
  carve(out, parts, ['east', 'south'], [wall - .05, .16, z0, wall + .3, 7, z0 + wide], (x, y, z) => [WEST + z - z0, y + LIFT, PINK[1] + wall - x])
  if (!kabadi) carve(out, parts, ['east', 'south'], [wall - .33, .16, z0, wall + .3, 9, z0 + 3], (x, y, z) => [WEST + z0 + 3 - z, y + LIFT, END + x - wall], .1)

  // Paving. The lane's own is 2.5 m wide, so it is laid wider here and runs under the walls.
  const across = x => WEST - .1 + (x + 28.55) * (EAST - WEST + .2) / 2.5
  const pave = (z0, z1, to, end) => carve(out, parts, ['ground'], [-28.55, .1, z0, -26.05, .2, z1],
    (x, y, z) => [across(x), y + LIFT, to + (z - z0) * (end - to) / (z1 - z0)])
  pave(-7.4, 1.8, HEAD, 7.18)
  pave(-7.4, 6.8, 10.5, END)

  // The two flights, turned to climb north and widened to the lane.
  carve(out, parts, ['east'], [-42.16, .1, 7.36, -36.14, 3.42, 9.2],
    (x, y, z) => [WEST + (z - 7.36) * (EAST - WEST) / 1.84, y, FOOT - 36.15 - x])

  const added = finish(out)
  // The end house's stone ledge runs through the Kabadi Road sign (upper-passage.js): take its front off.
  if (!kabadi) for (const part of added) if (part.name === 'upper-lane-south') part.cuts = [[-44.9, 5.69, 27.6, -43.3, 5.8, 28.05]]
  for (const part of parts) if (part.name === 'east') part.cuts = [...part.cuts ?? [], ...openings]
  parts.push(...added)
  return added
}

/** Adds the buildings either side of the steps and the closed corner across the road, from the street's own rows.
 * Run on the host after its join's cuts are set. */
export function extendUpperStreet(data, { kabadi = false } = {}) {
  const out = new Map(), { parts } = data, rows = ['rows', 'signs', 'shopfront']
  // The south row's end, turned to face the road, west of the steps.
  carve(out, parts, rows, [-30.4, .01, -34.4, -24, 16, -31.6], (x, y, z) => [-24 - 52 - x, y, -41 - z])
  // The north row's plain end, between the steps and the first shop.
  carve(out, parts, ['rows'], [-23.95, 2.85, -9, -22.72, 16, -7.7], (x, y, z) => [EAST + x + 23.95, y, z])
  // The north row again, across the road.
  carve(out, parts, rows, [-34, .01, -9.6, -23, 16, -6.6], (x, y, z) => [-41 - 34 - x, y, -41 - z])
  // Upper floors of the west row along the steps.
  const long = HEAD - FOOT
  carve(out, parts, ['rows'], [-52.4, 2.85, -12.5, -51.5, 14.2, -7.9], (x, y, z) => [WEST + x + 52, y, FOOT + (z + 12.5) * long / 4.6])
  carve(out, parts, ['rows'], [-52.4, 2.85, -36.2, -51.5, 14.2, -32.1], (x, y, z) => [EAST - 52 - x, y, HEAD - (z + 36.2) * long / 4.1])
  const added = finish(out)
  // Flat render on the west row's stair head, the most even patch in the street's paint.
  const patch = { part: 'rows', wall: [-57.6, 14.2, -16.23, -54.2, 16.7, -16.23] }
  const plain = framePart(parts, { patch, frame: [
    // Under the side walls of the steps, and the pier beside the first shop.
    [WEST - .3, 0, FOOT + .1, WEST, 2.86, HEAD], [EAST, 0, FOOT + .1, EAST + .3, 2.86, HEAD], [EAST, 0, -8.05, -40.95, 2.86, -7.7],
    // Hollow ends of the walls cut open beside the landing.
    ...[[6.88, 7.35], [10.36, 10.94]].flatMap(([z0, z1]) => [[-44.52, LEVEL, z0, -44.27, 6.37, z1], [EAST - .08, LEVEL, z0, EAST + .02, 6.37, z1]])
  ] })
  // The bakes left out what nobody could see. These stand behind window openings and joints, so none shows the sky.
  const backs = framePart(parts, { patch, frame: [
    [WEST - .8, 3.2, HEAD, WEST - .36, 6.6, PINK[0]], [WEST - .8, 3.2, PINK[1], WEST - .36, 6.6, END],
    [EAST + .36, 3.2, HEAD, EAST + .8, 6.6, PINK[0]], [EAST + .36, 3.2, PINK[1], EAST + .8, 6.6, END],
    ...kabadi ? [] : [[WEST - .4, 3.2, END + .36, EAST + .4, 6.6, END + .8]],
    [WEST - .9, 2.85, FOOT + .7, WEST - .55, 13.4, HEAD], [EAST + .55, 2.85, FOOT + .7, EAST + .9, 13.4, HEAD],
    [-52, 0, -6.5, WEST - .3, 2.85, -6.4], [-41, 0, -6.5, -29, 2.85, -6.4], [-52, 0, -34.6, -23, 2.85, -34.5], // shops
    [-52, 2.85, -7.3, WEST - .55, 12.6, -7.2], [EAST + .55, 2.85, -7.3, -23, 12.6, -7.2], // floors above them
    [-52, 2.85, -33.9, -24, 12.6, -33.8], [-52.8, 2.85, -40, -52.7, 12.6, HEAD], [-53.5, 0, -40, -53.4, 2.85, HEAD]
  ] })
  if (!plain || !backs) throw new Error('Upper Lane: the plain wall patch has moved')
  added.push({ ...plain, name: 'upper-lane-plain', scale: plain.scale * .35 }, { ...backs, name: 'upper-lane-backs', scale: backs.scale * .25 })
  parts.push(...added)
  return added
}
