import rooftop from '../tools/places/rooftop-effects.json' with { type: 'json' }
import house from '../tools/places/house-effects.json' with { type: 'json' }
import hall from '../tools/places/hall-effects.json' with { type: 'json' }

// at is where the player stands to use an exit. An exit with rides: true opens the list of places that have a ride.
// spawn on an exit is where the player appears in the next place. Without one, that place's own spawn is used.
// props are loose models a mission can pick up. Effects are described in qa/graphics/README.md.
// soon: the place is not baked yet. It opens at ?scene=<name> for its builder, but no door or auto leads there.
// To open it to the player, ship public/<prefix>.json and delete that one line.
const fromAuto = [5.2, -16.6, .25]

export const places = {
  classroom: {
    prefix: null,
    exposure: null,
    exits: [{ at: [4.88, 4.65], label: 'Go outside', to: 'street', spawn: [-9, -21, .42] }]
  },
  street: {
    prefix: 'exterior',
    exposure: 2.2,
    exits: [
      { at: [-1.4, -10.9], label: 'Enter classroom', to: 'classroom', spawn: [4.34, 4.65, -Math.PI / 2] },
      { at: [6.6, -14.6], label: 'Take an auto', rides: true },
      { at: [6.6, -12.2], label: 'Take an auto', rides: true },
      { at: [-21.2, -12], label: 'Walk into the lane', to: 'basti' }
    ],
    effects: {
      sky: { mood: 'morning', level: 1.35 },
      sun: { to: [-.0995, -.6624, .7425], colour: [2.6, 2.1, 1.5] },
      haze: { colour: [.5, .49, .47], density: .0021, base: 0, height: 100, sun: [.4, .3, .17] },
      surfaces: {
        ground: { kind: 'tar', metres: .5, depth: .5, gloss: .25, fade: 9 },
        shopfront: { kind: 'plaster', metres: .6, depth: .35, gloss: .1, fade: 12 },
        upper: { kind: 'plaster', metres: .8, depth: .35, gloss: .1, fade: 18 },
        rows: { kind: 'plaster', metres: .8, depth: .35, gloss: .1, fade: 18 },
        vehicles: { kind: 'metal', metres: .5, depth: .06, gloss: .8, fade: 14, areas: [[-3.2, -13.4, 2.4, 1.6]] }
      },
      water: {
        part: 'ground', height: 0, roughness: .1, strength: 1, cool: true,
        pools: [[-12.2, -18.75, 1.4, .8], [9.6, -24.3, 1.6, .8], [1.1, -12.75, 3.6, .55], [-18.6, -12.7, 2.4, .5], [16.6, -12.8, 2.7, .5], [-6.5, -20.4, 1.5, .6]]
      },
      motes: [
        { kind: 'dust', at: [-6, 1.6, -15], box: [12, 3, 7], count: 260, colour: [.9, .75, .5] },
        { kind: 'litter', at: [0, 0, -13.5], box: [40, .12, 2.4], count: 22, colour: [1, 1, 1] }
      ],
      sway: [
        { part: 'props', from: [-14.6, 5.5, -12.7], to: [33.1, 8.2, -12.5], hold: 'ends', amount: .035 },
        { part: 'props', from: [-19.5, 2.2, -11.4], to: [-15.8, 2.75, -9], hold: 'edges', amount: .03 },
        { part: 'upper', from: [-11.8, 6.6, -7.6], to: [11.8, 7.2, -7.3], hold: 'top', amount: .03 }
      ],
      people: 1.5,
      look: { globalSaturation: 4, highlightsHue: 32, highlightsDensity: 14 }
    }
  },
  junkyard: {
    prefix: 'junkyard',
    exposure: 2,
    ride: { label: 'Junkyard', note: 'Behind the rail sheds' },
    exits: [{ at: [0, -11.25], label: 'Leave the yard', to: 'street', spawn: fromAuto }],
    props: [
      { name: 'bag', file: 'junkyard-bag.glb', at: [0, .006, 10.48], yaw: .08, shadow: [1.7, .9] },
      { name: 'handcart', file: 'junkyard-handcart.glb', at: [8.95, .002, 2.31], yaw: .78, shadow: [2.4, 1.3] }
    ],
    effects: {
      sky: { mood: 'dusk', level: .4 },
      sun: { to: [.9, -.27, .46], colour: [2.4, 1.2, .5] },
      haze: { colour: [.3, .22, .19], density: .006, start: 9, base: 0, height: 9, sun: [.75, .38, .15] },
      lamps: [[-13.3, 2.02, -8.1], [-10.3, 1.95, -7.3], [-2.55, 3.1, -5.3], [-3.95, 2.55, 1.25], [-3.69, 2.49, 5.28], [.23, 2.48, 10.3]]
        .map(at => ({ at, colour: [1, .55, .24], strength: at[2] > 5 ? .005 : .014, reach: 2.5, flicker: 'bulb' })),
      surfaces: {
        ground: { kind: 'tar', metres: .7, depth: .7, gloss: .1, fade: 9 },
        yard: { kind: 'metal', metres: .5, depth: .1, gloss: .15, fade: 12 },
        fence: { kind: 'metal', metres: .8, depth: .1, gloss: .15, fade: 12 },
        shelter: { kind: 'plaster', metres: .6, depth: .25, gloss: .1, fade: 12 }
      },
      water: {
        part: 'ground', height: 0, roughness: .12, cool: true, edge: .1,
        pools: [[-2.75, -6.3, 1.5, .9], [1.3, .75, 1.7, .7], [7.9, -9.7, 1.7, .9], [9.4, -1.4, .9, 1.5], [-1.1, -11, 1.3, .7], [-3.6, -2.9, .9, 1.5], [8.9, 8.9, 1.1, 1.8], [-12.6, 1, 1.5, .8]]
      },
      motes: [
        { kind: 'dust', at: [0, 1.6, 0], box: [24, 3, 20], count: 900, colour: [1, .6, .3] },
        { kind: 'insects', at: [-2.55, 3.05, -5.3], box: [.9, .7, .9], count: 14, colour: [1.6, 1, .5] },
        { kind: 'insects', at: [-3.69, 2.45, 5.28], box: [.8, .6, .8], count: 10, colour: [1.6, 1, .5] },
        { kind: 'litter', at: [0, .01, -5], box: [18, .15, 9], count: 14, colour: [.6, .45, .35] }
      ],
      adapt: 2.2,
      people: 1,
      look: { globalSaturation: -6, highlightsHue: 30, highlightsDensity: 30, shadowsHue: 255, shadowsDensity: 8 }
    }
  },
  site: {
    prefix: 'site',
    exposure: 2.2,
    ride: { label: 'Unfinished building', note: 'Third floor, no lift, no walls' },
    exits: [{ at: [5.96, -7.36], label: 'Leave the building', to: 'street', spawn: fromAuto }],
    effects: {
      sky: { mood: 'night', level: .3, tint: [.4, .6, 1], dome: true },
      sun: { to: [-4, -7, -15], colour: [.1, .15, .25] },
      haze: { colour: [.035, .035, .05], density: .006, start: 7, base: 0, height: 20 },
      lamps: [
        { at: [-1.2, 2.47, 3.68], colour: [1, .6, .29], strength: .028, reach: 3, flicker: 'bulb' },
        { at: [3.25, 2.86, -4.3], colour: [.72, .9, 1], strength: .01, reach: 2.4, flicker: 'tube' }
      ],
      surfaces: {
        structure: { kind: 'plaster', metres: .6, depth: .5, gloss: .1, fade: 10 },
        infill: { kind: 'plaster', metres: .4, depth: .4, gloss: 0, fade: 8 },
        ground: { kind: 'tar', metres: .8, depth: .5, gloss: .1, fade: 8 }
      },
      water: {
        part: 'ground', height: 0, roughness: .1, cool: true, edge: .05,
        pools: [[1.55, 1.3, 1.9, 1], [-2.2, -2.55, 1.7, .8], [5.1, 5.6, 2, 1.1], [4.6, -4.7, 1.1, .7], [-.2, 6.6, 1.7, .6], [-6.6, .3, 1.2, .7]]
      },
      motes: [
        { kind: 'insects', at: [-1.2, 2.5, 3.68], box: [.9, .7, .9], count: 18, colour: [1.5, 1, .55] },
        { kind: 'dust', at: [-1.2, 1.7, 3], box: [4, 2.4, 4], count: 140, colour: [.7, .42, .2] }
      ],
      adapt: 2,
      people: 1,
      look: { highlightsHue: 30, highlightsDensity: 24, shadowsHue: 222, shadowsDensity: 24, contrast: 1.14 }
    }
  },
  basti: {
    prefix: 'basti',
    exposure: 2.3,
    exits: [{ at: [-11.5, 0], label: 'Walk to the main road', to: 'street', spawn: [-20.6, -12, 1.65] }],
    effects: {
      sky: { mood: 'morning', level: 1.2, tint: [1.1, .96, .82] },
      sun: { to: [.695, -.53, .486], colour: [2.6, 1.9, 1.2] },
      haze: { colour: [.5, .42, .33], density: .005, start: 6, base: 0, height: 12, sun: [.45, .3, .15] },
      lamps: [[-.56, 2.19, 3.2], [-7.16, 2.2, 1.95]]
        .map(at => ({ at, colour: [1, .7, .4], strength: .006, reach: 1.6, flicker: 'bulb' })),
      surfaces: { ground: { kind: 'tar', metres: .5, depth: .4, gloss: .12, fade: 7 } },
      water: { part: 'ground', height: 0, roughness: .1, cool: true, edge: .06, pools: [[1.86, -1.2, .9, .6], [.04, -1.2, .5, .6], [-2.98, -.8, .5, .45], [-7.77, -.45, .6, .4], [-11.7, -.8, .7, .7], [2.76, .35, .5, .35], [1.7, 1.55, .7, .35], [3.27, 4.6, .5, .5]] },
      motes: [
        { kind: 'dust', at: [-5, 1.7, 0], box: [13, 3, 2.4], count: 320, colour: [1, .75, .45] },
        { kind: 'dust', at: [2.4, 1.7, 5], box: [3, 3, 7], count: 120, colour: [1, .75, .45] },
        { kind: 'insects', at: [-7.16, 2.15, 1.95], box: [.6, .5, .6], count: 8, colour: [1.2, .8, .4] },
        { kind: 'litter', at: [-5, .01, 0], box: [12, .12, 1.6], count: 8, colour: [1, .9, .75] }
      ],
      sway: [
        { part: 'lane', from: [-5.65, 2.6, -1.2], to: [-4.95, 3.97, 1.3], hold: 'top', amount: .05 },
        { part: 'lane', from: [-9.3, 2.8, -1.25], to: [-8.6, 4.12, 1.1], hold: 'top', amount: .05 },
        { part: 'lane', from: [-12.95, 3, -1.25], to: [-12.25, 4.36, 1.1], hold: 'top', amount: .05 },
        { part: 'lane', from: [-2.3, 3, -1.25], to: [-1.7, 4.35, 1.25], hold: 'top', amount: .04 },
        { part: 'lane', from: [1.2, 2.8, 4.25], to: [4.05, 4.2, 4.95], hold: 'top', amount: .05 }
      ],
      people: 1.4,
      look: { globalSaturation: 4, highlightsHue: 34, highlightsDensity: 20 }
    }
  },
  office: {
    prefix: 'office',
    exposure: 1.6,
    ride: { label: 'Exam office', note: 'Night shift. Bring your own form' },
    exits: [{ at: [-14.3, 0], label: 'Leave the office', to: 'street', spawn: fromAuto }],
    effects: {
      sky: { mood: 'night', level: .22, tint: [.3, .5, 1] },
      lamps: [[-6.6, 0], [-.6, 0, 1], [8.3, 0], [-11.5, 2.3], [-5.2, -6.2], [9.6, -8.4], [9.85, 8.35]]
        .map(([x, z, tired]) => ({ at: [x, 2.8, z], colour: tired ? [1, .84, .64] : [.74, .95, .95], strength: .007, reach: 2.6, ...(tired && { flicker: 'tube' }) }))
        .concat({ at: [1.7, 2.2, 5.9], colour: [1, .6, .3], strength: .01, reach: 2.6, flicker: 'bulb' }),
      shafts: [2, 8.7, 12.7].map(x => ({ at: [x, 1.75, -12], into: [0, 1], size: [1.4, 1.2], to: [-2.2, -3.25, 5.1], length: 2.6, colour: [1, .5, .16], strength: .04 })),
      surfaces: {
        walls: { kind: 'plaster', metres: .7, depth: .3, gloss: .1, fade: 10 },
        furniture: { kind: 'metal', metres: .5, depth: .1, gloss: .1, fade: 8 },
        copier: { kind: 'metal', metres: .3, depth: .03, gloss: .3, fade: 6 }
      },
      water: { part: 'ground', height: 0, roughness: .42, strength: .55, ripple: 0, pools: [[0, 0, 40, 40]] },
      motes: [
        { kind: 'insects', at: [1.7, 2.2, 5.9], box: [.6, .5, .6], count: 8, colour: [1.2, .8, .4] },
        { kind: 'dust', at: [-6.6, 1.8, 0], box: [3, 2, 2], count: 60, colour: [.35, .4, .4] },
        { kind: 'dust', at: [8.3, 1.8, 0], box: [3, 2, 2], count: 60, colour: [.35, .4, .4] }
      ],
      adapt: 1.5,
      people: .8,
      look: { globalSaturation: -10, highlightsHue: 95, highlightsDensity: 14, shadowsHue: 150, shadowsDensity: 16, contrast: 1.12 }
    }
  },
  // The builders of the next three keep their own numbers in tools/places/<name>-effects.json.
  rooftop: {
    soon: true,
    prefix: rooftop.prefix,
    exposure: rooftop.exposure,
    exits: [{ at: rooftop.exit, label: rooftop.exitLabel, to: 'street', spawn: [.9, -12.2, Math.PI] }],
    effects: rooftop.effects
  },
  house: {
    soon: true,
    prefix: house.prefix,
    exposure: house.exposure,
    ride: { label: 'Ira’s house', note: 'Shoes off, best manners on' },
    exits: [{ ...house.exits[0], to: 'street', spawn: fromAuto }],
    effects: { ...house.effects, fans: [house.fan] }
  },
  hall: {
    soon: true,
    prefix: hall.prefix,
    exposure: hall.exposure,
    ride: { label: 'Exam hall', note: 'Pen, admit card, straight face' },
    exits: [{ ...hall.exits[0], to: 'street', spawn: fromAuto }],
    effects: { ...hall.effects, fans: hall.fanRotors }
  }
}

