import { MaterialPluginBase } from '@babylonjs/core/Materials/materialPluginBase.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { loadPerson } from './people.js'
import { loadModelPerson } from './model-person.js'
import { addCarried } from './carried.js'
import { nextStep } from './brains.js'
import { places } from './place.js'

// Background people. Floor points are [x, z].
// at, facing   where someone stands and the point they look towards.
// walk         a closed round instead, starting at its first point. Keep it wide: it has no sharp turns.
// pace         share of their normal walking speed.
// y            floor height, only where the player cannot walk and the place has no floor light to ask.
// model        a still model from public/ instead of a person of people.js; appearance stands in if it is missing.
// light        colour and strength of the lamp over them. The floor light still dims it.
// build, dye   [width, height] and a shirt colour, so one model can be two different people.
// A shopkeeper's wiping palm is .9 m above his feet, so his counter must be .87 to .91 m high.
export const casts = {
  road: [
    { person: 'student-phone', appearance: 'student-morning', at: [-30.7, 6.55], facing: [-31.5, 5] },
    { person: 'student-strap', appearance: 'student-evening', at: [-18.1, -6.5], facing: [-20, -7] },
    { person: 'shopkeeper', appearance: 'uncle', pace: .88,
      walk: [[-31.2, 4.85], [-14.2, 4.85], [-13, 5.22], [-14.2, 5.62], [-31.2, 5.62], [-32, 5.2]] },
    { person: 'guard', appearance: 'constable', police: true, carry: 'rifle', at: [34, 5.65], facing: [37, .8] },
    { person: 'student-phone', appearance: 'student-headphones', at: [25.1, -6.35], facing: [26, -5.3], build: [.94, 1.025] }
  ],
  platform: [
    { person: 'student-strap', appearance: 'student-evening', at: [2.12, -11.25], facing: [4.5, -7.8] },
    { person: 'student-phone', appearance: 'student-morning', at: [-1.75, -7], facing: [.6, -8] },
    { person: 'guard', appearance: 'constable', police: true, carry: 'rifle', at: [2.32, 10.15], facing: [1.15, 2] },
    { person: 'shopkeeper', appearance: 'uncle', pace: .8,
      walk: [[-.9, -4], [-.9, 13], [-.3, 14.4], [.27, 13], [.27, -4], [-.3, -5.3]] }
  ],
  studio: [
    { person: 'guard', appearance: 'gate-guard', at: [-1.84, -14.52], facing: [0, -15.3] },
    { person: 'student-phone', appearance: 'student-morning', at: [1.05, -4.9], facing: [-2, -3.1] }
  ],
  street: [
    { person: 'shopkeeper', appearance: 'uncle', role: 'spice seller', at: [-18.38, -10.62], facing: [-18.2, -12.2], obstacle: false },
    { person: 'shopkeeper', appearance: 'chaiwala', role: 'pot seller', at: [-14.73, -10.56], facing: [-14.55, -12.1], obstacle: false },
    { person: 'shopkeeper', appearance: 'chaiwala', model: 'props/chai-seller.glb', at: [13.25, -33.74], facing: [13.25, -30], y: .17, light: [.34, .33, .29] },
    { person: 'guard', appearance: 'gate-guard', at: [.05, -10.85], facing: [-1.4, -16] },
    { person: 'student-phone', appearance: 'student-morning', at: [1.8, -13.7], facing: [2.9, -14.4] },
    { person: 'student-strap', appearance: 'student-evening', at: [3.05, -13.8], facing: [1.9, -14.2] },
    { person: 'shopkeeper', appearance: 'uncle', build: [.95, 1.05],
      walk: [[-12, -15.9], [6, -16.6], [9, -18.4], [8.5, -22.5], [4, -25], [-15, -25], [-19.5, -22], [-19.6, -16.6]] }
  ],
  basti: [
    { person: 'shopkeeper', appearance: 'chaiwala', model: 'props/chai-seller.glb', at: [-7.1, 1.84], facing: [-7.1, -1], light: [.75, .6, .42] }, // the kirana
    { person: 'student-phone', appearance: 'student-morning', at: [3.1, 6.9], facing: [2.2, 5], build: [1.02, 1.03] }
  ],
  junkyard: [
    { person: 'shopkeeper', appearance: 'chaiwala', at: [-13.14, -7.9], facing: [-10, -7.9], light: [.85, .62, .4] },
    { person: 'guard', appearance: 'corrupt-guard', carry: 'rifle-low', at: [1, -5], facing: [0, -8], light: [.64, .39, .18] }
  ],
  site: [{ person: 'goon-boss', carry: 'pistol-hand', at: [-1.9, 2.75], facing: [2, -1], obstacle: false }],
  rooftop: [], // Ira joins Kabir only during their meeting in ira-meet.js.
  hall: [
    // The invigilator, slowly round one column of desks on the far side from seat 15.
    { person: 'shopkeeper', appearance: 'invigilator', build: [1, 1.03], pace: .55, walk: [[2.17, 7.2], [2.17, -8.4], [4.32, -8.4], [4.32, 7.2]] },
    // Last looks at the notes, beside the bags on the veranda.
    { person: 'student-strap', appearance: 'student-evening', at: [3.5, -11.7], facing: [4.3, -11.15] },
    { person: 'student-phone', appearance: 'student-morning', at: [4.35, -11.15], facing: [3.5, -11.7] },
    { person: 'student-phone', appearance: 'student-headphones', at: [-4.7, -11.35], facing: [-3.9, -10.5], build: [1.02, 1.03] }
  ]
  // Nobody in the office: at night, whoever is in there belongs to the mission.
}

