import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { shoulderView } from '../src/chase-camera.js'
import { chapterAccess } from '../src/city-route.js'
import { coachingBounds, extendCoachingStreet } from '../src/coaching-interior.js'
import { extendCoachingStairs, openStairBounds } from '../src/coaching-stairs.js'
import { joins, mover } from '../src/joins.js'
import { buildKabadiRoad, kabadiHeight, kabadiObstacles, stationOrigin, walk as roadWalk } from '../src/kabadi-road.js'
import { arrivalSpawn, canWalk, decodeExterior } from '../src/place.js'
import { crossingArrival, crossingAt, crossings, crossingURL } from '../src/upper-crossing.js'
import { extendUpperLane, extendUpperStreet, openUpperLaneBounds, upperLaneHeight } from '../src/upper-lane.js'
import { restoreVijayStairs } from '../src/vijay-stairs.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))
const load = name => decodeExterior(JSON.parse(read(name + '.json')), new Uint8Array(read(name + '.bin')).buffer)

// The street side as tests/upper-lane.test.js builds it, lane closed at its north end.
const join = { host: 'street', ...joins.street }, move = mover(join)
const lane = load('basti')
restoreVijayStairs(lane)
for (const part of lane.parts) Object.assign(part, { positions: move.positions(part.positions), cuts: join.trim })
const street = load('exterior')
extendCoachingStreet(street)
extendCoachingStairs(street)
for (const part of street.parts) part.cuts = [...part.cuts ?? [], ...join.open]
extendUpperLane(lane)
extendUpperStreet(street)
const data = { ...street, join, walk: join.walk, obstacles: [...street.obstacles, ...lane.obstacles.map(move.box), ...join.blocks] }
coachingBounds(data)
openStairBounds(data)
assert.equal(openUpperLaneBounds(data), true)

// The road side: Kabadi Road without 'upper', walked in Station Road's own metres.
const [ox, , oz] = stationOrigin
// buildKabadiRoad answers in street metres, so its parts move to the station's frame as the walk and blocks do.
const station = mover({ turn: 0, at: [-ox, 0, -oz] })
const roadParts = buildKabadiRoad(load('road').parts).map(part => ({ ...part, positions: station.positions(part.positions) }))
const local = ([x0, x1, z0, z1]) => [x0 - ox, x1 - ox, z0 - oz, z1 - oz]
const blocks = kabadiObstacles().map(([x, z, w, d]) => [x - ox, z - oz, w, d])

const sides = {
  street: { open: (x, z) => canWalk(x, z, data.walk, data.obstacles), height: upperLaneHeight, parts: [...lane.parts, ...street.parts], origin: [0, 0] },
  road: { open: (x, z) => canWalk(x, z, local(roadWalk), blocks), height: (x, z) => kabadiHeight(x + ox, z + oz), parts: roadParts, origin: [ox, oz] }
}

const gates = (finished = [], extra = {}) => {
  const done = id => finished.includes(id)
  return { done, access: chapterAccess({}, done), ...extra }
}
const day = gates()
const href = 'http://game/index.html?scene=street&levels=1&resume=abc&meet=ira'
const heading = side => side === 'street' ? 0 : Math.PI

// Is there a surface within reach, straight ahead at this height? Checks only triangles that span the ray.
function wallAhead(parts, [x, y, z], dir, reach) {
  return parts.some(({ positions: p, indices }) => {
    for (let i = 0; i < indices.length; i += 3) {
      const [a, b, c] = [0, 1, 2].map(k => indices[i + k] * 3)
      const side = (s, t) => (p[t] - p[s]) * (y - p[s + 1]) - (p[t + 1] - p[s + 1]) * (x - p[s])
      const u = side(a, b), v = side(b, c), w = side(c, a)
      if (!((u > 0 && v > 0 && w > 0) || (u < 0 && v < 0 && w < 0))) continue
      const depth = (p[a + 2] * v + p[b + 2] * w + p[c + 2] * u) / (u + v + w), t = (depth - z) * dir
      if (t > 0 && t <= reach) return true
    }
    return false
  })
}

for (const from of ['street', 'road']) test(`${from}: walk up to a solid, drawn end and cross to the other floor`, () => {
  const side = sides[from], there = sides[crossings[from].to], ahead = crossings[from].ahead
  for (const x of [-45.05, -44.6, -43.9, -43.2, -42.75]) {
    // walk forward in 2 cm steps from well short of the end until blocked
    let z = 28.1 - ahead * 2.5 - side.origin[1]
    const lx = x - side.origin[0]
    assert.ok(side.open(lx, z), `${from}: start blocked at ${x}`)
    while (side.open(lx, z + ahead * .02)) z += ahead * .02
    const offer = crossingAt({ scene: from, at: [lx, z], ...day })
    assert.ok(offer, `${from}: no offer where walking stops, z ${z + side.origin[1]}`)
    assert.ok(Math.abs(side.height(lx, z) - 3.41) < 1e-9)
    assert.ok(Math.hypot(offer.point[0] - lx, offer.point[2] - z) <= 1.5, 'within interaction reach')
    for (const eye of [.3, 1.2, 1.9]) assert.ok(wallAhead(side.parts, [lx, 3.41 + eye, z], ahead, 1), `${from}: see-through end at ${x}, ${eye}`)

    const url = crossingURL(href, { scene: from, at: [lx, z], yaw: heading(from) + .2, ...day })
    const params = new URL(url).searchParams, to = crossings[from].to
    assert.equal(params.get('scene'), to)
    assert.equal(params.get('levels'), '1')
    assert.equal(params.get('resume'), null)
    assert.equal(params.get('meet'), null)
    assert.equal(arrivalSpawn(params, to), undefined, 'the door registry ignores a crossing')
    const [ax, az, yaw] = crossingArrival(params, to, day)
    assert.ok(there.open(ax, az), `${to}: arrival blocked at ${ax}, ${az}`)
    assert.ok(Math.abs(there.height(ax, az) - 3.41) < 1e-9)
    assert.ok(Math.abs(ax + there.origin[0] - x) < .006, 'same place across the lane')
    assert.ok(Math.abs(yaw - heading(from) - .2) < .001)
    // no bounce: facing away from the end just arrived through, and forward is clear
    assert.equal(crossingURL(href, { scene: to, at: [ax, az], yaw, ...day }), null)
    assert.ok(there.open(ax, az + ahead * 1.5))
  }
})

