import { createPhoneFrame } from '../src/phone-frame.js'

const question = 'Oye Kabir, mock ka result aa gaya na? Kitne marks aaye?'
const sms = 'Papa ka scooter bik gaya. Fees bhar denge. Tu fikr mat kar.'
const buttons = [...document.querySelectorAll('[data-screen]')]
const replay = document.querySelector('#replay')
const scene = document.querySelector('#scene')
const subtitle = document.querySelector('#subtitle')
const phone = createPhoneFrame(scene, {
  subtitle,
  onCall(action) {
    render('home', { notify: action === 'decline' })
    if (action === 'answer') setSubtitle('Mummy', sms)
  },
})
let active, pending

function setSubtitle(speaker, words) {
  subtitle.firstElementChild.textContent = speaker
  subtitle.lastElementChild.textContent = words
}

function render(screen, { notify = true, still = false } = {}) {
  clearTimeout(pending)
  active = screen
  for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.screen === screen))
  if (screen === 'chat') {
    replay.textContent = 'Type reply'
    setSubtitle('Manu', question)
    phone.open('chat', { name: 'Manu', app: 'Dori Post', time: '7:12', date: 'Friday' })
    phone.showMessage(question, { time: '7:12', sound: !still })
    if (still) void phone.type('Theek the', { interval: 0 })
  } else if (screen === 'home') {
    replay.textContent = 'Replay SMS'
    setSubtitle('Mummy · SMS', sms)
    phone.close()
    phone.open('home', { time: '5:26', date: 'Friday' })
    if (notify) pending = setTimeout(() => phone.notification({ sound: !still }), still ? 0 : 360)
  } else {
    replay.textContent = 'Ring again'
    setSubtitle('Phone', 'Mummy calling')
    phone.open('call', { caller: 'Mummy', time: '5:26', sound: !still })
  }
}

for (const button of buttons) button.addEventListener('click', () => render(button.dataset.screen))
replay.addEventListener('click', async () => {
  if (active === 'chat') {
    render('chat', { still: true })
    await phone.type('', { erase: true, interval: 0 })
    await phone.type('Theek the')
  } else render(active)
})
const initial = location.hash.slice(1) || new URLSearchParams(location.search).get('screen')
render(['home', 'call'].includes(initial) ? initial : 'chat', { still: true })
