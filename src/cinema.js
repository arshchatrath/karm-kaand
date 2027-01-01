import '@babylonjs/core/Rendering/depthRendererSceneComponent.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { DefaultRenderingPipeline } from '@babylonjs/core/PostProcesses/RenderPipeline/Pipelines/defaultRenderingPipeline.js'
import { DepthOfFieldEffectBlurLevel } from '@babylonjs/core/PostProcesses/depthOfFieldEffect.js'
import './cinema.css'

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
  let pipeline, current, time = 0, shake = 0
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
    if (!grade) process.applyByPostProcess = graded
  }
  const update = scene.onBeforeRenderObservable.add(() => {
    if (!current) return
    const dt = Math.min(.05, scene.getEngine().getDeltaTime() / 1000)
    time += dt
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
      dof.focusDistance += ((current.focus ?? focus) * 1000 - dof.focusDistance) * (time < .05 ? 1 : 1 - Math.exp(-dt * 5))
      dof.focalLength = 12 / Math.tan(fov / 2)
      dof.fStop = current.fstop ?? 2.2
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
    },
    kick(amount) { shake = amount },
    bars(on) { bars.classList.toggle('on', on) },
    toBlack: (ms = 500) => fade(1, ms),
    fromBlack: (ms = 700) => fade(0, ms),
    dispose() {
      scene.onBeforeRenderObservable.remove(update)
      pipeline?.dispose()
      bars.remove()
    },
  }
}
