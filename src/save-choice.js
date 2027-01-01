// Asked when a sign-in finds more than one game: which one goes on.
import './save-choice.css'

const names = { account: 'Saved in your account', device: 'Saved in this browser', here: 'What you are playing now' }
const when = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

export function chooseSave(options) {
  return new Promise(resolve => {
    const dialog = document.createElement('dialog')
    dialog.id = 'save-choice'
    dialog.setAttribute('aria-labelledby', 'save-choice-title')
    dialog.innerHTML = `<h2 id="save-choice-title">Which game do you want to keep?</h2>
      <p>The others stay in this browser, under Menu → Checkpoints.</p>
      <nav class="lettered"></nav>
      <button type="button" class="save-later">Decide later</button>`
    let picked = null
    for (const option of options) {
      const button = document.createElement('button')
      button.type = 'button'
      button.dataset.letter = ''
      const text = document.createElement('span')
      const label = document.createElement('strong')
      label.textContent = option.entry.label
      const detail = document.createElement('small')
      detail.textContent = names[option.from] + ' · ' + when.format(new Date(option.entry.at))
      text.append(label, detail)
      button.append(text)
      button.addEventListener('click', () => { picked = option; dialog.close() })
      dialog.querySelector('nav').append(button)
    }
    // Keys pressed here must not walk the player around behind the question.
    for (const type of ['keydown', 'keyup']) dialog.addEventListener(type, event => event.stopPropagation())
    dialog.querySelector('.save-later').addEventListener('click', () => dialog.close())
    dialog.addEventListener('close', () => { dialog.remove(); resolve(picked) })
    document.body.append(dialog)
    dialog.showModal()
  })
}
