import { foley, soundEnabled } from './foley.js'

// Effects for the film scenes. Recordings come from foley.js; the small made-up ones fill in for the rest.
export function sounds() {
  let audio
  const ready = () => {
    try {
      audio ??= new AudioContext()
      audio.resume()
    } catch { /* The scene plays silently. */ }
    return soundEnabled() && audio?.state === 'running' ? audio : null
  }
  const shaped = (source, seconds, volume, filter) => {
    const gain = audio.createGain(), now = audio.currentTime
    gain.gain.setValueAtTime(.0001, now)
    gain.gain.exponentialRampToValueAtTime(volume, now + Math.min(.02, seconds / 4))
    gain.gain.exponentialRampToValueAtTime(.0001, now + seconds)
    if (filter) source.connect(filter).connect(gain)
    else source.connect(gain)
    gain.connect(audio.destination)
    source.start(now)
    source.stop(now + seconds)
  }
  const tone = (from, to, seconds, volume, type = 'sine') => {
    if (!ready()) return
    const osc = audio.createOscillator()
    osc.type = type
    osc.frequency.setValueAtTime(from, audio.currentTime)
    osc.frequency.exponentialRampToValueAtTime(to, audio.currentTime + seconds)
    shaped(osc, seconds, volume)
  }
  const noise = (frequency, seconds, volume, q = 1) => {
    if (!ready()) return
    const buffer = audio.createBuffer(1, audio.sampleRate * seconds, audio.sampleRate), data = buffer.getChannelData(0)
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1
    const source = audio.createBufferSource(), filter = audio.createBiquadFilter()
    source.buffer = buffer
    filter.type = 'bandpass'
    filter.frequency.value = frequency
    filter.Q.value = q
    shaped(source, seconds, volume, filter)
  }
  return {
    unlock: ready,
    buzz() { if (foley('phone-table')) return; for (const wait of [0, 330]) setTimeout(() => { tone(142, 138, .24, .12, 'sawtooth'); noise(420, .24, .1, 3) }, wait) },
    heart() { tone(62, 38, .16, .4); setTimeout(() => tone(54, 34, .18, .28), 170) },
    tap() { noise(2600, .035, .06, 2) },
    step() { noise(300, .09, .07, .8) },
    scrape(seconds = .85) { noise(520, seconds, .24, 2.5); tone(88, 67, seconds, .05, 'sawtooth') },
    chair() { if (!foley('chair')) noise(520, .9, .16, 2.5) },
    glass() { foley('glass-down') },
    smash() { foley('smash'); noise(4200, .6, .2, .6); noise(900, .25, .2, .7); for (let i = 0; i < 7; i++) setTimeout(() => tone(2400 + Math.random() * 2600, 1800, .18, .05, 'triangle'), 40 + i * 55) },
    close() { audio?.close().catch(() => {}) },
  }
}
