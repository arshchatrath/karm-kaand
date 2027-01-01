import { cameraClearance } from './chase-camera.js'
import { joins, mover } from './joins.js'
import { atlasLocation } from './city-atlas.js'
import { HOME } from './beacon.js'
import { liveLight } from './live-light.js'
import { houseLit } from './house-story.js'
import { canWalk, places } from './place.js'
import { installBakedPlace } from './street.js'
import { createTerrain } from './terrain.js'
import { eastLink, houseApproach, houseNight, houseTraverse, houseYardWalls, moveBounds, roadDoors, sections, streamSections, within, yardPassage } from './world-layout.js'

const outlines = [-60, 190, -78, 75]
const surface = { walk: outlines, obstacles: [], y: 0 }
const ids = Object.keys(sections)
const baseFor = id => 1 + ids.indexOf(id) * 16
// The city numbers every place's floors in one list: sixteen slots each, 0 for the ground.
export const floorFor = (id, floor) => floor > 0 ? baseFor(id) + floor : 0
export const indexOf = floor => (floor - 1) % 16
const moves = Object.fromEntries(ids.map(id => [id, mover(sections[id])]))
const road = moves.road
export const outdoorPlace = id => id === 'basti' || id === 'basti-night' ? 'street' : id === 'platform' ? 'road' : Object.hasOwn(sections, id) ? id : null

function bakeConfig(id, phase) {
  const { prefix, effects } = places[id]
  if (phase === 'day' || phase === 'dusk' && id === 'junkyard') return { prefix, effects }
  const next = ['street', 'road', 'house', 'junkyard'].includes(id) ? prefix + '-night' : prefix
  return { prefix: next, effects: {
    ...effects, sky: phase === 'dusk' ? { mood: 'dusk', level: .58, tint: [1, .86, .78] }
      : { mood: 'night', level: .36, tint: [.57, .71, 1] },
    sun: { to: [.26, -.87, -.41], colour: [.45, .59, .88] },
    haze: { colour: [.046, .062, .089], density: .0028, height: 16 }
  } }
}

function sectionFloor(place, index) {
  const f = place.terrain.levels?.floors[index]
  const { forward, lift } = place
  return f && { ...f, y: f.y + lift, walk: moveBounds(f.walk, forward.flat),
    holes: f.holes?.map(forward.box), obstacles: f.obstacles?.map(forward.box) }
}

export function cityHeights(location, passage, forFloor, indexOf, floorOf, houseClimb) {
  const partAt = (x, z, floor) => floor ? forFloor(floor) : location(x, z)
  const moveAction = (part, action) => {
    if (!action) return null
    const [x, z] = part.forward.flat(action.x, action.z)
    return { ...action, x, z }
  }
  function inDirection(x, z, dx, dz, run) {
    const part = location(x, z)
    if (!part || passage(x, z) !== undefined) return null
    const [a, b] = part.forward.local(x, z), [u, v] = part.forward.local(x + dx, z + dz)
    return run(part, a, b, u - a, v - b)
  }
  return {
    heightAt(x, z, floor = 0) {
      const path = !floor ? passage(x, z) : undefined
      if (path !== undefined) return path
      const part = partAt(x, z, floor)
      return part ? part.lift + part.terrain.heightAt(...part.forward.local(x, z), floor ? indexOf(floor) : 0) : 0
    },
    actionAt: (x, z, dx, dz) => inDirection(x, z, dx, dz, (part, ...local) =>
      moveAction(part, part.terrain.actionAt(...local))),
    approach: (x, z, dx, dz) => houseClimb(x, z, dx, dz) ?? inDirection(x, z, dx, dz, (part, ...local) => {
      const result = part.terrain.approach(...local)
      if (!result) return null
      const [a, b] = part.forward.flat(result.a, result.b)
      return { ...result, a, b, action: moveAction(part, result.action) }
    }),
    nextFloor(floor, x, z) {
      const part = partAt(x, z, floor)
      if (!part?.terrain.nextFloor) return floor
      return floorOf(part, part.terrain.nextFloor(floor ? indexOf(floor) : 0, ...part.forward.local(x, z)))
    },
    climbAt(floor, x, z, y, yaw) {
      const part = partAt(x, z, floor)
      if (!part) return null
      const route = part.terrain.climbAt(floor ? indexOf(floor) : 0, ...part.forward.local(x, z),
        y - part.lift, yaw + sections[part.id].turn * Math.PI / 2)
      if (!route) return null
      const [a, b] = part.forward.flat(route.a, route.b)
      return { ...route, a, b, foot: part.forward.flat(...route.foot), top: part.forward.flat(...route.top),
        from: floor, to: floorOf(part, route.to), yaw: part.forward.yaw(route.yaw) }
    },
    dropAt(floor, x, z, nx, nz) {
      const part = partAt(x, z, floor)
      const route = part?.terrain.levels?.dropAt(floor ? indexOf(floor) : 0, ...part.forward.local(x, z), ...part.forward.local(nx, nz))
      return route && { ...route, from: floor, to: floorOf(part, route.to),
        edge: part.forward.flat(...route.edge), land: part.forward.flat(...route.land) }
    },
    coverAt(x, z, floor) {
      const part = partAt(x, z, floor)
      const cover = part?.terrain.coverAt(...part.forward.local(x, z), floor ? indexOf(floor) : 0)
      return cover && { ...cover, at: part.forward.flat(...cover.at), yaw: part.forward.yaw(cover.yaw) }
    }
  }
}

