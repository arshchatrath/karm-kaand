// Recorded effects, cut by tools/pack_sounds.py. Volumes are linear, against dialogue at about -18 dB.
export const cues = {
  knock: .3, 'door-open': .2, 'door-close': .26, chair: .24, 'glass-down': .16, 'phone-table': .22,
  smash: .5, splash: .4, gate: .26, copier: .22, rat: .12, siren: .2, drawer: .2, zip: .22, paper: .16, caught: .45, click: .05, goal: .08,
}
const buffers = new Map()
let audio, enabled = true

function unlock(event) {
  if (event && !event.isTrusted) return
  const AudioContext = globalThis.AudioContext ?? globalThis.webkitAudioContext
  if (!AudioContext) return
  try {
    if (!audio) {
      audio = new AudioContext()
      for (const name of Object.keys(cues)) buffers.set(name, fetch((import.meta.env?.BASE_URL ?? './') + 'sound/cues/' + name + '.ogg')
        .then(answer => answer.ok ? answer.arrayBuffer() : Promise.reject(answer.status))
        .then(bytes => audio.decodeAudioData(bytes))
        .then(buffer => buffers.set(name, buffer))
        .catch(() => buffers.delete(name))) // A missing clip is silent.
    }
    if (audio.state !== 'running') audio.resume().catch(() => {})
  } catch { /* No audio device. */ }
}
// Browsers only start sound after a real press; every press may retry.
for (const type of ['keydown', 'pointerdown', 'pointerup']) globalThis.window?.addEventListener(type, unlock, true)
try { enabled = globalThis.localStorage?.getItem('margin.sound') !== 'off' } catch { /* Storage may be blocked. */ }

export const soundEnabled = () => enabled
export function setFoleyEnabled(on) { enabled = Boolean(on) }

/** Plays one effect now, or not at all: a late effect is worse than a missing one. Says whether it played. */
export function foley(name, volume = 1) {
  const buffer = buffers.get(name)
  if (!enabled || audio?.state !== 'running' || !buffer || buffer instanceof Promise) return false
  const source = audio.createBufferSource(), gain = audio.createGain()
  source.buffer = buffer
  gain.gain.value = cues[name] * volume
  source.connect(gain).connect(audio.destination)
  source.start()
  return true
}
