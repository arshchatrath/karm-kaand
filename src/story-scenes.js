import { offerChoices } from './choices.js'
import { line, playVoice, stopVoice } from './dialogue.js'

export const dream = ['D010', 'D020', 'D030', 'D040', 'D050', 'D060', 'D070', 'D080']
export const houseVisit = ['IH010', 'IH020', 'IH030', 'IH040', 'IH050', 'IH060', 'IH065', 'IH070']
export const offer = ['JY010', 'JY020', 'JY030', 'JY035', 'JY036', 'JY037', 'JY040', 'JY070', 'JY080', 'JY090', 'JY100', 'JY110', 'JY115']
export const handoff = ['JY210', 'JY220']
export const bagVoice = ['BG010', 'BG020', 'BG030', 'BG040', 'BG050']
export const newDeal = ['JY230', 'JY240', 'JY250', 'JY260', 'JY270', 'JY280', 'JY290', 'JY300']
export const mapTalk = ['MP010', 'MP020', 'MP030', 'MP040', 'MP050', 'MP060', 'MP070', 'MP080']

/** Advance the captions with a button. Back skips to the previous approved take. */
export function playScene({ title, cues, finish, choice, opening, cancel, choiceTimeout }) {
  if (document.querySelector('dialog[open]')) return false
  const dialog = document.createElement('dialog')
  dialog.id = 'guard-meeting'
  dialog.setAttribute('aria-label', title)
  dialog.innerHTML = '<section><div aria-live="polite" aria-atomic="true"><b></b><p></p></div><nav><button type="button">Back</button><button type="button" autofocus>Next</button></nav></section>'
  const [back, next] = dialog.querySelectorAll('button')
  const speaker = dialog.querySelector('b'), caption = dialog.querySelector('p')
  let index = opening ? -1 : 0
  let result, timeout
  const draw = () => {
    const cue = cues[index]
    const row = index < 0 ? opening : typeof cue === 'string' ? line(cue) : cue
    speaker.textContent = row.speaker
    caption.textContent = row.text
    back.disabled = index <= (opening ? -1 : 0)
    next.textContent = index < cues.length - 1 ? 'Next' : choice ? 'Choose' : 'Continue'
    playVoice(typeof cue === 'string' ? cue : undefined)
  }
  const complete = value => {
    result = { value }
    dialog.close()
  }
  back.onclick = () => { --index; draw() }
  next.onclick = () => {
    if (index < cues.length - 1) {
      ++index
      draw()
    } else if (choice) {
      const nav = dialog.querySelector('nav')
      nav.className = 'lettered'
      nav.replaceChildren(...choice.map(([label, value]) => {
        const button = document.createElement('button')
        button.dataset.letter = ''
        button.textContent = label
        button.onclick = () => complete(value)
        return button
      }))
      offerChoices(nav)
      if (choiceTimeout) timeout = setTimeout(() => complete(choiceTimeout.value), choiceTimeout.ms)
    } else complete()
  }
  dialog.onclose = () => {
    clearTimeout(timeout)
    stopVoice()
    dialog.remove()
    if (result) finish?.(result.value)
    else cancel?.()
  }
  dialog.onkeydown = event => {
    if (event.code === 'KeyE' && !next.disabled && next.isConnected) {
      event.preventDefault()
      if (!event.repeat) next.click()
    }
  }
  document.body.append(dialog)
  dialog.showModal()
  draw()
  return true
}
