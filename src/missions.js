import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { denLevel, removeBakedDenProps, renderDen, showBagChoice } from './den.js'
import { readSiteProgress } from './site-save.js'
import officeLevel from '../tools/places/office-level.json' with { type: 'json' }
import houseLevel from '../tools/places/house-level.json' with { type: 'json' }
import { houseMic } from './house-mic.js'
import { houseCameras, houseStory, nightHouseStory } from './house-story.js'
import { officeStory, officeWorldStory } from './office-story.js'
import { createGuardFallback, installMission } from './mission.js'
import { loadPerson } from './people.js'
import { readProgress } from './stealth.js'

// One entry per place in place.js. guards: one name from src/people.js per route in the level.
// The level comes from the place's builder, and an entry may rewrite its words. Its rules are in src/stealth.js.
const missions = {
  site: { guards: ['shopkeeper', 'guard'] },
  office: {
    guards: officeLevel.routes.map(() => 'guard'),
    level: officeStory(officeLevel)
  },
  house: {
    guards: houseLevel.routes.map(() => 'ira-father'),
    // Kabir is a guest in the living and dining room. Only the passage and the study are off limits.
    // At the far end of his round he stops for one whole play of his habit: he sets his glasses straight.
    level: houseStory({
      welcome: [[-4.04, 4.04, -3.54, 3.58]], ...houseLevel,
      routes: houseLevel.routes.map(([[x, z], ...rest]) => [[x, z, 6], ...rest])
    })
  }
}

export function missionLevel(name, place, worldStory = false) {
  if (!Object.hasOwn(missions, name)) return null
  const level = name === 'site' ? denLevel(place) : worldStory
    ? name === 'office' ? officeWorldStory(officeLevel) : nightHouseStory(houseLevel)
    : missions[name].level
  return { ...level, id: name, walk: place.walk, obstacles: place.obstacles }
}

const TOW = 1.55

/** Pulls the cart along the player's own footsteps, so it goes round corners. It only ever stands on clear floor:
 * where a footstep is too close to a wall, it goes on to the next one that is not. */
export function towCart({ bag, handcart }, clear) {
  let trail = []
  return (state, at, yaw, reset) => {
    if (state.progress < 1) return
    if (handcart) {
      const cart = handcart.position
      if (reset) {
        // Behind the player, or as far back as the wall allows.
        let back = 0
        while (back < TOW && clear(at.x - Math.sin(yaw) * (back + .05), at.z - Math.cos(yaw) * (back + .05))) back += .05
        cart.x = at.x - Math.sin(yaw) * back
        cart.z = at.z - Math.cos(yaw) * back
        trail = []
      }
      const last = trail.at(-1) ?? [cart.x, cart.z]
      if (Math.hypot(at.x - last[0], at.z - last[1]) > .02) trail.push([at.x, at.z])
      let from = [cart.x, cart.z], slack = -TOW, blocked = false
      for (const step of trail) { slack += Math.hypot(step[0] - from[0], step[1] - from[1]); from = step }
      let [x, z] = [cart.x, cart.z]
      while (trail.length && (slack > 0 || blocked)) {
        const [toX, toZ] = trail[0], gap = Math.hypot(toX - x, toZ - z)
        const part = !blocked && gap > slack ? slack / gap : 1
        x += (toX - x) * part
        z += (toZ - z) * part
        slack -= gap
        if (part === 1) trail.shift()
        blocked = !clear(x, z)
        if (!blocked) { cart.x = x; cart.z = z }
      }
      const dx = at.x - cart.x, dz = at.z - cart.z
      if (Math.hypot(dx, dz) > .3) handcart.rotation.y = Math.atan2(dx, dz) - Math.PI / 2
    }
    if (bag && state.progress >= 2) {
      bag.position.set(handcart?.position.x ?? at.x, .54, handcart?.position.z ?? at.z)
      bag.rotation.y = handcart?.rotation.y ?? yaw
    }
  }
}

/** Load only local game assets. A missing costume still leaves a visible patrol.
 * null when the place has no mission, or when it is already done: then it is an ordinary place again. */
export async function installPlaceMission(scene, camera, name, place, options = {}) {
  const level = missionLevel(name, place, options.preserveEntry)
  if (!level) return null
  const saveKey = 'margin.mission.' + name
  let storage
  try { storage = options.storage === undefined ? globalThis.localStorage : options.storage } catch {}
  const saved = name === 'site' ? readSiteProgress(storage) : readProgress(storage, saveKey, level)
  if (name === 'site' && place.props) {
    removeBakedDenProps(scene?.getMeshByName?.('stock'), level, place.props)
    if (saved?.done) {
      place.props.bag?.setEnabled(false)
      place.props.handcart?.setEnabled(false)
    }
  }
  if (level.restart && saved?.done || saved?.progress === level.objectives.length) return null
  const assetRoot = (import.meta.env?.BASE_URL ?? './') + 'people/'
  const load = options.loadPerson ?? loadPerson
  const live = await place.live?.().catch(() => null)
  const guards = await Promise.all(level.routes.map(async (_, index) => {
    const person = missions[name].guards[index]
    const [x, z] = level.routes[index][0]
    const y = level.floors?.[level.guardFloors?.[index]]?.y ?? 0
    try {
      const actor = await load(scene, person, { assetRoot, position: new Vector3(x, y, z), sunDirection: options.sunDirection, terrain: options.parent ? place.terrain : undefined })
      if (options.parent) actor.root.parent = options.parent
      const stop = (options.live ?? live)?.follow(actor.root, { shadow: false }) // the person draws their own
      return { ...actor, dispose() { stop?.(); actor.dispose() } }
    } catch {
      if (scene.isDisposed) return null
      const actor = createGuardFallback(scene)
      if (options.parent) actor.root.parent = options.parent
      actor.root.position.y += y
      return actor
    }
  }))
  if (scene.isDisposed) return null
  const renderMic = level.restart && options.parent ? houseMic(scene, options.parent) : null
  return installMission(scene, camera, level, {
    paused: options.paused, onProgress: options.onProgress, storage, motor: options.motor, idlePrompt: options.idlePrompt, playCue: options.playCue,
    noCatch: options.noCatch, preserveEntry: options.preserveEntry,
    saveOnComplete: name !== 'site' || options.preserveEntry,
    onComplete: name === 'site' && !options.preserveEntry
      ? state => showBagChoice(storage, state.checkpoint, options.onComplete)
      : options.onComplete,
    saved: level.restart ? { progress: 0, checkpoint: -1 } : saved, saveKey, eyeHeight: place.spawn?.[1], guards,
    onFrame: level.restart ? state => {
      scene.metadata.houseBeams = state.house?.beams ?? houseCameras(0)
      renderMic?.(state)
    } : name === 'site' && place.props ? renderDen(place.props, level) : undefined,
    onDispose: level.restart ? () => { delete scene.metadata.houseBeams } : undefined
  })
}