// How much of the time each of them does their one thing (wiping, phone, strap, looking round).
const BUSY = { guard: .4, shopkeeper: .8, 'student-phone': .85, 'student-strap': .45 }
// Hem and collar of each shirt, in metres on the unposed model.
const SHIRTS = { shopkeeper: [.8, 1.48], 'student-phone': [.43, 1.32], 'student-strap': [.975, 1.59] }
const BODY = .4 // metres across, for the player to bump into

async function equip(scene, person, carry) {
  if (carry) await addCarried(scene, person, carry).catch(error => console.warn(`${carry} left out:`, error))
}

/** Keep the mission's route actor and replace its costume at the normal loading point. */
export function missionCastLoader(place, load = loadPerson) {
  const costumes = place === 'site'
    ? { shopkeeper: ['goon-hoodie', 'pistol-belt'], guard: ['goon-yard', 'pistol-hand'] }
    : place === 'office' ? { guard: ['office-guard', 'rifle'] } : null
  if (!costumes) return undefined

  return async (scene, original, options) => {
    const costume = costumes[original]
    if (!costume) return load(scene, original, options)
    const [appearance, carry] = costume
    const actor = await load(scene, appearance, options).catch(error => {
      console.warn(`${appearance} left out:`, error)
      return load(scene, original, options)
    })
    const dressed = actor.root.name === appearance
    actor.root.metadata = { ...actor.root.metadata, castAppearance: actor.root.name }
    actor.root.name = original
    if (dressed) await equip(scene, actor, carry)
    return actor
  }
}

/** Turns the hue of a shirt, then multiplies it. Skin, eyes, hair and trousers keep their colour. */
class Dye extends MaterialPluginBase {
  constructor(material, [turn, ...tint], span) {
    super(material, 'Dye', 210, { DYE: false })
    this.dye = [...tint, turn]
    this.span = [...span, Number(span === SHIRTS['student-strap'])]
    this._enable(true)
  }

  getClassName() { return 'Dye' }
  prepareDefines(defines) { defines.DYE = true }
  getUniforms() {
    return { ubo: [{ name: 'dye', size: 4, type: 'vec4' }, { name: 'dyeSpan', size: 3, type: 'vec3' }], fragment: 'uniform vec4 dye;\nuniform vec3 dyeSpan;' }
  }

  bindForSubMesh(buffer) {
    buffer.updateFloat4('dye', ...this.dye)
    buffer.updateFloat3('dyeSpan', ...this.span)
  }

