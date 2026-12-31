import test from 'node:test'
import assert from 'node:assert/strict'
import { register } from 'node:module'
import { missionDone } from '../src/place.js'

// Vite loads the stylesheet in the game. Node gets an empty module for it.
register('data:text/javascript,' + encodeURIComponent(`export const load = (url, context, next) =>
  url.endsWith('.css') ? { format: 'module', source: '', shortCircuit: true } : next(url, context)`))
const { guardTalk, mountGuardMeeting } = await import('../src/guard-meeting.js')

const before = () => false
const after = name => name === 'site'
const words = done => guardTalk(done).lines.map(line => line[1]).join(' ')

function setGlobal(t, name, descriptor) {
  const original = Object.getOwnPropertyDescriptor(globalThis, name)
  Object.defineProperty(globalThis, name, { configurable: true, ...descriptor })
  t.after(() => original ? Object.defineProperty(globalThis, name, original) : delete globalThis[name])
}

// Just enough of a page to press the buttons.
function page(t) {
  const element = () => {
    const parts = {}
    return {
      open: false, setAttribute() {}, focus() {},
      querySelector: selector => parts[selector] ??= element(),
      click() { if (!this.disabled) this.onclick() },
      showModal() { this.open = true }, close() { this.open = false }
    }
  }
  const added = [], keys = []
  const other = { open: false }
  setGlobal(t, 'document', { value: {
    createElement: element,
    body: { append: (...items) => added.push(...items) },
    querySelector: () => [other, ...added].find(item => item.open) ?? null
  } })
  setGlobal(t, 'addEventListener', { value: (_type, handler) => keys.push(handler) })
  const press = (code, extra) => keys.forEach(handler => handler({ code, preventDefault() {}, ...extra }))
  return { added, other, press }
}

test('the guard names his price first and hands over the plan after the site', () => {
  assert.match(words(before), /bag.*Kilo/)
  assert.equal(guardTalk(before).lines.some(line => line[2]), false)
  assert.match(words(after), /Kuch dekha.*naksha/)
  assert.equal(guardTalk(after).lines.at(-1)[2], true)
})

test('a blocked save falls back to the first talk', t => {
  setGlobal(t, 'localStorage', { get() { throw new Error('Storage denied') } })
  assert.deepEqual(guardTalk(missionDone), guardTalk(before))
})

test('other places get no offer and touch no page', () => {
  for (const name of ['classroom', 'street', 'site', 'office']) {
    assert.equal(mountGuardMeeting({ name, missionDone: before })(), false)
  }
})

test('the talk waits for the player, walks both ways and closes at the end', t => {
  const { added, other, press } = page(t)
  const isOpen = mountGuardMeeting({ name: 'junkyard', missionDone: after })
  const [offer, dialog] = added
  const back = dialog.querySelector('#guard-back'), next = dialog.querySelector('#guard-next')
  const line = () => dialog.querySelector('p').textContent
  const { lines } = guardTalk(after)
  assert.equal(isOpen(), false)

  other.open = true
  press('KeyF')
  assert.equal(isOpen(), false, 'another dialog keeps the screen')
  other.open = false
  press('KeyF', { repeat: true })
  assert.equal(isOpen(), false)
  press('KeyF')
  assert.equal(isOpen(), true)

  assert.equal(back.disabled, true)
  next.click()
  back.click()
  assert.equal(line(), lines[0][1])
  for (const [, text, plan = false] of lines) {
    assert.equal(line(), text)
    assert.equal(dialog.querySelector('#guard-plan').hidden, !plan)
    next.click()
  }
  assert.equal(isOpen(), false)

  offer.click()
  assert.equal(line(), lines[0][1], 'it can be heard again')
  dialog.querySelector('#guard-leave').click()
  assert.equal(isOpen(), false)
})
