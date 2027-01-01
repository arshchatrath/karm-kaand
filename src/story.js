// Kabir's phone: Manu's mock-score conversation, Ira's match and the guard's call.
import { missionDone } from './place.js'

export const STORAGE_KEY = 'karm-kaand:story'
const VERSION = 1
const IRA_STORAGE_KEY = 'karm-kaand:ira'
const GUARD_CALL_KEY = 'karm-kaand:guard-call'
const IRA_MEET = { scene: 'street', label: 'Ira se chai pe milo' }
const IRA_ROOFTOP = { scene: 'rooftop', label: 'Ira se rooftop pe milo' }
const IRA_HOUSE = { scene: 'house', label: 'Ira ke ghar jao' }

export const CHOICES = {
  truth: {
    label: 'Sach bata de',
    message: 'Yaar, 180 mein se 38. Sabke saath achha hota hai. Mere saath jo hota hai, achhe ke liye hota hai. Yahi bol ke khud ko samjha raha hoon.',
    reply: 'Manu: 38? Bhai, ek mock se kya decide hoga? Shaam ko chai pe paper dekhte hain, ek ek mistake. Akele mat baith.',
    aura: '+50 Aura · Sach bolne ki himmat'
  },
  lie: {
    label: 'Jhooth bol de',
    message: 'Mock mast gaya, bhai. Around 142.',
    reply: 'Manu: Waah, topper! Kal Rotation samjha dena phir. Pakka?',
    aura: '−30 Aura · Ab Rotation bhi padhana padega'
  }
}

export const HINGE = [
  ['Kabir', 'Chai pe chalein? Marks ki baat nahi karenge.'],
  ['Ira', 'Done. Paanch baje, photocopy shop ke paas Chai Point.'],
  ['Kabir', 'Pehchaan logi?'],
  ['Ira', 'Jo sabse zyada nervous dikhega, usse poochh lungi.'],
]
export const QUESTION = 'Oye Kabir, mock ka result aa gaya na? Kitne marks aaye?'
// draft: the dream left "38" typed but unsent, so Manu's message stays unanswered.
const isChoice = c => c === 'draft' || typeof c === 'string' && Object.hasOwn(CHOICES, c)

export function loadChoice(storage) {
  try {
    const saved = JSON.parse(storage.getItem(STORAGE_KEY))
    return saved?.v === VERSION && isChoice(saved.choice) ? saved.choice : null
  } catch {
    return null
  }
}

export function saveChoice(storage, choice) {
  if (choice !== null && !isChoice(choice)) return false
  try {
    storage.setItem(STORAGE_KEY, JSON.stringify({ v: VERSION, choice }))
    return true
  } catch {
    return false // blocked or full storage: the scene still plays, it just is not remembered
  }
}

export function iraDestination(storage) {
  try {
    const saved = JSON.parse(storage.getItem(IRA_STORAGE_KEY))
    if (saved?.v === VERSION) {
      if (saved.stage === 'met') return IRA_ROOFTOP
      if (saved.stage === 'roof') return IRA_HOUSE
    }
  } catch {
    // The first meeting is available when storage is blocked or unreadable.
  }
  return IRA_MEET
}

export function rememberMeeting(storage, scene) {
  if (scene !== 'street' && scene !== 'rooftop') return false
  if (iraDestination(storage) === IRA_HOUSE) return true
  try {
    storage.setItem(IRA_STORAGE_KEY, JSON.stringify({ v: VERSION, stage: scene === 'street' ? 'met' : 'roof' }))
    return true
  } catch { return false }
}

export function canLeaveForIra(url) {
  const scene = url.searchParams.get('scene') ?? 'classroom'
  return scene === 'classroom' || scene === 'street' || scene === 'rooftop'
}

export const guardHandoffAvailable = (done = missionDone) => done('house') && !done('site')

export function loadGuardCall(storage) {
  try { return JSON.parse(storage.getItem(GUARD_CALL_KEY))?.v === VERSION } catch { return false }
}

export function rememberGuardCall(storage) {
  try {
    storage.setItem(GUARD_CALL_KEY, JSON.stringify({ v: VERSION }))
    return true
  } catch { return false }
}

export function guardMeetingUrl(url, done = missionDone) {
  if (url.searchParams.get('scene') !== 'street' || !guardHandoffAvailable(done)) return null
  const destination = new URL(url)
  destination.searchParams.set('scene', 'junkyard')
  destination.searchParams.delete('via')
  destination.searchParams.delete('meet')
  return destination
}