  getCustomCode(type) {
    if (type === 'vertex') return { CUSTOM_VERTEX_DEFINITIONS: 'varying float vRest;', CUSTOM_VERTEX_MAIN_END: 'vRest = position.y;' }
    // The bake marks skin in the blue channel of the surface picture.
    return {
      CUSTOM_FRAGMENT_DEFINITIONS: 'varying float vRest;',
      CUSTOM_FRAGMENT_UPDATE_ALBEDO: `{
  float cloth = (1. - texture2D(reflectivitySampler, vReflectivityUV).b) * step(dyeSpan.x, vRest) * step(vRest, dyeSpan.y);
  // The backpack and this rig's red shirt share both a texture and a height
  // range. Isolate red fabric so the bag and its straps keep their denim blue.
  if (dyeSpan.z > .5) {
    cloth *= smoothstep(.001, .014, surfaceAlbedo.r - max(surfaceAlbedo.g, surfaceAlbedo.b));
  }
  vec3 grey = vec3(.57735);
  vec3 turned = mix(grey * dot(grey, surfaceAlbedo), surfaceAlbedo, cos(dye.w)) + cross(grey, surfaceAlbedo) * sin(dye.w);
  surfaceAlbedo = mix(surfaceAlbedo, max(turned, 0.) * dye.rgb, cloth);
}`
    }
  }
}

/** The point a distance along a closed walk. */
export function along(walk, distance) {
  const next = i => walk[(i + 1) % walk.length]
  const sides = walk.map(([x, z], i) => Math.hypot(next(i)[0] - x, next(i)[1] - z))
  let left = distance % sides.reduce((sum, side) => sum + side)
  let i = 0
  while (i < walk.length - 1 && left > sides[i]) left -= sides[i++]
  const part = left / sides[i], [x, z] = walk[i], [u, v] = next(i)
  return [x + (u - x) * part, z + (v - z) * part]
}

/** Colour and strength of the lamp over someone. */
export function lightPerson(root, light) {
  const strength = Math.max(...light), colour = Color3.FromArray(light).scale(1 / strength)
  for (const { material } of root.getChildMeshes()) {
    if (!material || !('directIntensity' in material)) continue // the contact shadow
    // A roof hides the sky, so there is little of it left to shine on hair.
    Object.assign(material, { directIntensity: strength, environmentIntensity: strength * .3 })
    if (material.albedoTexture) material.albedoColor = colour // black frames without a picture stay black
    if (material.name === 'strands') material.specularIntensity = .3
  }
}

/** Follow the authored round, rechecking the next leg against nearby people and scenery. */
function stroll(scene, person, walk, light, box, player, bounds, obstacles) {
  let index = 1, wait = 0, walking = false
  return () => {
    const { x, y, z } = person.root.position
    box[0] = x
    box[1] = z
    box.y = y
    if (person.talking) { wait = 0; return }
    wait -= scene.getEngine().getDeltaTime() / 1000
    if (wait > 0) return
    wait = .12
    if (Math.hypot(x - walk[index][0], z - walk[index][1]) < .14) index = (index + 1) % walk.length
    const [u, v] = walk[index]
    const position = player?.position ?? scene.activeCamera.globalPosition
    const step = nextStep(x, z, u, v, bounds, obstacles, box, position)
    if (step) {
      person.moveTo(new Vector3(step[0], light?.at(...step).height ?? y, step[1]))
    } else if (walking) {
      person.moveTo(person.root.position)
      person.play('idle')
    }
    walking = Boolean(step)
  }
}

