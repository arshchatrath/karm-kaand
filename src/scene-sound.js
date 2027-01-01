import { foley } from './foley.js'

const cues = {
  snore: [38, 54, 1.2, .045, 'triangle'],
  rat: [840, 1300, .16, .035, 'sine'],
  copier: [72, 88, 1.45, .055, 'sawtooth'],
  drawer: [94, 44, .22, .06, 'triangle'],
  chair: [230, 85, .6, .045, 'triangle'],
  siren: [420, 830, 1.8, .055, 'triangle']
}

export function sceneSound(events) {
  let audio, bus
  let enabled = true
  const unlock = () => {
    try {
      const Audio = globalThis.AudioContext
      if (!Audio) return
      if (!audio) {
        audio = new Audio()
        bus = audio.createGain()
        bus.gain.value = Number(enabled)
        bus.connect(audio.destination)
      }
      audio.resume().catch(() => {})
    } catch {}
  }
  addEventListener('keydown', unlock, { signal: events.signal, once: true })
  events.signal.addEventListener('abort', () => audio?.close().catch(() => {}), { once: true })
  const play = cue => {
    if (!enabled || foley(cue) || audio?.state !== 'running' || !cues[cue]) return
    const [from, to, duration, volume, type] = cues[cue]
    const start = audio.currentTime
    const voice = audio.createOscillator()
    const gain = audio.createGain()
    voice.type = type
    voice.frequency.setValueAtTime(from, start)
    voice.frequency.exponentialRampToValueAtTime(to, start + duration * .7)
    gain.gain.setValueAtTime(.001, start)
    gain.gain.exponentialRampToValueAtTime(volume, start + duration * .25)
    gain.gain.exponentialRampToValueAtTime(.001, start + duration)
    voice.connect(gain).connect(bus)
    voice.start(start)
    voice.stop(start + duration)
  }
  play.setEnabled = on => {
    enabled = Boolean(on)
    if (bus) bus.gain.value = Number(enabled)
  }
  return play
}
