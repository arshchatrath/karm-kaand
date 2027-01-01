import { paintedBoxes } from './coaching-walls.js'
import { framePart } from './joins.js'

// The coaching centre stair: ground book hall, first-floor corridor and the second
// floor with the rooftop door. Coordinates are Coaching Street's own, in metres.
// Each storey has a west flight climbing +z and an east flight climbing back.
const LEVELS = [.6, 4.2, 8.025]
const TOP = LEVELS.length - 1
const WEST = 5.2, EAST = 9, REAR = 9.7
const FRONT = 5.98, HALF = 8.5 // landing edges, shared by every flight but the last
const SOUTH = 4.66 // front landing meets the back of classroom B
const RISERS = 10, SLAB = .2
const MID = (FRONT + HALF) / 2
const RAIL = [7.05, 7.12]
const CENTRE = (RAIL[0] + RAIL[1]) / 2
const HALL_BACK = 7.4, SIDE = 1.5, CORRIDOR_FRONT = -7.2
// The second-floor stair head: outer x 5.2..9, z 5.8..9.9, rooftop door z 7..7.95.
const HEAD = 5.8, ROOF_DOOR = [7, 7.95], ROOF_SLAB = 8

const rise = storey => (LEVELS[storey + 1] - LEVELS[storey]) / (2 * RISERS)
const half = storey => LEVELS[storey] + RISERS * rise(storey)
// The last flight is tighter so its landing fits inside the stair head.
const returning = storey => storey === TOP - 1 ? { from: 8.95, going: .25 } : { from: HALF, going: .28 }

const up = (storey, z) => LEVELS[storey] + rise(storey) *
  Math.max(0, Math.min(RISERS, 1 + Math.floor((z - FRONT) / .28 + 1e-9)))
function back(storey, z) {
  const { from, going } = returning(storey)
  return half(storey) + rise(storey) * Math.max(0, Math.min(RISERS, 1 + Math.floor((from - z) / going + 1e-9)))
}

/** Floor index: even numbers are the storeys (0 ground, 2 first floor, 4 rooftop door),
 * odd numbers the half landings between them. Returns undefined where the stair has no say. */
export function stairHeight(x, z, floor = 0) {
  const storey = Math.floor(floor / 2)
  const inWell = x >= WEST && x <= EAST && z >= FRONT && z <= REAR
  if (!inWell) return floor === 0 ? undefined : floor % 2 && x >= CENTRE ? LEVELS[storey + 1] : LEVELS[storey]
  if (x < CENTRE) return storey === TOP ? LEVELS[TOP] : up(storey, z)
  if (floor % 2) return back(storey, z)
  return storey ? back(storey - 1, z) : LEVELS[0]
}

/** Call after every move. The floors change half way along a flight, where both agree on the height. */
export function nextStairFloor(floor, x, z) {
  if (x < WEST || x > EAST || z < FRONT || z > REAR) return floor
  const west = x < CENTRE
  if (floor % 2) return z >= MID ? floor : west ? floor - 1 : floor + 1
  if (z < MID) return floor
  if (west) return floor < 2 * TOP ? floor + 1 : floor
  return floor ? floor - 1 : floor
}