const icon = (d, box = '0 0 24 24') => `<svg viewBox="${box}" aria-hidden="true">${d}</svg>`
const BACK = icon('<path d="M20 12H5m6-7-7 7 7 7"/>')
const CROSS = icon('<path d="m6 6 12 12M18 6 6 18"/>')
const CHAT = icon('<path d="M4 5h16v11H10l-4 4v-4H4z"/><path d="M8 9h8M8 12h5"/>')
const TICKS = icon('<path d="m1 6 3.5 3.5L11 2M7.5 8.5l1 1L15 2"/>', '0 0 16 11')
const STATUS = `<div class="phone-status" aria-hidden="true"><span>9:47</span><i></i><span>
  ${icon('<path d="M0 8h3v4H0zM5 5.5h3V12H5zM10 3h3v9h-3zM15 0h3v12h-3z"/>', '0 0 18 12')}
  ${icon('<path d="M8.5 12 6 9.1a3.8 3.8 0 0 1 5 0zM4.7 7.6 3.3 6a7.8 7.8 0 0 1 10.4 0l-1.4 1.6a5.7 5.7 0 0 0-7.6 0zM2 4.5.6 2.9a12 12 0 0 1 15.8 0L15 4.5a9.9 9.9 0 0 0-13 0z"/>', '0 0 17 12')}
  ${icon('<rect x=".5" y=".5" width="21" height="11" rx="3" fill="none" stroke="currentColor" opacity=".55"/><rect x="2" y="2" width="12" height="8" rx="1.7"/><path d="M23 4v4c1.3-.5 1.3-3.5 0-4z" opacity=".55"/>', '0 0 25 12')}
</span></div>`
const bubble = (attrs, who, text, time, ticks = '') =>
  `<p ${attrs}><span class="phone-sr">${who}: </span><span class="phone-text">${text}</span><small>${time}${ticks}</small></p>`

