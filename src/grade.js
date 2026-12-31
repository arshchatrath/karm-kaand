import { Constants } from '@babylonjs/core/Engines/constants'
import { Effect } from '@babylonjs/core/Materials/effect'
import { ImageProcessingConfiguration } from '@babylonjs/core/Materials/imageProcessingConfiguration'
import { ColorCurves } from '@babylonjs/core/Materials/colorCurves'
import { Vector3 } from '@babylonjs/core/Maths/math.vector'
import { Color4 } from '@babylonjs/core/Maths/math.color'
import { PostProcess } from '@babylonjs/core/PostProcesses/postProcess'
import { ImageProcessingPostProcess } from '@babylonjs/core/PostProcesses/imageProcessingPostProcess'
import { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator'

// Camera-only blur: one screen-space vector per frame, no velocity buffer.
Effect.ShadersStore.cameraBlurFragmentShader = `precision highp float;
varying vec2 vUV;
uniform sampler2D textureSampler;
uniform vec2 velocity;
uniform float zoom;
void main() {
  vec2 v = velocity + (vUV - 0.5) * zoom;
  vec4 c = texture2D(textureSampler, vUV);
  if (dot(v, v) > 1e-7) {
    for (int i = 0; i < 6; i++) c += texture2D(textureSampler, vUV + v * (float(i) / 5.0 - 0.5));
    c /= 7.0;
  }
  gl_FragColor = c;
}`

export function installGrade (scene, camera, shadows, exposure = 2.2, motionBlur = true, look = {}) {
  const engine = scene.getEngine()
  const cleanups = []
  const hdr = engine.getCaps().textureHalfFloatRender
    ? Constants.TEXTURETYPE_HALF_FLOAT : Constants.TEXTURETYPE_UNSIGNED_BYTE

  // Softer PCF: 5x5 kernel over larger texels. PCSS was tried and rejected: with the
  // air pass it raised WebGL sampler-type mismatches and dropped draw calls.
  if (shadows) {
    const old = { quality: shadows.filteringQuality, size: shadows.mapSize, darkness: shadows.darkness }
    shadows.filteringQuality = ShadowGenerator.QUALITY_HIGH
    shadows.mapSize = 1536
    shadows.setDarkness(0.04)
    cleanups.push(() => {
      shadows.filteringQuality = old.quality
      shadows.mapSize = old.size
      shadows.setDarkness(old.darkness)
    })
  }

  // No SSAO: the baked room light (light.js) already holds finer contact shadows, and SSAO was
  // most of the frame time on integrated graphics.
  const config = scene.imageProcessingConfiguration
  const keys = ['toneMappingEnabled', 'toneMappingType', 'exposure', 'contrast', 'colorCurvesEnabled',
    'colorCurves', 'vignetteEnabled', 'vignetteWeight', 'vignetteColor', 'vignetteBlendMode', 'ditheringEnabled']
  const saved = keys.map(k => [k, config[k]])
  const curves = new ColorCurves()
  const { contrast = 1.1, vignette = .9, ...tones } = look // one look per place, from its effects in place.js
  Object.assign(curves, {
    globalSaturation: 0, highlightsHue: 35, highlightsDensity: 8, shadowsHue: 215, shadowsDensity: 8, ...tones
  })
  Object.assign(config, {
    toneMappingEnabled: true,
    // Khronos neutral keeps material colours and does not crush shadows the way ACES does.
    toneMappingType: ImageProcessingConfiguration.TONEMAPPING_KHR_PBR_NEUTRAL,
    exposure,
    contrast,
    colorCurvesEnabled: true,
    colorCurves: curves,
    vignetteEnabled: true,
    vignetteWeight: vignette,
    vignetteColor: new Color4(0, 0, 0, 0),
    vignetteBlendMode: ImageProcessingConfiguration.VIGNETTEMODE_MULTIPLY,
    ditheringEnabled: true
  })
  const grade = new ImageProcessingPostProcess('grade', 1, camera, undefined, engine, false, hdr)
  grade.samples = motionBlur ? Math.min(4, engine.getCaps().maxMSAASamples || 1) : 1
  cleanups.push(() => {
    grade.dispose(camera)
    for (const [k, v] of saved) config[k] = v
  })

  const media = matchMedia('(prefers-reduced-motion: reduce)')
  const forward = new Vector3()
  const previous = new Vector3()
  const local = new Vector3()
  const lastPosition = new Vector3()
  let blur = null
  const addBlur = () => {
    camera.getDirectionToRef(Vector3.Forward(), previous)
    lastPosition.copyFrom(camera.position)
    blur = new PostProcess('cameraBlur', 'cameraBlur', ['velocity', 'zoom'], null, 1, camera, undefined, undefined, false, null, shadows ? Constants.TEXTURETYPE_UNSIGNED_BYTE : hdr)
    blur.onApply = effect => {
      camera.getDirectionToRef(Vector3.Forward(), forward)
      Vector3.TransformNormalToRef(previous, camera.getViewMatrix(), local)
      const step = Vector3.Dot(camera.position.subtract(lastPosition), forward)
      const distance = Vector3.Distance(camera.position, lastPosition)
      // Large jumps are cuts or teleports, not motion.
      const cut = local.z < 0.95 || distance > 0.5
      const t = 2 * Math.tan(camera.fov / 2)
      const clamp = v => Math.max(-0.012, Math.min(0.012, v))
      const x = cut ? 0 : clamp(local.x / local.z / (t * engine.getAspectRatio(camera)) * 0.5)
      const y = cut ? 0 : clamp(local.y / local.z / t * 0.5)
      effect.setFloat2('velocity', x, y)
      effect.setFloat('zoom', cut ? 0 : clamp(step * 0.15))
      previous.copyFrom(forward)
      lastPosition.copyFrom(camera.position)
    }
  }
  let requested = true
  try { requested = localStorage.getItem('margin.motionBlur') !== 'off' } catch {}
  const syncMotion = () => {
    const enabled = motionBlur && requested && !media.matches
    if (!enabled && blur) { blur.dispose(camera); blur = null }
    if (enabled && !blur) addBlur()
  }
  const control = {
    get supported() { return motionBlur && !media.matches },
    get enabled() { return Boolean(blur) },
    toggle() {
      if (!this.supported) return
      requested = !requested
      try { localStorage.setItem('margin.motionBlur', requested ? 'on' : 'off') } catch {}
      syncMotion()
    }
  }
  scene.metadata ??= {}
  scene.metadata.motionBlur = control
  syncMotion()
  media.addEventListener('change', syncMotion)
  cleanups.push(() => {
    media.removeEventListener('change', syncMotion)
    if (scene.metadata.motionBlur === control) delete scene.metadata.motionBlur
    blur?.dispose(camera)
  })

  const dispose = () => {
    while (cleanups.length) cleanups.pop()()
  }
  scene.onDisposeObservable.addOnce(dispose)
  return dispose
}
