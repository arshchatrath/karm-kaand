import { angleDelta, bearing, blocked } from './stealth.js'
import { SITE_KEY } from './site-save.js'
import { guardChatter } from './npc-lines.js'
import { cueForCaption, line as dialogueLine, playVoice, stopVoice } from './dialogue.js'

const cart = [5.99, -3.27]
const fallbackBag = [4, 3]
const roofBag = [2.53, 6.27]
const door = [5.96, -7]
const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1])
const radians = degrees => degrees * Math.PI / 180
const groundCameras = [
  { at: [7.2, 2.49, -7.4], yaw: -.46 },
  { at: [3.51, 2.69, -.35], yaw: 2.52 }
]

export function siteCamera(camera, index, time, floors) {
  const [x, y, z] = camera.at
  const floor = floors.findLastIndex(slab => slab.y < y)
  const phase = index === 0 ? time % 10 : (time + (index === 1 ? .9 : 0)) % 5
  const turn = index === 0
    ? Math.max(-1, Math.min(1, 2 - 2 * Math.abs(phase - 5) / 3))
    : Math.cos(phase * Math.PI * .4) * (index === 3 ? -1 : 1)
  return {
    at: [x, z], floor: Math.max(0, floor), yaw: camera.yaw + radians(60) * turn,
    green: Math.abs(turn) >= .75 && (index < 2 || phase < .6 || phase > 4.4)
  }
}

export function cameraSees(camera, at, obstacles) {
  return !camera.green && distance(camera.at, at) < (camera.range ?? 5.3) &&
    Math.abs(angleDelta(camera.yaw, bearing(camera.at, at))) < (camera.angle ?? radians(24)) &&
    // A bracket above a low wall can share its footprint. Other obstacles still break line of sight.
    !obstacles.some(obstacle => {
      const [x, z, w, d] = obstacle
      const onMount = Math.abs(camera.at[0] - x) <= w / 2 && Math.abs(camera.at[1] - z) <= d / 2
      return !onMount && blocked(camera.at, at, [obstacle])
    })
}

