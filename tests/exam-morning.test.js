import test from 'node:test'
import assert from 'node:assert/strict'
import { register } from 'node:module'

// Vite handles the stylesheet import; Node needs an empty stand-in.
register('data:text/javascript,' + encodeURIComponent(`export const load = (url, context, next) =>
  url.endsWith('.css') ? { format: 'module', source: '', shortCircuit: true } : next(url, context)`))
const { epilogueBeat, mountExamMorning, loadStep, saveStep, scripts, STORAGE_KEY } = await import('../src/exam-morning.js')
const { epilogue } = await import('../src/epilogue.js')

const store = () => {
  const data = new Map()
  return { data, getItem: key => data.get(key) ?? null, setItem: (key, value) => data.set(key, value) }
}
const blocked = { getItem() { throw new Error('denied') }, setItem() { throw new Error('denied') } }
const office = place => place === 'office'

/** Just enough page for the card. */
function page(t, storage) {
  const keys = new Set(), shown = []
  const element = () => ({
    textContent: '', parts: {}, focused: 0,
    querySelector(selector) { return this.parts[selector] ??= element() },
    addEventListener(type, run) { this[type] = run },
    contains(other) { return Object.values(this.parts).includes(other) },
    remove() { shown.splice(shown.indexOf(this), 1) },
    focus() { this.focused++ }
  })
  const canvas = element()
  const fake = {
    window: { get localStorage() { if (!storage) throw new Error('denied'); return storage } },
    document: {
      dialog: null, activeElement: null, createElement: element,
      body: { dataset: { ready: '1' }, append: card => shown.push(card) },
      querySelector: selector => selector === '#room' ? canvas : fake.document.dialog
    },
    addEventListener: (type, run) => keys.add(run),
    removeEventListener: (type, run) => keys.delete(run)
  }
  for (const [name, value] of Object.entries(fake)) {
    const before = Object.getOwnPropertyDescriptor(globalThis, name)
    Object.defineProperty(globalThis, name, { configurable: true, value })
    t.after(() => before ? Object.defineProperty(globalThis, name, before) : delete globalThis[name])
  }
  const press = more => {
    const event = { code: 'KeyN', preventDefault: assert.fail, stopPropagation: assert.fail, ...more }
    for (const run of [...keys]) run(event)
  }
  return { shown, keys, canvas, press, document: fake.document }
}

test('the scene waits for the office and belongs to two places only', t => {
  const { shown, keys } = page(t, store())
  for (const name of ['basti', 'office', 'classroom', 'constructor']) assert.equal(mountExamMorning({ name, missionDone: office }), null)
  for (const name of Object.keys(scripts)) assert.equal(mountExamMorning({ name, missionDone: () => false }), null)
  assert.equal(shown.length + keys.size, 0)
  assert.deepEqual(Object.keys(scripts), ['basti-night', 'hall'])
})

test('N or the button moves on, and the scene resumes, ends once and lets go of the keyboard', t => {
  const storage = store()
  for (const [name, { lines }] of Object.entries(scripts)) {
    const { shown, keys, canvas, press, document } = page(t, storage)
    let card = mountExamMorning({ name, missionDone: office })
    assert.equal(card.querySelector('p').textContent, lines[0][2])
    assert.equal(card.querySelector('button').focused, 0, 'arriving must not take the focus')
    press()
    card.querySelector('button').click()
    assert.equal(loadStep(storage, name), 2)
    card.remove()
    keys.clear()

    card = mountExamMorning({ name, missionDone: office })
    assert.equal(card.querySelector('p').textContent, lines[2][2])
    document.activeElement = card.querySelector('button')
    for (let i = 2; i < lines.length; i++) press()
    assert.equal(shown.length + keys.size, 0)
    assert.equal(canvas.focused, 1)
    assert.equal(mountExamMorning({ name, missionDone: office }), null)
  }
  assert.equal(loadStep(storage, 'basti-night'), scripts['basti-night'].lines.length)
})

test('other keys, held keys, shortcuts, loading and open dialogs leave the scene alone', t => {
  const { press, document } = page(t, store())
  const card = mountExamMorning({ name: 'hall', missionDone: office })
  const first = card.querySelector('p').textContent
  for (const code of ['KeyW', 'KeyE', 'KeyP', 'Escape', 'Space']) press({ code })
  for (const held of ['repeat', 'ctrlKey', 'metaKey', 'altKey']) press({ [held]: true })
  document.dialog = {}
  press()
  document.dialog = null
  delete document.body.dataset.ready
  press()
  document.body.dataset.ready = '1'
  card.open = false
  press()
  assert.equal(card.open, true, 'a folded card opens first')
  assert.equal(card.querySelector('p').textContent, first)
  press()
  assert.notEqual(card.querySelector('p').textContent, first)
})

test('blocked storage still plays the whole scene', t => {
  for (const storage of [null, blocked]) {
    const { shown, press } = page(t, storage)
    mountExamMorning({ name: 'hall', missionDone: office })
    for (const _ of scripts.hall.lines) press()
    assert.equal(shown.length, 0)
  }
  assert.equal(saveStep(blocked, 'hall', 1), false)
  assert.equal(loadStep(null, 'hall'), 0)
})

test('broken, foreign and out-of-range saves start from the first line', () => {
  const storage = store()
  for (const raw of ['{', 'null', '"x"', '{"v":2,"steps":{"hall":3}}', '{"v":1}', '{"v":1,"steps":{"hall":99}}',
    '{"v":1,"steps":{"hall":-1}}', '{"v":1,"steps":{"hall":1.5}}', '{"v":1,"steps":{"hall":"2"}}']) {
    storage.data.set(STORAGE_KEY, raw)
    assert.equal(loadStep(storage, 'hall'), 0, raw)
    assert.equal(saveStep(storage, 'hall', 1), true)
    assert.equal(loadStep(storage, 'hall'), 1, raw)
  }
})

test('the celebration, news, and late call play in order from an old exam save', t => {
  const storage = store()
  const { shown, press } = page(t, storage)
  const opts = { missionDone: office, storage }
  assert.equal(mountExamMorning({ ...opts, name: 'results' }), null)
  saveStep(storage, 'hall', 8)
  assert.equal(epilogueBeat(storage), 'results')
  assert.equal(mountExamMorning({ ...opts, name: 'call' }), null)
  for (const [name, { lines }] of Object.entries(epilogue)) {
    assert.equal(epilogueBeat(storage), name)
    let finished = 0
    const card = mountExamMorning({ ...opts, name, onFinish: () => finished++ })
    for (let i = 0; i < lines.length; i++) {
      if (name === 'call' && i === lines.length - 1) {
        assert.equal(card.querySelector('.scene-alternate').textContent, 'Papa, yeh jhooth bol rahi hai.')
        card.querySelector('.scene-alternate').click()
      } else press()
    }
    assert.equal(finished, 1)
    assert.equal(shown.length, 0)
  }
  assert.equal(epilogueBeat(storage), 'complete')
})
