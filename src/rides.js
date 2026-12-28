import { ridesFrom } from './place'

let allowed = null

/** A mission may limit where the auto goes: limitRides(['office']). null opens every place again. */
export const limitRides = names => { allowed = names }
export const rides = () => ridesFrom(allowed)

/** The auto's list of places, in the style of the pause menu. Returns { open, isOpen }. */
export function mountRides(go) {
  document.body.insertAdjacentHTML('beforeend', `
    <dialog id="ride-menu" aria-labelledby="ride-title">
      <h2 id="ride-title">Auto</h2>
      <p>Meter is broken. Meter is always broken.</p>
      <div></div>
      <button type="button" data-act="stay"><span>Stay here</span><em>Esc</em></button>
    </dialog>`)
  const menu = document.querySelector('#ride-menu')
  const list = menu.querySelector('div')
  menu.addEventListener('click', event => {
    const button = event.target.closest('button')
    if (!button) return
    menu.close()
    if (button.dataset.to) go(button.dataset.to)
  })
  // Up and down move between the places. Tab, Enter and Escape are the browser's own.
  menu.addEventListener('keydown', event => {
    if (event.code === 'KeyP') event.stopPropagation() // the phone stays in the pocket while the auto waits
    const step = { ArrowDown: 1, KeyS: 1, ArrowUp: -1, KeyW: -1 }[event.code]
    if (!step) return
    event.preventDefault()
    const buttons = [...menu.querySelectorAll('button')]
    buttons.at((buttons.indexOf(document.activeElement) + step) % buttons.length).focus()
  })
  return {
    open() {
      if (document.querySelector('dialog[open]')) return
      list.replaceChildren(...rides().map(({ to, label, note }) => {
        const button = document.createElement('button')
        button.type = 'button'
        button.dataset.to = to
        const name = document.createElement('span'), small = document.createElement('small')
        name.textContent = label
        small.textContent = note
        name.append(small)
        button.append(name)
        return button
      }))
      menu.showModal()
      menu.querySelector('button').focus()
    },
    isOpen: () => menu.open
  }
}
