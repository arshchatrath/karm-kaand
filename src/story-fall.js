import { offerChoices } from './choices.js'
import { cueForCaption, line, playVoice, stopVoice } from './dialogue.js'
import './story-fall.css'
import { chapterTitle } from './chapters.js'

const shots = [
  [6, 'basti-night', 'Tuesday · Before dawn', 'The copy lands under Kabir’s desk lamp. A crossed-out answer stays beside it as the window turns blue.'],
  [4, 'hall', 'Tuesday · Exam morning', 'The question on the exam booklet is the one Kabir studied. His pen moves before he finishes reading.'],
  [4, 'street', 'Wednesday · Results', 'AIR 1'],
  [6, 'studio', 'SANJEEVANI PAPER LEAK', 'END005'],
  [5, 'house', 'At Ira’s door', 'The mic and repaired mock are taped beside the door. In red pen, “Tumhe aata tha.”'],
  [3, null, 'Incoming call · Ghar', 'END010'],
  [2, null, 'On speaker', 'END020'],
]

/** filmed: story-film.js has already shown everything up to his reply, so only the title and the last message are left. */
export function playFall(zip, finish, filmed = false) {
  if (document.querySelector('dialog[open]')) return false
  const dialog = document.createElement('dialog')
  dialog.id = 'story-fall'
  dialog.setAttribute('aria-label', chapterTitle(5))
  dialog.innerHTML = '<img alt=""><section><small></small><p aria-live="polite"></p><nav></nav></section>'
  const image = dialog.querySelector('img'), when = dialog.querySelector('small')
  const caption = dialog.querySelector('p'), actions = dialog.querySelector('nav')
  let index = 0, timer, completed = false
  const button = (label, click) => {
    const element = document.createElement('button')
    element.textContent = label
    element.onclick = click
    return element
  }
  const postCredits = () => {
    when.textContent = zip === 'open' ? 'Nakul · New message' : 'Shamsher · New message'
    caption.textContent = zip === 'open'
      ? 'Zip khuli chhodi thi tune. Isliye pehle tujhe bata raha hoon. Main bahar hoon.'
      : 'Bag khaali hai. Woh bhaag gaya. Aur usne tera chehra dekha hai.'
    actions.replaceChildren(button('Continue', () => { completed = true; dialog.close() }))
    actions.firstElementChild.focus()
  }
  const endTitle = () => {
    stopVoice()
    when.textContent = ''
    caption.textContent = ''
    actions.className = ''
    actions.replaceChildren()
    timer = setTimeout(() => {
      caption.textContent = 'TO BE CONTINUED'
      actions.append(button('After the credits', postCredits))
      actions.firstElementChild.focus()
    }, 1800)
  }
  const draw = () => {
    if (index === shots.length) {
      caption.textContent = 'Kabir takes a breath.'
      actions.className = 'lettered'
      actions.append(...['Papa, maine…', 'Papa, yeh jhooth bol rahi hai.'].map(words => {
        const reply = button(words, () => {
          actions.replaceChildren()
          caption.textContent = words
          const clip = playVoice(cueForCaption(`Kabir · ${words}`))
          if (!clip) return endTitle()
          const finish = () => {
            clip.removeEventListener('ended', finish)
            clip.removeEventListener('error', finish)
            clearTimeout(timer)
            if (dialog.open) endTitle()
          }
          clip.addEventListener('ended', finish, { once: true })
          clip.addEventListener('error', finish, { once: true })
          timer = setTimeout(finish, 4000)
        })
        reply.dataset.letter = ''
        return reply
      }))
      offerChoices(actions)
      return
    }
    const [seconds, place, heading, words] = shots[index++]
    image.hidden = !place
    if (place) image.src = import.meta.env.BASE_URL + 'guide/' + place + '.webp'
    when.textContent = heading
    caption.textContent = line(words)?.text ?? words
    playVoice(words)
    timer = setTimeout(draw, seconds * 1000)
  }
  dialog.oncancel = event => event.preventDefault()
  dialog.onclose = () => {
    clearTimeout(timer)
    stopVoice()
    dialog.remove()
    if (completed) finish()
  }
  document.body.append(dialog)
  dialog.showModal()
  if (filmed) { image.hidden = true; endTitle() } else draw()
  return true
}
