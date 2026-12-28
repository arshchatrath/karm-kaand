import { CreateCapsule } from '@babylonjs/core/Meshes/Builders/capsuleBuilder.js'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { canWalk } from './place.js'
import {
  angleDelta, bearing, createStealth, nearbyAction, normalizeLevel,
  readProgress, stepStealth, writeProgress
} from './stealth.js'

const hudStyle = `
.mission-ui { color:#fff6e2;font:16px/1.45 'Segoe UI',sans-serif;pointer-events:none }
.mission-ui [hidden] { display:none }
.mission-ui .mission-objective { position:fixed;right:2.5vw;bottom:3vh;z-index:2;display:flex;align-items:center;gap:.65rem;
  max-width:min(26rem,88vw);box-sizing:border-box;border:1px solid #72634e;border-radius:12px;padding:.55rem .75rem;
  background:#12100e;animation:none;cursor:default }
.mission-eye { position:fixed;top:calc(2.5vh + 58px);right:2.5vw;z-index:2;display:flex;align-items:center;gap:.45rem;
  color:#ffe3a9;background:#12100e;border:1px solid #72634e;border-radius:12px;padding:.5rem .75rem }
.mission-eye svg { width:20px;height:15px;flex:none }
.mission-eye meter { accent-color:#b3261e;width:4rem;height:.75rem }
.mission-eye meter::-webkit-meter-bar { background:#544638;border:0 }
.mission-eye meter::-webkit-meter-optimum-value,
.mission-eye meter::-webkit-meter-suboptimum-value { background:#ffc985 }
.mission-eye meter::-webkit-meter-even-less-good-value { background:#e65747 }
.mission-direction { display:inline-block;font-size:1.45rem;line-height:1 }
.mission-ring { display:grid;place-items:center;width:38px;height:38px;border-radius:50%;flex:none;
  color:#fff6e2;background:radial-gradient(circle,#12100e 53%,transparent 56%),
  conic-gradient(#ffc985 var(--hold,0%),#544638 0);font:700 16px monospace }
.mission-vignette { position:fixed;inset:0;background:radial-gradient(ellipse at center,transparent 30%,#12100eeb 92%) }
body:has(.mission-ui)>footer { z-index:1 }
body:has(.mission-ui) #story-prompt:not(.mission-objective) { display:none }
body:has(dialog[open]) .mission-ui { visibility:hidden }
.mission-fail { position:fixed;inset:0;z-index:5;display:grid;place-content:center;justify-items:center;gap:1rem;
  background:#12100e88;color:#fff6e2 }
.mission-fail strong { padding:.16em .36em;border:.09em double currentColor;
  font:900 clamp(1.6rem,7vw,6.5rem)/1.15 Georgia,serif;letter-spacing:.025em;color:#b3261e;
  background:#d9cbb0;transform:rotate(-7deg);box-shadow:.12em .16em 0 #12100eb0;text-align:center }
.mission-fail span { background:#12100e;padding:.35em .75em }
@media(max-width:640px) { .mission-ui .mission-objective { bottom:80px } }
`

