import { canWalk } from './place.js'
import { boxHit } from './brains.js'

const within = (x, z, walk) => x > walk[0] && x < walk[1] && z > walk[2] && z < walk[3]
function holeAt(x, z, holes = [], margin = 0) {
  return holes.find(([cx, cz, w, d]) =>
    Math.abs(x - cx) <= w / 2 + margin && Math.abs(z - cz) <= d / 2 + margin)
}

export function floorSurface(floor, x, z) {
  return floor && within(x, z, floor.walk) && !holeAt(x, z, floor.holes)
}

export function createFloors(place) {
  const floors = place.floors
  if (!floors?.length) return null
  const startingObstacles = new Set(place.obstacles ?? [])
  const obstaclesAt = index => {
    const obstacles = floors[index]?.obstacles ?? []
    if (index !== 0) return obstacles
    if (!floors[0].obstacles) return place.obstacles ?? []
    return [...obstacles, ...(place.obstacles ?? []).filter(box => !startingObstacles.has(box))]
  }
  const clear = (index, x, z) => {
    const floor = floors[index]
    return floor && canWalk(x, z, floor.walk, obstaclesAt(index))
  }
  const below = (x, z, y) => floors.reduce((best, floor, index) =>
    floor.y <= y + .04 && floorSurface(floor, x, z) &&
    (best === null || floor.y > floors[best].y) ? index : best, null)
  const climbs = (place.climbs ?? []).filter(({ from, to, foot, top }) =>
    floorSurface(floors[from], ...foot) && floorSurface(floors[to], ...top) &&
    clear(to, ...top) && floors[to].y > floors[from].y)
  const drops = (place.drops ?? []).filter(({ from, to, land }) =>
    floors[from] && floorSurface(floors[to], ...land) && clear(to, ...land) && floors[to].y < floors[from].y)
  function climbAt(index, x, z, yaw, reachable) {
    let best
    for (const route of climbs) {
      if (route.from !== index || Math.cos(route.yaw - yaw) < .76) continue
      const [a, b] = route.foot
      const gap = Math.hypot(a - x, b - z)
      if (gap > .78 || (best && gap >= best.gap) || !reachable(route)) continue
      const obstacles = obstaclesAt(index)
      if (obstacles.some(box => boxHit(x, z, a, b, box) < 1 &&
          boxHit(x, z, x, z, box) === Infinity && boxHit(a, b, a, b, box) === Infinity)) continue
      best = { ...route, a, b, gap }
    }
    return best
  }
  function dropAt(index, x, z, nx, nz) {
    const floor = floors[index]
    const hole = holeAt(nx, nz, floor.holes)
    if (!hole && within(nx, nz, floor.walk)) return null
    // Use the nearest matching authored edge. Interior holes can also fall to
    // the highest lower floor directly under them when they have no marker.
    const candidates = drops.filter(d => d.from === index)
    let best, nearest = hole ? .85 : .72
    for (const drop of candidates) {
      if (hole && !holeAt(...drop.edge,[hole],.42)) continue
      const distance = Math.hypot(nx - drop.edge[0], nz - drop.edge[1])
      if (distance < nearest) { best = drop; nearest = distance }
    }
    if (best) return best
    if (!hole) return null
    const to = below(nx, nz, floor.y - .05)
    return to === null || !clear(to, nx, nz) ? null : { from:index, to, edge:[x,z], land:[nx,nz] }
  }
  return { floors, obstaclesAt, clear, below, climbAt, dropAt }
}

// Find the first supported point on the upper slab along the actual climb line.
export function climbLip(floor, foot, top) {
  if (floorSurface(floor, ...foot)) return null
  const [x, z] = foot, [u, v] = top
  let lo = 0, hi = 1
  for (let i = 0; i < 22; i++) {
    const t = (lo + hi) / 2
    if (floorSurface(floor, x + (u - x) * t, z + (v - z) * t)) hi = t
    else lo = t
  }
  return [x + (u - x) * hi, z + (v - z) * hi]
}

export function sampleMotion(path, frame) {
  const at = Math.max(0, Math.min(path.length - 1, frame))
  const i = Math.floor(at), t = at - i
  const next = path[Math.min(i + 1, path.length - 1)]
  return path[i].map((v, axis) => v + (next[axis] - v) * t)
}