/** Someone standing: their habit for a while, then a rest, each at their own times. */
function linger(scene, person, busy, player) {
  const yaw = person.root.rotation.y
  let busyNow = false, left = Math.random() * 5
  return () => {
    if (person.talking) return
    const dt = scene.getEngine().getDeltaTime() / 1000
    if (player) {
      const root = person.root, dx = root.position.x - player.position.x, dz = root.position.z - player.position.z
      const relative = Math.atan2(dx, dz) - yaw
      const bearing = Math.atan2(Math.sin(relative), Math.cos(relative))
      const nearby = dx * dx + dz * dz < 6.25 && Math.abs(root.position.y + 1.5 - player.position.y) < 1
      const goal = nearby && Math.abs(bearing) < 1.1 ? yaw + bearing : yaw
      root.rotation.y += (goal - root.rotation.y) * Math.min(1, dt * 5)
    }
    if (!busy) return
    left -= dt
    if (left > 0) return
    busyNow = !busyNow
    left = (6 + Math.random() * 14) * (busyNow ? busy : 1 - busy)
    person.play(busyNow ? 'habit' : 'idle')
  }
}

/** Puts a place's people in it. The place itself can be passed as the options.
 * Never throws and never holds the place up for long: whoever fails to load is left out with a warning,
 * and whoever takes longer than patience walks in late. */
/** guests: people of a place joined to this one, already moved into its metres. */
export async function installCast(scene, name, { guests = [], live, walk: bounds, obstacles = [], onPerson, loadPerson: load = loadPerson, patience = 10000 } = {}, player) {
  const people = [], undo = []
  let closed = false, timer

  const enter = async (part, light, index) => {
    const [x, z] = part.at ?? part.walk[0], [u, v] = part.facing ?? part.walk[1]
    const appearance = part.appearance ?? part.person
    const options = {
      portrait: appearance === 'corrupt-guard',
      police: part.police === true,
      assetRoot: (import.meta.env?.BASE_URL ?? './') + 'people/',
      pace: part.pace, position: new Vector3(x, part.y ?? light?.at(x, z).height ?? 0, z), yaw: Math.atan2(x - u, z - v),
      sunDirection: places[name]?.effects?.sun && Vector3.FromArray(places[name].effects.sun.to)
    }
    const still = part.model && await loadModelPerson(scene, part.model, { ...options, name: appearance })
      .catch(error => console.warn(`${part.model} left out:`, error.message))
    const person = still || await load(scene, appearance, options)
    if (closed || scene.isDisposed) return person.dispose()
    const { root } = person, [width, height] = part.build ?? [1, 1]
    root.scaling.set(width, height, 1) // depth stays, or a walker's feet would slide
    await equip(scene, person, part.carry)
    if (closed || scene.isDisposed) return person.dispose()
    const materials = root.getChildMeshes().map(mesh => mesh.material)
    if (part.dye) new Dye(materials.find(material => material?.name === 'solid'), part.dye, SHIRTS[part.person])
    if (part.light) lightPerson(root, part.light)
    const unlit = light?.follow(root, { shadow: false }) // people draw their own shadow
    const box = [x, z, BODY, BODY]
    if (part.obstacle !== false) obstacles.push(box)
    const tick = scene.onBeforeRenderObservable.add(part.walk ? stroll(scene, person, part.walk, light, box, player, bounds, obstacles) : linger(scene, person, BUSY[part.person], player))
    undo.push(() => {
      scene.onBeforeRenderObservable.remove(tick)
      const index = obstacles.indexOf(box)
      if (index >= 0) obstacles.splice(index, 1)
      unlit?.()
      person.dispose()
    })
    people.push(person)
    const origin = part.home ?? (name === 'basti-night' ? 'basti' : name)
    if (part.talk !== false) onPerson?.(person, { id: origin + ':' + (part.castIndex ?? index), place: origin, part })
  }

  const everyone = (async () => {
    const parts = [...casts[name] ?? casts[name === 'basti-night' ? 'basti' : name] ?? [], ...guests]
    if (!parts.length) return
    const light = await live?.()
    await Promise.all(parts.map((part, index) => enter(part, light, index).catch(error => console.warn(`${part.person} left out of ${name}:`, error))))
  })().catch(error => console.warn(`Nobody in ${name}:`, error))
  await Promise.race([everyone, new Promise(resolve => { timer = setTimeout(resolve, patience) })])
  clearTimeout(timer)
  return {
    people,
    dispose() {
      closed = true
      for (const step of undo.splice(0)) step()
      people.length = 0
    }
  }
}
