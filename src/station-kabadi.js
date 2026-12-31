import { framePart } from './joins.js'
import { buildKabadiRoad, gates, kabadiHeight, kabadiObstacles, stationChanges, stationOrigin, walk } from './kabadi-road.js'
import { arrivalSpawn, places } from './place.js'

// Kabadi Road as the north end of Station Road, in Station Road's own metres. Both yard gates and the end at
// Upper Lane stay shut and solid here: E loads what is behind them (upper-crossing.js has the western one).
const [ox, , oz] = stationOrigin
const SEAM = 9.3 - oz // where kabadi-road.js starts to draw its floor
const HILL = 34       // a line along the middle of the road, where its height is the slope alone
const bounds = ([x, , z]) => [walk[0] - x, walk[1] - ox, walk[2] - oz, walk[3] - z]
const solid = (x0, z0, x1, z1) => [(x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0]
const same = (a, b) => a.every((n, i) => n === b[i])

export const kabadiWalk = bounds(stationOrigin)
export const onKabadi = (x, z) => z > SEAM
/** The slope under the road, without paving or steps. */
export const slopeAt = (x, z, origin = stationOrigin) => onKabadi(x, z) ? kabadiHeight(x + origin[0], HILL, origin) : 0
export const kabadiFloor = (x, z, origin = stationOrigin) => kabadiHeight(x + origin[0], z + origin[2], origin)

/** The closed south end. Its old scrapyard board is covered, because that yard is on Kabadi Road now. */
export const southBarrier = [0, -28.2, 12.4, .5]
const southEnd = {
  patch: { part: 'fronts', wall: [43.08, .12, -5.6, 46.45, 6.6, -5.6] },
  frame: [
    ...Array.from({ length: 6 }, (_, i) => [-5.88 + i * 1.97, -.15, -28.4, -3.97 + i * 1.97, .95, -28]),
    ...[-2.75, 0].map(x => [x, 3.25, -31.2, x + 2.75, 4.45, -30.78])
  ]
}

// chase-camera.js leaves out whatever starts 4.4 m above the station, which on the hill is the top half of a wall.
// These quads stand in the wall faces from the ground up. They stop the camera and are never drawn.
function hillWalls(parts, origin) {
  const [west] = bounds(origin), foot = -20 - origin[0], south = 28.1 - origin[2], north = 39.9 - origin[2]
  const positions = [], indices = []
  for (const [x0, z0, x1, z1] of [[west, north, foot, north], [west, south, foot, south], [west, south, west, north]]) {
    const first = positions.length / 3, a = slopeAt(x0, z0, origin), b = slopeAt(x1, z1, origin)
    positions.push(x0, a, z0, x1, b, z1, x1, b + 2.58, z1, x0, a + 2.58, z0)
    indices.push(first, first + 1, first + 2, first, first + 2, first + 3)
  }
  const { texture, scale } = parts.find(part => part.name === 'kabadi-overhead')
  return { name: 'kabadi-camera', hidden: true, texture, scale, positions: Float32Array.from(positions), uvs: new Float32Array(positions.length / 3 * 2), indices: Uint32Array.from(indices) }
}

/** Draws the road. Run on the decoded station once its own cuts are set: only its geometry is clipped here. */
export function extendStationRoad(data, open = [], origin = stationOrigin) {
  data.stationOrigin = origin
  const { parts } = data
  data.shopLots = []
  const added = buildKabadiRoad(parts, open, origin, data.shopLots).map(part => ({ ...part, positions: part.positions.map((n, i) => n - origin[i % 3]) }))
  const end = framePart(parts, southEnd)
  if (!end) throw new Error('Kabadi Road: the plain wall patch has moved')
  for (const part of parts) part.cuts = [...part.cuts ?? [], ...stationChanges.cuts]
  parts.push(...added, { ...end, name: 'kabadi-barrier' }, hillWalls(added, origin))
}

/** Opens the north end to walkers. Run after a guest is attached, on the joined floor. */
export function openStationBounds(data, open = []) {
  const { remove } = stationChanges
  if (!remove.every(gone => data.obstacles.some(box => same(gone, box)))) throw new Error('Kabadi Road: the station end has changed')
  const origin = data.stationOrigin ?? stationOrigin
  const [x0, x1, z0, z1] = data.walk, [west, east, , north] = bounds(origin)
  // canWalk pads obstacles, not the walk rectangle, so the old edges stay exactly where they were.
  data.obstacles = [
    ...data.obstacles.filter(box => !remove.some(gone => same(gone, box))),
    ...kabadiObstacles(open, origin).map(([x, z, w, d]) => [x - origin[0], z - origin[2], w, d]),
    southBarrier,
    solid(west - 1, z0 - 1, x0 - .22, 8.3 - oz),  // the block between Coaching Street and Kabadi Road
    solid(east, z1 - .9, x1 + 1, north + 1)       // behind the exam office and the platform
  ]
  data.walk = [Math.min(x0, west), Math.max(x1, east), z0, north]
}

/** People's light. The station keeps its own reading. sample(parts, walk) is floorLight with the pictures given. */
export function stationLight(parts, stationWalk, sample, origin = stationOrigin) {
  const kabadi = part => part.name.startsWith('kabadi-')
  const road = sample(parts.filter(part => !kabadi(part)), stationWalk)
  // floorLight only reads level floors at y 0, so the slope is taken out and put back.
  const north = sample(parts.filter(kabadi).map(part => ({ ...part,
    positions: part.positions.map((n, i, p) => i % 3 === 1 ? n - slopeAt(p[i - 1], p[i + 1], origin) : n) })), [...bounds(origin).slice(0, 2), SEAM, bounds(origin)[3]])
  return (x, z) => {
    if (!onKabadi(x, z)) return road(x, z)
    const { level, height } = north(x, z)
    return { level, height: height + slopeAt(x, z, origin) }
  }
}

// The two yard doors, moved from the station's ends to their gates. Their via ids still name places.road's exits.
export const stationExits = places.road.exits.map((exit, i) => {
  if (!Object.hasOwn(gates, exit.to)) return exit
  const [x, z] = gates[exit.to].at
  return { ...exit, via: 'road:' + i, at: [x - ox, z + .4 - oz],
    // Out on the pavement beside the gate, looking along the road towards the station with room for the camera.
    arrival: [x + 1.6 - ox, z - .6 - oz, Math.PI / 2] }
})
const registry = { ...places, road: { ...places.road, exits: stationExits } }
export const stationArrival = params => arrivalSpawn(params, 'road', registry)
