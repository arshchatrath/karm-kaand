import { createFloors } from './levels3d.js'
import { cameraClearance } from './chase-camera.js'
import { nearestCover } from './brains.js'
import { coachingHeight } from './coaching-layout.js'
import { nextStairFloor, stairHeight } from './coaching-stairs.js'
import { vijayStairHeight } from './vijay-stairs.js'
import { kabadiFloor, onKabadi, slopeAt } from './station-kabadi.js'
import { upperLaneHeight } from './upper-lane.js'
import { eastBendHeight } from './east-bend.js'

const PLAYER_MARGIN = .22 // Same clearance as canWalk in place.js.
const CURB_Z = -12.225
const OPPOSITE_CURB_Z = -30.2
const SIDEWALK_HEIGHT = .15

// [x, z, width, depth, yaw, top Y] from the site stock bake.
const siteBoards = [
  [3.9, .95, 2.7, .28, .5, .042],
  [4.25, 1.2, 2.4, .28, .56, .042],
  [-.8, 6.4, 2.8, .28, .06, .042],
  [1.5, 3.3, 1.22, 1.9, .3, .018],
  [4.3, -2.6, .9, 1.5, 1.3, .018],
  [-3.6, 3.7, .7, 1.1, .1, .018]
]

// Takeoff and landing are measured on either side of the baked prop.
// The collision box stays active during ordinary walking.
// Clearance was checked along a parabolic arc (4 * t * (1 - t) * height).
const crossings = {
  site: [
    { box: [-8.15, 1.25, 1.4, 2.25], from: [-9.24, 1.46], to: [-7.06, 1.46], height: 1.12, duration: .62 },
    { box: [7.5, 3.95, 1.5, 1], from: [6.77, 3.03], to: [7.29, 4.91], height: 1.12, duration: .62 }
  ],
  junkyard: [
    { box: [-.66, 6.9, .5, .45], from: [-.85, 6.08], to: [-.85, 7.42], height: 1.12, duration: .52 }
  ]
}

function boardHeight(x, z, boards, floor = 0) {
  let height = floor
  for (const [cx, cz, width, depth, yaw, top] of boards) {
    const px = x - cx
    const pz = z - cz
    const cos = Math.cos(yaw)
    const sin = Math.sin(yaw)
    if (Math.abs(px * cos + pz * sin) <= width / 2 &&
        Math.abs(-px * sin + pz * cos) <= depth / 2) {
      height = Math.max(height, top)
    }
  }
  return height
}

// In road.py the cross street starts where the main asphalt ends. On both
// sides the raised paving starts just beyond a 29 cm drain and a kerb lip.
function roadHeight(x, z, origin) {
  const bend = eastBendHeight(x, z)
  if (bend !== undefined) return bend
  if (onKabadi(x, z)) return kabadiFloor(x, z, origin)
  const along = Math.abs(x), across = Math.abs(z)
  if (along >= 5.9) return across >= 4.55 + .61 ? .105 : 0
  return across >= 4.55 && along >= 3.1 + .61 ? .105 : 0
}

const heights = {
  road: roadHeight,
  site: (x,z) => boardHeight(x,z,siteBoards),
  junkyard: (x, z) => Math.abs(x) <= 8 && z >= 1.6 && z <= 11.8 ? .004 : 0,
  // Past the shopfronts lies the basti lane, which src/joins.js sets level with the pavement.
  street: (x, z) => coachingHeight(x, z) ?? (z >= CURB_Z || z <= OPPOSITE_CURB_Z ? SIDEWALK_HEIGHT : 0)
}

// Clip the entire travel segment against the same padded AABBs as walking.
// Checking only the destination would allow traversal through thin walls.
function intersectsBox(x, z, endX, endZ, [cx, cz, width, depth]) {
  let enter = 0
  let exit = 1
  for (const [start, end, center, size] of [[x, endX, cx, width], [z, endZ, cz, depth]]) {
    const extent = size / 2 + PLAYER_MARGIN
    const delta = end - start
    if (delta === 0) {
      if (Math.abs(start - center) > extent) return false
      continue
    }
    const near = (center - extent - start) / delta
    const far = (center + extent - start) / delta
    enter = Math.max(enter, Math.min(near, far))
    exit = Math.min(exit, Math.max(near, far))
    if (enter > exit) return false
  }
  return true
}

