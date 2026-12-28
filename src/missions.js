import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import junkyardLevel from '../tools/places/junkyard-level.json' with { type: 'json' }
import officeLevel from '../tools/places/office-level.json' with { type: 'json' }
import houseLevel from '../tools/places/house-level.json' with { type: 'json' }
import { createGuardFallback, installMission } from './mission.js'
import { loadPerson } from './people.js'
import { canWalk } from './place.js'
import { readProgress } from './stealth.js'

const [handcart, bag, yardExit] = junkyardLevel.objectives
const [file, copier, officeExit] = officeLevel.objectives
const desk = officeLevel.hides.find(spot => spot.name === 'Under the records desk')

// One entry per place in place.js. guards: one name from src/people.js per route in the level.
// The level comes from the place's builder, and an entry may rewrite its words. Its rules are in src/stealth.js.
const missions = {
  junkyard: {
    guards: ['shopkeeper', 'guard'],
    level: {
      ...junkyardLevel,
      objectives: [
        { ...handcart, label: 'Find a handcart', hint: handcart.label, noise: 1.4 },
        { ...bag, label: 'Find the sports bag in the store', hint: bag.label, noise: 1.6 },
        { ...yardExit, label: 'Get the bag out', hint: yardExit.label, noise: 0 }
      ]
    }
  },
  office: {
    guards: officeLevel.routes.map(() => 'guard'),
    level: {
      ...officeLevel,
      hides: officeLevel.hides.map(spot => spot === desk ? { ...spot, eye: .6 } : spot),
      objectives: [
        { ...file, label: 'Find the exam paper in the controller’s office', hint: file.label, noise: .8 },
        { ...copier, label: 'Start the photocopier in records', hint: 'Start the photocopier', seconds: 0, noise: 1.6 },
        { id: 'wait', at: desk.at, label: 'Hide under the records desk while it copies',
          hide: desk.name, seconds: copier.seconds, noise: 0 },
        { ...copier, id: 'copy', label: 'Collect the copy', seconds: .4, noise: .65 },
        { ...file, id: 'return', label: 'Put the original back', seconds: .8, noise: .8 },
        { ...officeExit, noise: 0 }
      ]
    }
  },
  house: {
    // The shopkeeper stands in for Ira's father until his own model is in public/people.
    guards: houseLevel.routes.map(() => 'shopkeeper'),
    // Kabir is a guest in the living and dining room. Only the passage and the study are off limits.
    level: { welcome: [[-4.04, 4.04, -3.54, 3.58]], ...houseLevel }
  }
}

export function missionLevel(name, place) {
  if (!Object.hasOwn(missions, name)) return null
  return { ...missions[name].level, id: name, walk: place.walk, obstacles: place.obstacles }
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
  const level = missionLevel(name, place)
  if (!level) return null
  const saveKey = 'margin.mission.' + name
  let storage
  try { storage = options.storage === undefined ? globalThis.localStorage : options.storage } catch {}
  if (readProgress(storage, saveKey, level).progress === level.objectives.length) return null
  const assetRoot = (import.meta.env?.BASE_URL ?? './') + 'people/'
  const load = options.loadPerson ?? loadPerson
  const live = await place.live?.().catch(() => null)
  const guards = await Promise.all(missions[name].guards.map(async (person, index) => {
    const [x, z] = level.routes[index][0]
    try {
      const actor = await load(scene, person, { assetRoot, position: new Vector3(x, 0, z), sunDirection: options.sunDirection })
      const stop = live?.follow(actor.root, { shadow: false }) // the person draws their own
      return { ...actor, dispose() { stop?.(); actor.dispose() } }
    } catch {
      return scene.isDisposed ? null : createGuardFallback(scene)
    }
  }))
  if (scene.isDisposed) return null
  return installMission(scene, camera, level, {
    paused: options.paused, storage, onComplete: options.onComplete, idlePrompt: options.idlePrompt,
    saveKey, eyeHeight: place.spawn?.[1], guards,
    onFrame: name === 'junkyard' && place.props
      ? towCart(place.props, (x, z) => canWalk(x, z, place.walk, place.obstacles))
      : undefined
  })
}
