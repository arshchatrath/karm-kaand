const SIZE = 184, SCALE = 6.4, INK = '#2a140c' // css pixels across, css pixels per metre
// Painted with p5.brush by tools/map_icons.py, which writes them in this order.
const icons = ['door', 'home', 'book', 'auto', 'train', 'stairs', 'goal']
const kinds = { classroom: 'book', hall: 'book', house: 'home', basti: 'home', 'basti-night': 'home', platform: 'train', road: 'door' }
const names = { classroom: 'Class', street: 'Street', basti: 'Room', 'basti-night': 'Room', rooftop: 'Roof', house: 'Ira', site: 'Building',
  junkyard: 'Kabaadi', office: 'Office', hall: 'Exam', road: 'Road', platform: 'Station', studio: 'News' }

/** Exits as map marks. Two exits at one spot share a mark: the first one wins. */
export function marksFor(exits) {
  const marks = []
  for (const { at, to, rides, stairs, mapLabel } of exits)
    if (at && !marks.some(mark => Math.hypot(mark.at[0] - at[0], mark.at[1] - at[1]) < .8))
      marks.push({ at, icon: rides ? 'auto' : stairs || to === 'rooftop' ? 'stairs' : kinds[to] ?? 'door', name: mapLabel ?? (rides ? 'Auto' : names[to] ?? '') })
  return marks
}

/** Where a spot lies on a map that turns with the player: right and down from the middle, held inside the rim. */
export function onMap([x, z], [px, pz], yaw, rim = Infinity) {
  const dx = x - px, dz = z - pz, sin = Math.sin(yaw), cos = Math.cos(yaw)
  const right = (dx * cos - dz * sin) * SCALE, down = -(dx * sin + dz * cos) * SCALE
  const far = Math.hypot(right, down), held = far > rim ? rim / far : 1
  return { x: right * held, y: down * held, inside: held === 1 }
}

// areas: one or more { walk, obstacles }. A spot is floor if any one of them leaves it
// clear, so where two roads meet neither paints a wall over the other.
function ground(areas, sharp) {
  const pad = 2, k = SCALE * sharp
  const x0 = Math.min(...areas.map(a => a.walk[0])), x1 = Math.max(...areas.map(a => a.walk[1]))
  const z0 = Math.min(...areas.map(a => a.walk[2])), z1 = Math.max(...areas.map(a => a.walk[3]))
  const canvas = () => {
    const sheet = document.createElement('canvas')
    sheet.width = Math.ceil((x1 - x0 + pad * 2) * k)
    sheet.height = Math.ceil((z1 - z0 + pad * 2) * k)
    const c = sheet.getContext('2d')
    c.setTransform(k, 0, 0, -k, (pad - x0) * k, (z1 + pad) * k) // metres, z upwards
    return [sheet, c]
  }
  const rect = ([a, b, d, e]) => [a, d, b - a, e - d]
  const [sheet, c] = canvas(), [part, p] = canvas()
  c.strokeStyle = '#5c2417'; c.lineWidth = .3
  for (const { walk } of areas) c.strokeRect(...rect(walk))
  c.fillStyle = '#a8492c'
  for (const { walk } of areas) c.fillRect(...rect(walk))
  p.fillStyle = '#e9c27c'
  for (const { walk, obstacles } of areas) {
    p.save(); p.setTransform(1, 0, 0, 1, 0, 0); p.clearRect(0, 0, part.width, part.height); p.restore()
    p.globalCompositeOperation = 'source-over'
    p.fillRect(...rect(walk))
    p.globalCompositeOperation = 'destination-out'
    for (const [x, z, w, d] of obstacles) p.fillRect(x - w / 2, z - d / 2, w, d)
    c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(part, 0, 0); c.restore()
  }
  return { sheet, x: x0 - pad, z: z1 + pad, sharp }
}

