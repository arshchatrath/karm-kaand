import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight.js'
import { loadProp } from './props.js'

/** A still model standing in for one of the people of people.js: he breathes and turns to whoever talks to him. */
export async function loadModelPerson(scene, file, { position, yaw = 0, sunDirection, name }) {
  const root = await loadProp(scene, { name, file, at: position.asArray(), yaw })
  const meshes = root.getChildMeshes()
  const sky = new HemisphericLight(name + ' sky', Vector3.Up(), scene)
  sky.groundColor = new Color3(.35, .3, .26)
  const sun = new DirectionalLight(name + ' sun', (sunDirection ?? new Vector3(-.4, -1, .3)).normalizeToNew(), scene)
  sun.intensity = 1.2
  sky.includedOnlyMeshes = sun.includedOnlyMeshes = meshes
  let facing = null
  const tick = scene.onBeforeRenderObservable.add(() => {
    root.scaling.y = 1 + .0025 * Math.sin(performance.now() / 640)
    if (!facing) return
    const goal = Math.atan2(root.position.x - facing.x, root.position.z - facing.z) - root.rotation.y
    root.rotation.y += Math.atan2(Math.sin(goal), Math.cos(goal)) * Math.min(1, scene.getEngine().getDeltaTime() / 180)
  })
  return {
    root,
    get talking() { return Boolean(facing) },
    engage(at) { facing = at ? at.clone() : null },
    play() {}, speak() {}, moveTo() {},
    dispose() {
      scene.onBeforeRenderObservable.remove(tick)
      sky.dispose()
      sun.dispose()
      root.dispose(false, true)
    },
  }
}