function mountHud(idlePrompt = () => '') {
  const root = document.createElement('div')
  root.className = 'mission-ui'
  root.innerHTML = `
    <style>${hudStyle}</style>
    <div class="mission-vignette" hidden></div>
    <div class="mission-eye">
      <svg viewBox="0 0 24 18" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">
        <path d="M1 9s4-7 11-7 11 7 11 7-4 7-11 7S1 9 1 9Z"/><circle cx="12" cy="9" r="3"/>
      </svg>
      <meter min="0" max="1" low=".3" high=".7" optimum="0" value="0" aria-label="Guard suspicion"></meter>
      <span class="mission-direction" aria-hidden="true" hidden>↑</span>
      <span class="mission-status" role="status"></span>
    </div>
    <div class="mission-fail" role="alert" hidden><strong>KAAND HO GAYA</strong><span>Enter · Retry from checkpoint</span></div>
  `
  const card = document.createElement('div')
  card.className = 'mission-objective'
  // The standalone stealth room has no phone card and its smoke check uses this id.
  if (!document.querySelector('#story-prompt')) card.id = 'story-prompt'
  card.innerHTML = '<span class="mission-ring" aria-hidden="true" hidden></span><strong role="status"></strong>'
  root.append(card)
  document.body.append(root)

  const canvas = document.querySelector('#room')
  const prompt = document.querySelector('#door-prompt')
  const meter = root.querySelector('meter')
  const arrow = root.querySelector('.mission-direction')
  const status = root.querySelector('.mission-status')
  const vignette = root.querySelector('.mission-vignette')
  const fail = root.querySelector('.mission-fail')
  const ring = card.querySelector('.mission-ring')
  const objectiveText = card.querySelector('strong')
  const originalFilter = canvas?.style.filter ?? ''
  let ownsPrompt = false
  return {
    render(level, state, at, yaw, fade, stamp) {
      const next = level.objectives[state.progress]
      const objective = next?.label ?? 'Mission complete'
      if (objectiveText.textContent !== objective) objectiveText.textContent = objective
      const action = nearbyAction(level, state, at)
      const label = action
        ? (action.objective?.seconds > 0 ? 'Hold E  ' : 'E  ') + action.label
        : state.caught ? '' : idlePrompt()
      const active = Boolean(next || !level.objectives.length)
      if (prompt && (active || ownsPrompt) && prompt.textContent !== label) prompt.textContent = label
      ownsPrompt = active
      const waiting = next?.hide && state.hidden?.name === next.hide
      ring.hidden = !waiting && !(action?.objective?.seconds > 0)
      const ringText = waiting ? String(Math.max(1, Math.ceil(next.seconds - state.hold))) : 'E'
      if (ring.textContent !== ringText) ring.textContent = ringText
      ring.style.setProperty('--hold', (next?.seconds ? 100 * state.hold / next.seconds : 0) + '%')
      let guard
      for (const candidate of state.guards) {
        if (candidate.suspicion > (guard?.suspicion ?? 0)) guard = candidate
      }
      meter.value = guard?.suspicion ?? 0
      arrow.hidden = !guard
      if (guard) arrow.style.transform = `rotate(${angleDelta(yaw, bearing(at, guard.at))}rad)`
      const awareness = guard ? 'Noticed' : state.hidden ? 'Hidden' : 'Clear'
      if (status.textContent !== awareness) status.textContent = awareness
      vignette.hidden = !state.hidden
      fail.hidden = !stamp
      if (canvas) canvas.style.filter = fade ? `grayscale(${fade})` : originalFilter
    },
    dispose() {
      if (prompt && ownsPrompt) prompt.textContent = ''
      if (canvas) canvas.style.filter = originalFilter
      root.remove()
    }
  }
}

// The same plain silhouette serves the practice room and missing character assets.
export function createGuardFallback(scene) {
  const root = CreateCapsule('guard capsule placeholder', { height: 1.78, radius: .29, tessellation: 12 }, scene)
  root.position.y = .89
  const front = CreateBox('guard facing marker', { width: .23, depth: .08, height: .15 }, scene)
  front.parent = root
  front.position.set(0, .46, .27)
  for (const [mesh, hex] of [[root, '#76594a'], [front, '#322621']]) {
    const material = new StandardMaterial(mesh.name, scene)
    material.diffuseColor = Color3.FromHexString(hex)
    material.emissiveColor = material.diffuseColor.scale(.55)
    mesh.material = material
    mesh.isPickable = false
  }
  return { root, dispose: () => root.dispose(false, true) }
}

/** Slide along walls with the same axis order used by the normal place camera. */
export function movePlayer(level, x, z, dx, dz) {
  if (canWalk(x + dx, z, level.walk, level.obstacles)) x += dx
  if (canWalk(x, z + dz, level.walk, level.obstacles)) z += dz
  return [x, z]
}

export const walkSpeed = slow => slow ? 1.15 : 2.6