/** The wet edge: a wave that is pushed by turning and running, swings back and settles. push is radians a frame. */
export function slosh(state, push, dt) {
  state.speed += (-state.lean * 90 - state.speed * 5) * dt + push * 9
  state.lean = Math.max(-1, Math.min(1, state.lean + state.speed * dt))
  state.time += dt * (1 + Math.min(3, Math.abs(state.speed)))
  return state
}

/** How deep the liquid stands at an angle of the rim, in css pixels. */
const depth = (angle, { lean, time }, still) => still ? 5 :
  5 + lean * 9 * Math.sin(angle) + (1 + Math.abs(lean) * 2.4) * (Math.sin(angle * 5 + time * 1.7) + .6 * Math.sin(angle * 8 - time * 2.3))

/** Painted once, like the back of a truck: a brass ring, marigolds and leaves. */
function rim(c, r) {
  const ring = (radius, width, colour) => { c.strokeStyle = colour; c.lineWidth = width; c.beginPath(); c.arc(0, 0, radius, 0, 7); c.stroke() }
  ring(r - 6, 12, '#7c1f2d')
  ring(r - 1, 2, '#e8b04a')
  ring(r - 12, 2, '#e8b04a')
  for (let i = 0; i < 32; i++) {
    c.save()
    c.rotate(i * Math.PI / 16)
    c.translate(0, -(r - 6.5))
    if (i % 2) { c.fillStyle = '#2f9c8a'; c.beginPath(); c.ellipse(0, 0, 4.2, 1.9, 0, 0, 7); c.fill() }
    else {
      c.fillStyle = i % 4 ? '#f3e3bd' : '#f59a23'
      for (let p = 0; p < 6; p++) { c.beginPath(); c.arc(Math.cos(p * 1.047) * 2, Math.sin(p * 1.047) * 2, 1.5, 0, 7); c.fill() }
      c.fillStyle = '#7c1f2d'; c.beginPath(); c.arc(0, 0, 1.1, 0, 7); c.fill()
    }
    c.restore()
  }
}

/** What the map shows of one storey: its own walls, and only the doors that open on it. People and Ghar are on the ground. */
export function storeyMap({ map, exits, home, floors }, level = 0) {
  const here = floors ? exits.filter(exit => (exit.floor ?? 0) === level) : exits
  return { bounds: level ? floors[level] : map, marks: [...home && !level ? [{ at: home, icon: 'home', name: 'Ghar' }] : [], ...marksFor(here)] }
}