export async function installWorld(scene, asked, phase, access, cinema) {
  const loaded = streamSections(sections, async (id, layout) => {
    const { prefix, effects } = bakeConfig(id, phase)
    const join = joins[id] && access[joins[id].to] === true ? joins[id] : null
    const guest = id === 'street' && phase !== 'day' ? 'basti-night' : join?.to
    const options = {
      section: { ...layout, id, access, phase, sky: id === 'street' && !scene.getMeshByName('street-sky') },
      join: join && { ...join, host: id, prefix: places[guest].prefix, effects: places[guest].effects }
    }
    let place
    try {
      place = await installBakedPlace(scene, prefix, effects, cinema, options)
    } catch (error) {
      if (prefix === places[id].prefix) throw error
      place = await installBakedPlace(scene, places[id].prefix, effects, cinema, options)
    }
    const forward = moves[id]
    return Object.assign(place, {
      id, forward, lift: layout.at[1], terrain: createTerrain(id, place),
      map: { walk: moveBounds(place.walk, forward.flat), obstacles: place.obstacles.map(forward.box) },
      clearance: cameraClearance(place), light: await place.live().then(live => live.at).catch(() => null)
    })
  }, (id, error) => console.warn('City section unavailable', id, error))
  scene.onDisposeObservable.addOnce(() => loaded.dispose())

  const nightHouse = phase === 'night' && access.house === true
  const houseGround = (x, z) => nightHouse && [houseNight.lane, houseNight.court].some(box => within(x, z, box, .002))
  const host = outdoorPlace(asked)
  // The renderer uses one sky for the whole city, regardless of which region was the entry point.
  const first = await loaded.load('street')
  const start = host === 'street' ? first : await loaded.load(host)
  if (!first || !start) throw new Error('Could not load the city entrance')
  const localStart = start.spawn
  const entry = joins[host]?.to === asked || asked === 'basti-night' ? joins[host].arrive : null
  const local = entry ? mover(joins[host]).point([entry[0], 1.6, entry[1]]) : localStart
  if (host === 'house') await loaded.load('road')
  const spawn = host === 'house' ? nightHouse ? [houseNight.spawn[0], 1.6, houseNight.spawn[1], -Math.PI / 2]
    : [houseApproach[0], 1.6, houseApproach[1], 0] : [...start.forward.point(local.slice(0, 3)), start.forward.yaw(entry ? mover(joins[host]).yaw(entry[2]) : localStart[3])]

  const location = (x, z) => {
    const candidates = loaded.loaded().sort((a, b) => ids.indexOf(b.id) - ids.indexOf(a.id))
    for (const place of candidates) {
      if (access[place.id] !== true) continue
      const [a, b] = place.forward.local(x, z)
      if (within(a, b, place.walk)) {
        if (place.id === 'road') {
          const [[west, east], [south, north]] = [[-41.83, place.join ? 87.2 : 41.83], [-30.83, 62.3]]
          if (!within(a, b, [west, east, south, north]) && (z < 28.1 || z > 41.3)) continue
        }
        return place
      }
    }
    return null
  }
  function passage(x, z) {
    // The bridge is part of Station Road. Its floor is already there while
    // Coaching Street streams back in on the walk west from the junction.
    if (eastLink.some(box => within(x, z, box, .001))) {
      if (!loaded.get('road')) return
      const [[, right, bottom, inside], , [left, , outside, top]] = eastLink
      const kerb = z - bottom < .78 || top - z < .78 ||
        (z > inside && x - left < .78) || (z < outside && right - x < .78)
      return kerb ? .105 : 0
    }
    if (within(x, z, yardPassage)) return access.site === true && access.junkyard === true &&
      loaded.get('site') && loaded.get('junkyard') ? .105 : undefined
    if (houseGround(x, z)) return .105
    for (const [id, { bore }] of roadDoors(access)) {
      if (!loaded.get(id) || !loaded.get('road')) continue
      if (within(...road.local(x, z), bore, -.035)) return .105
    }
  }
  const forFloor = floor => loaded.get(ids[Math.floor((floor - 1) / 16)])
  const floorOf = (place, floor) => floorFor(place.id, floor)
  const floors = new Proxy([surface], {
    get(target, floor) {
      if (typeof floor !== 'string' || !/^\d+$/.test(floor) || floor === '0') return target[floor]
      return forFloor(Number(floor)) && sectionFloor(forFloor(Number(floor)), indexOf(Number(floor)))
    }
  })
  // Things that open and shut, like the gate at Ira's house (swing-gate.js). Each says whether it stops someone at x, z.
  const barriers = []
  function clear(floor, x, z) {
    if (!floor && barriers.some(stops => stops(x, z))) return false
    if (!floor && nightHouse) {
      if (houseYardWalls.some((wall, index) => within(x, z, wall, index === 0 ? .38 : .27))) return false
      const [a, b] = moves.house.local(x, z)
      const [u, v, w, d] = houseNight.door
      if (Math.abs(a - u) < w / 2 + .22 && Math.abs(b - v) < d / 2 + .22) return false
      if (a > 5.45 && a < 10.39 && Math.abs(z - houseNight.window.z) < houseNight.window.near + .39) return false
    }
    const place = floor ? forFloor(floor) : location(x, z)
    const height = !floor && passage(x, z)
    if (!floor && eastLink.some(box => within(x, z, box, .001))) {
      const station = loaded.get('road')
      return !!station && canWalk(...road.local(x, z), outlines, station.bendObstacles)
    }
    if (height !== false && height !== undefined) return true
    if (!place) return false
    const [a, b] = place.forward.local(x, z)
    const level = place.terrain.levels
    return level ? level.clear(floor ? indexOf(floor) : 0, a, b) : canWalk(a, b, place.walk, place.obstacles)
  }
  const obstruction = (x, y, z, dx, dy, dz) => loaded.loaded().reduce((best, place) => {
    const [a, b, c] = place.forward.localPoint([x, y, z])
    const [endX, endZ] = place.forward.local(x + dx, z + dz)
    return Math.min(best, place.clearance(a, b, c, endX - a, dy, endZ - c))
  }, 1)
  const houseClimb = (x, z, dx, dz) => {
    if (!nightHouse || !loaded.get('house')) return null
    const route = houseTraverse(x, z, dx, dz)
    return route && clear(0, route.a, route.b) && clear(0, route.action.x, route.action.z) ? route : null
  }
  const { heightAt, actionAt, approach, nextFloor, climbAt, coverAt, dropAt } = cityHeights(location, passage, forFloor, indexOf, floorOf, houseClimb)
  function below(x, z, y) {
    const part = location(x, z)
    if (!part) return null
    if (!part.terrain.levels) return y + .04 >= heightAt(x, z) ? 0 : null
    const level = part.terrain.levels.below(...part.forward.local(x, z), y - part.lift)
    return level == null ? null : floorOf(part, level)
  }
  const terrain = {
    heightAt, actionAt, approach, nextFloor, climbAt, coverAt, obstacles: [],
    levels: { clear, floors, dropAt, below, obstaclesAt: floor => floor ? floors[floor]?.obstacles ?? [] : [] }
  }
  const lightAt = (x, z) => {
    const part = location(x, z)
    const beams = scene.metadata?.houseBeams
    const lit = beams && houseLit(beams, moves.house.local(x, z))
    const level = lit ? 1 : part?.light?.(...part.forward.local(x, z)).level ?? .65
    return { level, height: heightAt(x, z) }
  }
  const follow = liveLight(scene, lightAt, 1.2)
  const getLocation = (x, z) => {
    if (houseGround(x, z) && z > houseNight.court[2]) return 'house'
    const part = location(x, z)
    if (!part) return 'road'
    const [a, b] = part.forward.local(x, z)
    const region = atlasLocation(part.id, part.join, a, b)
    return region === 'basti' && phase === 'night' ? 'basti-night' : region
  }
  const home = mover(joins.street).flat(...HOME)
  const stops = Object.entries(sections).flatMap(([id, section]) => section.mouth ? [[id, id === 'house' && nightHouse ? houseNight.spawn : section.mouth]] : [])
  const marks = Object.fromEntries([
    ...stops, ['junkyard', sections.junkyard.centre], ['site', sections.site.centre],
    ['basti', home], ['basti-night', home], ['platform', road.flat(43, 0)], ['road', road.flat(0, 0)], ['street', [4.48, -11.9]]
  ])
  const mapExits = Object.entries(marks).filter(([id]) => access[id] === true && id !== 'basti-night' && id !== 'basti')
    .map(([to, at]) => ({ at, to }))
  // Every open section in memory, plus the road pieces that belong to none. The same
  // list is handed out until that set changes, so the round map is only redrawn then.
  let shown, shownKey
  const flat = ([left, right, back, front]) => ({ walk: [left, right, back, front], obstacles: [] })
  function cityMap() {
    const open = loaded.loaded().filter(place => access[place.id] === true)
    const key = open.map(place => place.id).sort().join()
    if (key === shownKey) return shown
    shownKey = key
    const has = id => open.some(place => place.id === id)
    const owned = place => {
      if (place.id !== 'road') return [place.map]
      const own = moveBounds([-41.83, place.join ? 87.2 : 41.83, -30.83, 62.3], place.forward.flat)
      const { walk, obstacles } = place.map
      return [own, [walk[0], walk[1], 28.1, 41.3]].map(([a, b, c, d]) =>
        ({ walk: [Math.max(a, walk[0]), Math.min(b, walk[1]), Math.max(c, walk[2]), Math.min(d, walk[3])], obstacles }))
    }
    return shown = [...open.flatMap(owned),
      ...(has('road') ? eastLink.map(flat) : []),
      ...(has('site') && has('junkyard') ? [flat(yardPassage)] : [])]
  }
  return {
    barriers,
    ...first, spawn, terrain, cameraClearance: obstruction, live: async () => ({ at: lightAt, follow }),
    getLocation, loaded, move: id => moves[outdoorPlace(id)], floorFor,
    destination: id => marks[id],
    mapAt: cityMap,
    mapExits,
    coachingFloor: floor => forFloor(floor)?.id === 'street' ? indexOf(floor) : 0,
    tick(x, z, floor) { loaded.update(x, z, (floor ? forFloor(floor) : location(x, z))?.id, access) },
    localAt(id, at) { return moves[outdoorPlace(id)].flat(...at) }
  }
}
