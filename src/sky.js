import { HDRCubeTexture } from '@babylonjs/core/Materials/Textures/hdrCubeTexture.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder.js'
import { Matrix } from '@babylonjs/core/Maths/math.vector.js'
// HDR prefiltering needs these registered in a tree-shaken build.
import '@babylonjs/core/Materials/Textures/baseTexture.polynomial.js'
import '@babylonjs/core/Engines/Extensions/engine.rawTexture.js'
import '@babylonjs/core/Engines/Extensions/engine.renderTargetCube.js'

// Poly Haven "Urban Alley 01", CC0. Provenance: docs/sky.json. Served locally.
const FILE = 'urban_alley_01_1k.hdr'
const ROTATION = Math.PI * 1.3 // radians about +Y; picks what the -x windows look at
const BRIGHTNESS = 1 // visible sky only; calibration knob for the tone mapper

// Photographed skies for the baked places, all Poly Haven, CC0. sun is where the brightest point sits across the picture, 0 to 1.
export const skies = {
  morning: { file: 'kloofendal_48d_partly_cloudy_puresky_1k.hdr', sun: .5947 },
  dusk: { file: 'belfast_sunset_puresky_1k.hdr', sun: .6045 },
  night: { file: 'kloppenheim_07_puresky_1k.hdr', sun: .5986 }
}

/** The turn about +Y that puts the photographed sun where the place's own light comes from. */
export const skyTurn = (mood, sunDirection) =>
  (skies[mood].sun - .5) * Math.PI * 2 - Math.atan2(-sunDirection[0], -sunDirection[2])

/** The visible sky as a cube, or null when the file is missing. */
export const loadSky = (scene, mood) => new Promise(resolve => {
  const texture = new HDRCubeTexture(import.meta.env.BASE_URL + skies[mood].file, scene, 256, false, false, false, false,
    () => resolve(texture), () => { texture.dispose(); resolve(null) })
})

/** The same sky as soft light for people. Built on demand, because a place without people never needs it. */
export function lightFromSky(scene, mood, turn, intensity) {
  if (scene.environmentTexture) return
  const environment = new HDRCubeTexture(import.meta.env.BASE_URL + skies[mood].file, scene, 128, false, true, false, true)
  environment.setReflectionTextureMatrix(Matrix.RotationY(turn))
  scene.environmentTexture = environment
  scene.environmentIntensity = intensity
}

// Call after classroom(): the painted exterior card is hidden once the HDR has loaded,
// so it stays as the fallback if loading fails.
export function installSky (scene) {
  const url = import.meta.env.BASE_URL + FILE
  const turn = Matrix.RotationY(ROTATION)

  const environment = new HDRCubeTexture(url, scene, 128, false, true, false, true)
  environment.setReflectionTextureMatrix(turn)
  scene.environmentTexture = environment
  scene.environmentIntensity = 0.3

  // 1024 px wide panorama = 256 px per cube face; bigger adds nothing.
  const view = new HDRCubeTexture(url, scene, 256, true, false, false, false, () => {
    scene.getMeshByName('room-outside')?.setEnabled(false)
    box.setEnabled(true)
  })
  view.coordinatesMode = Texture.SKYBOX_MODE
  view.setReflectionTextureMatrix(turn)
  view.level = BRIGHTNESS

  const material = new PBRMaterial('sky', scene)
  material.backFaceCulling = false
  material.disableLighting = true
  material.reflectionTexture = view
  material.microSurface = 1
  material.environmentIntensity = 1 / scene.environmentIntensity // IBL dimming must not dim the sky

  // Far beyond SSAO maxZ, so the sky never gets occlusion halos around the window frames.
  const box = CreateBox('sky', { size: 1000 }, scene)
  box.material = material
  box.infiniteDistance = true
  box.isPickable = false
  box.applyFog = false
  box.setEnabled(false)
  return box
}
