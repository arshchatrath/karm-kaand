import { mapPosition } from './map-position.js'
import { upperLaneHeight } from './upper-lane.js'
import { interiors, sections } from './world-layout.js'

// Spots on public/guide/city-map.webp, given in world metres so they match the drawn map.
// Access rules stay in city-route.js: everything here only reads getRoute().
const at = mapPosition
const [houseLeft, houseRight, houseFront, houseBack] = interiors.house
const [roadX, , roadZ] = sections.road.at
const house = at(roadX + (houseLeft + houseRight) / 2, roadZ + (houseFront + houseBack) / 2)

export const spots = [
  { key: 'junkyard', ids: ['junkyard'], ...at(-12, 54) },
  { key: 'site', ids: ['site'], ...at(21, 54) },
  { key: 'rooftop', ids: ['rooftop'], tag: 'Roof', ...at(-4, 9) },
  { key: 'classroom', ids: ['classroom'], tag: 'Classroom', ...at(-4, -6) },
  { key: 'house', ids: ['house'], ...house },
  { key: 'office', ids: ['office'], ...at(96, 11.5) },
  { key: 'platform', ids: ['platform'], ...at(158, -8) },
  { key: 'home', ids: ['basti', 'basti-night'], ...at(-35, 11) },
  { key: 'road', ids: ['road'], ...at(70, -9) },
  { key: 'street', ids: ['street'], ...at(4, -21) },
  { key: 'hall', ids: ['hall'], ...at(56.5, -18) },
  { key: 'studio', ids: ['studio'], ...at(103, -18) },
]

export function canTravel({ destinations }, id, here, readOnly) {
  return !readOnly && id !== here && destinations.some(place => place.id === id && !place.locked)
}

/** Where the player stands inside a scene. name: the scene that is loaded (the host of a join),
 * join: what joinFor() gave or null, x and z: the player in the host's metres.
 * Upper Lane is cut from the Vijay Nagar bakes but is street ground, not the district. */
export function atlasLocation(name, join, x, z) {
  return join?.host === name && join.inside?.(x, z) &&
    !(join.to === 'basti' && upperLaneHeight(x, z) !== undefined) ? join.to : name
}

// One marker per spot. A shared spot (Kabir's home) offers the open next stop, else where the player is,
// else the first open entry, so it can never offer anything getRoute() has locked. It can be both
// current and next: by day in the room with the study night waiting.
export function atlasMarkers({ destinations, next, missionPlace }, here, readOnly = false) {
  return spots.flatMap(({ ids, ...spot }) => {
    const places = ids.map(id => destinations.find(place => place.id === id)).filter(Boolean)
    if (!places.length) return []
    const active = places.find(p => p.id === missionPlace)
    const ahead = !missionPlace && places.find(p => p.id === next && p.id !== here && !p.locked)
    const standing = places.find(p => p.id === here)
    const place = active || ahead || standing || places.find(p => !p.locked) || places[0]
    const current = Boolean(standing)
    const locked = !current && Boolean(place.locked)
    const isNext = Boolean(active || ahead)
    const onward = readOnly ? 'Travel is off during a mission' : isNext ? 'Next stop. Travel here' : 'Travel here'
    const why = active ? 'Current mission objective' : locked ? 'Locked. ' + place.note : !current ? onward
      : isNext ? 'You are here. ' + onward : 'You are here'
    const reason = place.mark ? why + '. ' + place.note : why
    return [{ ...spot, id: place.id, label: place.label, reason, current, locked, next: isNext, mark: place.mark,
      travel: canTravel({ destinations }, place.id, here, readOnly) }]
  })
}