const solid = (x0, z0, x1, z1) => [(x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0]
const divider = (z0 = FRONT, z1 = HALF) => solid(RAIL[0], z0, RAIL[1], z1)

/** Upper floors in the shape levels3d.js takes. The ground entry keeps the street's own obstacles. */
export function stairFloors(walk) {
  const pad = .22 // canWalk pads obstacles, not the walk rectangle
  return Array.from({ length: 2 * TOP + 1 }, (_, floor) => {
    const storey = Math.floor(floor / 2)
    if (floor === 0) return { y: 0, walk } // terrain.js adds the street's own height here
    const y = floor % 2 ? half(storey) : LEVELS[storey]
    const well = [WEST + pad, EAST - pad, SOUTH + pad, REAR - pad]
    if (floor === 2) return { y, walk: [-SIDE + pad, EAST - pad, CORRIDOR_FRONT + pad, REAR - pad], obstacles: [
      solid(SIDE, CORRIDOR_FRONT, EAST, SOUTH), // classroom B
      solid(-SIDE, HALL_BACK, WEST, REAR),
      solid(WEST - .14, FRONT, WEST, HALL_BACK),
      divider()
    ] }
    if (floor === 2 * TOP) return { y, walk: [WEST, EAST - .2 - pad, HEAD + .2 + pad, REAR - pad], obstacles: [
      solid(WEST, HEAD, WEST + .2, ROOF_DOOR[0]),
      solid(WEST, ROOF_DOOR[1], RAIL[1], REAR), // guard at the slab edge, and the open well behind it
      divider(6.95, 8.75)
    ] }
    return { y, walk: well, obstacles: [floor === 2 * TOP - 1 ? divider(FRONT, 8.75) : divider()] }
  })
}

/** Run after coachingBounds. Opens the stairwell on the ground floor and seals round it. */
export function openStairBounds(data) {
  const [west, east, south, north] = data.walk, back = Math.max(north, REAR), eps = .001
  data.obstacles = data.obstacles.filter(([x, z, w, d]) =>
    !(x + w / 2 > WEST + eps && x - w / 2 < EAST - eps && z + d / 2 > 5.62 + eps && z - d / 2 < REAR - eps))
  data.obstacles.push(
    solid(Math.max(west, -25.7), 6, WEST, back + .1),
    solid(EAST, 3, east, back + .1),
    solid(WEST, REAR, EAST, back + .1),
    solid(RAIL[0], FRONT, EAST, HALF), // store under the return flight
  )
  data.walk = [west, east, south, back]
}

/** at: middle of the closed leaf. stand: clear spot in the corridor. yaw faces the door. */
export const classroomDoors = [
  { name: 'A', floor: 2, at: [-1.57, 3.1], stand: [-.85, 3.1], yaw: -Math.PI / 2 },
  { name: 'B', floor: 2, at: [1.57, -6.2], stand: [.85, -6.2], yaw: Math.PI / 2 }
]
export const roofDoor = { floor: 2 * TOP, at: [5.3, 7.475], stand: [6, 7.475], yaw: -Math.PI / 2 }

// Drop the one-flight placeholder that coaching-interior.js draws. Its boxes come
// from framePart, 24 vertices and 24 triangles each. Harmless once they are deleted there.
function clearPlaceholder(parts) {
  for (const part of parts) {
    const { positions: p, indices } = part
    const boxes = /^arcade-(plaster|dado|timber|stone|trim)$/.test(part.name)
    if (!boxes && !/^arcade-(shelves|books)$/.test(part.name)) continue
    const size = boxes ? 72 : 3, kept = []
    for (let i = 0; i < indices.length; i += size) {
      const chunk = indices.slice(i, i + size), lo = [Infinity, Infinity, Infinity], hi = lo.map(n => -n)
      for (const v of chunk) for (let k = 0; k < 3; k++) {
        lo[k] = Math.min(lo[k], p[3 * v + k])
        hi[k] = Math.max(hi[k], p[3 * v + k])
      }
      if (hi[0] > 5.21 && lo[0] < 8.99 && hi[1] > .62 && hi[2] > 5.63) continue
      kept.push(...chunk)
    }
    part.indices = Uint32Array.from(kept)
  }
}

// framePart draws upright boxes. A sloping piece is a box sheared along z.
function shear(part, slopes) {
  slopes.forEach((slope, box) => {
    if (!slope) return
    const z0 = part.positions[box * 72 + 2]
    let start = z0
    for (let i = 0; i < 24; i++) start = Math.min(start, part.positions[(box * 24 + i) * 3 + 2])
    for (let i = 0; i < 24; i++) {
      const v = (box * 24 + i) * 3
      part.positions[v + 1] += (part.positions[v + 2] - start) * slope
    }
  })
}

/** Run after extendCoachingStreet. Adds the stair parts. */
export function extendCoachingStairs(data) {
  const signs = data.parts.find(({ name }) => name === 'signs')
  if (!signs || !data.parts.some(({ name }) => name === 'rows')) return // ground-only fixture
  clearPlaceholder(data.parts)

  const plaster = [], stone = [], trim = [], timber = [], dado = []
  const box = (list, x0, y0, z0, x1, y1, z1, slope = 0) => list.push({ box: [x0, y0, z0, x1, y1, z1], slope })

  // Ground ceiling, now stopping at the well, and the walls it no longer covers.
  box(plaster, -.35, 3.8, 3, WEST, 3.95, 6)
  box(plaster, WEST, 3.8, 3, EAST, 3.95, FRONT)
  box(plaster, 8.78, 3.53, 3, 8.93, 3.8, 5.62)
  box(plaster, WEST - .14, .59, 9.28, WEST, 3.95, REAR + .1)
  box(plaster, EAST, .59, 9.28, EAST + .16, 3.95, REAR + .1)
  box(plaster, WEST, .59, REAR, EAST, 3.95, REAR + .1)
  // Close the space under the first return flight.
  box(plaster, RAIL[1] - .01, .6, FRONT, EAST, 3.8, FRONT + .08)
  box(plaster, RAIL[0], .6, FRONT, RAIL[1], 2.2, HALF)

  function flight(storey, west) {
    const step = rise(storey), y = west ? LEVELS[storey] : half(storey)
    const { from, going } = west ? { from: FRONT, going: .28 } : returning(storey)
    const dir = west ? 1 : -1, slope = dir * step / going
    const end = from + dir * going * (RISERS - 1), z0 = Math.min(from, end), z1 = Math.max(from, end)
    const [x0, x1] = west ? [WEST, RAIL[0]] : [RAIL[1], EAST]
    // Height of the line under the steps at the lower-z end of the flight.
    const low = west ? y : y + step * (RISERS - 1)
    for (let i = 0; i < RISERS - 1; i++) {
      const a = from + dir * going * i, b = a + dir * going
      box(stone, x0, y + step * i, Math.min(a, b), x1, y + step * (i + 1), Math.max(a, b))
    }
    if (storey || !west) box(stone, x0 + .01, low - .17, z0, x1 - .01, low + .01, z1, slope) // waist slab, set in from the step ends
    const rail = west ? RAIL[0] - .01 : RAIL[1] - .02
    const base = low + step // nosing line
    // The roof landing is narrow, so its rail and divider stop one tread short of it.
    const short = !west && storey === TOP - 1 ? 1 : 0, r0 = z0 + short * going, r = base - short * step
    box(trim, rail, r + .88, r0, rail + .03, r + .93, z1, slope)
    box(trim, rail, r + .46, r0, rail + .03, r + .49, z1, slope)
    for (let i = 0; i < RISERS - 1 - short; i += 2) {
      const z = from + dir * going * (i + .5)
      box(trim, rail + .005, y + step * (i + 1), z - .015, rail + .025, y + step * (i + 1.5) + .9, z + .015)
    }
    // Teal dado on the outer wall, following the slope like the hall's.
    const [d0, d1] = west ? [WEST, WEST + .025] : [EAST - .025, EAST - .005]
    box(dado, d0, low, z0, d1, base + .87, z1, slope)
    box(trim, west ? d0 : d0 - .02, base + .86, z0, west ? d1 + .02 : d1, base + .92, z1, slope)
  }

  for (let storey = 0; storey < TOP; storey++) {
    flight(storey, true)
    flight(storey, false)
    const mid = half(storey), { from } = returning(storey)
    // Newel posts where the two rails turn at each landing.
    box(trim, RAIL[0], LEVELS[storey], FRONT - .07, RAIL[1], LEVELS[storey] + 1.15, FRONT)
    box(trim, RAIL[0], mid, HALF, RAIL[1], mid + 1.15, HALF + .07)
    // Rear half landing. The last return flight starts further back.
    box(stone, WEST, mid - SLAB, HALF, from > HALF ? CENTRE : EAST, mid, REAR)
    if (from > HALF) box(stone, CENTRE, mid - SLAB, from, EAST, mid, REAR)
    box(dado, WEST, mid, REAR - .025, EAST, mid + .87, REAR)
    box(trim, WEST, mid + .86, REAR - .045, EAST, mid + .92, REAR)

    if (!storey) continue
    const y = LEVELS[storey], bottom = storey === 1 ? 3.95 : y - SLAB, top = LEVELS[storey + 1] - SLAB
    box(stone, WEST - .02, bottom, SOUTH - .09, EAST, y, FRONT)
    box(plaster, EAST, bottom, SOUTH - .09, EAST + .16, top, REAR + .1)
    box(plaster, WEST, bottom, REAR, EAST, top, REAR + .1)
    box(plaster, WEST - .14, bottom, FRONT, WEST, top, REAR + .1)
  }

  // The visible part of the under-stair wall, which the first waist slab does not reach.
  box(dado, RAIL[1], .61, FRONT - .025, EAST, 1.48, FRONT)
  box(trim, RAIL[1], 1.46, FRONT - .045, EAST, 1.53, FRONT)

  // First floor: rear hall, then the corridor between the two classroom shells.
  const y = LEVELS[1], ceiling = LEVELS[2] - SLAB, [doorA, doorB] = classroomDoors
  const outer = SIDE + .13, front = CORRIDOR_FRONT - .1
  box(stone, -outer, 3.95, SOUTH - .09, WEST - .02, y, HALL_BACK + .1)
  box(stone, -outer, 3.95, front, outer, y, SOUTH - .09)
  box(plaster, -outer, ceiling, SOUTH - .09, WEST, ceiling + SLAB, HALL_BACK + .1)
  box(plaster, -outer, ceiling, front, outer, ceiling + SLAB, SOUTH - .09)
  box(plaster, -SIDE, y, HALL_BACK, WEST - .14, ceiling, HALL_BACK + .1)
  box(plaster, SIDE, y, SOUTH - .09, EAST, ceiling, SOUTH)
  box(plaster, -SIDE, y, front, SIDE, ceiling, CORRIDOR_FRONT)
  for (const z of [-5, -2, 1, SOUTH - .15]) box(plaster, -SIDE, ceiling - .27, z, SIDE, ceiling, z + .15)
  box(plaster, WEST - .15, ceiling - .27, SOUTH, WEST, ceiling, FRONT)
  for (const [side, z, z0, z1] of [[-1, doorA.at[1], front, HALL_BACK + .1], [1, doorB.at[1], front, SOUTH - .09]]) {
    const across = (list, d0, y0, a, d1, y1, b) =>
      box(list, Math.min(side * d0, side * d1), y0, a, Math.max(side * d0, side * d1), y1, b)
    const a = z - .53, b = z + .53
    across(plaster, SIDE, y, z0, outer, ceiling, a)
    across(plaster, SIDE, y, b, outer, ceiling, z1)
    across(plaster, SIDE, y + 2.18, a, outer, ceiling, b)
    across(timber, 1.55, y, a, 1.59, y + 2.18, b) // closed leaf, set back in the opening
    across(trim, SIDE - .03, y, a - .07, SIDE, y + 2.25, a)
    across(trim, SIDE - .03, y, b, SIDE, y + 2.25, b + .07)
    across(trim, SIDE - .03, y + 2.18, a, SIDE, y + 2.25, b)
    across(trim, 1.51, y + 1, a + .1, 1.55, y + 1.04, a + .3) // handle
    const inner0 = CORRIDOR_FRONT, inner1 = side < 0 ? HALL_BACK : SOUTH
    for (const [c, d] of [[inner0, a - .07], [b + .07, inner1]]) {
      across(dado, SIDE - .025, y, c, SIDE, y + .87, d)
      across(trim, SIDE - .045, y + .87, c, SIDE, y + .92, d)
    }
  }
  for (const [x0, x1, z0, z1] of [[-SIDE, WEST - .14, HALL_BACK - .025, HALL_BACK], [SIDE, EAST, SOUTH, SOUTH + .025],
    [-SIDE, SIDE, CORRIDOR_FRONT, CORRIDOR_FRONT + .025], [WEST - .165, WEST - .14, FRONT, HALL_BACK]]) {
    box(dado, x0, y, z0, x1, y + .87, z1)
    box(trim, x0, y + .87, z0, x1, y + .92, z1)
  }

  // Second floor: arrival strip, a slab to the rooftop door, and a guard on its open edge.
  const roof = LEVELS[TOP]
  box(stone, WEST, roof - SLAB, SOUTH - .09, EAST, roof, 6.7)
  box(stone, WEST + .01, roof - SLAB + .01, 6.7, RAIL[0], roof, ROOF_SLAB)
  for (const h of [.46, .88]) {
    box(trim, WEST + .2, roof + h, ROOF_SLAB - .03, RAIL[0], roof + h + .05, ROOF_SLAB)
    box(trim, RAIL[0] - .03, roof + h, 6.95, RAIL[0], roof + h + .05, ROOF_SLAB)
  }
  for (const [x, z] of [[6.2, 7.97], [7.02, 7.97]]) box(trim, x, roof, z, x + .03, roof + .93, z + .03)
  box(trim, RAIL[0], roof - SLAB, 6.95, RAIL[1], roof + 1.15, 7.02)
  // Stair head walls, so the arrival is closed from inside.
  const sky = roof + 2.55
  // Rooftop door, shut: a steel leaf (doorLeaf below) in a wooden frame.
  const jamb = .06
  for (const [z0, z1] of [[ROOF_DOOR[0], ROOF_DOOR[0] + jamb], [ROOF_DOOR[1] - jamb, ROOF_DOOR[1]]])
    box(timber, WEST + .08, roof, z0, WEST + .22, roof + 2.1, z1)
  box(timber, WEST + .08, roof + 2.04, ROOF_DOOR[0] + jamb, WEST + .22, roof + 2.1, ROOF_DOOR[1] - jamb)
  box(plaster, WEST, roof, HEAD, WEST + .2, sky, ROOF_DOOR[0])
  box(plaster, WEST, roof - SLAB, ROOF_DOOR[1], WEST + .2, sky, REAR)
  box(plaster, WEST, roof + 2.1, ROOF_DOOR[0], WEST + .2, sky, ROOF_DOOR[1])
  box(plaster, WEST + .2, roof, HEAD, EAST, sky, HEAD + .2)
  box(plaster, EAST - .2, roof, HEAD + .2, EAST, sky, REAR)
  box(plaster, WEST, roof - SLAB, REAR, EAST, sky, REAR + .2)
  box(plaster, WEST, sky, HEAD, EAST, sky + .13, REAR + .2)

  box(dado, EAST - .225, roof, HEAD + .2, EAST - .2, roof + .87, REAR)
  box(dado, WEST + .2, roof, HEAD + .2, EAST - .2, roof + .87, HEAD + .225)

  // Walls take the room's paint; the rest keeps the hall's patches and brightness.
  const added = []
  for (const [name, list, wall, dim] of [
    ['stairs-timber', timber, [-18.942, 5.124, -8, -16.172, 6.542], .66],
    ['stairs-stone', stone, [-23.7, 15.2, -32.97, -9.3, 16.25], .72],
    ['stairs-trim', trim, [-7.2, 8.1, -36, -4.8, 10.5], .65]
  ]) {
    const part = framePart(data.parts, { frame: list.map(({ box }) => box), patch: { part: 'rows', wall } })
    shear(part, list.map(({ slope }) => slope))
    added.push({ ...part, name, scale: part.scale * dim })
  }
  for (const [name, list, paint] of [['stairs-plaster', plaster, 'cream'], ['stairs-dado', dado, 'teal']]) {
    const part = paintedBoxes(paint, name, list.map(({ box }) => box))
    shear(part, list.map(({ slope }) => slope))
    added.push(part)
  }
  added.push(doorLeaf(roof, ROOF_DOOR[0] + .06, ROOF_DOOR[1] - .06))
  added.push(tubes(signs, [[0, -5.6, ceiling], [0, -.5, ceiling], [0, 3.2, ceiling], [2.6, 6, ceiling],
    ...LEVELS.slice(2).map(level => [7.1, 5.3, level - SLAB]), [7.6, 9.1, sky]]))
  data.parts.push(...added)
}

// One picture of a whole door (tools/stair_door.py), facing east into the stair head, handle to the north.
function doorLeaf(foot, z0, z1) {
  const x = WEST + .12, head = foot + 2.04
  return { name: 'stairs-door', texture: 'stairs-door.webp', scale: .3,
    positions: Float32Array.from([x, foot, z0, x, foot, z1, x, head, z1, x, head, z0]),
    uvs: Float32Array.from([0, 0, 1, 0, 1, 1, 0, 1]), indices: Uint32Array.from([0, 1, 2, 0, 2, 3]) }
}

// Repeat the shop's own ceiling tube, hung just under each ceiling.
function tubes({ positions: p, uvs, indices, texture, scale }, places) {
  const inside = v => p[3*v] > -9.62 && p[3*v] < -8.38 && p[3*v+1] > 3.12 && p[3*v+1] < 3.21 && p[3*v+2] > -8.29 && p[3*v+2] < -8.2
  const source = []
  for (let i = 0; i < indices.length; i += 3) if ([0, 1, 2].every(k => inside(indices[i + k]))) source.push(...indices.slice(i, i + 3))
  const out = { positions: [], uvs: [], indices: [] }
  for (const [x, z, y] of places) for (const v of source) {
    out.indices.push(out.positions.length / 3)
    out.positions.push(p[3*v] + 9 + x, p[3*v+1] - 3.2 + y - .02, p[3*v+2] + 8.25 + z)
    out.uvs.push(uvs[2*v], uvs[2*v+1])
  }
  return { name: 'stairs-lamps', texture, scale, positions: Float32Array.from(out.positions),
    uvs: Float32Array.from(out.uvs), indices: Uint32Array.from(out.indices) }
}
