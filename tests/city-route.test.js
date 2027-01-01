import assert from 'node:assert/strict'
import test from 'node:test'
import { chapterAccess, cityRoute, travelURL, loadJourney, saveJourney } from '../src/city-route.js'
import { places } from '../src/place.js'

test('the guide connects the phone, meetings, three missions and exam in order', () => {
  const state = {}
  const finished = new Set()
  const route = (name='street') => cityRoute(name,state,id => finished.has(id))
  assert.equal(route().mode,'match')
  state.choice = 'draft'
  assert.equal(route().mode,'match')
  state.ira = 'rooftop'
  assert.equal(route().mode,'date')
  state.ira = 'house'
  assert.equal(route().next,'house')
  finished.add('house')
  assert.equal(route().mode,'call')
  state.guardCalled = true
  assert.equal(route().next,'junkyard')
  state.job = true
  assert.equal(route().next,'site')
  finished.add('site')
  assert.equal(route().next,'junkyard')
  state.deal = true
  assert.equal(route().next,'office')
  finished.add('office')
  assert.equal(route().next,'basti-night')
  assert.equal(route('basti-night').mode,'walk')
  state.studied = true
  assert.equal(route().next,'hall')
  assert.equal(route('hall').next,'hall')
  state.examOver=true
  assert.equal(route('hall').next,null)
})

test('every destination is registered and each chapter requires the previous stage', () => {
  for (const complete of [false,true]) {
    const {destinations} = cityRoute('street',{},id => complete && id === 'office')
    assert.deepEqual(destinations.map(p=>p.id).sort(),Object.keys(places).sort())
    assert.deepEqual(destinations.filter(p=>!p.locked).map(p=>p.id),
      complete ? ['classroom','street','basti','rooftop','house','junkyard','site','office','basti-night','road'] : ['classroom','street','basti','road'])
  }
})

test('post-exam directions lead through the celebration, broadcast and call', () => {
  const done = name => name === 'office'
  const route = (place, endBeat, reading = false) => cityRoute(place, { examOver: true, endBeat, reading }, done)
  assert.equal(route('hall', 'results').next, 'street')
  assert.equal(route('street', 'results').mode, 'walk')
  assert.equal(route('street', 'results', true).mode, 'read')
  assert.equal(route('street', 'news').next, 'studio')
  assert.equal(route('studio', 'call').next, 'house')
  assert.equal(route('house', 'complete').mode, 'stay')
})

test('free travel clears prior exits and date flags, preserving the base path and quality', () => {
  const url = 'game://margin/index.html?scene=street&quality=base&via=house%3A0&meet=ira'
  assert.equal(travelURL(url,'site'),'game://margin/index.html?scene=site&quality=base')
  assert.equal(travelURL(url,'rooftop',true),'game://margin/index.html?scene=rooftop&quality=base&meet=ira')
})

test('meeting saves are versioned, tolerate corrupt data and cannot turn arbitrary strings into progress', () => {
  const empty = {job:false,deal:false}
  for (const raw of ['{','null','{"v":0,"deal":true}','{"v":1,"job":"false"}']) {
    assert.deepEqual(loadJourney({getItem:()=>raw}),empty)
  }
  let data
  const storage = {getItem:()=>data,setItem:(_,value)=>{data=value}}
  saveJourney(storage,{job:true})
  assert.deepEqual(loadJourney(storage),{job:true,deal:false})
  saveJourney(null,empty)
  assert.deepEqual(loadJourney(null),empty)
})

test('the web build stops after chapter 2 and keeps later places locked, even with a later save', () => {
  const later = ['junkyard', 'site', 'office', 'basti-night', 'hall', 'platform', 'studio']
  const fresh = { oneWorld: true, demo: true, choice: 'draft', ira: 'street' }
  assert.equal(cityRoute('street', fresh, () => false).next, 'street')
  assert.equal(chapterAccess(fresh, () => false).rooftop, 'Meet Ira for chai first')
  for (const ira of ['rooftop', 'house']) {
    const route = cityRoute('street', { ...fresh, ira }, () => false)
    assert.deepEqual([route.next, route.chapter], [ira, 2])
  }
  for (const [state, done] of [[{ ...fresh, ira: 'house', visited: true }, () => false], [{ ...fresh, visited: true, job: true, deal: true, examOver: true }, () => true]]) {
    const access = chapterAccess(state, done), route = cityRoute('street', state, done)
    for (const id of later) assert.equal(access[id], 'Locked · Coming soon')
    assert.deepEqual([route.next, route.mode, route.chapter], [null, 'stay', 2])
  }
})