/** The places an auto can go to. allowed limits the list to those names, null means all of them. */
export const ridesFrom = (allowed = null, registry = places) => Object.entries(registry)
  .filter(([name, place]) => place.ride && !place.soon && (!allowed || allowed.includes(name)))
  .map(([name, { ride }]) => ({ to: name, ...ride }))

export function sceneName(search, registry = places) {
  const name = new URLSearchParams(search).get('scene')
  return Object.hasOwn(registry, name) ? name : 'classroom'
}

export function nearestExit(exits, x, z) {
  let nearest = null
  let distance = 1.5
  for (const exit of exits) {
    const gap = Math.hypot(x - exit.at[0], z - exit.at[1])
    if (gap >= distance) continue
    nearest = exit
    distance = gap
  }
  return nearest
}

export function arrivalSpawn(params, name, registry = places) {
  const route = params.get('via')
  if (route === null) return
  const separator = route.lastIndexOf(':')
  if (separator < 0) return
  const from = route.slice(0, separator)
  const index = route.slice(separator + 1)
  if (!Object.hasOwn(registry, from) || !/^\d+$/.test(index)) return
  const exit = registry[from].exits[Number(index)]
  if (exit?.to === name) return exit.spawn
}

export function canWalk(x, z, [minX, maxX, minZ, maxZ], obstacles) {
  return x > minX && x < maxX && z > minZ && z < maxZ &&
    obstacles.every(([a, b, w, d]) => Math.abs(x-a)>w/2+.22 || Math.abs(z-b)>d/2+.22)
}