export function denLevel(place) {
  const floors = place.floors ?? []
  const upper = floors.length > 2 && place.climbs?.some(climb => climb.from === 0 && climb.to === 1) &&
    place.climbs.some(climb => climb.from === 1 && climb.to === 2) &&
    place.drops?.some(drop => drop.from === 2 && drop.to === 1) &&
    place.drops.some(drop => drop.from === 1 && drop.to === 0)
  const cameras = (place.cameras ?? groundCameras).filter(camera => camera.at?.length === 3)
  const droneFloor = upper ? 1 : 0
  const goluFloor = upper ? 2 : 0
  return {
    spawn: place.spawn, floors,
    guardFloors: [droneFloor, goluFloor],
    routes: upper
      ? [[[.8, -.22], [-1.6, -.4]], [[2.8, 6.35], [4.3, 6.25]]]
      : [[[1, -4], [1, -1]], [[-2, 1], [-2, 3.5]]],
    checkpoints: [[...cart, Math.PI]],
    caughtBy(state) { guardChatter(state, 0, 'site') },
    checkpointFor: state => state.progress >= 2 ? 0 : state.checkpoint,
    objectives: [
      { id: 'cart', at: cart, label: 'Find the handcart' },
      { id: 'bag', floor: goluFloor, at: upper ? roofBag : fallbackBag, label: 'Pick up the sports bag' },
      { id: 'exit', at: door, label: 'Wheel the bag out' }
    ],
    objectiveReady: (objective, state) => {
      if (objective.id === 'bag') return !!state.den?.goluGone
      if (objective.id === 'exit') return !!state.den?.loaded && state.den.cartAt && distance(state.den.cartAt, door) < 2.1
      return true
    },
    advance(state, input, dt) {
      const { at, floor, moving, slow, alternate, crouch } = input
      const den = state.den = { time: 0, exposed: 0, scrap: 0, food: 0, cartAt: cart, ...state.den }
      den.time += dt
      den.cameras = cameras.map((camera, index) => siteCamera(camera, index, den.time, floors))
      const nearCameras = den.cameras.filter(camera => camera.floor === floor && distance(camera.at, at) < 7)
      const seen = !state.hidden && nearCameras.some(camera => cameraSees(camera, at, floors[floor]?.obstacles ?? place.obstacles ?? []))
      den.exposed = seen ? den.exposed + dt : 0
      if (den.exposed >= 1) state.caught = true
      if (nearCameras.length) {
        state.meter = den.exposed
        state.meterLabel = 'Camera exposure'
        state.watch = nearCameras[0].at
        state.cameraLight = nearCameras.every(camera => camera.green) ? 'green' : 'red'
        state.signal = seen ? 'CAMERA · Red beam, step behind cover' :
          state.cameraLight === 'green' ? 'CAMERA · Green, cross now' : 'CAMERA · Red, wait for green'
      }
      if (state.progress === 0 && den.time < 12) {
        state.line = [
          'Lala · Drone, entry register mein kaun aaya?',
          'Drone · Abhi tak hawa. Uska naam bhi likh doon?',
          'Lala · Udhaar pe andar aayi hai kya?'
        ][Math.floor(den.time / 4)]
      }

      if (state.progress === 1) {
        if (alternate && floor === droneFloor && (!den.scrap || den.time - den.scrap >= 8)) {
          den.scrap = den.time
          const guard = state.guards[0]
          const [from, to] = this.routes[0]
          guard.target = distance(guard.at, from) < distance(guard.at, to) ? to : from
          guard.pause = 0
          guard.cover = null
        }
        const distracted = den.scrap && den.time - den.scrap < 8
        if (distracted) {
          state.guards[0].blind = true
          state.guards[0].suspicion = .31
        }
        if (den.scrap) den.food += dt
        if (den.food >= 5 && den.food < 10) {
          const golu = state.guards[1]
          golu.blind = true
          golu.cover = null
          golu.suspicion = .325
          golu.target = upper ? [6.4, 6.3] : [-2, 5.5]
        }
        if (den.food >= 10) {
          den.goluGone = true
          state.guards[1].away = true
        }
        if (den.food > 0 && den.food < 9) state.line = [
          'Golu · Lala, dinner ka break?',
          'Lala · Samosa diya tha. Udhaar ki bahi mein bhi likha hai.',
          'Golu · Chutney waale ko bhejo.'
        ][den.food < 2.2 ? 0 : den.food < 6.8 ? 1 : 2]
        state.task = !den.scrap ? (upper ? 'Climb to Drone and press Q to throw scrap' : 'Press Q to throw scrap') :
          !den.goluGone ? 'Stay out of sight until Golu leaves for food' :
            floor === goluFloor ? 'Pick up the sports bag' : 'Climb to the sports bag'
      }
      if (state.progress === 2) {
        state.guards[1].away = true
        if (!den.loaded && floor === 0 && distance(at, cart) < 1.3) {
          den.loaded = true
          den.wheelUntil = den.time + 45
        }
        if (den.loaded && floor === 0 && moving) {
          // He pushes it: the cart keeps an arm's length ahead of where he is walking.
          const from = den.from ?? at, walked = distance(at, from)
          if (walked > .002) den.ahead = at.map((n, i) => (n - from[i]) / walked)
          const goal = at.map((n, i) => n + (den.ahead?.[i] ?? 0) * 1.65)
          const gap = distance(goal, den.cartAt)
          const step = Math.min(gap, (slow ? 2.6 : 4.4) * dt)
          if (gap > .02) {
            const point = den.cartAt.map((n, i) => n + (goal[i] - n) * step / gap)
            if (!blocked(den.cartAt, point, place.obstacles)) den.cartAt = point
          }
        }
        den.from = [...at]
        if (den.loaded) {
          const turn = Math.abs(angleDelta(den.yaw ?? input.yaw ?? 0, input.yaw ?? 0))
          den.yaw = input.yaw ?? 0
          den.rattle = Math.max(0, (den.rattle ?? 0) + dt * (!moving || slow ? -1 : .35) +
            (moving && !slow ? turn * .9 : 0))
          if (den.rattle >= 3 || den.time >= den.wheelUntil) state.caught = true
          state.line = den.time < den.wheelUntil - 41 ? 'Kabir · Thele ke dono pahiye alag syllabus mein hain.' : ''
          state.task = 'Wheel the bag out · hold Shift to keep it quiet'
          state.signal = state.signal || `CART · ${Math.ceil(den.wheelUntil - den.time)} s before they return`
          state.meter = Math.max(state.meter ?? 0, den.rattle / 3)
        } else state.task = 'Bring the bag down to the handcart'
      }
      if (upper && floor > 0 && state.progress === 2) {
        state.task = 'Carry the bag down through the marked drops'
      } else if (upper && floor === 1 && state.progress === 1) {
        state.signal ||= crouch ? 'Cover · Stay behind the bricks' : 'Space · Climb at the marked ledge'
      }
      if (state.caught) state.line = 'Lala · Drone, isko entry kisne di?'
      guardChatter(state, dt, 'site', den.scrap ? 'scrap' : undefined)
    }
  }
}

