import { LoadAssetContainerAsync } from '@babylonjs/core/Loading/sceneLoader.js'
import '@babylonjs/core/Loading/Plugins/babylonFileLoader.js'
import '@babylonjs/core/Animations/animatable.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder.js'
import { MorphTarget } from '@babylonjs/core/Morph/morphTarget.js'
import { MorphTargetManager } from '@babylonjs/core/Morph/morphTargetManager.js'
import { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator.js'
import '@babylonjs/core/Lights/Shadows/shadowGeneratorSceneComponent.js'
import { Matrix, Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture.js'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight.js'
import { createFaceMotion, smileShape } from './face-motion.js'
import { refinePerson, refinePortrait } from './character-detail.js'
import { addFibres } from './fibres.js'

export const personNames = ['guard', 'shopkeeper', 'student-phone', 'student-strap']

// Converted from Mixamo by tools/mixamo_cast.py. Already detailed, so Cinema mode does not refine them further.
export const studioCast = ['manu', 'corrupt-guard', 'office-guard', 'goon-boss', 'goon-hoodie', 'goon-yard',
  'student-evening', 'student-morning', 'student-headphones', 'anchor',
  'chaiwala', 'uncle', 'constable', 'gate-guard', 'invigilator']
export const mainCast = ['ira', 'ira-father', 'kabir']
const leads = ['ira', 'kabir']  // made by tools/leads.py: finished maps, own light version, no refining
const finished = [...leads, 'ira-father']  // models that arrive with all their detail
export const lightMoods = {
  sun: { level: 1, colour: new Color3(1, .94, .85) },
  tube: { level: .48, colour: new Color3(.79, .92, .96) },
}
const packedFields = {
  positions: Float32Array, normals: Float32Array, uvs: Float32Array,
  indices: Uint32Array, matricesIndices: Uint8Array, matricesWeights: Float32Array,
}

async function loadMain(scene, path, refine, iraOutfit, lead) {
  const responses = await Promise.all(['.babylon', '.bin'].map(ext => fetch(path + ext)))
  if (responses.some(response => !response.ok)) throw new Error('Missing main cast files for ' + path)
  const [data, binary] = await Promise.all([responses[0].json(), responses[1].arrayBuffer()])
  const wardrobe = iraOutfit && data.wardrobe ? iraOutfit : null
  if (wardrobe && !Object.hasOwn(data.wardrobe, wardrobe)) throw new RangeError('Unknown Ira outfit ' + wardrobe)
  const unpack = (mesh, buffer) => {
    if (lead && scene.metadata?.highPolyPeople === false && mesh.baseIndices) mesh.indices = mesh.baseIndices
    for (const [field, Type] of Object.entries(packedFields)) mesh[field] = Array.from(new Type(buffer, ...mesh[field]))
  }
  for (const mesh of data.meshes) unpack(mesh, binary)
  let clothingBinary
  if (wardrobe) {
    const clothing = await fetch(path + '-' + wardrobe + '.bin')
    if (!clothing.ok) throw new Error('Missing Ira outfit ' + wardrobe)
    const solid = data.wardrobe[wardrobe]
    clothingBinary = await clothing.arrayBuffer()
    unpack(solid, clothingBinary)
    data.meshes.push(solid)
    delete data.wardrobe
  }
  const container = await LoadAssetContainerAsync('data:' + JSON.stringify(data), scene, { pluginExtension: '.babylon' })
  const morphs = new Map()
  for (const mesh of container.meshes) {
    const refineTarget = lead ? null : refine?.(mesh)
    const entry = data.meshes.find(item => item.id === mesh.id)
    if (!entry || !Object.keys(entry.morphs).length) continue
    const manager = new MorphTargetManager(scene)
    scene.removeMorphTargetManager(manager)
    container.morphTargetManagers.push(manager)
    mesh.morphTargetManager = manager
    for (const [name, range] of Object.entries(entry.morphs)) {
      const delta = new Int16Array(wardrobe && mesh.name === 'solid' ? clothingBinary : binary, ...range)
      const morph = new MorphTarget(name, 0, scene)
      morph.setPositions(refineTarget ? refineTarget(delta) :
        Float32Array.from(entry.positions, (value, i) => value + delta[i] / 100000))
      manager.addTarget(morph)
      const targets = morphs.get(name) ?? []
      targets.push(morph)
      morphs.set(name, targets)
    }
  }
  return { container, morphs, wardrobe }
}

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

function joinLights(scene, meshes, sunDirection, brightness, close = false, portraitLighting = false) {
  const individual = close || portraitLighting
  let shared = individual ? null : lightsByScene.get(scene)
  if (!shared) {
    const sky = new HemisphericLight('people sky', Vector3.Up(), scene)
    sky.diffuse = new Color3(.86, .92, 1)
    sky.groundColor = new Color3(.40, .36, .32)
    sky.intensity = (portraitLighting ? .54 : 1.05) * brightness
    const sun = new DirectionalLight('people sun', sunDirection, scene)
    sun.diffuse = portraitLighting ? new Color3(1, .96, .91) : new Color3(1, .95, .87)
    sun.intensity = (portraitLighting ? 2.65 : 2.1) * brightness
    sky.includedOnlyMeshes = []
    sun.includedOnlyMeshes = []
    shared = { sky, sun, users: 0 }
    if (!individual) lightsByScene.set(scene, shared)
  }
  const { sky, sun } = shared
  shared.users++
  for (const light of [sky, sun]) light.includedOnlyMeshes = [...light.includedOnlyMeshes, ...meshes]
  const shadow = individual && scene.getEngine().getCaps().depthTextureExtension
    ? new ShadowGenerator(portraitLighting ? 2048 : 1024, sun) : null
  if (shadow) {
    if (!portraitLighting) sky.intensity = .53 * brightness
    shadow.usePercentageCloserFiltering = true
    shadow.bias = portraitLighting ? .0001 : .00035
    shadow.normalBias = portraitLighting ? .001 : .004
    shadow.darkness = portraitLighting ? .18 : 0
    for (const mesh of meshes) {
      mesh.receiveShadows = true
      if (mesh.name !== 'glass' && !(portraitLighting && mesh.name === 'moustache')) {
        shadow.addShadowCaster(mesh, false)
      }
    }
  }
  const leave = () => {
    shadow?.dispose()
    for (const light of [sky, sun]) {
      light.includedOnlyMeshes = light.includedOnlyMeshes.filter(mesh => !meshes.includes(mesh))
    }
    if (--shared.users) return
    sky.dispose()
    sun.dispose()
    if (!individual) lightsByScene.delete(scene)
  }
  // Something put on them later is lit with the rest of them.
  const add = mesh => {
    meshes.push(mesh)
    for (const light of [sky, sun]) light.includedOnlyMeshes = [...light.includedOnlyMeshes, mesh]
    if (!shadow) return
    mesh.receiveShadows = true
    shadow.addShadowCaster(mesh, false)
  }
  return { add, leave }
}

const accessoryFinish = {
  frames: [[.009,.007,.006], .32],
  earphones: [[.83,.81,.76], .45],
  curls: [[.008,.005,.004], .82],
  moustache: [[.022,.013,.008], .68]
}

function dress(scene, container, path, softSkin, close, police, wardrobe, lead) {
  const load = (key, gamma, embedded) => {
    const prefix = police && key === 'colour' ? path.replace(/guard$/, 'police') : path
    const texture = new Texture(embedded ?? `${prefix}-${key}.webp`, scene, false, true, Texture.TRILINEAR_SAMPLINGMODE)
    texture.gammaSpace = gamma
    texture.anisotropicFilteringLevel = 4
    return texture
  }
  const calm = lead || path.endsWith('ira-father') // their own pictures already hold the red of the skin
  const textures = []
  const loadMaps = prefix => ['colour', 'normal', 'surface'].map((key, i) => {
    const texture = load(prefix + key, i === 0)
    textures.push(texture)
    return texture
  })
  const shared = close ? null : loadMaps('')
  const groomAtlas = container.meshes.find(mesh => mesh.name === 'curls')?.metadata?.portraitGroom
  const revisedKabir = typeof groomAtlas === 'string' && groomAtlas.length > 0
  const materials = container.meshes.map(mesh => {
    const maps = shared ?? loadMaps(wardrobe && mesh.name === 'solid' ? wardrobe + '-solid-' : mesh.name + '-')
    const strands = mesh.name === 'strands'
    const material = new PBRMaterial(mesh.name, scene)
    if (Object.hasOwn(accessoryFinish, mesh.name)) {
      const [colour, roughness] = accessoryFinish[mesh.name]
      material.albedoColor = Color3.FromArray(colour)
      material.metallic = 0
      material.roughness = roughness
      material.specularIntensity = mesh.name === 'curls' ? .18 : .55
      material.backFaceCulling = false
      if (revisedKabir && mesh.name === 'curls') {
        const fibres = load('curls-colour', true, `data:image/webp;base64,${groomAtlas}`)
        fibres.hasAlpha = true
        textures.push(fibres)
        material.albedoTexture = fibres
        material.albedoColor = Color3.White()
        material.useAlphaFromAlbedoTexture = true
        material.transparencyMode = PBRMaterial.PBRMATERIAL_ALPHATEST
        material.alphaCutOff = .29
        material.roughness = .54
        material.specularIntensity = .48
        material.twoSidedLighting = true
        material.sheen.isEnabled = true
        material.sheen.color = new Color3(.13, .084, .058)
        material.sheen.roughness = .64
      }
      if (revisedKabir && mesh.name === 'moustache') {
        material.albedoColor = new Color3(.071, .043, .029)
        material.specularIntensity = .17
      }
      mesh.material = material
      mesh.alwaysSelectAsActiveMesh = true
      return material
    }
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
    if (mesh.name === 'face') {
      material.specularIntensity = lead ? .30 : .25
      material.bumpTexture.level = lead ? .94 : .68
    }
    if (revisedKabir && mesh.name === 'solid') material.specularIntensity = .50
    if (strands && close) {
      material.specularIntensity = .37
      material.sheen.isEnabled = true
      material.sheen.color = new Color3(.14, .095, .065)
      material.sheen.roughness = .72
    }
    if (mesh.name === 'eyes') {
      material.indexOfRefraction = 1.38
      material.clearCoat.isEnabled = true
      material.clearCoat.roughness = lead ? .11 : .085
      material.specularIntensity = lead ? .36 : .8
      if (lead) {
        material.clearCoat.intensity = .28
        material.bumpTexture.level = .24
      } else {
        material.emissiveTexture = maps[0]
        material.emissiveColor = new Color3(.27, .27, .27)
      }
    }
    if (softSkin && !strands && mesh.name !== 'eyes' && mesh.name !== 'glass') {
      // Cheap skin scattering: light wraps past the shadow edge and comes out red. The bake
      // marks skin in the blue channel, so cloth is untouched and no extra pass is drawn.
      const skin = material.subSurface
      skin.isTranslucencyEnabled = true
      skin.thicknessTexture = maps[2]
      skin.useMaskFromThicknessTexture = true
      skin.useGltfStyleTextures = false
      skin.minimumThickness = .35
      skin.maximumThickness = .35
      skin.translucencyIntensity = calm ? .14 : revisedKabir ? .23 : close ? .29 : .21
      skin.tintColor = calm ? new Color3(.70, .45, .40) : new Color3(.80, .27, .17)
      skin.diffusionDistance = new Color3(1, .35, .2)
    }
    if (strands) {
      // Solid strand cores write depth, then their soft edges blend over the face.
      maps[0].hasAlpha = true
      material.useAlphaFromAlbedoTexture = true
      material.transparencyMode = PBRMaterial.PBRMATERIAL_ALPHATESTANDBLEND
      material.alphaCutOff = close ? .32 : .45
      if (lead) {
        material.transparencyMode = PBRMaterial.PBRMATERIAL_ALPHATEST
        material.alphaCutOff = .27
        material.anisotropy.isEnabled = true
        material.anisotropy.intensity = .44
        material.anisotropy.direction.set(0, 1)
        material.twoSidedLighting = true
        // His short curls catch the sun at every turn; strong highlights read as bits of wire.
        if (path.endsWith('kabir')) {
          material.specularIntensity = .16
          material.anisotropy.intensity = .18
          material.sheen.intensity = .5
        }
      }
    } else if (mesh.name === 'glass') {
      material.alpha = .13
      material.disableDepthWrite = true
      mesh.alphaIndex = 10
      material.transparencyMode = PBRMaterial.PBRMATERIAL_ALPHABLEND
    } else material.transparencyMode = PBRMaterial.PBRMATERIAL_OPAQUE
    mesh.material = material
    // Skinning moves people well outside their rest pose bounds.
    mesh.alwaysSelectAsActiveMesh = true
    return material
  })
  const ready = Promise.all(textures.map(texture => new Promise((resolve, reject) => {
    if (texture.isReady()) return resolve()
    texture.onLoadObservable.addOnce(resolve)
    const timer = setTimeout(() => reject(new Error('Character texture did not load: ' + texture.name)), 20000)
    texture.onLoadObservable.addOnce(() => clearTimeout(timer))
  })))
  return {
    ready,
    dispose() {
      materials.forEach(material => material.dispose())
      textures.forEach(texture => texture.dispose())
    },
  }
}

/** The walk clip presses the heel into the floor as it lands and the toe as it leaves. Raises that foot by just as much. */
export function plantFeet(skeleton, mesh) {
  const { from, to } = skeleton.getAnimationRange('walk')
  const [points, joints, weights] = ['position', 'matricesIndices', 'matricesWeights'].map(kind => mesh.getVerticesData(kind))
  const floor = -mesh.position.y
  const named = name => skeleton.bones.find(bone => bone.name === name)
  // Where a bone stands at a frame, worked out down from the hips.
  const pose = (bone, frame) => {
    const own = bone.animations[0]?.evaluate(frame) ?? bone.getRestMatrix()
    return bone.getParent() ? own.multiply(pose(bone.getParent(), frame)) : own.clone()
  }
  for (const side of 'lr') {
    const calf = named('calf_' + side), clip = named('foot_' + side)?.animations[0]
    if (!clip || !calf) continue
    const own = new Set(['foot_', 'ball_'].map(name => named(name + side)?.getIndex()))
    const sole = []
    for (let i = 0; i < points.length / 3; i++) {
      if (points[i * 3 + 1] > floor + .08) continue
      const most = [0, 1, 2, 3].reduce((a, b) => weights[i * 4 + b] > weights[i * 4 + a] ? b : a)
      if (own.has(joints[i * 4 + most])) sole.push(i)
    }
    const raised = []
    for (let frame = from; frame <= to; frame++) {
      const skins = new Map()
      const skin = joint => {
        if (!skins.has(joint)) {
          const bone = skeleton.bones.find(bone => bone.getIndex() === joint)
          skins.set(joint, bone.getAbsoluteInverseBindMatrix().multiply(pose(bone, frame)))
        }
        return skins.get(joint)
      }
      let low = floor
      for (const i of sole) {
        const point = Vector3.FromArray(points, i * 3)
        let y = 0
        for (let j = i * 4; j < i * 4 + 4; j++) {
          if (weights[j]) y += weights[j] * Vector3.TransformCoordinates(point, skin(joints[j])).y
        }
        low = Math.min(low, y)
      }
      const value = clip.evaluate(frame).clone()
      const lift = Vector3.TransformNormal(new Vector3(0, floor - low, 0), Matrix.Invert(pose(calf, frame)))
      raised.push({ frame, value: value.setTranslation(value.getTranslation().add(lift)) })
    }
    const keys = clip.getKeys()
    clip.setKeys([...keys.filter(key => key.frame < from), ...raised, ...keys.filter(key => key.frame > to)])
  }
}

export async function loadPerson(scene, name, {
  position = Vector3.Zero(), yaw = 0, assetRoot = './people/',
  sunDirection = new Vector3(-.6, -1, .55), brightness = 1,
  // A place may answer { level, colour } for a spot on its floor, so people match its light.
  // pace is a share of their normal walking speed. The clip slows with it, so the feet do not slide.
  lightAt = null, light, shadow = true, softSkin = true, pace = 1,
  portrait = mainCast.includes(name), portraitLighting = false,
  police = false, terrain: floorPlan,
  iraOutfit = scene.metadata?.highPolyPeople === undefined ? 'formal' : 'casual',
} = {}) {
  const close = mainCast.includes(name)
  const protagonist = name === 'kabir'
  const studio = studioCast.includes(name)
  if (!close && !protagonist && !studio && !personNames.includes(name)) throw new RangeError('Unknown person ' + name)
  const path = assetRoot + name
  const detailed = portrait && scene.metadata?.portraitDetail
  const refine = scene.metadata?.highPolyPeople && !studio && !finished.includes(name) ? (detailed ? refinePortrait : refinePerson) : null
  const { container, morphs, wardrobe } = close || protagonist || studio
    ? await loadMain(scene, path, refine, name === 'ira' ? iraOutfit : undefined, leads.includes(name)) : {
    container: await LoadAssetContainerAsync(path + '.babylon', scene),
    morphs: new Map(),
  }
  const skeleton = container.skeletons[0]
  if (!close && !protagonist && refine) container.meshes.forEach(refine)
  if (container.skeletons.length !== 1 ||
      !['idle', 'walk', 'habit'].every(clip => skeleton.getAnimationRange(clip))) {
    container.dispose()
    throw new Error('Missing character asset or animation for ' + name)
  }
  const outfit = dress(scene, container, path, softSkin, close, police && name === 'guard', wardrobe, leads.includes(name))
  try {
    await outfit.ready
  } catch (error) {
    outfit.dispose()
    container.dispose()
    throw error
  }
  // Kabir's model came without expressions. This is the one the story needs from him.
  if (protagonist) for (const mesh of container.meshes) {
    if (!['solid', 'moustache'].includes(mesh.name) || mesh.morphTargetManager) continue
    const smile = new MorphTarget('half-smile', 0, scene)
    smile.setPositions(smileShape(mesh.getVerticesData('position')))
    mesh.morphTargetManager = new MorphTargetManager(scene)
    mesh.morphTargetManager.addTarget(smile)
    morphs.set('half-smile', [...morphs.get('half-smile') ?? [], smile])
  }
  container.addAllToScene()
  plantFeet(skeleton, container.meshes.find(mesh => mesh.name === 'solid'))
  const root = new TransformNode(name, scene)
  root.position.copyFrom(position)
  root.rotation.y = yaw
  for (const node of container.rootNodes) node.parent = root
  const groom = scene.metadata?.highPolyPeople && !studio && addFibres(scene, skeleton,
    container.meshes.find(mesh => mesh.name === 'strands'))
  const lit = groom ? [...container.meshes, groom] : [...container.meshes]
  const worn = []
  let direct = 1
  const iraPortrait = leads.includes(name) && scene.metadata?.highPolyPeople === undefined
  const lights = joinLights(scene, lit, sunDirection, brightness, close, portraitLighting || iraPortrait)
  const disposeShadow = shadow ? contactShadow(scene, root) : () => {}
  const litFrom = new Vector3(Infinity, 0, 0)
  function setLight({ level = 1, colour = Color3.White() } = {}) {
    direct = level
    for (const mesh of lit) {
      mesh.material.directIntensity = level
      const finish = accessoryFinish[mesh.name]
      if (finish) Color3.FromArray(finish[0]).multiplyToRef(colour,mesh.material.albedoColor)
      else mesh.material.albedoColor.copyFrom(colour)
    }
  }
  if (light) setLight(light)
  const updateFace = close && createFaceMotion(skeleton, container.meshes.find(mesh => mesh.name === 'face'), morphs, name)
  const setMorph = (key, value) => {
    for (const morph of morphs.get(key) ?? []) morph.influence = value
  }
  const gazePoint = close ? new Vector3() : null
  let gaze = null
  const walkDelta = new Vector3()
  let animation
  let current
  let target, restingYaw
  const traversal = skeleton.metadata?.traversal
  const terrain = !protagonist && (floorPlan ?? scene.metadata?.terrain)
  const floors = terrain?.levels
  let fall
  function checkDrop() {
    if (!floors || fall) return
    const {x,y,z} = root.position
    const floor = floors.below(x,z,y)
    if (floor === null) return
    const ground = terrain.heightAt(x,z,floor)
    const gap = y - ground
    if (gap <= .12) return
    const clip = gap >= 1 ? traversal?.hardland : null
    let start = clip?.impact ?? 0
    while (start > 0 && clip.path[start - 1][1] <= gap) start--
    target = undefined
    fall = { ground, gap, time:0, air:Math.sqrt(2*gap/9.81), clip, start }
  }
  let talking = false, speaking = false
  let disposed = false

  // `from` is the share of a loop to start at, so one gait takes over from another on the same foot.
  function play(clip, { loop = !traversal?.[clip], from = 0, frame, snap = false } = {}) {
    if (disposed) return
    if (fall && clip !== 'hardland') return animation
    const range = skeleton.getAnimationRange(clip)
    if (!range) throw new RangeError('Unknown animation ' + clip)
    if (current !== clip) {
      animation?.stop()
      // The auto changes position with the pose. There must be no blend from
      // the previous pose after Kabir has moved on or off the seat.
      const blended = snap ? skeleton.bones.flatMap(bone => bone.animations.filter(track => track.enableBlending)) : []
      for (const track of blended) track.enableBlending = false
      animation = scene.beginAnimation(skeleton, range.from, range.to, loop, clip === 'walk' ? pace : 1)
      for (const track of blended) track.enableBlending = true
      if (from || snap) animation.goToFrame(range.from + from * (range.to - range.from))
      if (leads.includes(name)) setMorph('seated-kurta', clip.startsWith('sit') ? 1 : 0)
      current = clip
    }
    if (frame !== undefined) {
      animation.pause()
      animation.goToFrame(range.from + Math.max(0, Math.min(range.to - range.from, frame)))
    }
    return animation
  }

  function land(dt) {
    const {ground, gap, air, clip, start} = fall
    fall.time += dt
    const phase = Math.min(1, fall.time/air)
    root.position.y = ground + gap*(1-phase*phase)
    if (clip) {
      const frame = phase < 1 ? start + (clip.impact-start)*phase : clip.impact + (fall.time-air)*30
      play('hardland',{frame})
      if (frame < clip.path.length-1) return
    }
    if (phase < 1) return
    fall = null
    play(target ? 'walk' : 'idle')
  }
  const tick = scene.onBeforeRenderObservable.add(() => {
    if (lightAt && Vector3.DistanceSquared(litFrom, root.position) > .04) {
      litFrom.copyFrom(root.position)
      setLight(lightAt(root.position))
    }
    const dt = Math.min(.05, scene.getEngine().getDeltaTime() / 1000)
    if (!target) checkDrop()
    if (fall) { land(dt); return }
    if (target || updateFace) {
      if (target) {
        target.subtractToRef(root.position, walkDelta)
        const gap = walkDelta.length()
        const step = dt * (skeleton.metadata?.walkSpeed ?? 1.25) * pace
        if (gap <= step) {
          root.position.copyFrom(target)
          target = undefined
          checkDrop()
          play('idle')
        } else {
          if (Math.hypot(walkDelta.x, walkDelta.z) > .001) root.rotation.y = Math.atan2(-walkDelta.x, -walkDelta.z)
          root.position.addInPlace(walkDelta.scaleInPlace(step / gap))
          checkDrop()
        }
      }
      if (updateFace && scene.animationsEnabled) updateFace(dt, gaze, speaking || ['talk', 'habit', 'sittalk'].includes(current))
    }
  })
  play('idle')
  checkDrop()
  // Ease from one clip into the next instead of snapping. Set after the first clip, or a person fades in from the T-pose.
  for (const bone of skeleton.bones) {
    for (const animation of bone.animations) {
      animation.enableBlending = true
      animation.blendingSpeed = .09
    }
  }
  return {
    root,
    skeleton,
    setLight,
    play,
    /** Puts on a mesh skinned to this skeleton, made in the same space as the body. */
    wear(mesh) {
      const body = container.meshes.find(item => item.name === 'solid')
      mesh.parent = body.parent
      mesh.position.copyFrom(body.position)
      mesh.skeleton = skeleton
      mesh.numBoneInfluencers = 4
      mesh.alwaysSelectAsActiveMesh = true
      mesh.material.directIntensity = direct
      lights.add(mesh)
      worn.push(mesh)
    },
    express(name, amount = 1) {
      for (const key of morphs.keys()) {
        if (!['blink', 'lids-down', 'seated-kurta'].includes(key)) setMorph(key, key === name ? Math.max(0, Math.min(1, amount)) : 0)
      }
    },
    lookAt(point) {
      gaze = point && gazePoint ? gazePoint.copyFrom(point) : null
    },
    /** Moves the lips without the standing talk clip, for someone in a chair. */
    speak(on) { speaking = Boolean(on) },
    get talking() { return talking },
    isFalling() { return Boolean(fall) },
    engage(point) {
      if (disposed) return
      if (point) {
        if (!talking) restingYaw = root.rotation.y
        talking = true
        target = undefined
        play('idle')
        root.rotation.y = Math.atan2(root.position.x - point.x, root.position.z - point.z)
      } else if (talking) {
        talking = false
        root.rotation.y = restingYaw
      }
      gaze = point && gazePoint ? gazePoint.copyFrom(point) : null
    },
    moveTo(destination) {
      if (disposed || fall) return
      target = destination.clone()
      if (Vector3.DistanceSquared(root.position, target) > .000001) play('walk')
    },
    dispose() {
      if (disposed) return
      disposed = true
      scene.onBeforeRenderObservable.remove(tick)
      animation?.stop()
      lights.leave()
      disposeShadow()
      for (const mesh of worn) mesh.dispose(false, true)
      for (const node of container.rootNodes) node.parent = null
      container.removeAllFromScene()
      container.dispose()
      outfit.dispose()
      root.dispose()
    },
  }
}
