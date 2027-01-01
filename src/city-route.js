import { places, isOpen } from './place.js'
import { epilogue } from './epilogue.js'
import { CHAPTERS, chapterPart } from './chapters.js'

const stops = [
  ['classroom', 'Classroom', 'Morning batch · Mock results'],
  ['street', 'Coaching street', 'Chai Point and the auto stand'],
  ['basti', 'Kabir’s room', 'Daytime · Take the lane home'],
  ['rooftop', 'Coaching rooftop', 'Between batches'],
  ['house', 'Ira’s house', 'Sunday · A study visit'],
  ['junkyard', 'Junkyard', 'Shamsher · Behind the rail sheds'],
  ['site', 'Unfinished building', 'Bajrangi den'],
  ['office', 'Exam office', 'Night shift'],
  ['basti-night', 'Study night', 'After the office mission'],
  ['hall', 'Exam hall', 'Morning of the exam'],
  ['road', 'Station Road', 'Station crossing and market'],
  ['platform', 'Railway platform', 'Chandreep Road station'],
  ['studio', 'News studio', 'Darpan Samachar']
]

export const placeName = id => stops.find(stop => stop[0] === id)?.[1] ?? ''

const journeyKey = 'karm-kaand:journey'
export function loadJourney(storage) {
  let data
  try { data = JSON.parse(storage.getItem(journeyKey)) } catch { /* unavailable or invalid */ }
  const old = Object.fromEntries(['job','deal'].map(k => [k, data?.v === 1 && data[k] === true]))
  if (data?.v !== 1) return old
  for (const key of ['dream', 'packed', 'visited', 'micOffer']) if (data[key] === true) old[key] = true
  if (data.zip === 'open' || data.zip === 'closed') old.zip = data.zip
  return old
}

// Outside Kabir's PG, looking down the lane. main.js reads after-scene as x, z, yaw.
export const PG_DOOR = [-27, 5, 3.1416]
export function afterDream(href) {
  const url = new URL(travelURL(href, 'street'))
  for (const key of ['level', 'resume']) url.searchParams.delete(key)
  url.searchParams.set('after-scene', PG_DOOR.join(','))
  return url.href
}

export function saveJourney(storage, journey) {
  try { storage.setItem(journeyKey, JSON.stringify({ ...journey, v: 1 })) } catch { /* session only */ }
}

// The public web build stops after chapter 2. tools/site.mjs sets the flag; the desktop and dev builds have no limit.
// To publish more chapters, take their places out of afterDemo and move the ending in cityRoute.
export const webDemo = import.meta.env?.VITE_DEMO === '1'
const DEMO_CHAPTERS = 2 // index.html caps its title card at the same number
const afterDemo = ['junkyard', 'site', 'office', 'basti-night', 'hall', 'platform', 'studio']

// All routes use this single unlock list, including scene links and walking exits.
// A completed mission from an earlier build still unlocks visits to that place.
export function chapterAccess(state, done) {
  if (state.demo) return { ...chapterAccess({ ...state, demo: false }, done), ...Object.fromEntries(afterDemo.map(id => [id, 'Locked · Coming soon'])) }
  const office = done('office'), yard = done('site') || office, house = done('house') || yard
  const invitations = house || state.ira === 'house'
  const afterExam = office && state.examOver
  const visited = house || state.oneWorld && state.visited
  return {
    classroom:true, street:true, basti:true, road:true,
    rooftop:invitations || state.ira === 'rooftop' || 'Meet Ira for chai first',
    house:invitations || 'Meet Ira on the rooftop first',
    junkyard:yard || state.oneWorld && visited || (house && (state.guardCalled || state.job)) || 'Call the guard after visiting Ira',
    site:yard || (visited && state.job) || 'Hear the guard’s offer',
    office:office || (yard && state.deal) || 'Return to the guard with the bag',
    'basti-night':office || 'Finish the exam office mission',
    hall:(office && (state.studied || state.examOver)) || 'Finish studying at home',
    platform:afterExam || 'Finish the exam first',
    studio:afterExam || 'Finish the exam first'
  }
}

export function stageNumber(state, done) {
  if (state.demo) return Math.min(DEMO_CHAPTERS, stageNumber({ ...state, demo: false }, done))
  if (state.deal || done('office')) return 5
  // Outside the joined city (world=0) the house mission comes before the deal, so it is not the fourth chapter.
  if (state.micOffer || state.oneWorld && done('house')) return 4
  if (state.visited || state.job || done('site') || done('house')) return 3
  return ['rooftop','house'].includes(state.ira) ? 2 : 1
}

