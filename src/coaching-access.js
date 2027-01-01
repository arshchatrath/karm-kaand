import { insideCoaching } from './coaching-layout.js'
import { classroomDoors, roofDoor, stairHeight } from './coaching-stairs.js'
import { arrivalSpawn, places } from './place.js'

// Reserve the next two via indices for B. The original exits stay untouched:
// autos, old links and the level picker still use the ground routes and room A.
const enterB = 'street:6', leaveB = 'classroom:1'
const [a, b] = classroomDoors
// Back out of a class facing the stairs. B's door is too near the dead end for
// the camera boom, so that return stands 1.2 m up the corridor, still in reach.
const returns = new Map([[a, [...a.stand, 0]], [b, [b.stand[0], b.stand[1] + 1.2, 0]]])
// Just inside the door at [4.6, 4.65], looking across the room. The exit's own
// spawn faces away from a wall 0.28 m behind and squeezes the camera to 0.16 m.
// E reach (1.5 m) keeps it near that wall, so the heading is diagonal, and it
// stands nearer the door than the light switch beside it, or E takes the switch.
const inside = [3.25, 4.3, -2 * Math.PI / 3]
export const classroomVariant = params => params.get('via') === enterB ? 'B' : 'A'

export function coachingFloors(name, place) {
  if (name === 'street' && place.floors?.[a.floor] && place.floors[roofDoor.floor]) return place.floors
}

// Only the part already in the scene loses its door. Autos have no `to`, so
// they must never match a missing join.
export const beyondJoin = join => exit => !join || exit.to !== join.to

export function walkingExits(name, variant, floors) {
  const exits = places[name].exits
  if (name === 'classroom' && variant === 'B') return [{ ...exits[0], via: leaveB }]
  if (!floors) return exits
  const classroom = exits.find(exit => exit.to === 'classroom')
  const upstairs = (exit, door, via) => ({
    ...exit, via, at: door.at, floor: door.floor,
    label: door.name ? 'Enter Classroom ' + door.name : 'Step onto the roof',
    mapLabel: door.name ? 'Class ' + door.name : 'Roof'
  })
  const doors = exits.map((exit, i) => {
    if (exit === classroom) return upstairs(exit, a, 'street:' + i)
    if (exit.to === 'rooftop') return upstairs(exit, roofDoor, 'street:' + i)
    return exit
  })
  doors.push(upstairs(classroom, b, enterB))
  return doors
}

/** Where E aims at a walking door. The joined city numbers its floors differently from the coaching
 * storeys, so it passes its own floorFor (world.js); a place on its own passes nothing. */
export const doorPoint = (exit, terrain, floorFor) => {
  const floor = exit.floor ?? 0
  return [exit.at[0], terrain.heightAt(...exit.at, floorFor ? floorFor('street', floor) : floor) + 1.45, exit.at[1]]
}

export function walkingArrival(params, name, floors, access) {
  const via = params.get('via')
  if (name === 'classroom' && (via === 'street:0' || via === enterB)) return { spawn: inside }
  if (name === 'street') {
    const door = via === 'classroom:0' ? a : via === leaveB ? b :
      via === 'rooftop:0' && access.rooftop === true ? roofDoor : null
    if (door && floors) return { spawn: returns.get(door) ?? [...door.stand, -door.yaw], floor: door.floor }
    if (via === leaveB) return { spawn: places.classroom.exits[0].spawn }
  }
  return { spawn: arrivalSpawn(params, name) }
}

export function coachingTitle(floor) {
  if (floor === a.floor) return 'Coaching · First floor'
  if (floor === roofDoor.floor) return 'Roof landing'
  if (floor) return floor % 2 ? 'Coaching stairs' : 'Coaching · Floor ' + floor / 2
}

// A floor code covers half of each flight, so the two flights meet at one end
// only: the rear landing on odd codes, the front landing on even ones. Close the
// other end, or the shortest way round the divider leads back to the last storey.
// The ground and the roof are already closed there.
export const storeyWalls = floors => floors?.map((floor, i) => i === 0 || i === roofDoor.floor ? floor : {
  ...floor, obstacles: [...floor.obstacles, i % 2 ? [7.085, 6.58, .07, 3.84] : [7.085, 7.84, .07, 3.72]]
})

// Aim just past the change of floor on the next flight. The local obstacle
// map guides the player around the central divider at each switchback.
export function coachingGoal(next, point, floor) {
  if (!point) return
  const door = next === 'classroom' ? a : next === 'rooftop' ? roofDoor : null
  const target = door?.floor ?? 0
  if (floor === target) {
    if (door) return { at: door.stand, text: door === a ? 'Enter Classroom A.' : 'Go through the roof door to meet Ira.' }
    return
  }
  const up = floor < target
  const at = floor % 2 ? [up ? 8 : 6.1, 7] : [up ? 6.1 : 8, 7.5]
  const destination = door === a ? 'Classroom A on the first floor' : door ? 'the roof' : 'the street'
  const way = up ? 'up' : 'down'
  return { at, near: 'Go ' + way, text: 'Take the stairs ' + way + ' to ' + destination + '.' }
}

// The glowing goal is 1.9 m wide and 2.6 m tall. Keep it off the flights and
// inside the corridor; the card and the map lead round the turns.
export function coachingGlow(goal, floor) {
  if (!goal) return null
  if (goal === a.stand) return [-.5, a.stand[1]]
  if (goal === roofDoor.stand) return [6.24, roofDoor.stand[1]]
  return floor ? null : stairHeight(...goal) === undefined ? goal : [6.1, 5]
}

/** Where the stairs start on each storey, for the small map. */
export const stairMarks = floors => floors ? floors.flatMap((_, floor) => floor % 2 ? [] :
  { at: floor === roofDoor.floor ? [8, 7.5] : floor ? [7.085, 5.4] : [6.1, 7.5], floor, stairs: true, mapLabel: 'Stairs' }) : []

export const insideCentre = (x, z) => insideCoaching(x, z) || stairHeight(x, z) !== undefined
