import { MaterialPluginBase } from '@babylonjs/core/Materials/materialPluginBase.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { loadPerson } from './people.js'
import { places } from './place.js'

// Background people. Floor points are [x, z].
// at, facing   where someone stands and the point they look towards.
// walk         a closed round instead, starting at its first point. Keep it wide: it has no sharp turns.
// y            floor height, only where the player cannot walk and the place has no floor light to ask.
// light        colour and strength of the lamp over them. The floor light still dims it.
// build, dye   [width, height] and a shirt colour, so one model can be two different people.
// A shopkeeper's wiping palm is .9 m above his feet, so his counter must be .87 to .91 m high.
export const casts = {
  street: [
    { person: 'shopkeeper', at: [13.25, -33.74], facing: [13.25, -30], y: .17, light: [.34, .33, .29] },
    { person: 'guard', at: [.05, -10.85], facing: [-1.4, -16] },
    { person: 'student-phone', at: [1.8, -13.7], facing: [2.9, -14.4] },
    { person: 'student-strap', at: [3.05, -13.8], facing: [1.9, -14.2] },
    { person: 'shopkeeper', build: [.95, 1.05], dye: [0, .5, .72, 1.05],
      walk: [[-12, -15.9], [6, -16.6], [9, -18.4], [8.5, -22.5], [4, -25], [-15, -25], [-19.5, -22], [-19.6, -16.6]] }
  ],
  basti: [
    { person: 'shopkeeper', at: [-7.1, 1.84], facing: [-7.1, -1], dye: [0, .62, .85, .6], light: [.75, .6, .42] },
    { person: 'student-phone', at: [3.1, 6.9], facing: [2.2, 5], build: [1.02, 1.03], dye: [2.6, 1, 1, 1] }
  ],
  // The scrap dealer at his weighing counter.
  junkyard: [{ person: 'shopkeeper', at: [-13.14, -7.9], facing: [-10, -7.9], light: [.85, .62, .4] }],
  site: [{ person: 'guard', at: [-1.9, 2.75], facing: [2, -1], light: [.64, .39, .18] }],
  // Far from the two chairs, where the story talks.
  rooftop: [{ person: 'student-phone', at: [6.9, -4], facing: [8, -6.3], dye: [-1.9, 1, .9, 1] }]
  // Nobody in the office: at night, whoever is in there belongs to the mission.
}

// How much of the time each of them does their one thing (wiping, phone, strap, looking round).
const BUSY = { guard: .4, shopkeeper: .8, 'student-phone': .85, 'student-strap': .45 }
// Hem and collar of each shirt, in metres on the unposed model.
const SHIRTS = { shopkeeper: [.8, 1.48], 'student-phone': [.43, 1.32], 'student-strap': [.975, 1.59] }
const BODY = .4 // metres across, for the player to bump into
const LOOK_AHEAD = .7 // walkers steer at a point this far on, which rounds every corner

/** Turns the hue of a shirt, then multiplies it. Skin, eyes, hair and trousers keep their colour. */
class Dye extends MaterialPluginBase {
  constructor(material, [turn, ...tint], span) {
    super(material, 'Dye', 210, { DYE: false })
    this.dye = [...tint, turn]
    this.span = span
    this._enable(true)
  }

  getClassName() { return 'Dye' }
  prepareDefines(defines) { defines.DYE = true }
  getUniforms() {
    return { ubo: [{ name: 'dye', size: 4, type: 'vec4' }, { name: 'dyeSpan', size: 2, type: 'vec2' }], fragment: 'uniform vec4 dye;\nuniform vec2 dyeSpan;' }
  }

  bindForSubMesh(buffer) {
    buffer.updateFloat4('dye', ...this.dye)
    buffer.updateFloat2('dyeSpan', ...this.span)
  }

