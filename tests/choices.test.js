import assert from 'node:assert/strict'
import test from 'node:test'
import { offerChoices } from '../src/choices.js'

test('a set of replies opens with none picked, and the arrows move onto one and wrap round', t => {
  const page = { activeElement: null }
  globalThis.document = page
  t.after(() => { delete globalThis.document })
  const item = name => ({ name, focus() { page.activeElement = this } })
  const buttons = ['A', 'B', 'C'].map(item)
  const box = { ...item('box'), querySelectorAll: () => buttons }
  offerChoices(box)
  assert.equal(page.activeElement, box)
  const press = code => { box.onkeydown({ code, preventDefault() {}, stopPropagation() {} }); return page.activeElement.name }
  assert.equal(press('Enter'), 'box')
  assert.deepEqual(['ArrowDown', 'ArrowDown', 'ArrowDown', 'ArrowDown', 'ArrowUp'].map(press), ['A', 'B', 'C', 'A', 'C'])
  offerChoices(box)
  assert.equal(press('ArrowUp'), 'C')
})
