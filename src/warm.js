// While the dream plays, the street it ends on is downloaded into the browser's cache, so the street opens sooner.
// Only the web build gains: the desktop game reads its files from disk. A file that is missing or fails is skipped.
import { casts } from './cast.js'
import { places } from './place.js'
import { skies } from './sky.js'

const base = import.meta.env?.BASE_URL ?? './'
const maps = ['colour', 'normal', 'surface']

/** The files the street asks for as it opens, biggest first. */
export async function streetFiles(read = file => fetch(base + file).then(r => r.ok ? r.json() : null)) {
  const baked = [places.street.prefix, places.basti.prefix, places.road.prefix, 'bend']
  const sheets = await Promise.all(baked.map(prefix => read(prefix + '.json').catch(() => null)))
  const looks = new Set(['kabir', 'ira', ...['street', 'basti', 'road'].flatMap(id => casts[id].map(part => part.appearance ?? part.person))])
  return [...new Set([
    ...baked.flatMap((prefix, i) => [prefix + '.bin', ...(sheets[i]?.parts ?? []).map(part => part.texture)]),
    skies.morning.file,
    ...[...looks].flatMap(look => ['.babylon', '.bin', ...maps.map(map => '-' + map + '.webp')].map(end => 'people/' + look + end)),
    'people/ira-formal.bin',
    ...['face', 'eyes', 'strands', 'solid', 'formal-solid', 'backpack'].flatMap(part => ['kabir', 'ira'].flatMap(who => maps.map(map => `people/${who}-${part}-${map}.webp`)))
  ])].filter(Boolean)
}

/** Starts after `delay` ms and fetches two files at a time at low priority. Returns a stop function. */
export function warmStreet({ delay = 6000, lanes = 2 } = {}) {
  if (!/^https?:$/.test(location.protocol) || navigator.connection?.saveData) return () => {}
  let stopped = false
  const stop = () => { stopped = true }
  setTimeout(async () => {
    if (stopped) return
    const queue = await streetFiles().catch(() => [])
    const lane = async () => {
      while (!stopped && queue.length) {
        const file = queue.shift()
        try {
          const response = await fetch(base + file, { priority: 'low' })
          if (response.ok) await response.arrayBuffer() // read to the end, or the cache keeps nothing
        } catch { /* the street loads it itself */ }
      }
    }
    await Promise.all(Array.from({ length: lanes }, lane))
  }, delay)
  return stop
}