const numbers = (size, min = -Infinity, max = Infinity) => v =>
  Array.isArray(v) && v.length === size && v.every(n => Number.isFinite(n) && n >= min && n <= max)
const number = (min, max) => v => Number.isFinite(v) && v >= min && v <= max
const oneOf = (...names) => v => names.includes(v)
const list = (check, max) => v => Array.isArray(v) && v.length > 0 && v.length <= max && v.every(check)
const flag = v => typeof v === 'boolean'
const word = v => typeof v === 'string' && v.length > 0
const shape = (needed, optional = {}) => v => v !== null && typeof v === 'object' && !Array.isArray(v) &&
  Object.keys(needed).every(key => Object.hasOwn(v, key)) &&
  Object.entries(v).every(([key, value]) => (Object.hasOwn(needed, key) ? needed[key] : Object.hasOwn(optional, key) ? optional[key] : () => false)(value))
const colour = numbers(3, 0, 50), point = numbers(3), extent = numbers(3, 0, 200)
const patch = v => numbers(4)(v) && v[2] > 0 && v[3] > 0
const between = (from, to) => from.every((n, i) => n < to[i])

// What a place may ask for. Every field is optional. docs for authors: qa/graphics/README.md
const effectFields = {
  sky: shape({ mood: oneOf('morning', 'dusk', 'night') }, { level: number(0, 20), tint: colour, dome: flag }),
  sun: v => shape({ to: point, colour })(v) && Math.hypot(...v.to) > .1, // the way the main light travels
  haze: shape({ colour, density: number(0, .5), height: number(.1, 500) }, { base: number(-50, 50), start: number(0, 500), sun: colour }),
  lamps: list(shape({ at: point, colour }, { strength: number(0, 1), reach: number(.1, 50), flicker: oneOf('tube', 'bulb') }), 8),
  shafts: list(v => shape({ at: point, into: numbers(2), size: numbers(2, .05, 20), length: number(.2, 30), colour }, { to: point, strength: number(0, 1) })(v) && Math.hypot(...v.into) > .1, 6),
  surfaces: v => v !== null && typeof v === 'object' && !Array.isArray(v) && Object.values(v).every(shape(
    { kind: oneOf('tar', 'plaster', 'metal'), metres: number(.05, 10), depth: number(0, 2), gloss: number(0, 1), fade: number(1, 80) },
    { areas: list(patch, 8) })),
  water: shape({ part: word, height: number(-10, 50), pools: list(patch, 8) }, { roughness: number(0, 1), strength: number(0, 1), ripple: number(0, .02), cool: flag, edge: number(.002, 1) }),
  motes: list(shape({ kind: oneOf('dust', 'insects', 'litter', 'steam'), at: point, box: extent, count: v => Number.isSafeInteger(v) && v > 0 && v <= 2000, colour }, { alpha: number(0, 1) }), 10),
  sway: list(v => shape({ part: word, from: point, to: point, hold: oneOf('top', 'bottom', 'ends', 'edges'), amount: number(0, .5) })(v) && between(v.from, v.to), 16),
  fans: list(shape({ part: word, pivot: point, radiansPerSecond: number(-30, 30) }), 8),
  adapt: number(1, 3),
  people: number(0, 5),
  look: shape({}, {
    contrast: number(.5, 2), vignette: number(0, 5), globalSaturation: number(-100, 100), globalHue: number(0, 360), globalDensity: number(-100, 100), globalExposure: number(-100, 100),
    highlightsHue: number(0, 360), highlightsDensity: number(-100, 100), highlightsSaturation: number(-100, 100), highlightsExposure: number(-100, 100),
    midtonesHue: number(0, 360), midtonesDensity: number(-100, 100), midtonesSaturation: number(-100, 100), midtonesExposure: number(-100, 100),
    shadowsHue: number(0, 360), shadowsDensity: number(-100, 100), shadowsSaturation: number(-100, 100), shadowsExposure: number(-100, 100)
  })
}

