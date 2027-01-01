import { isOpen, leadsTo, missionDone, places, ridesFrom } from './place.js'

const nearby = [
  { to: 'classroom', label: 'Classroom', note: 'Inside the coaching centre' },
  { to: 'rooftop', label: 'Rooftop', note: 'Above the coaching centre' },
  { to: 'basti', label: 'The Journey', note: 'Past the main road' }
]

/** Street autos also serve places reachable on foot from the street. */
export function rideDestinations(allowed = null, registry = places, done = missionDone, morning = false) {
  const destinations = ridesFrom(allowed, registry, done)
  for (const { to, label, note } of nearby) {
    const exit = registry.street?.exits?.find(exit => exit.to === to)
    if (!exit || !isOpen(registry[to], done)) continue
    const destination = leadsTo(exit, done, registry, morning)
    if (allowed && !allowed.includes(destination)) continue
    if (destinations.some(ride => ride.to === destination)) continue
    destinations.push({ to: destination, label, note })
  }
  return destinations
}

let allowed = null

/** A mission may limit where the auto goes: limitRides(['office']). null opens every place again. */
export const limitRides = names => { allowed = names }
export const rides = (morning, returnToStreet = false) => {
  const options = rideDestinations(allowed, places, missionDone, morning)
  if (returnToStreet && (!allowed || allowed.includes('street'))) {
    options.push({ to:'street', label:'Coaching Street', note:'By the coaching centre' })
  }
  return options
}

/** The auto's list of places, in the style of the pause menu. Returns { open, isOpen }. */
export function mountRides(go, available = rides) {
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
      const nextPlace = document.body.dataset.nextPlace
      list.replaceChildren(...available().map(({ to, label, note }) => {
        const button = document.createElement('button')
        button.type = 'button'
        button.dataset.to = to
        const name = document.createElement('span'), small = document.createElement('small')
        name.textContent = label
        small.textContent = note
        name.append(small)
        button.append(name)
        if (to === nextPlace) {
          const story = document.createElement('em')
          story.className = 'ride-story'
          story.textContent = 'Story'
          button.append(story)
        }
        return button
      }))
      menu.showModal()
      menu.querySelector('button').focus()
    },
    isOpen: () => menu.open
  }
}