export function createTerrain(name, place) {
  const { obstacles = [], walk, join } = place
  const levels = createFloors({ ...place, obstacles })
  const stairs = name === 'street' && levels
  const hostHeight = Object.hasOwn(heights, name) ? heights[name] : () => 0
  function baseHeight(x, z) {
    // Its steps start just south of the join's own floor.
    const lane = join?.to === 'basti' ? upperLaneHeight(x, z) : undefined
    if (lane !== undefined) return lane
    if (!join?.inside(x, z)) return hostHeight(x, z, place.stationOrigin)
    // The lane is turned a quarter turn. Its stair climbs toward decreasing street x.
    if (join.to === 'basti') return join.at[1] + vijayStairHeight(join.at[0] - x)
    return join.at[1]
  }
  const heightAt = (x, z, floor = 0) => {
    if (stairs) {
      const tread = stairHeight(x, z, floor)
      if (tread !== undefined) return tread
    }
    const slab = (levels?.floors[floor]?.y ?? 0) + (floor === 0 ? baseHeight(x, z) : 0)
    const boards = place.siteBoards?.[floor]
    return boards ? boardHeight(x,z,boards,slab) : slab
  }
  const climbAt = (floor,x,z,y,yaw) => {
    const reachable = ({foot}) => {
      const takeoff = heightAt(...foot,floor)
      return Math.abs(takeoff-y)<=.24 && Math.abs(takeoff-heightAt(x,z,floor))<=.24
    }
    return levels?.climbAt(floor,x,z,yaw,reachable)
  }
  let coverRay
  function coverAt(x, z, floor, distance = .6) {
    if (!levels) return null
    if (place.parts && !coverRay) coverRay = cameraClearance(place)
    return nearestCover(x, z, levels.obstaclesAt(floor), distance, (box, ox, oz, ix, iz) => {
      if (box.length > 4) return box[4] >= .55 && box[4] <= 1.15
      if (!coverRay) return true
      const y = heightAt(ox, oz, floor)
      const dx = ix - ox, dz = iz - oz
      return coverRay(ox, y + .55, oz, dx, 0, dz) < 1 &&
        coverRay(ox, y + 1.18, oz, dx, 0, dz) === 1
    })
  }
  const activeCrossings = (Object.hasOwn(crossings, name) ? crossings[name] : []).flatMap(route => {
    const index = obstacles.findIndex(box => route.box.every((value, i) => box[i] === value))
    if (index === -1) return []
    return [{ ...route, index }, { ...route, index, from: route.to, to: route.from }]
  })

  const inside = (x, z) => walk && x > walk[0] && x < walk[1] && z > walk[2] && z < walk[3]
  const clear = (x, z, endX, endZ, skip = -1) => obstacles.every((box, index) =>
    index === skip || !intersectsBox(x, z, endX, endZ, box))

  function actionAt(x, z, dx, dz) {
    if (!activeCrossings.length && name !== 'street' && name !== 'road') return null
    if (!inside(x, z) || !Number.isFinite(dx) || !Number.isFinite(dz) || !clear(x, z, x, z)) return null

    for (const { from, to, height, duration, index } of activeCrossings) {
      if (Math.hypot(x - from[0], z - from[1]) > .04) continue
      const [endX, endZ] = to
      const ahead = (endX - x) * dx + (endZ - z) * dz
      if (ahead < .9 * Math.hypot(endX - x, endZ - z)) continue
      if (inside(endX, endZ) && clear(endX, endZ, endX, endZ) && clear(x, z, endX, endZ, index)) {
        return { kind: 'hop', x: endX, z: endZ, height, duration }
      }
    }

    if (name === 'road') {
      // Kerbs only: the slope of Kabadi Road is walked, not climbed.
        const kerb = (u,v) => Math.round((heightAt(u,v) - slopeAt(u,v,place.stationOrigin)) * 1e6) / 1e6
      const floor = kerb(x,z)
      // Stop on the paving, clear of the drain. Never snap along a wall.
      for (let i = 1; i <= 9; i++) {
        const ahead = i * .05
        const rise = kerb(x + dx*ahead, z + dz*ahead) - floor
        if (!rise) continue
        const u = x + dx*(ahead + .35), v = z + dz*(ahead + .35)
        if (!inside(u,v) || kerb(u,v) === floor || !clear(x,z,u,v)) return null
        return {kind: rise > 0 ? 'climb' : 'hop', x:u, z:v, height:.12, duration:.31}
      }
      return null
    }
    if (name !== 'street' || Math.abs(dz) < .75) return null
    const curbZ = z < (CURB_Z + OPPOSITE_CURB_Z) / 2 ? OPPOSITE_CURB_Z : CURB_Z
    const toCurb = (curbZ - z) / dz
    if (toCurb < .12 || toCurb > .56) return null
    const endZ = curbZ + Math.sign(dz) * .32
    const endX = x + dx * ((endZ - z) / dz)
    if (!inside(endX, endZ) || !clear(x, z, endX, endZ)) return null
    const rise = heightAt(endX, endZ) - heightAt(x, z)
    if (!rise) return null
    return { kind: rise > 0 ? 'climb' : 'hop', x: endX, z: endZ, height: .24, duration: .35 }
  }

  // Approach a measured takeoff along a clear segment. The actual vault stays on
  // its tested line even at low frame rates or with a keyboard's coarse heading.
  function approach(x,z,dx,dz) {
    let best = null
    for (const {from:[a,b],to:[u,v]} of activeCrossings) {
      const gap = Math.hypot(a-x,b-z)
      const length = Math.hypot(u-a,v-b)
      const fx = (u-a)/length, fz = (v-b)/length
      if (gap > .72 || (best && gap >= best.gap) || dx*fx+dz*fz < .76 ||
          (x-a)*fx+(z-b)*fz > .23 || !clear(x,z,a,b)) continue
      const action = actionAt(a,b,fx,fz)
      if (action) best = {a,b,gap,action}
    }
    return best
  }
  return { obstacles, heightAt, actionAt, approach, levels, climbAt, coverAt,
    nextFloor: stairs ? nextStairFloor : null }
}