  getCustomCode(type) {
    if (type === 'vertex') return { CUSTOM_VERTEX_DEFINITIONS: 'varying float vRest;', CUSTOM_VERTEX_MAIN_END: 'vRest = position.y;' }
    // The bake marks skin in the blue channel of the surface picture.
    return {
      CUSTOM_FRAGMENT_DEFINITIONS: 'varying float vRest;',
      CUSTOM_FRAGMENT_UPDATE_ALBEDO: `{
  float cloth = (1. - texture2D(reflectivitySampler, vReflectivityUV).b) * step(dyeSpan.x, vRest) * step(vRest, dyeSpan.y);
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

/** Steers someone round their walk. They wait while the player is in front of them. */
function stroll(scene, person, walk, light, box) {
  let gone = 0, waiting = false
  return () => {
    const { x, y, z } = person.root.position
    box[0] = x
    box[1] = z
    let [u, v] = along(walk, gone)
    let ahead = gone
    for (let i = 0; i < 40 && Math.hypot(u - x, v - z) < LOOK_AHEAD; i++) [u, v] = along(walk, ahead += .05)
    const { x: px, z: pz } = scene.activeCamera.globalPosition
    const dx = u - x, dz = v - z, gap = Math.hypot(dx, dz)
    const forward = ((px - x) * dx + (pz - z) * dz) / gap
    const lateral = Math.abs((px - x) * dz - (pz - z) * dx) / gap
    const blocked = forward > 0 && forward < (waiting ? 1.7 : 1.3) &&
      lateral < (waiting ? .65 : .5)
    if (blocked) {
      if (!waiting) {
        person.moveTo(person.root.position)
        person.play('idle')
      }
    } else {
      gone = ahead
      person.moveTo(new Vector3(u, light?.at(u, v).height ?? y, v))
    }
    waiting = blocked
  }
}

/** Someone standing: their habit for a while, then a rest, each at their own times. */
function linger(scene, person, busy) {
  let busyNow = false, left = Math.random() * 5
  return () => {
    left -= scene.getEngine().getDeltaTime() / 1000
    if (left > 0) return
    busyNow = !busyNow
    left = (6 + Math.random() * 14) * (busyNow ? busy : 1 - busy)
    person.play(busyNow ? 'habit' : 'idle')
  }
}

/** Puts a place's people in it. The place itself can be passed as the options.
 * Never throws and never holds the place up for long: whoever fails to load is left out with a warning,
 * and whoever takes longer than patience walks in late. */
export async function installCast(scene, name, { live, obstacles = [], loadPerson: load = loadPerson, patience = 10000 } = {}) {
  const people = [], undo = []
  let closed = false, timer

  const enter = async (part, light) => {
    const [x, z] = part.at ?? part.walk[0], [u, v] = part.facing ?? part.walk[1]
    const person = await load(scene, part.person, {
      assetRoot: (import.meta.env?.BASE_URL ?? './') + 'people/',
      position: new Vector3(x, part.y ?? light?.at(x, z).height ?? 0, z), yaw: Math.atan2(x - u, z - v),
      sunDirection: places[name]?.effects?.sun && Vector3.FromArray(places[name].effects.sun.to)
    })
    if (closed || scene.isDisposed) return person.dispose()
    const { root } = person, [width, height] = part.build ?? [1, 1]
    root.scaling.set(width, height, 1) // depth stays, or a walker's feet would slide
    const materials = root.getChildMeshes().map(mesh => mesh.material)
    if (part.dye) new Dye(materials.find(material => material?.name === 'solid'), part.dye, SHIRTS[part.person])
    if (part.light) {
      const strength = Math.max(...part.light), colour = Color3.FromArray(part.light).scale(1 / strength)
      for (const material of materials) {
        if (!('directIntensity' in material)) continue // the contact shadow
        // A roof hides the sky, so there is little of it left to shine on hair.
        Object.assign(material, { directIntensity: strength, environmentIntensity: strength * .3, albedoColor: colour })
        if (material.name === 'strands') material.specularIntensity = .3
      }
    }
    const unlit = light?.follow(root, { shadow: false }) // people draw their own shadow
    const box = [x, z, BODY, BODY]
    obstacles.push(box)
    const tick = scene.onBeforeRenderObservable.add(part.walk ? stroll(scene, person, part.walk, light, box) : linger(scene, person, BUSY[part.person]))
    undo.push(() => {
      scene.onBeforeRenderObservable.remove(tick)
      const index = obstacles.indexOf(box)
      if (index >= 0) obstacles.splice(index, 1)
      unlit?.()
      person.dispose()
    })
    people.push(person)
  }

  const everyone = (async () => {
    const parts = casts[name] ?? []
    if (!parts.length) return
    const light = await live?.()
    await Promise.all(parts.map(part => enter(part, light).catch(error => console.warn(`${part.person} left out of ${name}:`, error))))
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
