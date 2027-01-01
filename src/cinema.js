import '@babylonjs/core/Rendering/depthRendererSceneComponent.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { DefaultRenderingPipeline } from '@babylonjs/core/PostProcesses/RenderPipeline/Pipelines/defaultRenderingPipeline.js'
import { DepthOfFieldEffectBlurLevel } from '@babylonjs/core/PostProcesses/depthOfFieldEffect.js'
import './cinema.css'
import { splashReveal } from './splash.js'

const ease = t => t * t * (3 - 2 * t)
const mix = (a, b, t) => a.map((n, i) => n + (b[i] - n) * t)
const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** Where a shot's camera stands at `seconds`: a move from `at` to `to`, a look point and a lens. */
export function frameShot(shot, seconds) {
  const t = ease(Math.min(1, seconds / (shot.seconds ?? 6)))
  const at = shot.to ? mix(shot.at, shot.to, t) : shot.at
  const look = shot.lookTo ? mix(shot.look, shot.lookTo, t) : shot.look
  const fov = shot.fov + ((shot.fovTo ?? shot.fov) - shot.fov) * t
  return { at, look, fov, focus: Math.hypot(...look.map((n, i) => n - at[i])) }
}

/**
 * A film camera. `camera` is moved; `lens` is the camera that renders (the same one unless a view follows it).
 * shot({ at, to, look, lookTo, fov, fovTo, seconds, sway, blur, focus })
 */
export function createCinema(scene, camera, { lens = camera, grade = false } = {}) {
  const bars = document.createElement('div')
  bars.id = 'cinema-bars'
  bars.innerHTML = '<i></i><i></i><b></b>'
  document.body.append(bars)
  const black = bars.querySelector('b')
  let pipeline, current, time = 0, shake = 0, cut = false
  const soft = scene.metadata?.highPolyPeople !== false
  // With its own grade off, the pipeline hands tone mapping back to the materials each time it is rebuilt.
  // The place already grades on this lens, so that would do it twice and wash everything out.
  const process = scene.imageProcessingConfiguration, graded = process.applyByPostProcess
  if (soft || grade) {
    pipeline = new DefaultRenderingPipeline('cinema', grade, scene, [lens])
    pipeline.samples = grade ? 4 : 1
    pipeline.depthOfFieldBlurLevel = DepthOfFieldEffectBlurLevel.Medium
    if (!grade) process.applyByPostProcess = graded
  }
  const soften = on => {
    if (!pipeline) return
    pipeline.depthOfFieldEnabled = on
    if (!grade) {
      // The lens: lamps bleed a little, edges are crisp, and the picture has the grain of film.
      const filming = Boolean(current)
      pipeline.bloomEnabled = pipeline.sharpenEnabled = pipeline.grainEnabled = filming
      if (filming) {
        pipeline.bloomThreshold = .8
        pipeline.bloomWeight = .24
        pipeline.bloomKernel = 72
        pipeline.bloomScale = .5
        pipeline.sharpen.edgeAmount = .24
        pipeline.grain.intensity = 4.5
        pipeline.grain.animated = true
      }
      process.applyByPostProcess = graded
    }
  }
  // Filmed shots are drawn finer than the game: every pixel of a scaled screen, or a quarter more on a plain one.
  const engine = scene.getEngine()
  let plain, slow = 0
  const fine = on => {
    if (on && soft && plain === undefined && slow < 90) {
      plain = engine.getHardwareScalingLevel()
      if (plain === 1) engine.setHardwareScalingLevel(1 / Math.min(1.6, Math.max(1.25, devicePixelRatio || 1)))
    } else if (!on && plain !== undefined) {
      engine.setHardwareScalingLevel(plain)
      plain = undefined
    }
  }
  const update = scene.onBeforeRenderObservable.add(() => {
    if (!current) return
    const dt = Math.min(.05, scene.getEngine().getDeltaTime() / 1000)
    time += dt
    // A computer that cannot keep up gets its frames back first.
    if (plain !== undefined && time > 1 && (slow = dt > 1 / 32 ? slow + 1 : Math.max(0, slow - 2)) >= 90) fine(false)
    const { at, look, fov, focus } = frameShot(current, still() ? 0 : time)
    // Slow drift of a camera on a shoulder: sines that never line up.
    const sway = still() ? 0 : (current.sway ?? .006) + shake
    shake *= Math.exp(-dt * 6)
    const n = (a, b) => Math.sin(time * a + b) * .6 + Math.sin(time * a * 2.3 + b * 3) * .4
    camera.position.set(at[0] + n(.7, 1) * sway, at[1] + n(.9, 4) * sway, at[2] + n(.6, 7) * sway)
    camera.setTarget(new Vector3(look[0] + n(.5, 2) * sway * 1.5, look[1] + n(.8, 5) * sway * 1.5, look[2]))
    camera.fov = fov
    if (pipeline?.depthOfFieldEnabled) {
      const dof = pipeline.depthOfField
      dof.focusDistance += ((current.focus ?? focus) * 1000 - dof.focusDistance) * (cut ? 1 : 1 - Math.exp(-dt * 5))
      cut = false
      dof.focalLength = 12 / Math.tan(fov / 2)
      dof.fStop = current.fstop ?? 2.8
    }
  })
  const fade = (to, ms) => new Promise(done => {
    black.style.transition = `opacity ${ms}ms`
    black.offsetWidth
    black.style.opacity = to
    setTimeout(done, ms)
  })
  return {
    pipeline,
    get active() { return Boolean(current) },
    shot(next) {
      scene.filmRunning = true // player.js leaves its own picture alone until then
      current = next
      time = 0
      cut = true // the first frame is already in focus, however slow the computer
      fine(true)
      soften(soft && next.blur !== false)
    },
    /** Eases the running shot towards new values, for a camera that walks with someone. */
    follow(next, dt) {
      const t = 1 - Math.exp(-dt * 3.2)
      current = { ...next, at: mix(current.at, next.at, t), look: mix(current.look, next.look, t), fov: current.fov + (next.fov - current.fov) * t }
    },
    release() {
      scene.filmRunning = false
      current = null
      soften(false)
      fine(false)
    },
    kick(amount) { shake = amount },
    bars(on) { bars.classList.toggle('on', on) },
    toBlack: (ms = 500) => fade(1, ms),
    fromBlack: (ms = 700) => fade(0, ms),
    /** Opens the black with a splash of water instead of a fade. Takes the options of splashReveal(). */
    splash(options) {
      const open = splashReveal({ parent: bars, ...options }) // it covers the screen before the black goes
      fade(0, 0)
      return open
    },
    dispose() {
      scene.onBeforeRenderObservable.remove(update)
      fine(false)
      pipeline?.dispose()
      bars.remove()
    },
  }
}