export function cityRoute(name, state, done) {
  const access = chapterAccess(state,done)
  const chapter = stageNumber(state,done)
  // What the script marks on the map besides the next stop: the way back with the bag, and the two rooms on Shamsher’s plan.
  const marks = done('office') ? {}
    : state.deal ? { office: ['Marked on the plan', 'Controller ka cabin aur photocopier wala records room marked hain.'] }
    : state.job && !done('site') ? { junkyard: ['Return here', 'Shamsher ka kamra. Bag yahin wapas lao.'] } : {}
  const destinations = stops.filter(([id]) => places[id]).map(([id,label,note]) => {
    const locked = !isOpen(places[id],done) || access[id] !== true
    const [mark, why] = !locked && marks[id] || []
    return { id, label, note: locked ? access[id] : why ?? note, locked, ...mark && { mark } }
  })
  const beat = (next, objective, action, mode = 'travel') => ({ next, objective, action, mode, destinations, chapter, chapterCount: CHAPTERS.length, part: chapterPart(chapter, done('office')) })
  if (state.demo && (state.visited || done('house') || done('site') || done('office'))) return beat(null, 'To be continued. Chapter 3 is coming soon.', 'Keep exploring', 'stay')
  if (done('office')) {
    // The mission ends out on the street with the copy; the night at the desk follows as the film.
    if (state.oneWorld && name === 'office' && !state.examOver && !state.studied)
      return beat('basti-night', 'Copy le kar office se bahar niklo.', 'Return to your room')
    const ending = state.examOver && epilogue[state.endBeat]
    if (ending) {
      const here = name === ending.scene
      return beat(ending.scene, ending.lead, here ? 'Continue the scene' : 'Go to ' + placeName(ending.scene),
        here ? (state.reading ? 'read' : 'walk') : 'travel')
    }
    if (state.examOver && state.endBeat === 'complete') return beat(null, 'To be continued', 'Keep exploring', 'stay')
    if (state.examOver) return beat(null, 'The station and Darpan Samachar are open on Station Road.', 'Keep exploring', 'stay')
    if (state.reading) return beat(name, name === 'hall' ? 'Find seat 15 and wait for the bell.' : 'Read through the night before the exam.', 'Resume the scene', 'read')
    if (state.studied && name === 'hall') return beat('hall','Walk to seat 15.','Find your seat','walk')
    if (state.studied) return beat('hall', 'The bell is about to ring. Find seat 15.', 'Go to the exam hall')
    if (name === 'basti-night') return beat(name,'Walk to the desk in your room.','Find the desk','walk')
    return beat('basti-night', 'Get home before sunrise. Your notes are on the desk.', 'Return to your room')
  }
  if (state.oneWorld && (state.visited || done('site') || done('house'))) {
    if (state.deal) return beat('office', 'Kal raat Sanjeevani exam office jao. Question paper ki copy lo aur original wahin rakho.', 'Exam office')
    if (done('house')) return beat('junkyard', 'Shamsher ke paas wapas jao. Naksha lo.', 'Talk to Shamsher', 'guard')
    if (state.micOffer) return beat('house', name === 'house' ? 'Ira ke ghar ki deewar chadho, Rao ki study mein mic rakho, aur bina pakde niklo.'
      : 'Aaj raat Ira ke ghar wapas jao. Rao ki study mein mic rakho.', 'Ira’s house')
    if (done('site')) return beat('junkyard', 'Bag le kar junkyard mein Shamsher ke paas wapas jao.', 'Talk to Shamsher', 'guard')
    if (state.job) return beat('site', 'Adhoori building se Bajrangi ka bag lao aur Shamsher ko do.', 'Unfinished building')
    return beat('junkyard', 'Gali ke saamne junkyard mein Shamsher se milo.', 'Meet Shamsher', 'guard')
  }
  if (done('site')) {
    if (state.deal) return beat('office', 'The guard has handed over the plan.', 'Go to the exam office')
    return beat('junkyard', 'Bring the bag back to Shamsher.', name === 'junkyard' ? 'Talk to Shamsher' : 'Return to the junkyard', 'guard')
  }
  if (done('house')) {
    if (state.job) return beat('site', 'Shamsher wants Bajrangi’s bag from the unfinished building.', 'Go to the building')
    if (state.guardCalled) return beat('junkyard', 'Find Shamsher in the junkyard.', name === 'junkyard' ? 'Talk to Shamsher' : 'Meet the guard', 'guard')
    return beat('street', 'Ira has a message about the guard.', name === 'street' ? 'Read Ira’s message' : 'Return to the street', 'call')
  }
  if (state.ira === 'house') return beat('house', 'Ira ke ghar jao. Mock paper aur red pen le jaana.', 'Visit Ira')
  if (state.ira === 'rooftop') return beat('rooftop', state.oneWorld ? 'Kal shaam Margin ki chhat par Ira se milo. Apna mock paper le jaana.' : 'Ira is waiting by the two chairs.', 'Meet Ira on the roof', 'date')
  if (state.meeting || state.oneWorld && state.choice) return beat('street', state.oneWorld ? 'Shaam 5 baje Chai Point par Ira se milo.' : 'Find Ira at Chai Point.', 'Find Ira', 'walk')
  if (state.choice) return beat('street', 'You matched with Ira. Read her message before meeting for chai.', name === 'basti' ? 'Return to the street' : 'Open Hinge', 'match')
  return beat('street', 'Phone dekho. Ira ka message aaya hai.', 'Open Hinge', 'match')
}

export function travelURL(href, destination, meeting = false) {
  const url = new URL(href)
  url.searchParams.delete('via')
  url.searchParams.delete('meet')
  url.searchParams.set('scene', destination)
  if (meeting) url.searchParams.set('meet','ira')
  return url.href
}
