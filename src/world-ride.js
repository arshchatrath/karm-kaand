import { gates } from './kabadi-road.js'
import { bendRoute, sections } from './world-layout.js'

const [cx, , cz] = sections.road.at
const crossing = [cx, cz]
const street = [6.6, -21]
const corner = [cx, 34]
const destinations = {
  street: [6.6, -14.65], basti: [-20.2, -12.6], 'basti-night': [-20.2, -12.6],
  road: [cx, cz + 4.8], platform: [cx + 38, cz + 4.9],
  junkyard: [gates.junkyard.at[0], 38.2], site: [gates.site.at[0], 38.2],
  ...Object.fromEntries(Object.entries(sections).filter(([, section]) => section.mouth)
    .map(([id, { mouth }]) => [id, [mouth[0], cz + Math.sign(mouth[1] - cz) * 5.45]]))
}
const isStreet = id => ['street', 'basti', 'basti-night'].includes(id)
const isYard = id => id === 'site' || id === 'junkyard'
const onRoad = id => destinations[id] && !isStreet(id) && !isYard(id)
export const hasCityRide = id => Object.hasOwn(destinations, id)

function spur(id) {
  const [x] = destinations[id]
  if (isStreet(id)) return [[x, -21], street, ...bendRoute]
  if (isYard(id)) return [[x, 34], corner, crossing]
  return [[x, cz]]
}

export function rideRoute(from, to, start) {
  if (!hasCityRide(from) || !hasCityRide(to)) return []
  const a = spur(from), b = spur(to)
  if ((isStreet(from) && isStreet(to)) || (onRoad(from) && onRoad(to)) || (isYard(from) && isYard(to))) {
    a.splice(1)
    b.splice(1)
  }
  return [start, ...a, ...b.reverse(), destinations[to]]
    .filter((at, index, all) => index === 0 || Math.hypot(at[0] - all[index - 1][0], at[1] - all[index - 1][1]) > .03)
}

export function cityRide(world, camera, path, onArrival, onMove) {
  const footprint = []
  let segment = 1, distance = 0, speed = 0, arrived = false
  let pose = { x: path[0][0], z: path[0][1], yaw: camera.rotation.y, y: 0 }
  return {
    footprint, spawnClear: () => true,
    get speed() { return speed },
    get pose() { return pose },
    advance(seconds) {
      if (arrived) return false
      const from = path[segment - 1], to = path[segment]
      const dx = to[0] - from[0], dz = to[1] - from[1], span = Math.hypot(dx, dz)
      if (!world.loaded.get('road') && pose.x > 16 && pose.z > -27 && pose.z < -15) return false
      speed = Math.min(5.2, speed + seconds * 2.7, Math.sqrt(8 * (span - distance)) + .35)
      distance = Math.min(span, distance + speed * Math.min(.05, seconds))
      const t = span ? distance / span : 1
      const x = from[0] + dx * t, z = from[1] + dz * t, yaw = Math.atan2(dx, dz)
      pose = { x, z, yaw, y: world.terrain.heightAt(x, z) }
      camera.position.x = x
      camera.position.z = z
      onMove?.(pose.y)
      camera.rotation.y += Math.atan2(Math.sin(yaw - camera.rotation.y), Math.cos(yaw - camera.rotation.y)) * .22
      if (t === 1) {
        distance = 0
        if (++segment === path.length) {
          speed = 0
          arrived = true
          queueMicrotask(onArrival)
        }
      }
      return true
    }
  }
}
