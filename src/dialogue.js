import captions from './voiced-lines.json' with { type: 'json' }

let audio
let enabled = true

export const line = id => captions[id]

export function stopVoice() {
  audio?.pause()
  audio = null
}

export function setVoiceEnabled(on) {
  enabled = Boolean(on)
  if (!enabled) stopVoice()
}

export function playVoice(id) {
  stopVoice()
  if (!enabled || !captions[id] || typeof Audio === 'undefined') return
  const clip = new Audio((import.meta.env?.BASE_URL ?? './') + 'dialogue/' + id + '.ogg')
  audio = clip
  clip.play().catch(() => {
    if (audio === clip) audio = null
  })
  return clip
}
