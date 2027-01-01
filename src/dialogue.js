import captions from './voiced-lines.json' with { type: 'json' }

let audio
const ready = new Map()
const spoken = new Map(Object.entries(captions).map(([cue, { speaker, text }]) => [`${speaker} · ${text}`, cue]))
let enabled = true

export const line = id => captions[id]
export const cueForCaption = caption => spoken.get(caption)
export const secondsForCaption = caption => captions[cueForCaption(caption)]?.seconds

export function stopVoice(clip = audio) {
  if (clip !== audio) return
  audio?.pause()
  audio = null
}

export function setVoiceEnabled(on) {
  enabled = Boolean(on)
  if (!enabled) stopVoice()
}

const load = id => {
  const clip = new Audio((import.meta.env?.BASE_URL ?? './') + 'dialogue/' + id + '.ogg')
  clip.preload = 'auto'
  return clip
}

/** Fetches a scene's lines ahead, so a slow connection does not leave the captions talking alone. */
export function loadVoices(ids) {
  if (typeof Audio === 'undefined') return
  for (const id of ids) if (captions[id] && !ready.has(id)) ready.set(id, load(id))
}

export function playVoice(id) {
  stopVoice()
  if (!enabled || !captions[id] || typeof Audio === 'undefined') return
  const clip = ready.get(id) ?? load(id)
  if (clip.currentTime) clip.currentTime = 0
  audio = clip
  clip.play().catch(() => {
    if (audio === clip) audio = null
  })
  return clip
}
