import { atlasMarkers, canTravel } from './city-atlas.js'
import { mapPosition } from './map-position.js'
import './city-guide.css'
import { CHAPTERS, chapterTitle } from './chapters.js'

export function mountCityGuide({ name, getRoute, go, busy, getLocation = () => name, getPosition = () => null, readOnly = () => false }) {
  document.body.insertAdjacentHTML('beforeend', `
    <button type="button" id="city-guide-trigger" aria-haspopup="dialog"
      aria-controls="city-guide" aria-keyshortcuts="M"><kbd aria-hidden="true">M</kbd> City guide</button>
    <dialog id="city-guide" aria-labelledby="city-guide-title">
      <header class="guide-cover">
        <div>
          <p class="guide-label">Karm Kaand / Case file</p>
          <h2 id="city-guide-title">City Guide</h2>
        </div>
        <ol class="guide-chapters" aria-label="Chapter progress"></ol>
        <button type="button" class="guide-close" autofocus>Close <kbd aria-hidden="true">Esc</kbd></button>
      </header>
      <div class="guide-atlas">
        <figure class="guide-map">
          <img src="./guide/city-map.webp" width="1536" height="1024"
            alt="Illustrated north-up map of Vijay Nagar">
          <p class="guide-plate" aria-hidden="true"><strong>Karm Kaand</strong><span>Vijay Nagar</span></p>
          <p class="guide-key" aria-hidden="true"><span class="key-here">You</span><span class="key-next">Next</span><span class="key-locked">Locked</span></p>
          <div class="guide-markers" role="group" aria-label="Places on the map"></div>
          <i class="guide-you" aria-hidden="true" hidden></i>
        </figure>
      <div class="guide-side">
      <section class="guide-route" aria-labelledby="city-guide-route">
        <div>
          <h3 id="city-guide-route" class="guide-label">Current objective</h3>
          <p class="guide-objective"></p>
        </div>
        <button type="button" class="guide-continue"></button>
      </section>
      <p class="guide-info" aria-live="polite"></p>
      </div>
      </div>
      <section class="guide-index" aria-labelledby="city-guide-index">
        <h3 id="city-guide-index" class="guide-label">Destinations</h3>
        <ul class="guide-destinations" role="list"></ul>
      </section>
    </dialog>`)
  const trigger = document.querySelector('#city-guide-trigger')
  const dialog = document.querySelector('#city-guide')
  const objective = dialog.querySelector('.guide-objective')
  const chapters = dialog.querySelector('.guide-chapters')
  const progress = dialog.querySelector('#city-guide-route')
  const primary = dialog.querySelector('.guide-continue')
  const list = dialog.querySelector('.guide-destinations')
  const markers = dialog.querySelector('.guide-markers')
  const info = dialog.querySelector('.guide-info')
  const you = dialog.querySelector('.guide-you')
  // The arrow is the player's spot and heading; only the connected city has one.
  const place = () => {
    const spot = getPosition()
    you.hidden = !spot
    if (!spot) return
    const { x, y } = mapPosition(spot.x, spot.z)
    Object.assign(you.style, { left: x + '%', top: y + '%', rotate: spot.yaw + 'rad' })
  }
  const hint = 'Point at or tab to a marker to read about it.'
  // The map stays up if the picture fails; markers and the list below still work.
  const here = () => getLocation() || name
  const unavailable = () => document.body.classList.contains('on-date') ||
    Boolean(document.querySelector('dialog[open]:not(#city-guide)')) || busy()

  // Locks, place and mission state can all change while the map is open, so ask again here.
  function travel(id) {
    if (!dialog.open || unavailable() || readOnly()) return
    if (id !== 'continue' && !canTravel(getRoute(), id, here())) return render()
    dialog.close()
    go(id)
  }

  function marker({ key, id, x, y, tag, label, reason, current, locked, next, mark, travel: open }) {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'guide-marker'
    button.dataset.spot = key
    button.dataset.place = id
    button.style.left = x + '%'
    button.style.top = y + '%'
    button.classList.toggle('is-locked', locked)
    button.classList.toggle('is-next', next)
    if (current) button.setAttribute('aria-current', 'location')
    // aria-disabled, not disabled: a locked place must stay focusable so its reason can be read.
    if (!open) button.setAttribute('aria-disabled', 'true')
    const text = label + '. ' + reason
    button.setAttribute('aria-label', text)
    button.title = text
    const flag = [current && 'You are here', next && (readOnly() ? 'Objective' : 'Next'), mark].filter(Boolean).join(' · ') || tag
    if (flag) button.append(Object.assign(document.createElement('span'), { textContent: flag }))
    const show = () => { info.textContent = text }
    button.addEventListener('pointerenter', show)
    button.addEventListener('focus', show)
    button.addEventListener('click', () => { show(); if (open) travel(id) })
    return button
  }

  function destinationCard({ id, label, note, locked, mark }, next, location, viewOnly) {
    const current = id === location
    const item = document.createElement('li')
    item.innerHTML = `
      <button type="button" class="guide-card">
        <span class="guide-photo"><img alt=""><span class="guide-stamp"></span></span>
        <span class="guide-details"><strong></strong><span></span></span>
      </button>`
    const button = item.firstElementChild
    const image = item.querySelector('img')
    const stamp = item.querySelector('.guide-stamp')
    const title = item.querySelector('strong')
    const detail = title.nextElementSibling
    image.addEventListener('error', () => image.remove(), { once: true })
    image.src = `./guide/${encodeURIComponent(id)}.webp`
    title.textContent = label
    detail.textContent = note
    detail.hidden = !note
    button.disabled = current || locked || viewOnly
    if (current) button.setAttribute('aria-current', 'location')
    item.classList.toggle('guide-next', id === next)
    const status = []
    if (current) status.push('You are here')
    if (id === next) status.push('Next stop')
    if (locked && !current) status.push('Locked')
    if (mark) status.push(mark)
    stamp.textContent = status.join(' · ')
    stamp.hidden = !status.length
    button.addEventListener('click', () => travel(id))
    return item
  }

  function open() {
    if (unavailable()) return
    render()
    place()
    dialog.showModal()
    dialog.scrollTop = 0
  }

  function render() {
    const route = getRoute()
    const { objective: summary, action, next, destinations, chapter, part, chapterCount = CHAPTERS.length } = route
    const location = here()
    const viewOnly = Boolean(readOnly())
    const finished = !next && chapter === chapterCount
    progress.textContent = finished ? 'All chapters cleared' : 'Chapter 0' + chapter + ' · ' + chapterTitle(chapter) + (part ? ' · ' + part : '') + ' / Current objective'
    chapters.replaceChildren(...Array.from({length:chapterCount}, (_, index) => {
      const row = document.createElement('li')
      const number = index + 1
      const cleared = finished || number < chapter
      const current = !finished && number === chapter
      row.textContent = cleared ? '✓' : current ? String(number) : '🔒'
      if (current) row.setAttribute('aria-current', 'step')
      row.classList.toggle('cleared', cleared)
      const label = 'Chapter ' + number + ', ' + chapterTitle(number) + (cleared ? ' cleared' : current ? ' in progress' : ' locked')
      row.setAttribute('aria-label', label)
      row.title = label
      return row
    }))
    objective.textContent = summary
    primary.textContent = action
    primary.hidden = !action || viewOnly
    info.textContent = viewOnly ? 'Mission in progress: the map is for looking only.' : hint
    markers.replaceChildren(...atlasMarkers(route, location, viewOnly).map(marker))
    list.replaceChildren(...destinations.map(place => destinationCard(place, next, location, viewOnly)))
  }

  dialog.querySelector('.guide-close').addEventListener('click', () => dialog.close())
  primary.addEventListener('click', () => travel('continue'))
  trigger.addEventListener('click', open)

  addEventListener('keydown', event => {
    const shortcut = event.code === 'KeyM' && !event.altKey && !event.ctrlKey &&
      !event.metaKey && !event.isComposing
    if (dialog.open) {
      // Keep game handlers out while retaining the browser's dialog and button defaults.
      event.stopImmediatePropagation()
      if (shortcut) {
        event.preventDefault()
        if (!event.repeat) dialog.close()
      } else if (event.code === 'KeyP' || event.code === 'KeyE') {
        event.preventDefault()
      }
      return
    }
    if (!shortcut || event.repeat || unavailable()) return
    if (event.target.closest?.('input, textarea, select, [contenteditable]')) return
    event.preventDefault()
    event.stopImmediatePropagation()
    open()
  }, true)
  addEventListener('keyup', event => {
    if (dialog.open && (event.code === 'KeyP' || event.code === 'KeyE')) {
      event.stopImmediatePropagation()
    }
  }, true)

  // Mission proximity can change with no DOM event. Modal and date visibility are immediate in CSS.
  const syncBusy = () => { trigger.hidden = Boolean(busy()) }
  syncBusy()
  setInterval(() => {
    if (document.hidden) return
    syncBusy()
    if (dialog.open) place()
  }, 250)

  return { isOpen: () => dialog.open }
}
