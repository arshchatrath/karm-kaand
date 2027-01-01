import { createPhoneSound } from './phone-frame-sound.js'

const icons = {
  back: '<path d="m14 5-7 7 7 7"/>',
  chat: '<path d="M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-8l-6 3v-3a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z"/><path d="M7 9h10m-10 4h7"/>',
  sms: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="m4 7 8 6 8-6"/>',
  phone: '<path d="M7 3H4a1 1 0 0 0-1 1c0 9 8 17 17 17a1 1 0 0 0 1-1v-3l-5-2-2 2a14 14 0 0 1-7-7l2-2-2-5Z"/>',
  hang: '<path d="M3 16v-3a14 14 0 0 1 18 0v3l-5 1-1-4H9l-1 4-5-1Z"/>',
  send: '<path d="M12 20V5m-6 6 6-6 6 6"/>',
  camera: '<rect x="3" y="6" width="18" height="14" rx="3"/><circle cx="12" cy="13" r="3"/><path d="m8 6 1-2h6l1 2"/>',
  notes: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6m-6 4h6m-6 4h4"/>',
  dial: '<path d="M6 5h.01M12 5h.01M18 5h.01M6 12h.01M12 12h.01M18 12h.01M6 19h.01M12 19h.01M18 19h.01" stroke-width="4"/>',
  signal: '<path d="M4 19v-3m5 3v-6m5 6v-9m5 9V7" stroke-width="2.8"/>',
  battery: '<rect x="2" y="6" width="17" height="12" rx="2"/><path d="M22 10v4"/><rect x="5" y="9" width="10" height="6" rx=".6" fill="currentColor" stroke="none"/>',
}

const icon = name => `<svg viewBox="0 0 24 24" aria-hidden="true">${icons[name]}</svg>`
const asset = {
  handset: new URL('./phone-assets/handset.webp', import.meta.url).href,
}
export const PHONE_CONTACTS = Object.freeze({
  manu: Object.freeze({ name: 'Manu', photo: new URL('./phone-assets/manu.webp', import.meta.url).href }),
  ira: Object.freeze({ name: 'Ira', photo: new URL('./phone-assets/ira.webp', import.meta.url).href }),
})
const sms = 'Papa ka scooter bik gaya. Fees bhar denge. Tu fikr mat kar.'
const keys = [
  [...'qwertyuiop'], [...'asdfghjkl'], [...'zxcvbnm', '⌫'], ['123', ',', ' ', '.', '?'],
]
const numbers = [[...'1234567890'], [...'@#$%&*-+('], [...')!"\':;/', '⌫'], ['ABC', ',', ' ', '.', '?']]
const label = key => ({ '⌫': 'Backspace', ' ': 'Space', '123': 'Number keyboard', ABC: 'Letter keyboard' })[key] ?? key
const apps = [['chat', 'Dori Post', 'chat'], ['sms', 'Taara SMS', 'sms'], ['notes', 'Panna'], ['camera', 'Jhalak'], ['dial', 'LineDesk']]

function markup() {
  const appButtons = apps.map(([glyph, title, action]) => `<button type="button" ${action ? `data-pf-action="${action}"` : ''}${action !== 'chat' ? ' disabled' : ''}><i class="pf-app-icon pf-app-${glyph}">${icon(glyph)}</i><span>${title}</span></button>`).join('')
  return `<div class="pf-handset">
    <img class="pf-case" src="${asset.handset}" alt="" draggable="false">
    <div class="pf-screen" aria-label="Kabir’s phone" role="group">
      <div class="pf-status"><time></time><i class="pf-lens" aria-hidden="true"></i><span aria-label="Signal and battery" role="img">${icon('signal')}${icon('battery')}</span></div>
      <section class="pf-view pf-chat" aria-label="Chat" hidden>
        <div class="pf-chat-head"><button type="button" data-pf-action="home" aria-label="Home">${icon('back')}</button><span class="pf-avatar"><img alt=""></span><span class="pf-chat-name"><strong></strong><small></small></span></div>
        <div class="pf-thread-wrap"><div class="pf-day"></div><ol class="pf-thread" aria-label="Messages" aria-live="polite" tabindex="0"></ol></div>
        <div class="pf-compose"><button type="button" class="pf-draft" data-pf-action="keyboard" aria-label="Message draft"><span></span></button><button type="button" class="pf-send" data-pf-action="send" aria-label="Send message">${icon('send')}</button></div>
        <div class="pf-keyboard" role="group" aria-label="On-screen keyboard"></div>
      </section>
      <section class="pf-view pf-home" aria-label="Home screen" hidden>
        <div class="pf-clock"><time></time><span></span></div>
        <div class="pf-apps" aria-label="Apps">${appButtons}</div>
        <div class="pf-notifications" aria-live="polite" aria-atomic="true"></div>
      </section>
      <section class="pf-view pf-call" aria-label="Incoming call" hidden>
        <div class="pf-caller"><span class="pf-avatar"><img alt=""></span><p>Incoming call</p><strong></strong><small>Mobile</small></div>
        <div class="pf-call-actions">
          <button type="button" data-pf-action="decline"><i>${icon('hang')}</i><span>Decline</span></button>
          <button type="button" data-pf-action="answer"><i>${icon('phone')}</i><span>Answer</span></button>
        </div>
      </section>
      <button class="pf-nav" type="button" data-pf-action="home" aria-label="Home"><i></i></button>
    </div>
  </div>`
}