// Call once after loading the baked place. This owns movement and E for the
// mission scene. Supply guard actors in route order, each with a root node.
// Pass a stable, unique saveKey for level data without an id.
export function installMission(scene, camera, data, options = {}) {
  const level = normalizeLevel(data)
  const saveKey = options.saveKey ?? (data.id ? 'margin.mission.' + data.id : null)
  let storage
  try { storage = options.storage === undefined ? globalThis.localStorage : options.storage } catch {}
  let state = createStealth(level, saveKey ? readProgress(storage, saveKey, level) : undefined)
  const hud = mountHud(options.idlePrompt)
  const reduced = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')
  const events = new AbortController()
  const pressed = new Set()
  const animationTimeScale = scene.animationTimeScale
  let interact = false
  let failTime = 0
  let failPitch = 0
  let reportedComplete = level.objectives.length > 0 && state.progress === level.objectives.length
  let disposed = false

  const standing = options.eyeHeight ?? (data.spawn.length === 4 ? data.spawn[1] : 1.6)
  function resetCamera() {
    const [x, z, yaw = 0] = level.checkpoints[state.checkpoint] ?? level.spawn
    camera.position.set(x, standing, z)
    camera.rotation.set(0, yaw, 0)
    camera.cameraRotation?.set(0, 0)
  }
  resetCamera()

  function release() {
    pressed.clear()
    interact = false
  }
  const listener = { signal: events.signal }
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.altKey || e.metaKey || options.paused?.()) return
    if (e.code.startsWith('Arrow')) e.preventDefault()
    if (e.code === 'KeyE' && !e.repeat && !pressed.has(e.code)) interact = true
    if (!e.repeat || pressed.has(e.code)) pressed.add(e.code)
  }, listener)
  addEventListener('keyup', e => pressed.delete(e.code), listener)
  addEventListener('blur', release, listener)

  function syncPause() {
    if (!options.paused?.()) return false
    release()
    if (state.hold && !state.hidden) state = { ...state, hold: 0 }
    return true
  }

  function render(previousGuards, reset = false) {
    const pos = camera.position
    state.guards.forEach((guard, i) => {
      const actor = options.guards?.[i]
      if (!actor) return
      actor.root.position.x = guard.at[0]
      actor.root.position.z = guard.at[1]
      // The supplied characters face -Z in their neutral pose.
      actor.root.rotation.y = guard.yaw + (actor.play ? Math.PI : 0)
      if (actor.play) actor.play(previousGuards && previousGuards[i].at !== guard.at ? 'walk' : 'idle')
    })
    options.onFrame?.(state, pos, camera.rotation.y, reset)
    const fade = state.caught ? (reduced?.matches ? 1 : Math.min(1, failTime / .7)) : 0
    const stamp = state.caught && (reduced?.matches || failTime >= .42)
    hud.render(level, state, [pos.x, pos.z], camera.rotation.y, fade, stamp)
  }
  render(null, true)

  const axis = (positive, negative) => Number(pressed.has(positive)) - Number(pressed.has(negative))
  const observer = scene.onBeforeRenderObservable.add(() => {
    if (syncPause()) return
    const elapsed = scene.getEngine().getDeltaTime() / 1000
    const dt = Math.min(.05, elapsed)
    const pos = camera.position
    let previousGuards
    let reset = false
    if (state.caught) {
      failTime += Math.min(.12, elapsed)
      if (!reduced?.matches) {
        camera.rotation.x = failPitch + Math.min(failTime, 1.2) * .12
        camera.cameraRotation?.set(0, 0)
      }
      if (failTime >= 2.1 || (failTime >= .42 && pressed.has('Enter'))) {
        state = createStealth(level, state)
        scene.animationTimeScale = animationTimeScale
        failTime = 0
        release()
        resetCamera()
        reset = true
      }
    } else {
      camera.rotation.y += axis('ArrowRight', 'ArrowLeft') * dt * 1.6
      camera.rotation.x = Math.max(-1.3, Math.min(1.3,
        camera.rotation.x + axis('ArrowDown', 'ArrowUp') * dt * 1.6))
      const slow = pressed.has('ShiftLeft') || pressed.has('ShiftRight')
      const xAxis = axis('KeyD', 'KeyA')
      const zAxis = axis('KeyW', 'KeyS')
      const speed = dt * walkSpeed(slow) / (Math.hypot(xAxis, zAxis) || 1)
      const yaw = camera.rotation.y
      const previous = [pos.x, pos.z]
      if (!state.hidden) {
        const dx = speed * (xAxis * Math.cos(yaw) + zAxis * Math.sin(yaw))
        const dz = speed * (zAxis * Math.cos(yaw) - xAxis * Math.sin(yaw))
        const [x, z] = movePlayer(level, pos.x, pos.z, dx, dz)
        pos.x = x
        pos.z = z
      }
      const { progress, checkpoint } = state
      previousGuards = state.guards
      state = stepStealth(level, state, {
        at: [pos.x, pos.z], moving: previous[0] !== pos.x || previous[1] !== pos.z,
        slow, interact, holding: pressed.has('KeyE')
      }, dt)
      interact = false
      // Down behind cover, and up again. A hiding spot may give its own eye height.
      pos.y += ((state.hidden ? state.hidden.eye ?? 1.05 : standing) - pos.y) * (reduced?.matches ? 1 : Math.min(1, dt * 7))
      if (state.caught) {
        release()
        failPitch = camera.rotation.x
        if (!reduced?.matches) scene.animationTimeScale = animationTimeScale * .2
      }
      if (saveKey && (progress !== state.progress || checkpoint !== state.checkpoint)) {
        writeProgress(storage, saveKey, state, state.progress === level.objectives.length)
      }
      if (!reportedComplete && state.progress > progress && state.progress === level.objectives.length) {
        reportedComplete = true
        options.onComplete?.()
      }
    }
    render(previousGuards, reset)
  })

  function dispose() {
    if (disposed) return
    disposed = true
    events.abort()
    scene.animationTimeScale = animationTimeScale
    scene.onBeforeRenderObservable.remove(observer)
    scene.onDisposeObservable.remove(disposeObserver)
    options.guards?.forEach(guard => guard?.dispose())
    hud.dispose()
  }
  const disposeObserver = scene.onDisposeObservable.addOnce(dispose)
  return {
    dispose, syncPause,
    get complete() { return reportedComplete },
    /** E belongs to the mission right now, not to a door. */
    get busy() {
      return !reportedComplete && Boolean(state.caught || nearbyAction(level, state, [camera.position.x, camera.position.z]))
    }
  }
}
