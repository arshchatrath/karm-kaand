import { LoadAssetContainerAsync } from '@babylonjs/core/Loading/sceneLoader.js'
import '@babylonjs/core/Loading/Plugins/babylonFileLoader.js'
import '@babylonjs/core/Animations/animatable.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture.js'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight.js'

export const personNames = ['guard', 'shopkeeper', 'student-phone', 'student-strap']

function contactShadow(scene, root) {
  const ground = CreateGround('person contact shadow', { width: .94, height: .75 }, scene)
  ground.parent = root
  ground.position.y = .008
  ground.isPickable = false
  const material = new StandardMaterial('person contact shadow', scene)
  const texture = new DynamicTexture('shadow falloff', 64, scene, false)
  const context = texture.getContext()
  const gradient = context.createRadialGradient(32, 32, 2, 32, 32, 31)
  gradient.addColorStop(0, 'rgba(0,0,0,.34)')
  gradient.addColorStop(.55, 'rgba(0,0,0,.19)')
  gradient.addColorStop(1, 'rgba(0,0,0,0)')
  context.fillStyle = gradient
  context.fillRect(0, 0, 64, 64)
  texture.hasAlpha = true
  texture.update()
  material.disableLighting = true
  material.diffuseTexture = texture
  material.useAlphaFromDiffuseTexture = true
  ground.material = material
  return () => ground.dispose(false, true)
}

// One sky and one sun serve everybody in a scene, so a crowd costs no extra lights.
const lightsByScene = new WeakMap()

function joinLights(scene, meshes, sunDirection, brightness) {
  let shared = lightsByScene.get(scene)
  if (!shared) {
    const sky = new HemisphericLight('people sky', Vector3.Up(), scene)
    sky.diffuse = new Color3(.86, .92, 1)
    sky.groundColor = new Color3(.40, .36, .32)
    sky.intensity = 1.05 * brightness
    const sun = new DirectionalLight('people sun', sunDirection, scene)
    sun.diffuse = new Color3(1, .95, .87)
    sun.intensity = 2.1 * brightness
    sky.includedOnlyMeshes = []
    sun.includedOnlyMeshes = []
    shared = { sky, sun, users: 0 }
    lightsByScene.set(scene, shared)
  }
  const { sky, sun } = shared
  shared.users++
  for (const light of [sky, sun]) light.includedOnlyMeshes = [...light.includedOnlyMeshes, ...meshes]
  return () => {
    for (const light of [sky, sun]) {
      light.includedOnlyMeshes = light.includedOnlyMeshes.filter(mesh => !meshes.includes(mesh))
    }
    if (--shared.users) return
    sky.dispose()
    sun.dispose()
    lightsByScene.delete(scene)
  }
}

function dress(scene, container, path, softSkin) {
  const load = (key, gamma) => {
    const texture = new Texture(`${path}-${key}.webp`, scene, false, true, Texture.TRILINEAR_SAMPLINGMODE)
    texture.gammaSpace = gamma
    texture.anisotropicFilteringLevel = 4
    return texture
  }
  const maps = [load('colour', true), load('normal', false), load('surface', false)]
  const materials = container.meshes.map(mesh => {
    const strands = mesh.name === 'strands'
    const material = new PBRMaterial(mesh.name, scene)
    material.albedoTexture = maps[0]
    material.bumpTexture = maps[1]
    // The bake writes +Y normals for texture coordinates that start at the bottom.
    material.invertNormalMapX = true
    material.invertNormalMapY = true
    material.metallicTexture = maps[2]
    material.metallic = 0
    material.roughness = 1
    material.useRoughnessFromMetallicTextureAlpha = false
    material.useRoughnessFromMetallicTextureGreen = true
    material.useAmbientOcclusionFromMetallicTextureRed = true
    material.backFaceCulling = !strands
    if (softSkin && !strands) {
      // Cheap skin scattering: light wraps past the shadow edge and comes out red. The bake
      // marks skin in the blue channel, so cloth is untouched and no extra pass is drawn.
      const skin = material.subSurface
      skin.isTranslucencyEnabled = true
      skin.thicknessTexture = maps[2]
      skin.useMaskFromThicknessTexture = true
      skin.useGltfStyleTextures = false
      skin.minimumThickness = .35
      skin.maximumThickness = .35
      skin.translucencyIntensity = .55
      skin.tintColor = new Color3(.80, .27, .17)
      skin.diffusionDistance = new Color3(1, .35, .2)
    }
    if (strands) {
      // Solid strand cores write depth, then their soft edges blend over the face.
      maps[0].hasAlpha = true
      material.useAlphaFromAlbedoTexture = true
      material.transparencyMode = PBRMaterial.PBRMATERIAL_ALPHATESTANDBLEND
      material.alphaCutOff = .45
    } else material.transparencyMode = PBRMaterial.PBRMATERIAL_OPAQUE
    mesh.material = material
    // Skinning moves people well outside their rest pose bounds.
    mesh.alwaysSelectAsActiveMesh = true
    return material
  })
  const ready = Promise.all(maps.map(texture => new Promise((resolve, reject) => {
    if (texture.isReady()) return resolve()
    texture.onLoadObservable.addOnce(resolve)
    const timer = setTimeout(() => reject(new Error('Character texture did not load: ' + texture.name)), 20000)
    texture.onLoadObservable.addOnce(() => clearTimeout(timer))
  })))
  return {
    ready,
    dispose() {
      materials.forEach(material => material.dispose())
      maps.forEach(texture => texture.dispose())
    },
  }
}