/** Mount in a full-scene positioned overlay. See docs/PHONE_FRAME.md for the lifecycle and wiring. */
export function createPhoneFrame(host, { subtitle, sound = true, onSend, onCall } = {}) {
  const doc = host.ownerDocument, win = doc.defaultView
  const root = doc.createElement('div')
  root.className = 'pf-overlay'
  root.hidden = true
  root.innerHTML = markup()
  host.append(root)
  const $ = selector => root.querySelector(selector)
  const views = Object.fromEntries(['chat', 'home', 'call'].map(view => [view, $(`.pf-${view}`)]))
  const reduced = win.matchMedia('(prefers-reduced-motion: reduce)')
  const cues = sound ? createPhoneSound(win) : null
  const listeners = new AbortController()
  const thread = $('.pf-thread'), draftText = $('.pf-draft span'), keyboard = $('.pf-keyboard')
  const notifications = $('.pf-notifications')
  const defaults = { ...PHONE_CONTACTS.manu, app: 'Dori Post', editable: true, sendable: true, keyboard: true }
  const state = { ...defaults, time: '7:12', date: 'Friday' }
  let view, previousFocus, draft = '', numeric = false, highlights, typing, notice, disposed = false

  function reserveSubtitle() {
    const bounds = subtitle?.getBoundingClientRect()
    if (bounds?.height) {
      const clearance = Math.ceil(root.getBoundingClientRect().bottom - bounds.top + 12)
      root.style.setProperty('--pf-subtitle-clearance', `${Math.max(0, clearance)}px`)
    } else root.style.removeProperty('--pf-subtitle-clearance')
  }
  const observer = new win.ResizeObserver(reserveSubtitle)
  observer.observe(host)
  if (subtitle) observer.observe(subtitle)

  function avatar(node, name, photo) {
    const img = node.firstElementChild
    node.dataset.initial = [...name][0] ?? '?'
    img.hidden = !photo
    if (photo) img.src = photo
    else img.removeAttribute('src')
    img.onerror = () => { img.hidden = true }
  }

  function drawKeyboard() {
    keyboard.replaceChildren(...(numeric ? numbers : keys).map(row => {
      const strip = doc.createElement('div')
      strip.className = 'pf-keyrow'
      for (const key of row) {
        const button = doc.createElement('button')
        button.type = 'button'
        button.dataset.pfKey = key
        button.textContent = key === ' ' ? 'space' : key
        button.classList.toggle('pf-space', key === ' ')
        button.setAttribute('aria-label', label(key))
        button.disabled = !state.editable
        strip.append(button)
      }
      return strip
    }))
  }

  function setDraft(value) {
    draft = value
    draftText.textContent = value || 'Message'
    $('.pf-draft').setAttribute('aria-label', value ? `Message draft: ${value}` : 'Message draft')
    $('.pf-compose').classList.toggle('pf-has-draft', Boolean(value))
    $('.pf-send').disabled = !state.sendable || !value.trim()
  }

  function highlight(key) {
    highlights?.cancel()
    if (reduced.matches) return
    const button = [...keyboard.querySelectorAll('button')].find(el => el.dataset.pfKey === key.toLowerCase())
    highlights = button?.animate([{ backgroundColor: '#c1d5c9' }, { backgroundColor: '#fafcfa' }], { duration: 150 })
  }

  function stroke(key, audible = true) {
    if (key === '123' || key === 'ABC') {
      numeric = key === '123'
      drawKeyboard()
      keyboard.querySelector('.pf-keyrow:last-child button').focus({ preventScroll: true })
    } else setDraft(key === '⌫' ? [...draft].slice(0, -1).join('') : draft + key)
    highlight(key)
    if (audible) cues?.tap()
  }

  function cancelTyping() {
    typing?.abort()
    typing = undefined
    highlights?.cancel()
  }

  function showMessage(text, { from = 'contact', time = state.time, sound = true } = {}) {
    if (disposed) return
    const item = doc.createElement('li'), copy = doc.createElement('span'), stamp = doc.createElement('time')
    item.dataset.from = from === 'self' ? 'self' : 'contact'
    copy.textContent = text
    stamp.textContent = time
    item.append(copy, stamp)
    thread.append(item)
    thread.parentElement.scrollTop = thread.parentElement.scrollHeight
    if (sound && view === 'chat' && from !== 'self') cues?.buzz()
  }

  function open(screen = 'home', options = {}) {
    if (disposed) return
    if (!Object.hasOwn(views, screen)) throw new RangeError(`Unknown phone screen: ${screen}`)
    if (root.hidden) previousFocus = doc.activeElement
    const focusInside = root.contains(doc.activeElement)
    cancelTyping()
    cues?.stopRing()
    if (screen === 'chat') {
      Object.assign(state, options.keepThread ? options : { ...defaults, ...options })
      $('.pf-chat-name strong').textContent = state.name
      $('.pf-chat-name small').textContent = state.app
      $('.pf-day').textContent = state.date
      avatar($('.pf-chat-head .pf-avatar'), state.name, state.photo)
      if (!options.keepThread) {
        numeric = false
        thread.replaceChildren()
        setDraft('')
      }
      else setDraft(draft)
      drawKeyboard()
      keyboard.hidden = !state.keyboard
      $('.pf-draft').disabled = !state.editable
    } else {
      state.time = options.time ?? state.time
      state.date = options.date ?? state.date
    }
    if (screen === 'call') {
      const caller = options.caller ?? 'Mummy'
      $('.pf-caller strong').textContent = caller
      avatar($('.pf-call .pf-avatar'), caller, options.photo)
    }
    $('.pf-status time').textContent = state.time
    $('.pf-clock time').textContent = state.time
    $('.pf-clock span').textContent = state.date
    $('.pf-chat-head button').disabled = options.navigation === false
    $('.pf-nav').disabled = options.navigation === false
    for (const [name, section] of Object.entries(views)) section.hidden = name !== screen
    view = screen
    root.hidden = false
    root.dataset.view = screen
    reserveSubtitle()
    if (options.focus || focusInside) {
      const control = views[screen].querySelector('button:not(:disabled)')
      control?.focus({ preventScroll: true })
    }
    if (screen === 'call' && options.sound !== false) cues?.ring()
  }

  async function type(text, { erase = false, interval = 115 } = {}) {
    if (view !== 'chat') return false
    cancelTyping()
    const controller = new AbortController(), signal = controller.signal
    typing = controller
    const sequence = [...(erase ? draft : String(text))]
    if (reduced.matches || interval <= 0) {
      setDraft(erase ? '' : draft + sequence.join(''))
      if (sequence.length) cues?.tap()
    } else {
      for (const character of sequence) {
        if (!erase && ((numeric && /[a-z]/i.test(character)) || (!numeric && /[0-9]/.test(character)))) {
          numeric = !numeric
          drawKeyboard()
        }
        stroke(erase ? '⌫' : character)
        await new Promise(resolve => {
          const done = () => { win.clearTimeout(timer); signal.removeEventListener('abort', done); resolve() }
          const timer = win.setTimeout(done, interval)
          signal.addEventListener('abort', done, { once: true })
        })
        if (signal.aborted) return false
      }
    }
    if (typing === controller) typing = undefined
    return true
  }

  function notification({ sender = 'Mummy', text = sms, time = 'now', sound = true } = {}) {
    if (view !== 'home') return
    notice = { sender, text, time }
    const banner = doc.createElement('div')
    banner.className = 'pf-banner'
    banner.innerHTML = `<div><i>${icon('sms')}</i><span>Taara SMS</span><time></time></div><strong></strong><p></p>`
    banner.querySelector('strong').textContent = sender
    banner.querySelector('p').textContent = text
    banner.querySelector('time').textContent = time
    notifications.replaceChildren(banner)
    $('[data-pf-action="sms"]').disabled = false
    if (sound) cues?.buzz()
  }

  function send() {
    if (view !== 'chat' || !state.sendable || !draft.trim()) return
    const text = draft.trim()
    cancelTyping()
    setDraft('')
    showMessage(text, { from: 'self' })
    cues?.tap()
    onSend?.(text)
  }

  function close() {
    if (root.hidden) return
    cancelTyping()
    cues?.stopRing()
    if (root.contains(doc.activeElement)) previousFocus?.focus?.({ preventScroll: true })
    root.hidden = true
    view = undefined
    notice = undefined
    notifications.replaceChildren()
    $('[data-pf-action="sms"]').disabled = true
  }

  root.addEventListener('click', event => {
    const button = event.target.closest('button')
    if (!button || button.disabled) return
    if (button.dataset.pfKey !== undefined) { cancelTyping(); stroke(button.dataset.pfKey); return }
    switch (button.dataset.pfAction) {
      case 'home': if (view !== 'call') open('home'); break
      case 'chat': open('chat', { keepThread: true }); break
      case 'sms': if (notice) notification({ ...notice, sound: false }); break
      case 'keyboard': keyboard.hidden = !keyboard.hidden; break
      case 'send': send(); break
      case 'answer':
      case 'decline': open('home'); onCall?.(button.dataset.pfAction); break
    }
  }, { signal: listeners.signal })

  root.addEventListener('keydown', event => {
    if (view !== 'chat' || !state.editable || event.ctrlKey || event.metaKey || event.altKey ||
      event.isComposing || event.target === thread || (event.key === ' ' && event.target.matches('button'))) return
    if (event.key === 'Backspace' || [...event.key].length === 1) {
      event.preventDefault()
      cancelTyping()
      stroke(event.key === 'Backspace' ? '⌫' : event.key)
    }
  }, { signal: listeners.signal })

  return {
    open, showMessage, type, send, notification, close,
    element: root,
    dispose() {
      if (disposed) return
      close()
      disposed = true
      observer.disconnect()
      listeners.abort()
      cues?.dispose()
      root.remove()
    },
  }
}
