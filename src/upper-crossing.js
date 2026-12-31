// The walk between Upper Lane (Coaching Street) and Kabadi Road (Station Road). Only one of the two is ever
// loaded, so both keep their solid closed end and E swaps scenes: a short loading cut through the page URL.
// x and z here are street metres; Station Road's own are those less stationOrigin.
import { travelURL } from './city-route.js'
import { joinFor } from './joins.js'
import { stationOrigin } from './kabadi-road.js'
import { kabadiSeam } from './upper-lane.js'

const [west, east] = kabadiSeam.span, middle = kabadiSeam.at[0]
const [ox, , oz] = stationOrigin
const SIDE = [west + .5, east - .5] // Kabir clears the houses on both sides of the lane's end

/** ahead: the way to walk into the wall (1 is +z). near: where E is offered. stand: where the other side arrives, far enough out
 * from the end wall that the shoulder camera still has room to show Kabir. */
export const crossings = {
  street: { to: 'road', label: 'Go up to Kabadi Road', ahead: 1, near: [26.5, 27.55], stand: 26.3, origin: [0, 0] },
  road: { to: 'street', label: 'Go down Upper Lane', ahead: -1, near: [28.48, 29.4], stand: 29.8, origin: [ox, oz] }
}

/** The lane is joined only by day, before the office mission. `done` and `access` are main.js's own gates. */
export function crossingOpen({ done, access, demo = false }) {
  const join = joinFor('street', id => !(demo && id === 'office') && done(id), place => access[place] === true)
  return join?.to === 'basti' && access.road === true
}

/** What to offer the player, or null. `scene` is the host scene loaded; at is [x, z] in that scene's metres.
 * point is where the prompt hangs, also in that scene's metres. */
export function crossingAt({ scene, at, floor = 0, busy = false, ...gates }) {
  if (!Object.hasOwn(crossings, scene) || busy || floor !== 0) return null
  const side = crossings[scene], [dx, dz] = side.origin, x = at[0] + dx, z = at[1] + dz
  if (!(x > west && x < east && z >= side.near[0] && z <= side.near[1]) || !crossingOpen(gates)) return null
  const wall = side.ahead > 0 ? side.near[1] + .25 : side.near[0] - .22
  return { from: scene, to: side.to, label: side.label, point: [x - dx, kabadiSeam.y + 1.45, wall - dz] }
}

/** The page to load, or null unless Kabir is at the end and facing it. yaw is the camera's. */
export function crossingURL(href, { yaw, ...state }) {
  const offer = crossingAt(state)
  if (!offer || !Number.isFinite(yaw) || Math.cos(yaw) * crossings[offer.from].ahead <= 0) return null
  const offset = state.at[0] + crossings[offer.from].origin[0] - middle
  const url = new URL(travelURL(href, offer.to))
  url.searchParams.delete('resume')
  url.searchParams.set('via', `upper-lane:${offer.from}:${offset.toFixed(2)}:${yaw.toFixed(3)}`)
  return url.href
}

const via = /^upper-lane:(street|road):(-?\d{1,2}(?:\.\d{1,3})?):(-?\d{1,2}(?:\.\d{1,3})?)$/

/** [x, z, yaw] in the loaded scene's metres for a crossing arrival, else undefined: any other via, the wrong
 * scene, a locked route or a heading that did not come through the seam. */
export function crossingArrival(params, scene, gates) {
  const [, from, offset, yaw] = via.exec(params.get('via') ?? '') ?? []
  if (!from || crossings[from].to !== scene || Math.cos(yaw) * crossings[from].ahead <= 0 || !crossingOpen(gates)) return
  const [dx, dz] = crossings[scene].origin
  const x = Math.min(SIDE[1], Math.max(SIDE[0], middle + Number(offset)))
  return [x - dx, crossings[scene].stand - dz, Number(yaw)]
}
