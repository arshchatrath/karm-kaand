// Kabir's room is too tight for the shoulder boom, so inside it the eye camera renders.
// Lane metres, from tools/places/basti.py: DOOR, X0, X1, Y0, Y1 (Blender y is the game's z).
const ROOM = { x0:-2.78, x1:.82, z0:1.58, z1:4.78 }
const DOOR = [-.48, .64]
// The facade's outer face. Leaving takes a little more, so standing on the sill does not flicker.
const SILL = 1.4, STEP_OUT = 1.3

/** A test of whether a spot is in the room, or null where the scene has no such room.
 * scene: the scene asked for. join: the loaded place's join, which turns the lane into street metres. */
export function homeRoom(scene, join, move) {
  const joined = join?.to === 'basti'
  if (!joined && scene !== 'basti' && scene !== 'basti-night') return null
  let lane = (x,z) => [x,z]
  if (joined) {
    const [ox,oz] = move.flat(0,0), [ax,az] = move.flat(1,0), [bx,bz] = move.flat(0,1)
    lane = (x,z) => [(x-ox)*(ax-ox)+(z-oz)*(az-oz), (x-ox)*(bx-ox)+(z-oz)*(bz-oz)]
  }
  let inside = false
  const home = (x,z) => {
    const [u,v] = lane(x,z)
    const doorway = u > DOOR[0] && u < DOOR[1]
    inside = v < ROOM.z0
      ? doorway && v >= (inside ? STEP_OUT : SILL)
      : u > ROOM.x0 && u < ROOM.x1 && v < ROOM.z1
    return inside
  }
  // Outside, the shoulder boom stops at the facade rather than looking back through
  // the doorway, where the curtain and open door cover half of him.
  const at = joined ? move.flat : (u,v) => [u,v]
  home.wall = [...at(ROOM.x0,SILL), ...at(ROOM.x1,SILL)]
  return home
}

/** How far C still has to lower the eye camera. A mission lowers the anchor itself,
 * so only what it has not already taken is left. Shift's half crouch moves nothing. */
export function eyeDrop(crouch, standing, y) {
  return Math.max(0, .32*Math.max(0,(crouch-.55)/.45) - Math.max(0,standing-y))
}
