import style from './ira-meet.css?inline'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { exchangesFor, promptFor, repeatFor } from './npc-lines.js'
import { foley } from './foley.js'
import { cueForCaption, playVoice, stopVoice } from './dialogue.js'

// Reuse the styling of the story conversations, including its narrow and short layouts.
export function mountTalk(scene) {
  const dialog = document.createElement('dialog')
  dialog.id = 'life-talk'
  const sheet = document.createElement('style')
  sheet.textContent = style.replaceAll('#ira-meet', '#life-talk')
  document.head.append(sheet)
  dialog.setAttribute('aria-label', 'Conversation')
  dialog.innerHTML = '<section><div aria-live="polite" aria-atomic="true"><b></b><p></p></div><nav><button type="button" autofocus></button></nav></section><button type="button" class="leave-date">Leave</button>'
  document.body.append(dialog)
  const [next, leave] = dialog.querySelectorAll('button')
  const name = dialog.querySelector('b'), text = dialog.querySelector('p')
  let lines, index, done, cancel, voice
  function draw() {
    const [speaker, words, originalSpeaker = speaker] = lines[index]
    name.textContent = speaker
    text.textContent = words
    voice = playVoice(cueForCaption(`${originalSpeaker} · ${words}`))
    next.textContent = index === lines.length - 1 ? 'Done' : 'Next'
  }
  next.onclick = () => {
    foley('click')
    if (++index < lines.length) return draw()
    const finish = done
    dialog.close()
    finish?.()
  }
  leave.onclick = () => dialog.close()
  dialog.addEventListener('close', () => {
    if (voice) stopVoice(voice)
    cancel?.()
    cancel = null
  })
  dialog.onkeydown = event => {
    event.stopPropagation()
    if (event.code !== 'KeyE' || event.ctrlKey || event.altKey || event.metaKey) return
    event.preventDefault()
    if (!event.repeat) next.click()
  }
  scene.onDisposeObservable.addOnce(() => {
    if (voice) stopVoice(voice)
    dialog.remove()
    sheet.remove()
  })
  return {
    get open() { return dialog.open },
    start(words, onDone, onClose) {
      if (document.querySelector('dialog[open]')) return
      lines = words
      index = 0
      done = onDone
      cancel = onClose
      dialog.showModal()
      draw()
      return true
    },
  }
}

/** Gives one background person their prompt and their exchanges. Someone the script has nothing for stays silent. */
export function addCastTalk(interactions, person, { id, part }, { camera, talk, life, stage, available = () => true }) {
  return interactions.add({
    label: promptFor(id),
    available: () => available() && exchangesFor(id, stage()).length > 0,
    reach: part.person === 'shopkeeper' ? 2.6 : 1.9,
    point: () => {
      const { x, y, z } = person.root.position
      return [x, y + 1.5 * person.root.scaling.y, z]
    },
    run() {
      const memory = life.talk[id], now = Date.now(), when = stage()
      const recent = Number.isFinite(memory?.at) && now - memory.at >= 0 && now - memory.at < 60000
      const count = recent && Number.isInteger(memory?.count) ? Math.min(10, memory.count + 1) : 1
      const talks = exchangesFor(id, when)
      const last = memory?.stage === when && Number.isInteger(memory?.talk) ? memory.talk : -1
      const again = count >= 3 && repeatFor(id), next = again ? last : (last + 1) % talks.length
      life.talk[id] = { at: now, count, stage: when, talk: next }
      life.save()
      const eye = camera.position
      person.engage(new Vector3(eye.x, eye.y - .12, eye.z))
      if (!talk.start(again || talks[next], null, () => person.engage(null))) person.engage(null)
    },
  })
}
