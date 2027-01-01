// Chapter 07 in the player's own time: a card in the corner that never takes the keyboard, the camera or the doors.
// It is not a dialog, so main.js must not count it as modal.
import './exam-morning.css'
import { epilogue } from './epilogue.js'
import { cueForCaption, playVoice, stopVoice } from './dialogue.js'

export const STORAGE_KEY = 'karm-kaand:exam-morning'
const VERSION = 1

// Each line: when, who, words, action, and optional position in the scene.
// Hall times stop at the bell because the clock on its wall stands at 8:56.
export const scripts = {
  'basti-night': {
    title: 'Exam 9 baje',
    lines: [
      ['2:04 AM', 'Kabir', 'Poora exam paper. Mere room mein. Haath ab tak thande hain.', 'Darwaaze pe kaun hai?'],
      ['2:06 AM', 'Manu, darwaaze ke bahar', 'Kabir? Light on hai teri. Khol na yaar, neend nahi aa rahi.', 'Copy gadde ke neeche daalo'],
      ['2:07 AM', 'Manu', 'Itni der? Aur tu haanf kyun raha hai, bhai?', 'Baat taalo'],
      ['2:07 AM', 'Kabir', 'Kuch nahi yaar. Rotation revise kar raha tha. Saans phool jaati hai.', 'Darwaaza aadha hi kholo'],
      ['2:08 AM', 'Manu', 'Koi important question mile toh mujhe bhi bata dena. Dono saath clear karenge, yaad hai na?', 'Nazar churao'],
      ['2:08 AM', 'Kabir', 'Haan. Pakka. Ab so ja, Manu.', 'Phone dekho'],
      ['2:15 AM', 'Ira, message', 'Kal koi mistake ho jaaye toh tension mat lena. Baad mein saath baith ke dekhenge.', 'Phone ulta rakh do'],
      ['2:16 AM', 'Kabir', 'Kal galti nahi hogi, Ira. Wahi toh dikkat hai.', 'Padhna shuru karo'],
      ['3:20 AM', 'Kabir', 'Answers yaad ho rahe hain. Samajh kuch nahi aa raha.', 'Agla panna'],
      ['4:05 AM', 'Kabir', 'Friction wala question. Yeh toh mujhe aata tha. Bina paper ke bhi.', 'Aakhri panna'],
      ['4:30 AM', 'Kabir', 'Timetable mein likha hai, “4:30 uthna, pakka”. Aaj pehli baar time pe jaga hoon. Soya hi nahi.', 'Copy wapas chhupao']
    ]
  },
  hall: {
    title: 'Exam morning',
    lines: [
      ['8:56 AM', 'Manu', 'Manu sees Kabir and gives him a thumbs up.', 'Andar chalo'],
      ['8:56 AM', 'Invigilator', 'Bag aur phone bahar. Admit card desk par.', 'Seat 15 dhoondho'],
      ['8:58 AM', 'Ira', 'Ira reads the question twice, then stops to think.', 'Paper seedha rakho'],
      ['8:59 AM', 'Invigilator', 'Bell bajne tak paper band rakhiye.', 'Ghanti ka intezaar karo'],
      ['Ghanti', 'Kabir', 'Pehla wahi. Doosra bhi. Comma tak.', ['Sir khujao', 'Pankhe ko dekho', 'Thoda ruko']],
      ['Ghanti ke baad', 'Invigilator', 'Seat pandrah. Question padh bhi rahe ho?', 'Nazar jhukao'],
      ['Ghanti ke baad', 'Kabir', 'Ji, punctuation tak.', 'Jawaab likho'],
      ['Bell', 'Invigilator', 'Pens down.', 'Paper jama karo']
    ]
  }
}

function readSteps(storage) {
  try {
    const saved = JSON.parse(storage.getItem(STORAGE_KEY))
    return saved?.v === VERSION && saved.steps ? saved.steps : {}
  } catch { return {} } // Blocked or broken storage: the scene starts from its first line.
}

/** How many lines of a place's scene the player has finished. */
export function loadStep(storage, name) {
  const step = readSteps(storage)[name]
  const scene = scripts[name] ?? epilogue[name]
  return Number.isInteger(step) && step >= 0 && step <= scene?.lines?.length ? step : 0
}

