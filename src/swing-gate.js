// A gate on a hinge: shut until someone opens it, and it swings shut again once they are well past.
import { installProps } from './props.js'
import { foley } from './foley.js'

const smooth = t => t * t * (3 - 2 * t)
const ROOM = .22 // half a person, as in place.js canWalk

/** Whether a shut gate stops someone at x, z. `yaw` is the way its leaf runs from the hinge. */
export function gateStops({ at: [hingeX, , hingeZ], yaw = 0, width }, x, z) {
  const dx = x - hingeX, dz = z - hingeZ, cos = Math.cos(yaw), sin = Math.sin(yaw)
  const along = dx * cos - dz * sin, across = dx * sin + dz * cos
  return along > -ROOM && along < width + ROOM && Math.abs(across) < ROOM + .05
}

/** What opening the gate sets off: `run` once, the first time it opens while `due()`. */
export function firstOpening(due, run) {
  let done = false
  return () => {
    if (done || !due()) return
    done = true
    run()
  }
}

/**
 * gate: { name, file, at, yaw, width, swing }. at is the foot of the hinge; swing is how far it turns, in radians.
 * barriers: the list the walker checks (world.js). Without its model the way simply stays open.
 * where() gives the walker's [x, z]; held() stands it open, for a filmed scene.
 */
export async function createSwingGate(scene, gate, { floor, sun, barriers, where, held = () => false, leave = 4 }) {
  const { [gate.name]: node } = await installProps(scene, [{ ...gate, shadow: [.1, .1] }], floor, sun)
  if (!node) return null
  const yaw = gate.yaw ?? 0
  const middle = [gate.at[0] + Math.cos(yaw) * gate.width / 2, gate.at[2] - Math.sin(yaw) * gate.width / 2]
  let goal = Number(gateStops(gate, ...where())), turned = goal // a save made in the gateway finds it open
  const stops = (x, z) => goal === 0 && gateStops(gate, x, z)
  const turn = () => { node.rotation.y = yaw + gate.swing * smooth(turned) }
  turn()
  barriers.push(stops)
  const tick = scene.onBeforeRenderObservable.add(() => {
    if (!goal && held()) { goal = turned = 1; turn() } // a shut leaf would stand in front of the camera
    if (goal && turned === 1 && !held()) {
      const [x, z] = where()
      const away = Math.hypot(x - middle[0], z - middle[1])
      if (away > leave) { goal = 0; if (away < leave * 3) foley('gate', .6) }
    }
    if (turned === goal) return
    const step = Math.min(.05, scene.getEngine().getDeltaTime() / 1000) / 1.15
    turned = goal ? Math.min(1, turned + step) : Math.max(0, turned - step)
    turn()
  })
  node.onDisposeObservable.addOnce(() => {
    scene.onBeforeRenderObservable.remove(tick)
    barriers.splice(barriers.indexOf(stops), 1)
  })
  return {
    middle,
    get shut() { return goal === 0 },
    open() { if (!goal) { goal = 1; foley('gate') } }
  }
}
