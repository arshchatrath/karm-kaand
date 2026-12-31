import assert from 'node:assert/strict'
import test from 'node:test'
import { arrivalSpawn, places, ridesFrom } from '../src/place.js'
import { limitRides, mountRides, rideDestinations, rides } from '../src/rides.js'

const beforeOffice = () => false
const afterOffice = name => name === 'office'
const names = destinations => destinations.map(({ to }) => to)

test('the auto keeps existing rides in order and adds one version of each nearby place', () => {
  for (const [done, lane] of [[beforeOffice, 'basti'], [afterOffice, 'basti-night']]) {
    const existing = ridesFrom(null, places, done)
    const destinations = rideDestinations(null, places, done)
    assert.deepEqual(destinations.slice(0, existing.length), existing)
    assert.deepEqual(names(destinations), [...names(existing), 'classroom', 'rooftop', lane])
    assert.equal(names(destinations).includes('hall'), done('office'))
  }
})

test('auto restrictions and unavailable places apply to the added routes', () => {
  const allowed = ['office', 'rooftop', 'basti', 'hall']
  assert.deepEqual(names(rideDestinations(allowed, places, beforeOffice)), ['office', 'rooftop', 'basti'])
  assert.deepEqual(names(rideDestinations(allowed, places, afterOffice)), ['office', 'hall', 'rooftop'])
  assert.deepEqual(rideDestinations([], places, afterOffice), [])
  const fixture = {
    ...places,
    rooftop: { ...places.rooftop, soon: true },
    'basti-night': { ...places['basti-night'], soon: true }
  }
  assert.deepEqual(names(rideDestinations(['rooftop', 'basti', 'basti-night'], fixture, afterOffice)), ['basti'])
  limitRides(['classroom'])
  try {
    assert.deepEqual(names(rides()), ['classroom'])
  } finally {
    limitRides(null)
  }
  assert.ok(names(rides()).includes('rooftop'))
})

test('nearby rides use the destination spawn and walking still uses the door spawn', () => {
  const exits = places.street.exits
  const auto = new URLSearchParams({ via: `street:${exits.findIndex(exit => exit.rides)}` })
  for (const to of ['classroom', 'rooftop', 'basti', 'basti-night']) {
    assert.equal(arrivalSpawn(auto, to), undefined)
  }
  const classroom = exits.findIndex(exit => exit.to === 'classroom')
  const door = new URLSearchParams({ via: `street:${classroom}` })
  assert.deepEqual(arrivalSpawn(door, 'classroom'), exits[classroom].spawn)
})

test('the menu labels the matching recommendation and keeps the order and first focus', t => {
  const control = tag => ({
    tag, dataset: {}, children: [],
    append(child) { this.children.push(child) },
    focus() { this.focused = true }
  })
  const list = { replaceChildren(...rows) { this.rows = rows } }
  const menu = {
    querySelector: selector => selector === 'div' ? list : list.rows[0],
    addEventListener() {},
    showModal() {}
  }
  globalThis.document = {
    body: { dataset: {}, insertAdjacentHTML() {} },
    querySelector: selector => selector === '#ride-menu' ? menu : null,
    createElement: control
  }
  t.after(() => { delete globalThis.document })
  limitRides(['office', 'rooftop'])
  t.after(() => limitRides(null))

  const auto = mountRides(() => {})
  for (const nextPlace of [undefined, 'rooftop', 'hall', 'office']) {
    document.body.dataset.nextPlace = nextPlace
    auto.open()
    assert.deepEqual(list.rows.map(row => row.dataset.to), ['office', 'rooftop'])
    assert.ok(list.rows[0].focused)
    for (const row of list.rows) {
      const badge = row.children.find(child => child.tag === 'em')
      assert.equal(badge?.textContent, row.dataset.to === nextPlace ? 'Story' : undefined)
    }
  }
})
