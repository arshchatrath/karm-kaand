// What makes a filmed scene look filmed: lamps placed for each shot, a grade of its own, a lens, and air you can see.
import '@babylonjs/core/PostProcesses/RenderPipeline/postProcessRenderPipelineManagerSceneComponent.js'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { installMotes } from './motes.js'

/** Ways light travels for a camera looking along [x, z]: the key from one side of the lens, the rim from behind the other side. */
export function lampWays([x, z], side = 1) {
  const length = Math.hypot(x, z) || 1, f = [x / length, z / length], r = [f[1] * side, -f[0] * side]
  return {
    key: [f[0] * .62 + r[0] * .74, -.5, f[1] * .62 + r[1] * .74],
    rim: [-f[0] * .8 - r[0] * .5, -.55, -f[1] * .8 - r[1] * .5]
  }
}

/** Key and rim for the people and things of a scene only; the city keeps its own light. The flat sky light on people is turned down meanwhile. */
export function filmLamps(scene, { key = [1, .8, .58], rim = [.62, .78, 1], keyPower = 1.5, rimPower = 2.6, sky = .5, side = 1 } = {}) {
  const made = ['film key', 'film rim'].map((name, i) => {
    const light = new DirectionalLight(name, new Vector3(0, -1, 0), scene)
    light.diffuse = light.specular = Color3.FromArray(i ? rim : key)
    light.intensity = i ? rimPower : keyPower
    light.includedOnlyMeshes = []
    return light
  })
  const dimmed = scene.lights.filter(light => light.name === 'people sky').map(light => [light, light.intensity])
  for (const [light, power] of dimmed) light.intensity = power * sky
  return {
    /** Lights these from now on. */
    add(node) {
      const meshes = [node, ...node.getChildMeshes()].filter(mesh => mesh.material && !/shadow/.test(mesh.name))
      // Thin black spectacle frames would flare white in the light from behind.
      made.forEach((light, rim) => {
        light.includedOnlyMeshes = [...new Set([...light.includedOnlyMeshes, ...meshes.filter(mesh => !/^(frames|glass)$/.test(mesh.name) || !rim && mesh.name === 'glass')])]
      })
    },
    aim(at, look, turned, more = 1) {
      made[0].intensity = keyPower * more
      const ways = lampWays([look[0] - at[0], look[2] - at[2]], turned ?? side)
      made[0].direction = Vector3.FromArray(ways.key).normalize()
      made[1].direction = Vector3.FromArray(ways.rim).normalize()
    },
    dispose() {
      for (const light of made) light.dispose()
      for (const [light, power] of dimmed) if (!light.isDisposed()) light.intensity = power
    }
  }
}

/** Bends the place's own grade for the length of a scene. Numbers are added to it, exposure and contrast multiply. */
export function filmGrade(scene, { exposure = 1, contrast = 1.07, vignette = 1.1, ...tones } = {}) {
  const config = scene.imageProcessingConfiguration, curves = config.colorCurves
  const saved = [config.exposure, config.contrast, config.vignetteWeight]
  const wanted = { globalSaturation: 7, highlightsHue: 32, highlightsDensity: 14, shadowsHue: 208, shadowsDensity: 20, ...tones }
  const old = curves && Object.fromEntries(Object.keys(wanted).map(name => [name, curves[name]]))
  config.exposure *= exposure
  config.contrast *= contrast
  config.vignetteWeight += vignette
  if (curves) for (const [name, value] of Object.entries(wanted)) curves[name] = /Hue$/.test(name) ? value : (curves[name] ?? 0) + value
  return () => {
    [config.exposure, config.contrast, config.vignetteWeight] = saved
    if (curves) Object.assign(curves, old)
  }
}

/** Dust, smoke and sparks of one scene. list is in world metres, as motes in place.js. */
export function filmAir(scene, list) {
  const made = [], clock = { time: 40, still: matchMedia('(prefers-reduced-motion: reduce)').matches }
  const move = installMotes(scene, list, clock, thing => { made.push(thing); return thing })
  const tick = scene.onBeforeRenderObservable.add(() => { clock.time += Math.min(.05, scene.getEngine().getDeltaTime() / 1000); move() })
  return () => { scene.onBeforeRenderObservable.remove(tick); for (const thing of made) thing.dispose() }
}
