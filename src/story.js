// Kabir (adult aspirant) and one phone message: tell Manu the truth about the mock, or lie.
export const STORAGE_KEY = 'karm-kaand:story'
const VERSION = 1

export const CHOICES = {
  truth: {
    label: 'Sach bata de',
    message: 'Yaar, 38 aaya. 180 mein se. Dimaag kharab hai mera.',
    reply: 'Manu: 38? Theek hai, score hai, aukaat nahi. Shaam ko chai pe paper kholte hain, ek ek galti dekhenge. Akele mat baith.',
    aura: '+50 Aura · Sach bolne ki himmat'
  },
  lie: {
    label: 'Jhooth bol de',
    message: 'Mast gaya bhai. 142 ke aas paas. Chill.',
    reply: 'Manu: Arre waah, topper! Phir kal mujhe Rotation samjha dena. Pakka na?',
    aura: '−30 Aura · Ab Rotation bhi padhana padega'
  }
}

const QUESTION = 'Oye Kabir, mock ka result aa gaya na? Kitna bana?'
const isChoice = c => typeof c === 'string' && Object.hasOwn(CHOICES, c)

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

export function mountStory() {
  let storage
  try { storage = window.localStorage } catch { storage = null }
  let choice = loadChoice(storage)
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
          <div class="story-actions">
            <p id="story-ask">Manu ko kya bologe?</p>
            ${Object.entries(CHOICES).map(([id, c]) =>
              `<button type="button" data-choice="${id}"><b>${c.label}</b><span>${c.message}</span></button>`).join('')}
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
        <button class="phone-bar" type="button" data-go="home" aria-label="Phone ka home kholo"></button>
      </div>
    </dialog>
    <div id="story-toast" role="status" popover="manual"></div>`
  document.body.append(...root.children)

  const $ = s => document.querySelector(s)
  const phone = $('#story-phone')
  const toast = $('#story-toast')
  const thread = $('.story-thread')

  const render = () => {
    const picked = CHOICES[choice]
    $('#story-prompt strong').textContent = picked ? 'Manu ka jawab padho' : 'Manu ko mock score batao'
    for (const el of phone.querySelectorAll('[data-choice]')) el.hidden = !!picked
    $('#story-replay').hidden = !picked
    for (const [el, text] of [[phone.querySelector('.story-out'), picked?.message], [$('#story-reply'), picked?.reply]]) {
      el.hidden = !picked
      el.querySelector('.phone-text').textContent = text?.replace(/^Manu: /, '') ?? ''
    }
    $('#story-ask').hidden = !!picked
    $('.phone-app em').hidden = !!picked
    $('#phone-last').textContent = picked?.reply.replace(/^Manu: /, '') ?? QUESTION
    thread.scrollTop = thread.scrollHeight
  }

  const hideToast = () => {
    clearTimeout(timer)
    if (toast.matches(':popover-open')) toast.hidePopover()
  }

  const show = view => {
    phone.dataset.view = view
    for (const el of phone.querySelectorAll('.phone-view')) el.hidden = el.dataset.view !== view
    $('.phone-bar').setAttribute('aria-label', view === 'home' ? 'Phone band karo' : 'Phone ka home kholo')
    thread.scrollTop = thread.scrollHeight
  }

  // P always lands on the conversation, wherever the phone was left.
  const toggle = () => {
    if (phone.open) return phone.close()
    show('chat')
    phone.showModal()
    phone.focus() // not the back button, so a stray Enter or Space does nothing
    thread.scrollTop = thread.scrollHeight
  }

  $('#story-prompt').addEventListener('click', toggle)
  $('#story-close').addEventListener('click', () => phone.close())
  phone.addEventListener('click', e => {
    const go = e.target.closest('[data-go]')?.dataset.go
    if (go === 'close' || (go === 'home' && phone.dataset.view === 'home')) return phone.close()
    if (go) {
      show(go)
      phone.querySelector(`.phone-${go} [data-go]`).focus()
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
  return () => phone.open
}
