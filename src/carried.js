import { LoadAssetContainerAsync } from '@babylonjs/core/Loading/sceneLoader.js'
import '@babylonjs/core/Loading/Plugins/babylonFileLoader.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import { Matrix, Quaternion, Vector3 } from '@babylonjs/core/Maths/math.vector.js'

const assetRoot = (import.meta.env?.BASE_URL ?? './') + 'props/'
const templates = new WeakMap()

export const carries = {
  rifle: { file: 'carried-rifle', bone: 'spine_03', at: [-.215, .76, .105], roll: -.23 },
  'rifle-low': { file: 'carried-rifle', bone: 'spine_03', at: [-.215, .67, .100], roll: -.27 },
  'pistol-belt': { file: 'carried-pistol', bone: 'pelvis', at: [-.13, 1.01, .17], roll: Math.PI + .2, pitch: 1.44 },
  'pistol-hand': { file: 'carried-pistol', bone: 'hand_r', hand: true }
}

function template(scene, name) {
  let cache = templates.get(scene)
  if (!cache) templates.set(scene, cache = new Map())
  if (!cache.has(name)) {
    const pending = LoadAssetContainerAsync(assetRoot + name + '.babylon', scene).then(container => {
      if (scene.isDisposed) {
        container.dispose()
        return null
      }
      const texture = (kind, data = false) => {
        const map = new Texture(`${assetRoot}${name}-${kind}.webp`, scene)
        map.gammaSpace = !data
        map.wrapU = map.wrapV = Texture.CLAMP_ADDRESSMODE
        return map
      }
      scene.onDisposeObservable.addOnce(() => container.dispose())
      return {
        source: container.meshes[0], colour: texture('colour'), surface: texture('surface', true),
        normal: texture('normal', true)
      }
    }).catch(error => {
      cache.delete(name)
      throw error
    })
    cache.set(name, pending)
  }
  return cache.get(name)
}

function followTorso(mesh, bone, at, pitch, roll) {
  const base = Matrix.Compose(Vector3.One(), Quaternion.FromEulerAngles(pitch, 0, roll), Vector3.FromArray(at))
  const bind = base.multiply(bone.getAbsoluteInverseBindMatrix())
  const posed = new Matrix()
  mesh.rotationQuaternion = Quaternion.Identity()
  return () => {
    bind.multiplyToRef(bone.getAbsoluteMatrix(), posed)
    posed.decompose(undefined, mesh.rotationQuaternion, mesh.position)
  }
}

function followHand(mesh, skeleton, hand) {
  const named = name => skeleton.bones.find(bone => bone.name === name)
  const middle = named('middle_01_r'), index = named('index_01_r'), pinky = named('pinky_01_r')
  const wrist = new Vector3(), knuckle = new Vector3(), top = new Vector3(), bottom = new Vector3()
  const up = new Vector3(), side = new Vector3(), forward = new Vector3()
  mesh.rotationQuaternion = Quaternion.Identity()
  const position = (bone, to) => bone.getAbsoluteMatrix().getTranslationToRef(to)
  return () => {
    position(hand, wrist)
    position(middle, knuckle)
    position(index, top)
    position(pinky, bottom)
    wrist.subtractToRef(knuckle, up).normalize()
    top.subtractToRef(bottom, forward).normalize()
    // The prop's barrel points along +Z. Keep it below the waistline as the wrist swings.
    forward.y = Math.min(forward.y, -.35)
    forward.normalize()
    Vector3.CrossToRef(up, forward, side).normalize()
    Vector3.CrossToRef(forward, side, up).normalize()
    Quaternion.RotationQuaternionFromAxisToRef(side, up, forward, mesh.rotationQuaternion)
    Vector3.LerpToRef(wrist, knuckle, .72, mesh.position)
    mesh.position.x -= .009
  }
}

/** A cosmetic mesh only. Bind it to the animated actor before the place samples lighting. */
export async function addCarried(scene, actor, carry) {
  if (!carry || !actor.skeleton) return
  const { file, bone: joint, at, roll, pitch = 0, hand } = carries[carry]
  const body = actor.root.getChildMeshes().find(mesh => mesh.skeleton === actor.skeleton)
  const bone = actor.skeleton.bones.find(candidate => candidate.name === joint)
  if (!body || !bone) return

  const asset = await template(scene, file)
  if (!asset || actor.root.isDisposed()) return
  const mesh = asset.source.clone(file, body, true)
  mesh.isPickable = false
  mesh.receiveShadows = body.receiveShadows
  const finish = new PBRMaterial(file, scene)
  finish.albedoTexture = asset.colour
  finish.metallicTexture = asset.surface
  finish.bumpTexture = asset.normal
  finish.metallic = 1
  finish.roughness = 1
  finish.useRoughnessFromMetallicTextureAlpha = false
  finish.useRoughnessFromMetallicTextureGreen = true
  finish.useMetallnessFromMetallicTextureBlue = true
  finish.useAmbientOcclusionFromMetallicTextureRed = true
  finish.directIntensity = body.material.directIntensity
  finish.environmentIntensity = body.material.environmentIntensity
  finish.backFaceCulling = false
  mesh.material = finish

  const lights = body.lightSources.filter(light => light.includedOnlyMeshes.includes(body))
  const shadows = body.lightSources.map(light => light.getShadowGenerator()).filter(Boolean)
  for (const light of lights) light.includedOnlyMeshes = [...light.includedOnlyMeshes, mesh]
  for (const shadow of shadows) shadow.addShadowCaster(mesh, false)
  const update = hand ? followHand(mesh, actor.skeleton, bone) : followTorso(mesh, bone, at, pitch, roll)
  const tick = scene.onAfterAnimationsObservable.add(update)
  update()
  mesh.onDisposeObservable.addOnce(() => {
    scene.onAfterAnimationsObservable.remove(tick)
    for (const shadow of shadows) shadow.removeShadowCaster(mesh, false)
    for (const light of lights) light.includedOnlyMeshes = light.includedOnlyMeshes.filter(other => other !== mesh)
    finish.dispose()
  })
}
