const variants = {
  outdoor: ['outdoor-1.ogg', 'outdoor-2.ogg', 'outdoor-3.ogg'],
  interior: ['interior-1.ogg', 'interior-2.ogg', 'interior-3.ogg'],
  rubble: ['rubble-1.wav', 'rubble-2.wav', 'rubble-3.wav'],
  impact: ['landing.ogg'],
  fabric: ['fabric-1.wav', 'fabric-2.wav'],
}
const interiors = new Set(['classroom', 'office', 'house', 'hall', 'studio'])
const rubble = new Set(['junkyard', 'site'])
const traversal = new Set(['jump', 'climb', 'hop'])
const gestureEvents = ['keydown', 'pointerdown', 'pointerup']
const unit = value => Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0

export function createFootsteps(name) {
  const surface = interiors.has(name) ? 'interior' : rubble.has(name) ? 'rubble' : 'outdoor'
  const AudioContext = globalThis.AudioContext ?? globalThis.webkitAudioContext
  const buffers = new Map()
  const next = new Map()
  const voices = new Set()
  let enabled = true, disposed = false, activated = false
  let context, output, loading
  let previousStride, previousAction, previousPhase = 0, previousLanding = 0
  let previousReach = 0, previousCrouch = 0, fabricCooldown = 0

  async function load(file) {
    try {
      const response = await fetch((import.meta.env?.BASE_URL ?? './') + 'sound/' + file,
        { signal: loading.signal })
      if (!response.ok || disposed) return
      const samples = await context.decodeAudioData(await response.arrayBuffer())
      if (!disposed) buffers.set(file, samples)
    } catch {
      // A missing or unsupported clip is silent.
    }
  }

  async function unlock() {
    if (!AudioContext || !activated || !enabled || disposed ||
        context?.state === 'running') return
    try {
      if (!context) {
        context = new AudioContext()
        output = context.createGain()
        output.connect(context.destination)
        loading = new AbortController()
        for (const group of [surface, 'impact', 'fabric']) {
          for (const file of variants[group]) void load(file)
        }
      }
      await context.resume()
    } catch {
      // Autoplay or device failure can be retried on a later gesture.
    }
  }

  function onGesture(event) {
    if (!event.isTrusted || event.repeat || event.type === 'pointerdown' &&
        event.pointerType !== 'mouse') return
    activated = true
    void unlock()
  }

  const events = globalThis.window
  if (AudioContext) {
    for (const type of gestureEvents) events?.addEventListener(type, onGesture, true)
    activated = globalThis.navigator?.userActivation?.hasBeenActive === true
    if (activated) void unlock()
  }

  function play(group, volume, rate) {
    if (context?.state !== 'running' || voices.size >= 8) return
    const files = variants[group]
    const index = next.get(group) ?? 0
    next.set(group, (index + 1) % files.length)
    const buffer = buffers.get(files[index])
    if (!buffer) return
    const source = context.createBufferSource()
    const gain = context.createGain()
    source.buffer = buffer
    source.playbackRate.value = rate * (.96 + .08 * Math.random())
    gain.gain.value = volume * (.92 + .16 * Math.random())
    source.connect(gain)
    gain.connect(output)
    voices.add(source)
    source.onended = () => {
      voices.delete(source)
      source.disconnect()
      gain.disconnect()
    }
    source.start()
  }

  function setEnabled(value) {
    if (disposed) return
    enabled = Boolean(value)
    if (output) output.gain.value = Number(enabled)
    if (enabled) void unlock()
    else {
      for (const source of voices) source.stop()
      voices.clear()
    }
  }

  return {
    // Someone climbing out of sight.
    step: () => play(surface, .5, .92),
    update({ speed = 0, stride = 0, kind = null, phase = 0, landing = 0,
      crouch = 0, reach = 0 } = {}, dt) {
      if (disposed) return
      dt = Number.isFinite(dt) ? Math.max(0, dt) : 0
      const action = traversal.has(kind) ? kind : null
      const cycle = unit(stride) % 1
      const contact = previousStride !== undefined &&
        Math.floor(cycle * 2) !== Math.floor(previousStride * 2)
      const impact = unit(landing)
      const landed = impact > .04 && (impact > previousLanding + .015 ||
        (previousAction && !action && phase >= 1))
      const stance = unit(crouch)
      const cloth = unit(reach)
      const reaching = (previousReach < .23 && cloth >= .23) ||
        (previousReach > .52 && cloth <= .52)
      const shifting = (previousCrouch < .35 && stance >= .35) ||
        (previousCrouch > .22 && stance <= .22)
      const climbing = action === 'climb' && phase >= .25 &&
        (previousAction !== action || previousPhase < .25)

      previousStride = cycle
      previousAction = action
      previousPhase = phase
      previousLanding = impact
      previousReach = cloth
      previousCrouch = stance
      fabricCooldown = Math.max(0, fabricCooldown - dt)
      if (!enabled || !dt || dt > .2) return

      const surfaceVolume = surface === 'interior' ? .75 : 1
      if (landed) {
        play(surface, (.16 + .12 * impact) * surfaceVolume, .85)
        play('impact', .12 + .14 * impact, .9)
      } else if (contact && !action && speed > .16) {
        const pace = unit(speed / 2.6)
        play(surface, (.11 + .21 * pace) * (1 - .53 * stance) * surfaceVolume, .91 + .13 * pace)
      }
      if (!fabricCooldown && (reaching || shifting || climbing)) {
        play('fabric', reaching ? .17 : .105, reaching ? 1 : 1.12)
        fabricCooldown = .29
      }
    },
    setEnabled,
    dispose() {
      if (disposed) return
      setEnabled(false)
      disposed = true
      for (const type of gestureEvents) events?.removeEventListener(type, onGesture, true)
      loading?.abort()
      buffers.clear()
      if (context) void context.close().catch(() => {})
    },
  }
}
