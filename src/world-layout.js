import { mover } from './joins.js'
import { gates } from './kabadi-road.js'

// The standalone station keeps its old local exits. Only the connected city
// omits the repeated frontage between the two northern junctions.
const stationOrigin = [76, 0, -9]
const road = mover({ turn: 0, at: stationOrigin })
const rectangle = (x, z, width, depth) => [x - width / 2, x + width / 2, z - depth / 2, z + depth / 2]

// Coordinates are measured in the street frame. Each approach ends at the room threshold.
const rooms = {
  house:  { front: [-27,  7.05], threshold: [-2.95, -3.54], turn: 0, rear:  10.75, width: 1.18 },
  office: { front: [ 20,  7.05], threshold: [-14.75, 0],   turn: 1, rear:  18.4, width: 1.9 },
  hall:   { front: [-20, -7.05], threshold: [0, -12.05],   turn: 2, rear: -18.4, width: 2.9 },
  studio: { front: [ 27, -7.05], threshold: [0, -16.8],    turn: 2, rear: -18.4, width: 2.5 },
}

// The floor each interior covers, [left, right, back, front] in Station Road's own metres.
// The road's backdrop stands on the same ground, so it is cut away there.
export const interiors = {
  house:  [-28, -13.9, rooms.house.rear, rooms.house.rear + 7.2],
  office: [10.2, 31.8, 18.4, 48],
  hall:   [-26.9, -13.1, -40.4, -18.4],
  studio: [19, 35, -43, -18.4],
}

function roomPlacement({ front, threshold, turn, rear, width }) {
  const [x] = front
  const [a, b] = mover({ turn, at: [0, 0, 0] }).flat(...threshold)
  const point = road.flat(x, rear)
  return {
    turn, at: [point[0] - a, .105, point[1] - b],
    mouth: road.flat(...front), bore: rectangle(x, (front[1] + rear) / 2, width, Math.abs(front[1] - rear) + .6)
  }
}

export const sections = {
  street: { turn: 0, at: [0, 0, 0], centre: [-10, -12], preload: 72, retain: 83 },
  road: { turn: 0, at: stationOrigin, centre: [55, 1], preload: 120, retain: 130 },
  junkyard: { ...gates.junkyard.place, exterior: true, centre: gates.junkyard.at, preload: 44, retain: 54 },
  site: { ...gates.site.place, exterior: true, centre: gates.site.at, preload: 44, retain: 54 },
  ...Object.fromEntries(Object.entries(rooms).map(([id, layout]) => [id, {
    ...roomPlacement(layout), centre: road.flat(...layout.front), preload: 32, retain: 48
  }]))
}

// One full-width turn north beside the hall. The three rectangles share edges.
export const bendRoute = [[28, -21], [28, stationOrigin[2]]]
const radius = 4.36
const [[turn, lower], [, upper]] = bendRoute
export const eastApproach = [21.2, turn + radius, lower - radius, lower + radius]
export const eastLink = [
  eastApproach,
  [turn - radius, turn + radius, lower + radius, upper - radius],
  [turn - radius, stationOrigin[0] - 41.3, upper - radius, upper + radius]
]
// Across the clear ground floor aisle. The north side of the den is divided
// by a stair flight, which would strand a walker inside the western wall.
export const yardPassage = [2.45, 6.1, 43.46, 44.94]
export const houseApproach = road.flat(rooms.house.front[0], 6.25)
const house = mover(sections.house)
const [windowX, windowZ] = house.flat(7.66, 3.63)
export const houseNight = {
  lane: [62.30, 65.30, -3.05, 12.00],
  court: [57.65, 62.30, 8.96, 12.00],
  spawn: [63.07, 10.34],
  exit: [63.28, 10.34],
  door: [-2.92, -3.42, 1.15, .10],
  wall: { x: 62.30, z: 10.34, axis: 'x', top: .94, near: .09, far: .09 },
  window: { x: windowX, z: windowZ, axis: 'z', top: .9575, near: .155, far: .155 }
}
// The iron gate between the two walls in front of her door. It swings in, flat against the left wall.
export const houseGate = { name: 'house gate', file: 'props/house-gate.glb', at: [48.515, .107, -1.05], yaw: 0, width: .97, swing: -1.53 }
const { lane, court, wall } = houseNight
export const houseYardWalls = [
  [wall.x - wall.near, wall.x + wall.far, court[2], court[3], wall.top],
  [court[0] - .18, court[0], court[2], court[3], 2.45],
  [court[0] - .18, lane[1] + .18, court[3], court[3] + .18, 2.45],
  [lane[1], lane[1] + .18, lane[2] + .30, lane[3], 2.85],
  [lane[0] - .18, lane[0], lane[2] + .30, court[2], 2.85]
]

