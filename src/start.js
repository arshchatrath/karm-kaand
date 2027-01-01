import { continueURL } from './checkpoints.js'
import { webDemo } from './city-route.js'
import { firebaseConfig } from '../website/firebase-config.js'

// A static two-channel displacement map bends the background like a drop of water: a wide rolled rim
// and a slight swell across the middle. Only the backdrop bends; the text above it stays sharp.
function prepareLens() {
  const canvas=document.createElement('canvas')
  const size=canvas.width=canvas.height=192
  const ctx=canvas.getContext('2d')
  const map=ctx.createImageData(size,size)
  for(let i=0; i<size*size; ++i) {
    const x=(i%size+.5)*2/size-1
    const y=(Math.floor(i/size)+.5)*2/size-1
    const k=4*i
    map.data[k]=128-100*x**7-16*x
    map.data[k+1]=128-100*y**7-16*y
    map.data[k+3]=255
  }
  ctx.putImageData(map,0,0)
  // Attach the map only once it has a URL. An empty feImage creates an
  // unnamed resource entry that breaks Electron's local resource check.
  const lens=document.createElementNS('http://www.w3.org/2000/svg','feImage')
  lens.id='lens-map'
  for (const [key,value] of Object.entries({href:canvas.toDataURL(),x:0,y:0,
    width:'100%',height:'100%',preserveAspectRatio:'none',result:'bend'})) {
    lens.setAttribute(key,value)
  }
  document.querySelector('#glass-lens').prepend(lens)
}

// Megabytes each scene fetches before it is ready, measured on a first visit. Only the bar uses them,
// so a stale number makes it finish early or late and nothing worse.
const weigh = { dream: 34 }, usual = 60

/** A real bar on the loading card: what has arrived out of what this scene usually needs. */
function showLoading() {
  const card = document.querySelector('.reel article')
  if (!card || typeof PerformanceObserver === 'undefined') return
  const box = document.createElement('div')
  box.className = 'reel-load'
  box.innerHTML = '<i></i><span></span><p>WASD to walk &nbsp; · &nbsp; Mouse to look &nbsp; · &nbsp; E to talk &nbsp; · &nbsp; P for phone</p>'
  card.append(box)
  const [bar, text] = box.children
  const scene = new URLSearchParams(location.search).get('scene')
  const total = (scene ? weigh[scene] ?? usual : weigh.dream) * 1e6
  let got = 0
  const show = percent => {
    bar.style.transform = `scaleX(${percent / 100})`
    text.textContent = `Loading · ${percent}% · ${Math.round(got / 1e6)} MB`
  }
  show(0)
  performance.setResourceTimingBufferSize?.(3000)
  const watch = new PerformanceObserver(list => {
    for (const file of list.getEntries()) got += file.encodedBodySize || file.decodedBodySize || 0
    // Past the usual size it creeps, so it never claims to be done before the scene is.
    const share = got < total * .9 ? got / total : 1 - .1 * Math.exp(-(got / total - .9) * 6)
    show(Math.min(99, Math.floor(share * 100)))
  })
  watch.observe({ type: 'resource', buffered: true })
  new MutationObserver((_, self) => { if (document.body.dataset.ready) { watch.disconnect(); self.disconnect(); show(100) } })
    .observe(document.body, { attributes: true, attributeFilter: ['data-ready'] })
}

/** Holds a lock for as long as this tab is open. True if another tab already had one. */
async function otherTab() {
  try {
    const name = 'karm-kaand:playing'
    const { held } = await navigator.locks.query()
    navigator.locks.request(name, { mode: 'shared' }, () => new Promise(() => {}))
    return held.some(lock => lock.name === name)
  } catch { return false }
}

// The room paints its signs once, so the font faces must be ready first.
async function start() {
  // On the website only a signed-in player carries on; see visit.js.
  if (webDemo && location.protocol !== 'game:') {
    const { openVisit } = await import('./visit.js')
    const { chooseSave } = await import('./save-choice.js')
    let storage, session
    try { storage = localStorage; session = sessionStorage } catch { /* blocked: nothing can be kept */ }
    const visit = storage ? await openVisit({ storage, session, href: location.href, config: firebaseConfig, choose: chooseSave, shared: await otherTab() })
      .catch(() => null) : { guest: true }
    if (visit?.go) return location.replace(visit.go)
    if (visit?.guest) document.body.dataset.guest = '1'
  }
  // Opening the game with nothing asked for carries on from the last save, if there is one.
  const saved = location.search ? null : continueURL(() => localStorage, location.href)
  if (saved) return location.replace(saved)
  showLoading()
  prepareLens()
  await Promise.allSettled(['48px Kalam','48px "Yatra One"','48px Hind','600 48px Hind']
    .map(font=>document.fonts.load(font,'कक्षा ABC')))
  await import('./main')
}
start().catch(error=>{setTimeout(()=>{throw error},0)})
