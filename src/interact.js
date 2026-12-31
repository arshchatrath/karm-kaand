export const LIFE_KEY = 'karm-kaand:life'

export function loadLife(storage) {
  let saved
  try { saved = JSON.parse(storage?.getItem(LIFE_KEY)) } catch {}
  const change = Object.create(null)
  for (const kind of ['doors', 'talk', 'switches']) {
    const values = saved?.v === 1 ? saved[kind] : null
    change[kind] = Object.assign(Object.create(null), values && typeof values === 'object' &&
      !Array.isArray(values) ? values : null)
  }
  return {
    ...change,
    save() {
      try { storage?.setItem(LIFE_KEY, JSON.stringify({ v: 1, ...change })) } catch {}
    },
  }
}

/** Use the player for reach and aiming. Occlusion is checked only for nearby candidates. */
export function createInteractions(player, clearance) {
  const actions = []
  return {
    add(action) {
      actions.push(action)
      return () => { const index = actions.indexOf(action); if (index >= 0) actions.splice(index, 1) }
    },
    pick() {
      const { x, y, z } = player.position
      const { x: pitch, y: yaw } = player.rotation
      const forwardX = Math.sin(yaw), forwardZ = Math.cos(yaw)
      let best = null, distance = Infinity
      for (const action of actions) {
        if (action.available && !action.available()) continue
        const [a, b, c] = action.point()
        const dx = a - x, dy = b - y, dz = c - z
        const gap = Math.hypot(dx, dz)
        if (gap > action.reach || gap >= distance || Math.abs(dy) > 1.2) continue
        const forward = dx * forwardX + dz * forwardZ
        if (gap > .1 && forward < gap * .55) continue
        if (Math.abs(Math.atan2(-dy, Math.max(.25, gap)) - pitch) > .95) continue
        const open = clearance?.(x, y, z, dx, dy, dz) ?? 1
        if ((1 - open) * Math.hypot(dx, dy, dz) > (action.edge ?? .22)) continue
        best = action
        distance = gap
      }
      return best
    },
  }
}