export function epilogueBeat(storage) {
  return Object.keys(epilogue).find(name => loadStep(storage, name) < epilogue[name].lines.length) ?? 'complete'
}

export function saveStep(storage, name, step) {
  try {
    storage.setItem(STORAGE_KEY, JSON.stringify({ v: VERSION, steps: { ...readSteps(storage), [name]: step } }))
    return true
  } catch { return false } // The scene still plays, it only forgets.
}

/** Shows this place's scene. Returns the card, or null when there is nothing left to show here. */
export function mountExamMorning({ name, missionDone, storage, inReach = () => true, onAdvance, onFinish }) {
  if ((!Object.hasOwn(scripts, name) && !Object.hasOwn(epilogue, name)) || !missionDone('office')) return null
  try { if (storage === undefined) storage = window.localStorage } catch { storage = null }
  const { title, lines } = scripts[name] ?? epilogue[name]
  if (Object.hasOwn(epilogue, name) &&
      (loadStep(storage, 'hall') !== scripts.hall.lines.length || epilogueBeat(storage) !== name)) return null
  let step = loadStep(storage, name)
  if (step === lines.length) return null

  const card = document.createElement('details')
  card.id = 'exam-morning'
  card.open = true
  card.innerHTML = `<summary></summary>
    <div aria-live="polite" aria-atomic="true"><small></small><b></b><p lang="hi-Latn"></p></div>
    <button type="button" aria-keyshortcuts="N" data-letter><kbd aria-hidden="true">N</kbd><span lang="hi-Latn"></span></button>
    <button type="button" class="scene-alternate" data-letter hidden></button>
    <button type="button" class="scene-third" data-letter hidden></button>`
  const $ = selector => card.querySelector(selector)
  const alternate = $('.scene-alternate')
  const third = $('.scene-third')
  $('summary').textContent = title
  let voice
  const speak = () => {
    const [, who, words] = lines[step]
    const cue = cueForCaption(`${who.replace(', darwaaze ke bahar', '')} · ${words}`)
    if (voice) stopVoice(voice)
    if (cue && card.open && !document.querySelector('dialog[open]')) voice = playVoice(cue)
  }
  const draw = () => {
    const [when, who, words, action] = lines[step]
    $('small').textContent = when
    $('b').textContent = who
    $('p').textContent = words
    const choosing = Array.isArray(action)
    $('span').textContent = choosing ? action[0] : action
    // Several ways to answer are lettered; the single "next" button keeps its N key.
    card.className = choosing ? 'lettered' : ''
    $('kbd').hidden = choosing
    for (const [i, button] of [alternate, third].entries()) {
      const label = Array.isArray(action) ? action[i + 1] : undefined
      button.hidden = !label
      button.textContent = label ?? ''
    }
    if (card.isConnected) speak()
  }
  const next = answer => {
    if (!inReach()) return
    const action = lines[step][3]
    saveStep(storage, name, ++step)
    onAdvance?.(step)
    if (step < lines.length) return draw()
    if (voice) stopVoice(voice)
    card.ontoggle = null
    removeEventListener('keydown', onKey)
    const focused = card.contains(document.activeElement)
    card.remove()
    onFinish?.()
    const cue = Array.isArray(action) && cueForCaption(`Kabir · ${answer ?? action[0]}`)
    if (cue) playVoice(cue)
    if (focused) document.querySelector('#room')?.focus()
  }
  const onKey = e => {
    if (e.code !== 'KeyN' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return
    if (!inReach() || !document.body.dataset.ready || document.querySelector('dialog[open]')) return
    if (card.open) next()
    else card.open = true // folded away: show the line before moving past it
  }
  $('button').addEventListener('click', () => next())
  alternate.addEventListener('click', () => next(alternate.textContent))
  third.addEventListener('click', () => next(third.textContent))
  $('button').addEventListener('keydown', e => { if (e.repeat && e.key === 'Enter') e.preventDefault() }) // a held Enter would race through
  addEventListener('keydown', onKey)
  card.ontoggle = speak
  draw()
  document.body.append(card)
  return card
}
