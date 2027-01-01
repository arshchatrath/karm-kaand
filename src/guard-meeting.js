// Shamsher offers the job in the junkyard and trades the office plan for the bag.
import './guard-meeting.css'
import { cueForCaption, playVoice, stopVoice } from './dialogue.js'

export const guardAt = [1, -5]

const price = [
  ['Shamsher', 'Naksha chahiye? Site pe Bajrangi ka bag pada hai.'],
  ['Kabir', 'Bag mein kya hai?'],
  ['Shamsher', 'Imandari. Kilo ke hisaab se deta hoon.'],
  ['Kabir', 'Chashma raat ko bhi?'],
  ['Shamsher', 'Customer ko nazar aayi toh rate pe baat karega.'],
  ['Kabir', 'Customer idhar hai, sir.']
]

const plan = [
  ['Shamsher', 'Kuch dekha?'],
  ['Kabir', 'Nahi.'],
  ['Shamsher', 'Yeh lo naksha.', true]
]

export const guardTalk = missionDone => missionDone('site')
  ? { offer: 'Guard ko bag do', lines: plan }
  : { offer: 'Guard se baat karo', lines: price }

/** Offers the talk at the junkyard and returns whether it is open, like mountStory. It never opens by itself or travels. */
export function mountGuardMeeting({ name, missionDone, onFinish, inReach = () => true }) {
  if (name !== 'junkyard') return () => false

  const offer = document.createElement('button')
  offer.id = 'guard-offer'
  offer.type = 'button'
  offer.setAttribute('aria-keyshortcuts', 'F')
  offer.innerHTML = '<kbd>F</kbd><span></span>'
  offer.querySelector('span').textContent = guardTalk(missionDone).offer

  const dialog = document.createElement('dialog')
  dialog.id = 'guard-meeting'
  dialog.setAttribute('aria-label', 'Guard se mulaqat')
  dialog.setAttribute('aria-describedby', 'guard-line')
  dialog.innerHTML = `
    <aside id="guard-plan" aria-labelledby="guard-plan-title" hidden>
      <h2 id="guard-plan-title">Office ka naksha</h2>
      <dl>
        <div><dt>Controller ka cabin</dt><dd>Paper</dd></div>
        <div><dt>Records room</dt><dd>Photocopier</dd></div>
      </dl>
    </aside>
    <section>
      <div id="guard-line" aria-live="polite" aria-atomic="true"><b></b><p></p></div>
      <nav aria-label="Baatcheet"><button id="guard-back" type="button">Back</button><button id="guard-next" type="button" autofocus>Next</button></nav>
    </section>
    <button id="guard-leave" type="button">Leave</button>`
  document.body.append(offer, dialog)

  const $ = selector => dialog.querySelector(selector)
  const back = $('#guard-back'), next = $('#guard-next')
  let lines, i, voice

  const draw = () => {
    const [who, words, showPlan = false] = lines[i]
    $('b').textContent = who
    $('p').textContent = words
    voice = playVoice(cueForCaption(`${who} · ${words}`))
    $('#guard-plan').hidden = !showPlan
    if (!i) next.focus() // a disabled Back button would drop the focus
    back.disabled = !i
    next.textContent = i < lines.length - 1 ? 'Next' : 'Baat khatam'
  }
  const open = () => {
    if (!inReach() || document.querySelector('dialog[open]')) return
    lines = guardTalk(missionDone).lines
    i = 0
    dialog.showModal()
    draw()
  }

  offer.onclick = open
  back.onclick = () => { if (i) { i--; draw() } }
  next.onclick = () => {
    if (i < lines.length - 1) { i++; draw(); return }
    dialog.close()
    onFinish?.()
  }
  $('#guard-leave').onclick = () => dialog.close()
  dialog.onclose = () => { if (voice) stopVoice(voice) }
  dialog.onkeydown = e => {
    if (e.code === 'Escape' || e.code === 'Tab') return
    e.stopPropagation() // walking, the phone and the doors wait until the talk is over
    if (!['KeyE', 'ArrowRight', 'ArrowLeft'].includes(e.code) || e.ctrlKey || e.altKey || e.metaKey) return
    e.preventDefault()
    if (!e.repeat) (e.code === 'ArrowLeft' ? back : next).click()
  }
  addEventListener('keydown', e => {
    if (e.code !== 'KeyF' || e.repeat || e.ctrlKey || e.altKey || e.metaKey) return
    e.preventDefault()
    open()
  })

  return () => dialog.open
}