export function houseTraverse(x, z, dx, dz) {
  for (const [name, ledge] of [['wall', houseNight.wall], ['window', houseNight.window]]) {
    const alongX = ledge.axis === 'x'
    const forward = alongX ? dx : dz
    const across = alongX ? dz : dx
    if (Math.abs(forward) < .9 || Math.abs(across) > .41) continue
    const direction = Math.sign(forward)
    const centre = alongX ? ledge.x : ledge.z
    const position = alongX ? x : z
    const offset = alongX ? z - ledge.z : x - ledge.x
    const foot = centre - direction * (ledge.near + .43)
    const end = centre + direction * (ledge.far + (name === 'window' ? .47 : .57))
    const gap = Math.hypot(offset, position - foot)
    if (Math.abs(offset) > (name === 'window' ? .25 : .54) || gap > .59 ||
        direction * (position - centre) >= -(ledge.near + .18)) continue
    const grasp = centre - direction * ledge.near
    const point = coord => alongX ? { x: coord, z: ledge.z } : { x: ledge.x, z: coord }
    const { x: a, z: b } = point(foot)
    const label = name === 'wall' ? 'Climb' : direction < 0 ? 'Roll inside' : 'Roll outside'
    return { a, b, gap, action: { ...point(end), kind: 'climb', duration: 1.12, label,
      lip: { ...point(grasp), y: .105 + ledge.top }, depth: ledge.near + ledge.far,
      crouch: name === 'window', crossing: name } }
  }
  return null
}

export function within(x, z, [left, right, back, front], margin = 0) {
  return x > left - margin && x < right + margin && z > back - margin && z < front + margin
}

export function moveBounds(bounds, move) {
  const [minX, maxX, minZ, maxZ] = bounds
  const [x, z] = move(minX, minZ)
  const [u, v] = move(maxX, maxZ)
  return [Math.min(x, u), Math.max(x, u), Math.min(z, v), Math.max(z, v)]
}

export function roadDoors(access) {
  return Object.entries(sections).filter(([id, section]) => section.bore && access[id] === true)
}

/** Open a rectangular passage through a collision box. Keep the rim on all four sides. */
export function openPassage(obstacles, [west, east, south, north]) {
  const boxes = []
  const add = (a, b, c, d, rest) => {
    if (b > a && d > c) boxes.push([(a + b) / 2, (c + d) / 2, b - a, d - c, ...rest])
  }
  for (const box of obstacles) {
    const [x, z, width, depth, ...rest] = box
    const [a, b, c, d] = rectangle(x, z, width, depth)
    if (a >= east || b <= west || c >= north || d <= south) {
      boxes.push(box)
      continue
    }
    add(a, Math.max(a, west), c, d, rest)
    add(Math.min(b, east), b, c, d, rest)
    const left = Math.max(a, west), right = Math.min(b, east)
    add(left, right, c, Math.max(c, south), rest)
    add(left, right, Math.min(d, north), d, rest)
  }
  return boxes
}

// An entry remains resident while outside its preload distance until the larger
// retention radius is crossed. This avoids unloading and decoding on the same step.
export function streamSections(layouts, load, report = () => {}) {
  const resident = new Map()
  let closed = false
  const loadSection = id => {
    if (closed) return Promise.resolve(null)
    if (resident.has(id)) return resident.get(id).promise
    const entry = {}
    resident.set(id, entry)
    entry.promise = Promise.resolve().then(() => load(id, layouts[id])).then(place => {
      if (resident.get(id) !== entry) {
        place.dispose()
        return null
      }
      entry.place = place
      return place
    }).catch(error => {
      if (resident.get(id) === entry) resident.delete(id)
      if (!closed) report(id, error)
      return null
    })
    return entry.promise
  }
  const drop = id => {
    const entry = resident.get(id)
    resident.delete(id)
    entry?.place?.dispose()
  }
  return {
    load: loadSection,
    get: id => resident.get(id)?.place,
    loaded: () => [...resident.values()].flatMap(entry => entry.place ? [entry.place] : []),
    update(x, z, required, access) {
      for (const [id, { centre, preload, retain, exterior }] of Object.entries(layouts)) {
        const gap = Math.hypot(x - centre[0], z - centre[1])
        const visible = exterior || access[id] === true
        if (required === id || visible && gap < preload) loadSection(id)
        else if (!visible || gap > retain) drop(id)
      }
    },
    dispose() {
      closed = true
      for (const id of resident.keys()) drop(id)
    }
  }
}
