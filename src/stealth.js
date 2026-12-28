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
    guards: level.routes.map(route => {
      // A checkpoint may sit on a patrol waypoint. Begin a little farther
      // along that patrol so a retry cannot start in immediate contact.
      const start = Math.max(0, route.findIndex(at => gap(at, arrival) > 1.25))
      const direction = route.length === 1 ? 0 : start === route.length - 1 ? -1 : 1
      const next = start + direction
      return {
        at: [...route[start]], yaw: direction ? bearing(route[start], route[next]) : 0,
        next, direction, pause: 1, mode: 'patrol', suspicion: 0,
        target: null, departure: null, witnessed: false
      }
    })
  }
}

export function nearbyAction(level, state, at) {
  if (state.caught) return null
  const objective = level.objectives[state.progress]
  if (state.hidden) return { hide: state.hidden, label: 'Leave hiding spot' }
  if (objective && !objective.hide && gap(at, objective.at) <= (objective.radius ?? 1.15)) {
    return { objective, label: objective.hint ?? objective.label }
  }
  if (!objective && level.objectives.length) return null
  const hide = level.hides.find(spot => gap(at, spot.at) <= (spot.radius ?? 1))
  return hide ? { hide, label: 'Hide · ' + hide.name } : null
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

export function stepStealth(level, previous, { at, moving, slow, interact, holding }, dt) {
  if (previous.caught || (previous.progress > 0 && previous.progress === level.objectives.length)) return previous
  const state = { ...previous, guards: previous.guards.map(guard => ({ ...guard })) }
  const action = nearbyAction(level, state, at)
  if (interact && action?.hide) {
    state.hidden = state.hidden ? null : action.hide
    for (const guard of state.guards) {
      guard.witnessed = Boolean(state.hidden && canSee(guard, at, level.obstacles))
    }
  }

  // Where the player is a guest, being seen, heard or bumped into is fine.
  const welcome = (level.welcome ?? []).some(([x0, x1, z0, z1]) => at[0] > x0 && at[0] < x1 && at[1] > z0 && at[1] < z1)
  const next = level.objectives[state.progress]
  const waitingInCover = next?.hide && state.hidden?.name === next.hide
  const objective = waitingInCover ? next : action?.objective
  const seconds = objective?.seconds ?? 0
  const acting = objective && (waitingInCover || (seconds ? holding : interact))
  state.hold = acting && seconds ? Math.min(seconds, state.hold + dt) : 0
  const noise = Math.max(
    acting ? (objective.noise ?? (seconds ? 5 : 0)) : 0,
    moving && !state.hidden ? (slow ? .85 : 3.4) : 0
  )

  for (const [index, guard] of state.guards.entries()) {
    const distance = gap(guard.at, at)
    const seeing = !welcome && (!state.hidden || guard.witnessed) && canSee(guard, at, level.obstacles)
    const hearing = !welcome && noise > 0 && distance <= noise &&
      (distance <= noise * .35 || !blocked(guard.at, at, level.obstacles))
    const sight = moving && slow ? .62 : 1.05
    guard.suspicion = clamp(guard.suspicion + dt * (seeing ? sight : hearing ? .48 : -.28), 0, 1)
    if ((distance <= .48 && !welcome) || guard.suspicion >= 1) {
      guard.suspicion = 1
      guard.mode = 'alert'
      state.caught = true
      continue
    }
    if (seeing || hearing) guard.target = [...at]
    if (guard.suspicion >= .3) {
      guard.departure ??= [...guard.at]
      guard.mode = 'suspicious'
      if (guard.target) follow(guard, guard.target, seeing || hearing ? .95 : .7, dt, level.obstacles)
    } else {
      guard.mode = guard.suspicion > 0 ? 'suspicious' : 'patrol'
      if (!guard.suspicion) guard.target = null
      const route = level.routes[index]
      if (guard.departure) {
        if (follow(guard, guard.departure, 1.25, dt, level.obstacles)) guard.departure = null
      } else if (guard.pause > 0) guard.pause -= dt
      else if (follow(guard, route[guard.next], 1.25, dt, level.obstacles)) {
        guard.pause = .9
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
  const checkpoint = level.checkpoints.findIndex(pose => gap(at, pose) <= .7)
  if (checkpoint !== -1) state.checkpoint = checkpoint
  return state
}
