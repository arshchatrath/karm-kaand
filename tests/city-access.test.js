import test from 'node:test'
import assert from 'node:assert/strict'
import { cityAccess } from '../src/city-access.js'
import { cityRoute } from '../src/city-route.js'
import { leadsTo, places, sceneName } from '../src/place.js'
import { rideDestinations } from '../src/rides.js'
import { crossingArrival, crossingOpen, crossingURL } from '../src/upper-crossing.js'
import { kabadiSeam } from '../src/upper-lane.js'

const lane = places.street.exits.find(exit => exit.to === 'basti')
const office = id => id === 'office'
const street = { scene: 'street', at: [kabadiSeam.at[0], 27], yaw: 0 }

test('direct URLs, joins and filtered autos respect chapter locks in both modes', () => {
  for (const demo of [false, true]) {
    const done = () => false
    const route = cityRoute('street', {}, done)
    const open = id => route.destinations.some(item => item.id === id && !item.locked)
    const rides = rideDestinations(null, places, done).filter(ride => open(ride.to))
    for (const id of ['rooftop','house','junkyard','site','office','basti-night','hall','platform','studio']) {
      const asked = sceneName('?scene=' + id + (demo ? '&levels=1' : ''))
      const { access, join } = cityAccess(asked, {}, done, demo)
      assert.notEqual(access[asked], true, id)
      assert.ok(!join)
      assert.ok(!open(id) && !rides.some(ride => ride.to === id))
    }
  }
})

test('study night closes the crossing until morning, including forged arrivals', () => {
  const night = cityAccess('street', {}, office)
  assert.ok(!night.join && !crossingOpen(night.gates))
  assert.equal(crossingURL('https://example.test/', { ...street, ...night.gates }), null)
  assert.ok(crossingOpen(cityAccess('street', {}, office, true).gates))
  for (const state of [{}, { studied: true }, { examOver: true }]) {
    const { daylight, access, join, gates } = cityAccess('basti', state, office)
    const day = Boolean(state.studied || state.examOver)
    assert.equal(Boolean(join), day)
    assert.equal(access.hall === true, day)
    assert.equal(access.platform === true, Boolean(state.examOver))
    assert.equal(access['basti-night'], true)
    const target = day ? 'basti' : 'basti-night'
    assert.equal(leadsTo(lane, office, places, daylight), target)
    const rides = rideDestinations(null, places, office, daylight)
    assert.deepEqual(rides.filter(r => r.to.startsWith('basti')).map(r => r.to), [target])
    if (!day) continue
    const url = crossingURL('https://example.test/', { ...street, ...gates })
    const params = new URL(url).searchParams
    assert.ok(crossingArrival(params, 'road', cityAccess('road', state, office).gates))
    assert.equal(crossingArrival(params, 'road', night.gates), undefined)
  }
})