export function showBagChoice(storage, checkpoint, finish) {
  const dialog = document.createElement('dialog')
  dialog.id = 'guard-meeting'
  dialog.setAttribute('aria-label', 'The bag')
  dialog.tabIndex = -1
  dialog.className = 'bag-choice'
  dialog.innerHTML = '<section><div id="guard-line" aria-live="polite"><b>Awaaz</b><p></p></div><output hidden></output><nav class="lettered"><button type="button">Hold to open the zip</button><button type="button" data-letter hidden>Zip khuli chhodo</button><button type="button" data-letter hidden>Zip band karo</button></nav></section>'
  const [unzip, open, close] = dialog.querySelectorAll('button')
  const line = dialog.querySelector('p')
  line.textContent = dialogueLine('BG010').text
  const countdown = dialog.querySelector('output')
  let voice, choiceTimer, holdTimer, clock, finished = false
  const cancelHold = () => clearTimeout(holdTimer)
  const choose = zip => {
    if (finished) return
    finished = true
    cancelHold()
    clearTimeout(choiceTimer)
    clearInterval(clock)
    if (voice) stopVoice(voice)
    try {
      storage.setItem(SITE_KEY, JSON.stringify({ version: 1, progress: 3, checkpoint, done: true, zip }))
    } catch {}
    dialog.close()
    dialog.remove()
    finish?.()
  }
  const reveal = () => {
    if (choiceTimer) return
    dialog.classList.add('headlights')
    dialog.querySelector('b').textContent = 'Nakul'
    line.textContent = 'Shamsher ke paas mat le jaana. Please.'
    voice = playVoice(cueForCaption(`Nakul · ${line.textContent}`))
    unzip.hidden = true
    open.hidden = false
    close.hidden = false
    dialog.focus()
    countdown.hidden = false
    countdown.textContent = '5 s'
    const end = performance.now() + 5000
    clock = setInterval(() => { countdown.textContent = Math.max(0, Math.ceil((end - performance.now()) / 1000)) + ' s' }, 100)
    choiceTimer = setTimeout(() => choose('closed'), 5000)
  }
  const hold = () => {
    if (!choiceTimer) holdTimer = setTimeout(reveal, 550)
  }
  unzip.onpointerdown = hold
  unzip.onpointerup = unzip.onpointercancel = unzip.onpointerleave = cancelHold
  unzip.onkeydown = event => { if (!event.repeat && ['Space', 'Enter'].includes(event.code)) hold() }
  unzip.onkeyup = cancelHold
  open.onclick = () => choose('open')
  close.onclick = () => choose('closed')
  dialog.oncancel = event => { event.preventDefault(); choose('closed') }
  document.body.append(dialog)
  dialog.showModal()
  voice = playVoice('BG010')
}

export function renderDen({ bag, handcart }, level) {
  const stash = level.objectives[1]
  return (state, at, yaw) => {
    const den = state.den
    handcart?.position.set(den?.cartAt[0] ?? cart[0], .006, den?.cartAt[1] ?? cart[1])
    if (den?.loaded && handcart) handcart.rotation.y = yaw - Math.PI / 2
    if (state.progress < 2) {
      bag?.position.set(stash.at[0], (level.floors[stash.floor]?.y ?? 0) + .006, stash.at[1])
    } else if (den?.loaded && handcart) {
      bag?.position.set(handcart.position.x, .54, handcart.position.z)
    } else {
      bag?.position.set(at.x - Math.sin(yaw) * .6, at.y - .8, at.z - Math.cos(yaw) * .6)
    }
  }
}

// The finished place bakes copies of the movable props into the stock atlas.
// Remove only those triangles when the corresponding runtime prop has loaded.
export function removeBakedDenProps(mesh, level, { bag, handcart }) {
  const roof = level.floors[level.objectives[1].floor]?.y
  if (!mesh || !(roof > 0)) return
  const bounds = []
  if (handcart) bounds.push([5.4867, .0029, -4.6183, 6.4933, .7243, -2.3397])
  if (bag) bounds.push([1.7623, roof + .0047, 5.8888, 3.297, roof + .5243, 6.6475])
  if (!bounds.length) return
  const positions = mesh.getVerticesData('position')
  const indices = mesh.getIndices()
  const within = (vertex, box) => [0, 1, 2].every(axis => {
    const coordinate = positions[vertex * 3 + axis]
    return coordinate >= box[axis] && coordinate <= box[axis + 3]
  })
  const kept = []
  for (let i = 0; i < indices.length; i += 3) {
    const face = [indices[i], indices[i + 1], indices[i + 2]]
    const floorScrap = face.every(vertex => Math.abs(positions[vertex * 3 + 1] - .022) < .0001)
    if (floorScrap || !bounds.some(box => face.every(vertex => within(vertex, box)))) kept.push(...face)
  }
  if (kept.length < indices.length) mesh.setIndices(kept)
}