test('no offer away from the end, off the ground floor, while busy, or from other places', () => {
  const base = { scene: 'street', at: [-43.9, 27.3], ...day }
  assert.ok(crossingAt(base))
  for (const change of [{ at: [-43.9, 26] }, { at: [-41, 27.3] }, { at: [-43.9, 8.8] }, { floor: 1 }, { busy: true },
    { scene: 'classroom' }, { scene: 'platform' }, { scene: 'basti' }, { scene: 'constructor' }, { scene: 'road' }])
    assert.equal(crossingAt({ ...base, ...change }), null, JSON.stringify(change))
  assert.equal(crossingURL(href, { ...base, yaw: Math.PI }), null, 'back to the wall')
  assert.equal(crossingURL(href, { ...base, yaw: NaN }), null)
})

test('closed once the story joins the lane no longer, and the demo keeps it for exploring', () => {
  const after = gates(['office']), at = { street: [-43.9, 27.3], road: [-43.9 - ox, 28.8 - oz] }
  for (const [scene, spot] of Object.entries(at)) {
    assert.equal(crossingAt({ scene, at: spot, ...after }), null)
    assert.ok(crossingAt({ scene, at: spot, ...after, demo: true }))
    assert.equal(crossingAt({ scene, at: spot, ...day, access: { ...day.access, basti: 'locked' } }), null)
    assert.equal(crossingAt({ scene, at: spot, ...day, access: { ...day.access, road: 'locked' } }), null)
  }
  const params = new URLSearchParams({ via: 'upper-lane:street:0.00:0.000' })
  assert.equal(crossingArrival(params, 'road', after), undefined)
})

test('only a well-formed crossing into the matching scene moves the spawn', () => {
  const arrive = (via, scene = 'road') => crossingArrival(new URLSearchParams(via === null ? {} : { via }), scene, day)
  assert.ok(arrive('upper-lane:street:0.00:0.000'))
  for (const via of [null, '', 'road:0', 'upper-lane', 'upper-lane:street:0:0:0', 'upper-lane:studio:0:0', 'upper-lane:__proto__:0:0',
    'upper-lane:street:1e9:0', 'upper-lane:street:NaN:0', 'upper-lane:street:0:Infinity', 'upper-lane:street:0:3.142', 'upper-lane:road:0:3.142'])
    assert.equal(arrive(via), undefined, String(via))
  assert.equal(arrive('upper-lane:street:0:0', 'street'), undefined)
  // a hand-typed offset is held inside the lane
  for (const offset of ['99', '-99']) {
    const [x, z] = arrive(`upper-lane:street:${offset}:0`)
    assert.ok(sides.road.open(x, z))
  }
})

for (const from of ['street', 'road']) test(`${from}: Kabir is on screen on arrival, and walking back offers the way again`, () => {
  const to = crossings[from].to, there = sides[to], back = crossings[to].ahead
  const place = { parts: there.parts, walk: to === 'road' ? local(roadWalk) : data.walk, join: to === 'road' ? undefined : join, floors: [] }
  place.floors = [{ y: 3.41, walk: place.walk }]
  for (const x of [-45.05, -43.9, -42.75]) for (const turn of [-.3, 0, .3]) {
    const url = new URL(crossingURL(href, { scene: from, at: [x - sides[from].origin[0], (from === 'street' ? 27.4 : 28.9) - sides[from].origin[1]], yaw: heading(from), ...day }))
    url.searchParams.set('via', url.searchParams.get('via').replace(/[^:]+$/, (heading(from) + turn).toFixed(3)))
    const [ax, az, yaw] = crossingArrival(url.searchParams, to, day)
    const view = { position: { set() {} }, rotation: { set() {} } }
    const shown = shoulderView(view, place)({ position: { x: ax, y: 3.41 + 1.6, z: az }, rotation: { x: 0, y: yaw } }, { kind: 'idle', height: 0, rise: 0, crouch: 0 }, 1)
    assert.ok(shown, `${to}: camera too close to show Kabir at ${x}, turned ${turn}`)
    // a few steps back towards the gate brings the prompt again
    let z = az
    while (!crossingAt({ scene: to, at: [ax, z], ...day }) && there.open(ax, z + back * .02)) z += back * .02
    assert.ok(crossingAt({ scene: to, at: [ax, z], ...day }) && Math.abs(z - az) < 1.5, `${to}: no offer walking back`)
  }
})