/** The effects that are well formed, and the names of those that are not. A bad one is left out, never fatal. */
export function readEffects(effects, partNames) {
  const good = {}, bad = []
  if (effects === undefined) return { good, bad }
  if (effects === null || typeof effects !== 'object' || Array.isArray(effects)) return { good, bad: ['effects'] }
  for (const [name, value] of Object.entries(effects)) {
    const parts = name === 'surfaces' ? Object.keys(value ?? {}) : name === 'water' ? [value?.part] : ['sway', 'fans'].includes(name) && Array.isArray(value) ? value.map(one => one?.part) : []
    if (Object.hasOwn(effectFields, name) && effectFields[name](value) && (!partNames || parts.every(part => partNames.includes(part)))) good[name] = value
    else bad.push(name)
  }
  return { good, bad }
}

/** How far each vertex may move: 0 where the thing is held, up to amount where it hangs free. */
export function swayWeights(positions, zones) {
  const weights = new Float32Array(positions.length / 3)
  for (const { from, to, hold, amount } of zones) {
    const long = to[0] - from[0] > to[2] - from[2] ? 0 : 2
    for (let i = 0; i < weights.length; i++) {
      const s = [0, 1, 2].map(k => (positions[i * 3 + k] - from[k]) / (to[k] - from[k]))
      if (s.some(n => n < 0 || n > 1)) continue
      const free = { top: 1 - s[1], bottom: s[1], ends: Math.sin(Math.PI * s[long]), edges: Math.sin(Math.PI * s[0]) * Math.sin(Math.PI * s[2]) }[hold]
      weights[i] = Math.max(weights[i], amount * free)
    }
  }
  return weights
}

