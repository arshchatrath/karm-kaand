// Real shadows of people on the baked places: their own shape, sharp at the feet and soft further away.
// People are drawn once from the light into a small picture, and the baked shader looks it up.
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js'
import { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator.js'
import '@babylonjs/core/Lights/Shadows/shadowGeneratorSceneComponent.js'
import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { Matrix, Vector3 } from '@babylonjs/core/Maths/math.vector.js'

const SIZE = 1024, SPAN = 13, NEAR = 1, FAR = 36, LAMP = 5.5
const byScene = new WeakMap()

/** Which light throws the shadow at a point: the sun where it reaches, else the nearest lamp, else the moon. */
export function pickLight({ sun, lamps = [], open = () => true }, [x, y, z]) {
  const power = sun ? Math.max(...sun.colour) : 0
  if (power > 1 && open([x, y + 1.3, z], sun.to)) return { to: sun.to, strength: .68 }
  let best, near = LAMP
  for (const lamp of lamps) {
    const away = Math.hypot(lamp[0] - x, lamp[1] - y - 1, lamp[2] - z)
    if (lamp[1] > y + 1.5 && away < near) { near = away; best = lamp }
  }
  // Never flatter than about 35 degrees, or one step from a lamp would throw a shadow across the whole yard.
  if (best) {
    const flat = Math.hypot(x - best[0], z - best[2]), drop = Math.max(best[1] - y - .9, flat * .7)
    return { to: [x - best[0], -drop, z - best[2]], strength: .6 * (1 - (near / LAMP) ** 3) }
  }
  return power > 0 && power <= 1 ? { to: sun.to, strength: .3 } : { to: [.15, -1, .1], strength: .22 }
}

export function peopleShadow(scene) {
  if (byScene.has(scene)) return byScene.get(scene)
  if (!scene.getEngine().getCaps().textureFloatRender && !scene.getEngine().getCaps().textureHalfFloatRender) return null
  const light = new DirectionalLight('cast shadow', new Vector3(0, -1, 0), scene)
  light.intensity = 0
  light.includedOnlyMeshes = [new Mesh('cast shadow lights nobody', scene)]
  light.autoUpdateExtends = light.autoCalcShadowZBounds = false
  light.shadowFrustumSize = SPAN
  light.shadowMinZ = NEAR
  light.shadowMaxZ = FAR
  const generator = new ShadowGenerator(SIZE, light, true), map = generator.getShadowMap()
  map.renderList = []
  const places = [], way = new Vector3(.15, -1, .1).normalize(), goal = new Vector3(), ahead = new Vector3(), local = new Matrix()
  let strength = 0, frame = 0, subject
  const gather = focus => {
    const meshes = []
    let near = 7
    subject = undefined
    for (const root of scene.rootNodes) {
      if (!(root instanceof TransformNode) || root.name.endsWith(' geometry') || !root.isEnabled()) continue
      const at = root.getAbsolutePosition(), away = Math.hypot(at.x - focus.x, at.z - focus.z)
      if (away > 9) continue
      const own = root.getChildMeshes(), person = own.some(mesh => mesh.name === 'person contact shadow')
      if (!person && !root.metadata?.castShadow) continue
      if (person && away < near) { near = away; subject = at }
      meshes.push(...own.filter(mesh => !/shadow|glass|strands/.test(mesh.name)))
    }
    map.renderList = meshes
  }
  scene.onBeforeRenderObservable.add(() => {
    const camera = scene.activeCamera
    if (!camera) return
    camera.getDirectionToRef(Vector3.Forward(), ahead)
    ahead.y = 0
    const focus = camera.globalPosition.add(ahead.normalize().scale(3.6))
    if (frame++ % 10 === 0) gather(focus)
    const at = subject ?? focus
    const place = places.findLast(one => one.holds(at.x, at.z)) ?? places[0]
    const picked = subject && place ? place.pick([at.x, at.y, at.z]) : { to: [way.x, way.y, way.z], strength: 0 }
    const ease = 1 - Math.exp(-Math.min(.05, scene.getEngine().getDeltaTime() / 1000) * 5)
    Vector3.LerpToRef(way, goal.fromArray(picked.to).normalize(), ease, way)
    way.normalize()
    strength += (picked.strength - strength) * ease
    light.direction.copyFrom(way)
    light.position.copyFrom(focus).subtractInPlace(way.scale(18))
    light.position.y += at.y
    if (!subject) light.position.y -= focus.y
  })
  const shadow = {
    /** holds and pick take world metres. Later places win, so a joined guest is asked before its host. */
    add(place) { places.push(place); return { dispose() { places.splice(places.indexOf(place), 1) } } },
    bind(effect, root) {
      const way4 = generator.getTransformMatrix()
      if (root) root.getWorldMatrix().multiplyToRef(way4, local); else local.copyFrom(way4)
      effect.setMatrix('castMatrix', local)
      effect.setFloat4('castShape', map.renderList.length ? strength : 0, 1 / SIZE, SIZE / SPAN * .09, FAR - NEAR)
      effect.setTexture('castMap', map)
      const to = root ? Vector3.TransformNormal(way, Matrix.Invert(root.getWorldMatrix())) : way
      effect.setVector3('castWay', to)
    }
  }
  byScene.set(scene, shadow)
  scene.onDisposeObservable.addOnce(() => { generator.dispose(); byScene.delete(scene) })
  return shadow
}
