// Only the lane changes back to daytime. Chapter locks always use the actual mission saves.
import { chapterAccess } from './city-route.js'
import { joinFor } from './joins.js'

export function cityAccess(asked, state, done, demo = false) {
  const access = chapterAccess(state, done)
  const daylight = Boolean(state.studied || state.examOver)
  const joinDone = id => id === 'office' && (daylight || demo) ? false : done(id)
  const join = joinFor(asked, joinDone, place => access[place] === true)
  return { access, join, gates: { access, done: joinDone }, daylight }
}