// objective: only the first chapter's room shows the card for its message. The phone itself opens anywhere with P.
export function mountStory({ objective = true, storage, onDestination } = {}) {
  try { if (storage === undefined) storage = window.localStorage } catch { storage = null }
  let choice = loadChoice(storage)
  let openedHandoff = false
  let guardCalled = loadGuardCall(storage)
  let timer

  const root = document.createElement('div')
  root.innerHTML = `
    <button id="story-prompt" type="button" aria-keyshortcuts="P">
      <kbd>P</kbd>
      <span><small>Objective</small><strong></strong></span>
    </button>
    <dialog id="story-phone" aria-labelledby="story-title" tabindex="-1">
      <div class="phone-screen">
        ${STATUS}
        <section class="phone-view phone-chat" data-view="chat">
          <header>
            <button class="phone-icon" type="button" data-go="home" aria-label="Phone ka home kholo">${BACK}</button>
            <span class="phone-avatar" aria-hidden="true">M</span>
            <div><h2 id="story-title">Manu</h2><p>online</p></div>
            <button id="story-close" class="phone-icon" type="button" aria-label="Phone band karo">${CROSS}</button>
          </header>
          <div class="story-thread" aria-live="polite">
            <p class="phone-date">Aaj</p>
            ${bubble('class="story-in"', 'Manu', QUESTION, '9:45 AM')}
            <p class="story-note">Asli score: <b>38 / 180</b></p>
            ${bubble('class="story-out" hidden', 'Kabir', '', '9:47 AM', TICKS)}
            ${bubble('id="story-reply" class="story-in" hidden', 'Manu', '', '9:47 AM')}
          </div>
          <div class="story-actions lettered">
            <p id="story-ask">Manu ko kya bologe?</p>
            ${Object.entries(CHOICES).map(([id, c]) =>
              `<button type="button" data-choice="${id}" data-letter><b>${c.label}</b><span>${c.message}</span></button>`).join('')}
            <button id="story-ira-match" type="button" data-go="ira" hidden><b>Hinge</b><span>Ira se match hua!</span></button>
            <button id="story-ira-message" type="button" data-go="ira" hidden><b>Ira</b><span></span></button>
            <button id="story-replay" type="button" hidden>Phir se choose karo</button>
          </div>
        </section>
        <section class="phone-view phone-home" data-view="home" aria-label="Phone home" hidden>
          <div class="phone-clock"><strong>9:47</strong><p>Kabir ka phone</p></div>
          <div class="phone-tiles">
            <button class="phone-messages" type="button" data-go="chat">
              <span class="phone-app">${CHAT}<b>Messages</b><em>1 naya</em></span>
              <span class="phone-preview"><span class="phone-avatar" aria-hidden="true">M</span><span><b>Manu</b><span id="phone-last"></span></span></span>
            </button>
            <button type="button" data-go="score"><b>Mock score</b><strong>38<small> / 180</small></strong></button>
            <button type="button" data-go="close">${CROSS}<b>Phone band karo</b></button>
          </div>
        </section>
        <section class="phone-view phone-score" data-view="score" aria-labelledby="phone-score-title" hidden>
          <header>
            <button class="phone-icon" type="button" data-go="home" aria-label="Phone ka home kholo">${BACK}</button>
            <h2 id="phone-score-title">Mock score</h2>
          </header>
          <div class="phone-ring"><p><strong>38</strong><span>180 mein se</span></p></div>
          <dl><div><dt>Mile</dt><dd>38</dd></div><div><dt>Chhoote</dt><dd>142</dd></div></dl>
          <button class="phone-tell" type="button" data-go="chat">Manu ki chat kholo</button>
        </section>
        <section class="phone-view phone-ira" data-view="ira" aria-labelledby="phone-ira-title" hidden>
          <header>
            <button class="phone-icon" type="button" data-go="chat" aria-label="Manu ki chat par wapas jao">${BACK}</button>
            <div><p>Hinge</p><h2 id="phone-ira-title">Ira, 20</h2></div>
            <button class="phone-icon" type="button" data-go="close" aria-label="Phone band karo">${CROSS}</button>
          </header>
          <div class="ira-thread" tabindex="0" role="region" aria-label="Ira ki chat">
            <div class="ira-profile">
              <p>Best way to ask me out</p>
              <p>Chai. Aur first date pe mock ke marks mat poochhna, please.</p>
            </div>
            ${HINGE.map(([who, words]) => `<div class="ira-message${who === 'Kabir' ? ' ira-kabir' : ''}"><b>${who}</b><p>${words}</p></div>`).join('')}
            <div id="story-ira-update" class="ira-message" hidden>
              <b>Ira · Agli subah</b><p>Tumhare paper ka ek kona gayab hai.</p>
              <b>Kabir</b><p>Red pen zyada zor se chalaya hoga.</p>
              <b>Ira</b><p>Triangle bana ke? Paper main rakh rahi hoon.</p>
              <b>Rao · Recording, shaam</b><p>Paper controller ke cabin mein hai. Raat ko Shamsher ki duty.</p>
              <p>Mujhe us par bharosa nahi.</p>
              <b>Kabir</b><p>Mujhe hai.</p>
            </div>
            <div id="story-guard-call" class="ira-call" role="region" tabindex="-1" aria-labelledby="story-guard-title" hidden>
              <h3 id="story-guard-title">Guard se call</h3>
              <div class="ira-message ira-kabir"><b>Kabir</b><p>Hello sir, Kabir bol raha hoon. Aapki help chahiye thi.</p></div>
              <div class="ira-message"><b>Guard</b><p>Kar dunga. Free mein nahi.</p></div>
              <div class="ira-message ira-kabir"><b>Kabir</b><p>Kitne?</p></div>
              <div class="ira-message"><b>Guard</b><p>Junkyard mein mil. Phone pe rate nahi lagata.</p></div>
            </div>
          </div>
          <button id="story-ira-meet" class="ira-action" type="button" hidden></button>
          <button id="story-call-guard" class="ira-action" type="button" hidden>Guard ko call karo</button>
          <button id="story-visit-site" class="ira-action" type="button" hidden>Junkyard jao</button>
          <p id="story-site-note" class="ira-site-note" hidden>Junkyard jaane ke liye street par phone kholo.</p>
        </section>
        <button class="phone-bar" type="button" data-go="home" aria-label="Phone ka home kholo"></button>
      </div>
    </dialog>
    <div id="story-toast" role="status" popover="manual"></div>`
  document.body.append(...root.children)

  const $ = s => document.querySelector(s)
  $('#story-prompt').hidden = !objective
  const phone = $('#story-phone')
  const toast = $('#story-toast')
  const thread = $('.story-thread')
  const iraMeet = $('#story-ira-meet')
  const iraMessage = $('#story-ira-message')
  const iraUpdate = $('#story-ira-update')
  const callGuard = $('#story-call-guard')
  const call = $('#story-guard-call')
  const visitSite = $('#story-visit-site')

  const renderHandoff = () => {
    const available = guardHandoffAvailable()
    const canVisit = available && guardCalled && !!guardMeetingUrl(new URL(window.location.href))
    iraMessage.hidden = !available
    iraMessage.querySelector('span').textContent = guardCalled ? 'Guard se call' : openedHandoff ? 'Guard ka number' : 'Naya message'
    iraUpdate.hidden = !available
    callGuard.hidden = !available || guardCalled
    call.hidden = !available || !guardCalled
    visitSite.hidden = !canVisit
    $('#story-site-note').hidden = !available || !guardCalled || canVisit
    return available
  }

  const render = () => {
    const picked = CHOICES[choice], draft = choice === 'draft'
    $('#story-prompt strong').textContent = draft ? 'Phone kholo' : picked ? 'Manu ka jawab padho' : 'Manu ko mock score batao'
    for (const el of phone.querySelectorAll('[data-choice]')) el.hidden = !!choice
    $('#story-replay').hidden = !picked
    $('#story-ira-match').hidden = !choice
    for (const [el, text] of [[phone.querySelector('.story-out'), picked?.message], [$('#story-reply'), picked?.reply]]) {
      el.hidden = !picked
      el.querySelector('.phone-text').textContent = text?.replace(/^Manu: /, '') ?? ''
    }
    $('#story-ask').hidden = !!choice
    $('.phone-app em').hidden = !!picked
    $('#phone-last').textContent = picked?.reply.replace(/^Manu: /, '') ?? QUESTION
    thread.scrollTop = thread.scrollHeight
  }

  const hideToast = () => {
    clearTimeout(timer)
    if (toast.matches(':popover-open')) toast.hidePopover()
  }

  const show = view => {
    if (view === 'ira' && guardHandoffAvailable()) openedHandoff = true
    const handoff = renderHandoff()
    phone.dataset.view = view
    for (const el of phone.querySelectorAll('.phone-view')) el.hidden = el.dataset.view !== view
    phone.setAttribute('aria-labelledby', view === 'ira' ? 'phone-ira-title' : 'story-title')
    if (view === 'ira') {
      hideToast()
      iraMeet.hidden = handoff || !canLeaveForIra(new URL(window.location.href))
      iraMeet.textContent = iraDestination(storage).label
    }
    $('.phone-bar').setAttribute('aria-label', view === 'home' ? 'Phone band karo' : 'Phone ka home kholo')
    thread.scrollTop = thread.scrollHeight
  }

  const scrollToIraUpdate = () => {
    if (phone.dataset.view === 'ira' && !iraUpdate.hidden) {
      const message = guardCalled ? call : iraUpdate
      message.scrollIntoView({ block: 'start' })
    }
  }

  // The first open with a new message shows Ira. Later opens return to Manu.
  const toggle = view => {
    if (phone.open) return phone.close()
    show(view === 'ira' || (!openedHandoff && guardHandoffAvailable()) ? 'ira' : 'chat')
    phone.showModal()
    phone.focus() // not the back button, so a stray Enter or Space does nothing
    thread.scrollTop = thread.scrollHeight
    scrollToIraUpdate()
  }

  $('#story-prompt').addEventListener('click', toggle)
  $('#story-close').addEventListener('click', () => phone.close())
  iraMeet.addEventListener('click', () => {
    if (!choice || !phone.open || phone.dataset.view !== 'ira' || guardHandoffAvailable()) return
    const url = new URL(window.location.href)
    if (!canLeaveForIra(url)) return
    const { scene } = iraDestination(storage)
    if (onDestination?.(scene)) { phone.close(); return }
    url.searchParams.set('scene', scene)
    url.searchParams.delete('via')
    if (scene === 'house') url.searchParams.delete('meet')
    else url.searchParams.set('meet', 'ira')
    window.location.replace(url.href)
  })
  callGuard.addEventListener('click', () => {
    if (!phone.open || phone.dataset.view !== 'ira' || guardCalled || !guardHandoffAvailable()) return
    guardCalled = true
    rememberGuardCall(storage)
    renderHandoff()
    call.scrollIntoView({ block: 'start' })
    call.focus({ preventScroll: true })
  })
  visitSite.addEventListener('click', () => {
    if (!phone.open || phone.dataset.view !== 'ira' || !guardCalled) return
    const destination = guardMeetingUrl(new URL(window.location.href))
    if (destination && onDestination?.('junkyard')) { phone.close(); return }
    if (destination) window.location.replace(destination.href)
  })
  phone.addEventListener('click', e => {
    const go = e.target.closest('[data-go]')?.dataset.go
    if (go === 'close' || (go === 'home' && phone.dataset.view === 'home')) return phone.close()
    if (go) {
      show(go)
      phone.querySelector(`.phone-${go} [data-go]`).focus()
      scrollToIraUpdate()
      return
    }
    const id = e.target.closest('[data-choice]')?.dataset.choice
    if (!id || choice) return
    choice = id
    saveChoice(storage, choice)
    render()
    hideToast()
    toast.textContent = CHOICES[id].aura
    toast.dataset.tone = id
    toast.showPopover()
    timer = setTimeout(hideToast, 3600)
    $('#story-replay').focus()
  })
  $('#story-replay').addEventListener('click', () => {
    choice = null
    saveChoice(storage, choice)
    hideToast()
    render()
    phone.querySelector('[data-choice]').focus()
  })
  addEventListener('keydown', e => {
    if (e.code !== 'KeyP' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return
    e.preventDefault()
    toggle()
  })

  render()
  return Object.assign(() => phone.open, {
    open: view => { if (!phone.open) toggle(view) },
    progress: () => ({ choice, ira: iraDestination(storage).scene, guardCalled })
  })
}