/** A small map in the corner that turns with the player. update(goal, hidden, level) once a frame; goal is [x, z] or nothing. */
export function mountMinimap({ camera, map, exits, people = [], title = '', home = null, titleAt, seat, floors, mapAt }) {
  const box = document.createElement('aside')
  box.id = 'minimap'
  box.hidden = true
  box.setAttribute('aria-hidden', 'true') // the objective card already says the same in words
  const canvas = document.createElement('canvas'), label = document.createElement('b')
  label.textContent = title
  box.append(canvas, label)
  document.body.append(box)
  const sharp = Math.min(2, Math.max(1, devicePixelRatio || 1)), r = SIZE / 2, inner = r - 13
  canvas.width = canvas.height = SIZE * sharp
  const c = canvas.getContext('2d'), storeys = []
  const nearbyMaps = new WeakMap()
  const frame = document.createElement('canvas')
  frame.width = frame.height = SIZE * sharp
  const f = frame.getContext('2d')
  f.setTransform(sharp, 0, 0, sharp, r * sharp, r * sharp)
  rim(f, r)
  const sheet = new Image()
  sheet.src = (import.meta.env?.BASE_URL ?? './') + 'map-icons.webp'

  const badge = ({ x, y }, icon, name, size) => {
    if (sheet.complete && sheet.naturalWidth) c.drawImage(sheet, icons.indexOf(icon) * 128, 0, 128, 128, x - size, y - size, size * 2, size * 2)
    if (!name) return
    c.lineWidth = 3; c.strokeStyle = '#2a140ce6'; c.fillStyle = '#fff3d6'
    c.strokeText(name, x, y + size + 5); c.fillText(name, x, y + size + 5)
  }

  const wave = { lean: 0, speed: 0, time: 0 }, still = matchMedia('(prefers-reduced-motion:reduce)').matches
  let last, lastYaw, lastAt
  const liquid = () => {
    const shore = grow => {
      c.beginPath()
      for (let i = 0; i <= 72; i++) {
        const a = i * Math.PI / 36, d = inner - Math.max(1.5, depth(a, wave, still) + grow)
        c[i ? 'lineTo' : 'moveTo'](Math.cos(a) * d, Math.sin(a) * d)
      }
      c.closePath()
    }
    shore(0)
    c.arc(0, 0, inner + 2, 0, 7, true)
    const tea = c.createLinearGradient(-inner, -inner, inner, inner)
    tea.addColorStop(0, '#ffcf70e0'); tea.addColorStop(.5, '#f08a24d0'); tea.addColorStop(1, '#a8323ae0')
    c.fillStyle = tea; c.fill('evenodd')
    shore(0); c.strokeStyle = '#fff4d8d9'; c.lineWidth = 1.4; c.stroke()
    shore(2.6); c.strokeStyle = '#7c1f2d55'; c.lineWidth = 2.4; c.stroke()
    // Light on the glass: one broad shine that slides against the turn, and its small answer below.
    const slide = wave.lean * .5
    c.lineCap = 'round'
    c.strokeStyle = '#ffffff9c'; c.lineWidth = 3.5; c.beginPath(); c.arc(0, 0, inner - 7, -2.5 - slide, -1.75 - slide); c.stroke()
    c.strokeStyle = '#ffffff66'; c.lineWidth = 2; c.beginPath(); c.arc(0, 0, inner - 6, .75 - slide, 1.05 - slide); c.stroke()
  }

  return (goal, hidden, level = 0) => {
    if (box.hidden !== hidden) box.hidden = hidden
    if (hidden) return
    if (!storeys[level]) {
      const { bounds, marks } = storeyMap({ map, exits, home, floors }, level)
      storeys[level] = { land: ground([bounds], sharp), marks }
    }
    const at = [camera.position.x, camera.position.z], yaw = camera.rotation.y
    let { land } = storeys[level]
    const { marks } = storeys[level]
    const area = level === 0 && mapAt?.(...at)
    if (area) {
      if (!nearbyMaps.has(area)) nearbyMaps.set(area, ground(area, sharp))
      land = nearbyMaps.get(area)
    }
    const locationTitle = titleAt?.(at) ?? title
    if (label.textContent !== locationTitle) label.textContent = locationTitle
    const now = performance.now(), dt = Math.min(.05, (now - (last ?? now)) / 1000)
    const turn = lastAt ? Math.atan2(Math.sin(yaw - lastYaw), Math.cos(yaw - lastYaw)) : 0
    const step = lastAt ? Math.min(.2, Math.hypot(at[0] - lastAt[0], at[1] - lastAt[1])) : 0
    if (!still) slosh(wave, turn + step * .12 * Math.sin(now / 160), dt)
    last = now; lastYaw = yaw; lastAt = at
    c.setTransform(sharp, 0, 0, sharp, r * sharp, r * sharp)
    c.clearRect(-r, -r, SIZE, SIZE)
    c.save()
    c.beginPath(); c.arc(0, 0, inner, 0, 7); c.clip()
    c.fillStyle = '#3a1a1280'; c.fillRect(-r, -r, SIZE, SIZE)
    c.save()
    c.rotate(-yaw)
    c.globalAlpha = .84 // glass: the game shows through
    c.drawImage(land.sheet, (land.x - at[0]) * SCALE, (at[1] - land.z) * SCALE, land.sheet.width / sharp, land.sheet.height / sharp)
    c.restore()
    for (const { root, part } of level ? [] : people) {
      const spot = onMap([root.position.x, root.position.z], at, yaw, inner + 4)
      if (!spot.inside) continue
      c.fillStyle = /guard|goon/.test(part.person) ? '#d5273a' : '#1f9d8b'; c.strokeStyle = '#fff3d6'; c.lineWidth = 1.2
      c.beginPath(); c.arc(spot.x, spot.y, 3.2, 0, 7); c.fill(); c.stroke()
    }
    if (goal) { // rings spreading on the water
      const spot = onMap(goal, at, yaw, inner - 12)
      for (const lag of still ? [0] : [0, .5]) {
        const t = still ? .4 : (now / 1800 + lag) % 1
        c.strokeStyle = `rgb(255 246 222 / ${(1 - t) * .9})`; c.lineWidth = 2.2 * (1 - t) + .4
        c.beginPath(); c.arc(spot.x, spot.y, 9 + t * 20, 0, 7); c.stroke()
      }
    }
    liquid()
    c.restore()
    c.font = "600 10px 'Hind',sans-serif"; c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round'
    const placed = []
    let aimed = false
    for (const mark of marks) {
      const spot = onMap(mark.at, at, yaw, inner - 12), here = goal && Math.hypot(mark.at[0] - goal[0], mark.at[1] - goal[1]) < .8
      // Doors side by side stand side by side on the map too.
      for (const other of placed) if (Math.hypot(other.x - spot.x, other.y - spot.y) < 25) spot.x = other.x + (spot.x < other.x ? -27 : 27)
      const far = Math.hypot(spot.x, spot.y)
      if (far > inner - 12) { spot.x *= (inner - 12) / far; spot.y *= (inner - 12) / far }
      placed.push(spot)
      aimed ||= here
      badge(spot, mark.icon, spot.inside && spot.y < inner - 28 ? mark.name : '', here ? 15 : spot.inside ? 12.5 : 10)
    }
    if (goal && !aimed) {
      const spot = onMap(goal, at, yaw, inner - 12)
      if (seat && goal === seat.approach) {
        const { x, y, inside } = spot
        c.fillStyle = INK
        c.beginPath(); c.arc(x, y, 14, 0, 2 * Math.PI); c.fill()
        badge(spot, 'goal', '', 13)
        if (!inside) {
          c.save(); c.translate(x, y); c.rotate(Math.atan2(y, x))
          c.fillStyle = '#fff3d6'; c.strokeStyle = INK; c.lineWidth = 2
          c.beginPath(); c.moveTo(8, -6); c.lineTo(17, 0); c.lineTo(8, 6); c.closePath()
          c.stroke(); c.fill(); c.restore()
        }
        // Keep the label inside the rim as the map rotates.
        c.font = "700 12px 'Hind',sans-serif"
        const tx = x * .68, ty = y + (y > 0 ? -21 : 21)
        c.fillStyle = INK; c.fillRect(tx - 24, ty - 8, 48, 16)
        c.fillStyle = '#ffdc75'; c.fillText('Seat ' + seat.number, tx, ty + 1)
      } else badge(spot, 'goal', '', 15)
    }
    c.fillStyle = '#fff'; c.strokeStyle = INK; c.lineWidth = 2
    c.beginPath(); c.moveTo(0, -9); c.lineTo(6.5, 7); c.lineTo(0, 3.5); c.lineTo(-6.5, 7); c.closePath(); c.stroke(); c.fill()
    c.drawImage(frame, -r, -r, SIZE, SIZE)
    // North is +z, as in directions.js; "u" for uttar.
    const nx = -Math.sin(yaw) * (r - 9), ny = -Math.cos(yaw) * (r - 9)
    c.fillStyle = '#ffce5c'; c.strokeStyle = INK; c.lineWidth = 1.5
    c.beginPath(); c.arc(nx, ny, 8.5, 0, 7); c.fill(); c.stroke()
    c.fillStyle = '#7c1f2d'; c.font = "700 12px 'Hind',sans-serif"; c.fillText('उ', nx, ny + 1.5)
  }
}
