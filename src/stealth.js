const clamp = (value, min, max) => Math.max(min, Math.min(max, value))
const gap = ([x, z], [a, b]) => Math.hypot(x - a, z - b)
export const angleDelta = (from, to) => Math.atan2(Math.sin(to - from), Math.cos(to - from))
export const bearing = ([x, z], [a, b]) => Math.atan2(a - x, b - z)

export function normalizeLevel(level) {
  const spawn = level.spawn.length === 4
    ? [level.spawn[0], level.spawn[2], level.spawn[3]]
    : level.spawn
  return {
    ...level, spawn,
    obstacles: level.obstacles ?? [],
    hides: level.hides ?? [],
    routes: (level.routes ?? []).filter(route => route.length),
    checkpoints: level.checkpoints ?? [],
    objectives: level.objectives ?? []
  }
}

// Slab intersection against the level's top-down obstacle rectangles.
export function blocked(from, to, obstacles) {
  return obstacles.some(([x, z, width, depth]) => {
    let enter = 0
    let leave = 1
    for (const [axis, centre, size] of [[0, x, width], [1, z, depth]]) {
      const offset = from[axis] - centre
      const delta = to[axis] - from[axis]
      if (!delta) {
        if (Math.abs(offset) > size / 2) return false
        continue
      }
      const a = (-size / 2 - offset) / delta
      const b = (size / 2 - offset) / delta
      enter = Math.max(enter, Math.min(a, b))
      leave = Math.min(leave, Math.max(a, b))
      if (enter > leave) return false
    }
    return true
  })
}

export function canSee(guard, at, obstacles) {
  return gap(guard.at, at) <= 6 &&
    Math.abs(angleDelta(guard.yaw, bearing(guard.at, at))) <= Math.PI / 3 &&
    !blocked(guard.at, at, obstacles)
}

export function readProgress(storage, key, level) {
  try {
    const value = JSON.parse(storage.getItem(key))
    if (value?.version === 1 && Number.isInteger(value.progress) &&
        value.progress >= 0 && value.progress <= level.objectives.length &&
        Number.isInteger(value.checkpoint) && value.checkpoint >= -1 &&
        value.checkpoint < level.checkpoints.length) return value
  } catch {}
  return { version: 1, progress: 0, checkpoint: -1 }
}

/** done tells the rest of the game, such as the chapter title in index.html, that this mission is over. */
export function writeProgress(storage, key, state, done) {
  try {
    storage.setItem(key, JSON.stringify({
      version: 1, progress: state.progress, checkpoint: state.checkpoint, done: done || undefined
    }))
  } catch {}
}

export function createStealth(level, { progress = 0, checkpoint = -1 } = {}) {
  const arrival = level.checkpoints[checkpoint] ?? level.spawn
  return {
    progress, checkpoint, hidden: null, hold: 0, caught: false,
    guards: level.routes.map((route,index) => {
      // A checkpoint may sit on a patrol waypoint. Begin a little farther
      // along that patrol so a retry cannot start in immediate contact.
      const start = Math.max(0, route.findIndex(at => gap(at, arrival) > 1.25))
      const direction = route.length === 1 ? 0 : start === route.length - 1 ? -1 : 1
      const next = start + direction
      return {
        at: [...route[start]], yaw: direction ? bearing(route[start], route[next]) : 0,
        next, direction, pause: 1, mode: 'patrol', suspicion: 0,
        target: null, departure: null, witnessed: false,
        floor:level.guardFloors?.[index] ?? 0
      }
    })
  }
}

export function nearbyAction(level, state, at, floor=state.floor ?? 0) {
  if (state.caught) return null
  const objective = level.objectives[state.progress]
  if (state.hidden) return { hide: state.hidden, label: 'Leave hiding spot' }
  if (objective && (level.objectiveReady?.(objective, state) ?? true) && (objective.floor ?? 0) === floor && !objective.hide && gap(at, objective.at) <= (objective.radius ?? 1.15)) {
    return { objective, label: objective.hint ?? objective.label }
  }
  if (!objective && level.objectives.length) return null
  const hide = level.hides.find(spot => (spot.floor ?? 0) === floor && gap(at, spot.at) <= (spot.radius ?? 1))
  return hide ? { hide, label: 'Hide · ' + hide.name } : null
}

export function waitingInCover(level, state) {
  const next = level.objectives[state.progress]
  return Boolean(state.hidden && next?.hide &&
    (next.hide === '*' || state.hidden.name === next.hide) &&
    (level.objectiveReady?.(next, state) ?? true))
}

function follow(guard, target, speed, dt, obstacles) {
  const distance = gap(guard.at, target)
  if (distance < .04) return true
  const heading = bearing(guard.at, target)
  guard.yaw += clamp(angleDelta(guard.yaw, heading), -2.9 * dt, 2.9 * dt)
  if (Math.abs(angleDelta(guard.yaw, heading)) > .23) return false
  const stride = Math.min(distance, speed * dt)
  const next = [
    guard.at[0] + Math.sin(heading) * stride,
    guard.at[1] + Math.cos(heading) * stride
  ]
  if (!blocked(guard.at, next, obstacles)) guard.at = next
  return gap(guard.at, target) < .04
}

