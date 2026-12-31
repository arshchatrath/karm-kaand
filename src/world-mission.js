import { missionCastLoader } from './cast.js'
import { installPlaceMission } from './missions.js'
import { places } from './place.js'
import { loadProp } from './props.js'

export function missionView(anchor, move) {
  const turn = move.yaw(0)
  const here = () => move.local(anchor.position.x, anchor.position.z)
  const step = (x, z) => {
    const at = move.flat(x, z)
    anchor.position.x = at[0]
    anchor.position.z = at[1]
  }
  return {
    position: {
      get x() { return here()[0] },
      set x(x) { step(x, here()[1]) },
      get z() { return here()[1] },
      set z(z) { step(here()[0], z) },
      get y() { return anchor.position.y },
      set y(y) { anchor.position.y = y },
      set(x, y, z) { step(x, z); anchor.position.y = y }
    },
    rotation: {
      get x() { return anchor.rotation.x },
      set x(x) { anchor.rotation.x = x },
      get y() { return anchor.rotation.y - turn },
      set y(y) { anchor.rotation.y = y + turn },
      set(x, y, z) { anchor.rotation.set(x, y + turn, z) }
    },
    cameraRotation: anchor.cameraRotation
  }
}

export async function installWorldMission(scene, anchor, world, motor, id, options) {
  const place = world.loaded.get(id)
  if (!place || !['house', 'office', 'site'].includes(id)) return null
  const move = place.forward
  const view = missionView(anchor, move)
  const live = await world.live()
  const localFloor = () => motor.state.floor ? (motor.state.floor - 1) % 16 : 0
  const localMotor = {
    terrain: place.terrain,
    get busy() { return motor.busy },
    get state() { return { ...motor.state, floor: localFloor(), height: motor.state.height - place.lift } },
    clear: (x, z, floor) => motor.clear(...move.flat(x, z), world.floorFor(id, floor)),
    reset: (_, level) => motor.reset(anchor.position, world.floorFor(id, level)),
    update: (_, dt, input) => motor.update(anchor.position, dt, { ...input, yaw: move.yaw(input.yaw) }),
    stop: () => motor.stop()
  }
  if (places[id].props && !place.props) {
    place.props = Object.fromEntries(await Promise.all(places[id].props.map(async spec => {
      const model = await loadProp(scene, spec)
      model.parent = place.root
      const stop = live.follow(model, { shadow: false })
      model.onDisposeObservable.addOnce(stop)
      return [spec.name, model]
    })))
  }
  const active = await installPlaceMission(scene, view, id, place, {
    ...options, motor: localMotor, live, preserveEntry: true,
    parent: place.root, loadPerson: missionCastLoader(id)
  })
  return active && {
    ...active,
    get complete() { return active.complete },
    get busy() { return active.busy },
    get grounded() { return active.grounded },
    get act() {
      const act = active.act
      return act?.at ? { ...act, at: move.flat(...act.at), yaw: move.yaw(act.yaw) } : act
    },
    get objective() {
      const goal = active.objective
      return goal && { ...goal, place: id, at: move.flat(...goal.at), floor: world.floorFor(id, goal.floor) }
    }
  }
}