const tuple = (value, size) => Array.isArray(value) && value.length === size && value.every(Number.isFinite)

export function decodeExterior(data, buffer) {
  if (data?.version !== 1 || !tuple(data.spawn, 4) || !tuple(data.walk, 4) ||
      data.walk[0] >= data.walk[1] || data.walk[2] >= data.walk[3] ||
      !tuple(data.entrance, 2) || !tuple(data.sky?.top, 3) || !tuple(data.sky?.horizon, 3) ||
      !Array.isArray(data.obstacles) || !data.obstacles.every(o => tuple(o, 4) && o[2]>0 && o[3]>0) ||
      !Array.isArray(data.parts) || !data.parts.length) throw new Error('Invalid exterior metadata')

  const ranges = []
  function read(Type, offset, count) {
    const end = offset + count * 4
    if (!Number.isSafeInteger(offset) || offset < 0 || offset % 4 ||
        !Number.isSafeInteger(count) || count <= 0 || !Number.isSafeInteger(end) ||
        end > buffer.byteLength) throw new Error('Invalid exterior buffer range')
    ranges.push([offset, end])
    return new Type(buffer, offset, count)
  }

  const parts = data.parts.map(part => {
    if (typeof part?.name !== 'string' || !part.name ||
        typeof part.texture !== 'string' || !/^[\w-]+\.webp$/.test(part.texture) ||
        !Number.isFinite(part.scale) || part.scale <= 0 ||
        !Number.isSafeInteger(part.vertices) || part.vertices < 3 ||
        !Number.isSafeInteger(part.indices) || part.indices % 3) throw new Error('Invalid exterior part')
    const positions = read(Float32Array, part.positionsOffset, part.vertices * 3)
    const uvs = read(Float32Array, part.uvsOffset, part.vertices * 2)
    const indices = read(Uint32Array, part.indicesOffset, part.indices)
    if (!positions.every(Number.isFinite) || !uvs.every(Number.isFinite) ||
        !indices.every(index => index < part.vertices)) throw new Error('Invalid exterior geometry')
    return { ...part, positions, uvs, indices }
  })
  ranges.sort(([a], [b]) => a-b)
  if (ranges.some(([start], i) => i && start < ranges[i-1][1])) throw new Error('Overlapping exterior buffer ranges')
  return { ...data, parts }
}