export function stepStealth(level, previous, { floor=0, ...input }, dt) {
  if (previous.caught || (previous.progress > 0 && previous.progress === level.objectives.length)) return previous
  const { at, moving, slow, interact, holding, coverAt, airborne } = input
  const state = { ...previous, floor, task: '', signal: '', line: '', meter: undefined, meterLabel: undefined,
    watch: undefined, cue: undefined, tone: undefined, shadow: false, cameraLight: undefined,
    guards: previous.guards.map(guard => ({ ...guard, blind: false, listening: false })) }
  level.advance?.(state, { ...input, floor }, dt)
  if (state.caught) return state
  const action = nearbyAction(level, state, at)
  const playerObstacles = level.floors?.[floor]?.obstacles ?? level.obstacles
  if (interact && action?.hide) {
    state.hidden = state.hidden ? null : action.hide
    for (const guard of state.guards) {
      guard.witnessed = Boolean(state.hidden && guard.floor === floor && canSee(guard, at, playerObstacles))
    }
  }

  // Where the player is a guest, being seen, heard or bumped into is fine.
  const welcome = (level.welcome ?? []).some(([x0, x1, z0, z1]) => at[0] > x0 && at[0] < x1 && at[1] > z0 && at[1] < z1)
  const next = level.objectives[state.progress]
  const waiting = waitingInCover(level, state)
  const objective = waiting ? next : action?.objective
  const seconds = objective?.seconds ?? 0
  const acting = objective && (waiting || objective.threshold || (seconds ? holding : interact))
  state.hold = acting && seconds ? Math.min(seconds, state.hold + dt) : 0
  const noise = Math.max(
    acting ? (objective.noise ?? (seconds ? 5 : 0)) : 0,
    moving && !state.hidden ? (slow ? .85 : 3.4) : 0
  )

  for (const [index, guard] of state.guards.entries()) {
    if (airborne?.(index) || guard.away || guard.listening) continue
    const distance = gap(guard.at, at)
    const guardFloor = level.floors?.[guard.floor ?? 0]
    const obstacles = guardFloor ? [...guardFloor.obstacles ?? [],...guardFloor.holes ?? []] : level.obstacles
    const sameFloor = (guard.floor ?? 0) === floor
    const seeing = !guard.blind && sameFloor && !welcome && (!state.hidden || guard.witnessed) && canSee(guard, at, playerObstacles)
    const hearing = !guard.blind && sameFloor && !welcome && noise > 0 && distance <= noise &&
      (distance <= noise * .35 || !blocked(guard.at, at, playerObstacles))
    const sight = moving && slow ? .62 : 1.05
    guard.suspicion = clamp(guard.suspicion + dt * (seeing ? sight : hearing ? .48 : -.28), 0, 1)
    if (!input.noCatch && ((sameFloor && distance <= .48 && !welcome) || guard.suspicion >= 1)) {
      guard.suspicion = 1
      guard.mode = 'alert'
      state.caught = true
      level.caughtBy?.(state)
      continue
    }
    if (seeing || hearing) {
      guard.target = [...at]
      guard.cover = null
    } else if (coverAt && guard.target && !guard.cover && guard.suspicion >= .25) {
      const spot = coverAt(guard,index)
      if (spot) guard.cover = { ...spot, left:3, hold:0 }
    }
    if (guard.cover) {
      const cover = {...guard.cover, left:guard.cover.left-dt}
      guard.cover=cover
      const holding = cover.hold > 0
      if (holding) cover.hold-=dt
      else if (follow(guard,cover.at,.8,dt,obstacles)) cover.hold=2.1
      if (holding ? cover.hold <= 0 : cover.left <= 0) {
        guard.cover=null
        guard.target=null
      }
      continue
    }
    if (guard.suspicion >= .3) {
      guard.departure ??= [...guard.at]
      guard.mode = 'suspicious'
      if (guard.target) follow(guard, guard.target, seeing || hearing ? .95 : .7, dt, obstacles)
    } else {
      guard.mode = guard.suspicion > 0 ? 'suspicious' : 'patrol'
      if (!guard.suspicion) guard.target = null
      const route = level.routes[index]
      if (guard.departure) {
        if (follow(guard, guard.departure, level.pace ?? 1.25, dt, obstacles)) guard.departure = null
      } else if (guard.pause > 0) guard.pause -= dt
      else if (follow(guard, route[guard.next], level.pace ?? 1.25, dt, obstacles)) {
        guard.pause = guard.stay = route[guard.next][2] ?? .9 // a patrol point may say how long to stand there
        if (guard.next === 0) guard.direction = Math.abs(guard.direction)
        if (guard.next === route.length - 1) guard.direction = -Math.abs(guard.direction)
        guard.next += guard.direction
      }
    }
  }

  if (state.caught) return state
  if (acting && state.hold >= seconds) {
    state.progress++
    state.hold = 0
  }
  const checkpoint = level.checkpoints.findIndex(pose => (pose[3] ?? 0) === floor && gap(at, pose) <= .7)
  if (checkpoint !== -1) state.checkpoint = checkpoint
  if (level.checkpointFor) state.checkpoint = level.checkpointFor(state)
  return state
}
