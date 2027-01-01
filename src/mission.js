import { CreateCapsule } from '@babylonjs/core/Meshes/Builders/capsuleBuilder.js'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { canWalk } from './place.js'
import { cueForCaption, playVoice, stopVoice } from './dialogue.js'
import {
  angleDelta, bearing, createStealth, nearbyAction, normalizeLevel,
  readProgress, stepStealth, waitingInCover, writeProgress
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
.mission-status[data-camera="green"] { color:#a8f1b2 }
.mission-status[data-camera="red"] { color:#ffaba1 }
.mission-eye meter::-webkit-meter-bar { background:#544638;border:0 }
.mission-eye meter::-webkit-meter-optimum-value,
.mission-eye meter::-webkit-meter-suboptimum-value { background:#ffc985 }
.mission-eye meter::-webkit-meter-even-less-good-value { background:#e65747 }
.mission-direction { display:inline-block;font-size:1.45rem;line-height:1 }
.mission-line { position:fixed;bottom:14vh;left:50%;transform:translateX(-50%);z-index:6;
  max-width:85vw;padding:.45rem .8rem;background:#12100e;text-align:center }
.mission-rat-shadow { position:fixed;top:64vh;left:45vw;width:1.6rem;height:.65rem;border-radius:60%;
  background:#0d0909bd;filter:blur(2px);animation:mission-rat 1.4s ease-in-out infinite alternate }
.mission-rat-shadow::after { content:"";position:absolute;right:90%;top:40%;width:1.2rem;height:.3rem;
  border-radius:80%;border-top:2px solid #0d0909bd }
@keyframes mission-rat { 70%,100% { transform:translate(12vw, 2vh) rotate(-4deg) } }
@media(prefers-reduced-motion:reduce) { .mission-rat-shadow { animation:none } }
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
    <div class="mission-line" lang="hi-Latn" aria-live="polite" hidden></div>
    <div class="mission-rat-shadow" aria-hidden="true" hidden></div>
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
  const line = root.querySelector('.mission-line')
  const shadow = root.querySelector('.mission-rat-shadow')
  const vignette = root.querySelector('.mission-vignette')
  const fail = root.querySelector('.mission-fail')
  const ring = card.querySelector('.mission-ring')
  const objectiveText = card.querySelector('strong')
  const originalFilter = canvas?.style.filter ?? ''
  let ownsPrompt = false, voice
  return {
    render(level, state, at, yaw, fade, stamp) {
      const next = level.objectives[state.progress]
      const objective = next ? state.task || next.label : 'Mission complete'
      if (objectiveText.textContent !== objective) objectiveText.textContent = objective
      const action = nearbyAction(level, state, at)
      const fallback = idlePrompt()
      const label = state.caught ? '' : fallback.startsWith('Space  ') ? fallback : action && !action.objective?.threshold
        ? (action.objective?.seconds > 0 ? 'Hold E  ' : 'E  ') + action.label
        : fallback
      const active = Boolean(next || !level.objectives.length)
      if (prompt && (active || ownsPrompt) && prompt.textContent !== label) prompt.textContent = label
      ownsPrompt = active
      const waiting = waitingInCover(level, state)
      ring.hidden = !waiting && !(action?.objective?.seconds > 0)
      const ringText = waiting ? String(Math.max(1, Math.ceil(next.seconds - state.hold))) : 'E'
      if (ring.textContent !== ringText) ring.textContent = ringText
      ring.style.setProperty('--hold', (next?.seconds ? 100 * state.hold / next.seconds : 0) + '%')
      let guard
      for (const candidate of state.guards) {
        if (candidate.suspicion > (guard?.suspicion ?? 0)) guard = candidate
      }
      meter.value = state.meter ?? guard?.suspicion ?? 0
      meter.setAttribute?.('aria-label', state.meterLabel ?? 'Guard suspicion')
      const watch = state.watch ?? guard?.at
      arrow.hidden = !watch
      if (watch) arrow.style.transform = `rotate(${angleDelta(yaw, bearing(at, watch))}rad)`
      const awareness = state.signal || (guard ? 'Noticed' : state.hidden ? 'Hidden' : 'Clear')
      if (status.textContent !== awareness) status.textContent = awareness
      status.setAttribute?.('data-camera', state.cameraLight ?? '')
      line.hidden = !state.line
      shadow.hidden = !state.shadow
      if (line.textContent !== (state.line ?? '')) {
        line.textContent = state.line ?? ''
        const cue = cueForCaption(state.line)
        if (cue && !document.querySelector('dialog[open]')) voice = playVoice(cue)
      }
      vignette.hidden = !state.hidden
      fail.hidden = !stamp
      if (canvas) canvas.style.filter = fade ? `grayscale(${fade})` :
        state.tone === 'night' ? 'brightness(.55) saturate(.72)' :
          state.tone === 'dim' ? 'brightness(.68)' : originalFilter
    },
    dispose() {
      if (voice) stopVoice(voice)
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
  const terrain = options.motor?.terrain
  const level = normalizeLevel(terrain?.levels ? {...data,floors:terrain.levels.floors} : data)
  const saveKey = options.saveKey ?? (data.id ? 'margin.mission.' + data.id : null)
  let storage
  try { storage = options.storage === undefined ? globalThis.localStorage : options.storage } catch {}
  let state = createStealth(level, options.saved ?? (saveKey ? readProgress(storage, saveKey, level) : undefined))
  const hud = mountHud(options.idlePrompt)
  const reduced = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')
  const events = new AbortController()
  const pressed = new Set()
  const animationTimeScale = scene.animationTimeScale
  let interact = false, alternate = false
  let failTime = 0
  let failPitch = 0
  let reportedComplete = level.objectives.length > 0 && state.progress === level.objectives.length
  let disposed = false

  const standing = options.eyeHeight ?? (data.spawn.length === 4 ? data.spawn[1] : 1.6)
  function resetCamera() {
    const [x, z, yaw = 0, floor = 0] = level.checkpoints[state.checkpoint] ?? level.spawn
    camera.position.set(x, standing + (level.floors?.[floor]?.y ?? 0), z)
    state.floor = floor
    camera.rotation.set(0, yaw, 0)
    camera.cameraRotation?.set(0, 0)
    options.motor?.reset(camera.position, floor)
  }
  if (!options.preserveEntry || level.restart) resetCamera()

  function release() {
    pressed.clear()
    interact = alternate = false
  }
  const listener = { signal: events.signal }
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.altKey || e.metaKey || options.paused?.()) return
    if (e.code.startsWith('Arrow')) e.preventDefault()
    if (e.code === 'KeyE' && !e.repeat && !pressed.has(e.code)) interact = true
    if (e.code === 'KeyQ' && !e.repeat && !pressed.has(e.code)) alternate = true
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
      if (!actor || actor.isFalling?.()) return
      actor.root.setEnabled?.(!guard.away)
      if (guard.away) return
      actor.root.position.x = guard.at[0]
      actor.root.position.z = guard.at[1]
      // The supplied characters face -Z in their neutral pose.
      actor.root.rotation.y = guard.yaw + (actor.play ? Math.PI : 0)
      if (!actor.play) return
      const before = previousGuards?.[i].at ?? guard.at, walking = before !== guard.at
      // A long stop is long enough for their own habit.
      const settled = guard.mode === 'patrol' && guard.pause > 0 && guard.stay >= 3
      const low = guard.cover?.hold > 0 && actor.skeleton?.getAnimationRange('cover')
      if (low) actor.root.rotation.y = guard.cover.yaw + Math.PI * 1.5
      actor.play(low ? 'cover' : walking ? 'walk' : settled ? 'habit' : 'idle')
      // The clip was made for one speed. Played at the speed of the patrol, the feet do not slide.
      const clip = actor.skeleton && scene.getAnimatableByTarget(actor.skeleton)
      if (!clip) return
      const seconds = Math.min(.05, scene.getEngine().getDeltaTime() / 1000)
      const speed = Math.hypot(guard.at[0] - before[0], guard.at[1] - before[1]) / (seconds || 1)
      clip.speedRatio = walking ? Math.max(.6, Math.min(2, speed / (actor.skeleton.metadata?.walkSpeed ?? 1.25))) : 1
    })
    options.onFrame?.(state, pos, camera.rotation.y, reset)
    const fade = state.caught ? (reduced?.matches ? 1 : Math.min(1, failTime / .7)) : 0
    const stamp = state.caught && (reduced?.matches || failTime >= .42)
    hud.render(level, state, [pos.x, pos.z], camera.rotation.y, fade, stamp)
  }
  const coverAt = terrain?.levels && ((guard, index) => {
    if (!options.guards?.[index]?.skeleton?.getAnimationRange('cover')) return null
    const floor = guard.floor ?? 0
    const [x,z] = guard.at
    const spot = terrain.coverAt(x,z,floor,2.4)
    return spot && options.motor.clear(...spot.at,floor) ? spot : null
  })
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
        state = createStealth(level, level.restart ? undefined : state)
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
      const crouch = pressed.has('KeyC')
      const slow = crouch || pressed.has('ShiftLeft') || pressed.has('ShiftRight')
      const xAxis = axis('KeyD', 'KeyA')
      const zAxis = axis('KeyW', 'KeyS')
      const speed = dt * (crouch ? .82 : walkSpeed(slow)) / (Math.hypot(xAxis, zAxis) || 1)
      const yaw = camera.rotation.y
      const previous = [pos.x, pos.z]
      if (options.motor) {
        options.motor.update(pos, dt, {forward:zAxis, right:xAxis, yaw, crouch, slow, mission:true, hidden:!!state.hidden})
      } else if (!state.hidden) {
        const dx = speed * (xAxis * Math.cos(yaw) + zAxis * Math.sin(yaw))
        const dz = speed * (zAxis * Math.cos(yaw) - xAxis * Math.sin(yaw))
        const [x, z] = movePlayer(level, pos.x, pos.z, dx, dz)
        pos.x = x
        pos.z = z
      }
      const { progress, checkpoint } = state
      previousGuards = state.guards
      state = stepStealth(level, state, {
        noCatch: options.noCatch, traversing: options.motor?.busy,
        at: [pos.x, pos.z], floor:options.motor?.state.floor, coverAt,
        airborne: index => options.guards?.[index]?.isFalling?.(),
        moving: previous[0] !== pos.x || previous[1] !== pos.z,
        slow, crouch, yaw, pitch: camera.rotation.x, alternate: alternate && !options.motor?.busy,
        interact: interact && !options.motor?.busy, holding: pressed.has('KeyE') && !options.motor?.busy
      }, dt)
      if (state.cue) options.playCue?.(state.cue)
      if (state.progress > progress) options.onProgress?.(level.objectives[progress].id)
      interact = alternate = false
      // Down behind cover, and up again. A hiding spot may give its own eye height.
      const eye = state.hidden ? state.hidden.eye ?? 1.05 : standing - (crouch ? .32 : 0)
      const slab = options.preserveEntry ? 0 : options.motor?.state.height ?? 0, rise = options.motor?.state.rise ?? 0
      pos.y += (slab + rise + eye - pos.y) * (reduced?.matches ? 1 : Math.min(1, dt * 7))
      if (state.caught) {
        options.playCue?.('caught')
        options.motor?.stop()
        release()
        failPitch = camera.rotation.x
        if (!reduced?.matches) scene.animationTimeScale = animationTimeScale * .2
      }
      const done = state.progress === level.objectives.length
      if (saveKey && (!level.saveOnlyOnComplete || done) && (!done || options.saveOnComplete !== false) &&
          (progress !== state.progress || checkpoint !== state.checkpoint)) {
        writeProgress(storage, saveKey, state, done)
      }
      if (!reportedComplete && state.progress > progress && done) {
        reportedComplete = true
        options.onComplete?.(state)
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
    options.onDispose?.()
    hud.dispose()
  }
  const disposeObserver = scene.onDisposeObservable.addOnce(dispose)
  return {
    dispose, syncPause,
    get complete() { return reportedComplete },
    get objective() {
      if (reportedComplete || state.caught) return null
      const step = level.objectives[state.progress]
      return step?.at ? { at: step.at, floor: step.floor ?? 0, label: state.task || step.label, glow: step.glow } : null
    },
    /** What the player's body is busy with, for the character: a clip, or pushing the cart while walking. */
    get act() {
      if (reportedComplete || state.hidden) return null
      if (state.caught) return { clip: 'hit', loop: false }
      const goal = level.objectives[state.progress], at = [camera.position.x, camera.position.z]
      if (state.hold > 0 && goal?.seconds) return { clip: goal.act ?? 'interact' }
      if (goal?.seat && Math.hypot(at[0] - goal.at[0], at[1] - goal.at[1]) < goal.radius) return { clip: state.line ? 'sittalk' : 'sit', ...goal.seat }
      const cart = state.den?.loaded && state.den.cartAt
      return cart && !state.floor && Math.hypot(at[0] - cart[0], at[1] - cart[1]) < 2.2 ? { push: true } : null
    },
    get grounded() { return !state.caught && !state.hidden },
    /** E belongs to the mission right now, not to a door. */
    get busy() {
      return !reportedComplete && Boolean(state.caught || nearbyAction(level, state, [camera.position.x, camera.position.z]))
    }
  }
}