export async function loadPerson(scene, name, {
  position = Vector3.Zero(), yaw = 0, assetRoot = './people/',
  sunDirection = new Vector3(-.6, -1, .55), brightness = 1,
  // A place may answer { level, colour } for a spot on its floor, so people match its light.
  lightAt = null, shadow = true, softSkin = true,
} = {}) {
  if (!personNames.includes(name)) throw new RangeError('Unknown person ' + name)
  const container = await LoadAssetContainerAsync(assetRoot + name + '.babylon', scene)
  const skeleton = container.skeletons[0]
  if (container.skeletons.length !== 1 ||
      !['idle', 'walk', 'habit'].every(clip => skeleton.getAnimationRange(clip))) {
    container.dispose()
    throw new Error('Missing character asset or animation for ' + name)
  }
  const outfit = dress(scene, container, assetRoot + name, softSkin)
  try {
    await outfit.ready
  } catch (error) {
    outfit.dispose()
    container.dispose()
    throw error
  }
  container.addAllToScene()
  // Ease from one clip into the next instead of snapping.
  for (const bone of skeleton.bones) {
    for (const animation of bone.animations) {
      animation.enableBlending = true
      animation.blendingSpeed = .09
    }
  }
  const root = new TransformNode(name, scene)
  root.position.copyFrom(position)
  root.rotation.y = yaw
  for (const node of container.rootNodes) node.parent = root
  const leaveLights = joinLights(scene, container.meshes, sunDirection, brightness)
  const disposeShadow = shadow ? contactShadow(scene, root) : () => {}
  const litFrom = new Vector3(Infinity, 0, 0)
  function setLight({ level = 1, colour = Color3.White() } = {}) {
    for (const mesh of container.meshes) {
      mesh.material.directIntensity = level
      mesh.material.albedoColor.copyFrom(colour)
    }
  }
  let animation
  let current
  let target
  let disposed = false

  function play(clip) {
    if (disposed) return
    const range = skeleton.getAnimationRange(clip)
    if (!range) throw new RangeError('Unknown animation ' + clip)
    if (current === clip) return
    animation?.stop()
    animation = scene.beginAnimation(skeleton, range.from, range.to, true)
    current = clip
  }
  const tick = scene.onBeforeRenderObservable.add(() => {
    if (lightAt && Vector3.DistanceSquared(litFrom, root.position) > .04) {
      litFrom.copyFrom(root.position)
      setLight(lightAt(root.position))
    }
    if (!target) return
    const delta = target.subtract(root.position)
    const gap = delta.length()
    const step = Math.min(.05, scene.getEngine().getDeltaTime() / 1000) *
      (skeleton.metadata?.walkSpeed ?? 1.25)
    if (gap <= step) {
      root.position.copyFrom(target)
      target = undefined
      play('idle')
      return
    }
    if (Math.hypot(delta.x, delta.z) > .001) root.rotation.y = Math.atan2(-delta.x, -delta.z)
    root.position.addInPlace(delta.scale(step / gap))
  })
  play('idle')
  return {
    root,
    skeleton,
    setLight,
    play,
    moveTo(destination) {
      if (disposed) return
      target = destination.clone()
      if (Vector3.DistanceSquared(root.position, target) > .000001) play('walk')
    },
    dispose() {
      if (disposed) return
      disposed = true
      scene.onBeforeRenderObservable.remove(tick)
      animation?.stop()
      leaveLights()
      disposeShadow()
      container.removeAllFromScene()
      container.dispose()
      outfit.dispose()
      root.dispose()
    },
  }
}
