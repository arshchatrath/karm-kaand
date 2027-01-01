import { eastBendExit } from './east-bend.js'
import { readSiteProgress } from './site-save.js'
import rooftop from '../tools/places/rooftop-effects.json' with { type: 'json' }
import house from '../tools/places/house-effects.json' with { type: 'json' }
import hall from '../tools/places/hall-effects.json' with { type: 'json' }
import road from '../tools/places/road-effects.json' with { type: 'json' }
import platform from '../tools/places/platform-effects.json' with { type: 'json' }
import studio from '../tools/places/studio-effects.json' with { type: 'json' }

// at is where the player stands to use an exit. An exit with rides: true opens the list of places that have a ride.
// spawn on an exit is where the player appears in the next place. Without one, that place's own spawn is used.
// props are loose models a mission can pick up. Effects are described in qa/graphics/README.md.
// after: once that place's mission is done, the door leads to the place named here instead, if it is baked.
// instead: the place that opens when this one's files are missing.
// soon: the place is not baked yet. It opens at ?scene=<name> for its builder, but no door or auto leads there.
// To open it to the player, ship public/<prefix>.json and delete that one line.
// needs: a place whose mission has to be done first. Until then no door or auto leads here.
const fromAuto = [5.2, -16.6, .25]
const coachingLanding = [5.8, 4.05, -Math.PI / 2]

// stairs: the trip is a dark cut with footsteps instead of a loading card.
// afterMission: the door stays unused until this mission is done.

// The first flight of a walled stair that starts at x and climbs away along x. dim is how much light each group gets.
function stairFoot(x, z0, z1) {
  const treads = [], risers = []
  for (let i = 0; i < 8; i++) {
    const near = x + .7 + i * .28, top = .165 * (i + 1)
    risers.push([near, 0, z0, x + 3.2, top - .02, z1])
    treads.push([near - .02, top - .02, z0, x + 3.2, top, z1])
  }
  return [
    { dim: 3.2, boxes: [[x - .12, 0, z0 - .16, x + .22, 2.5, z0 + .02], [x - .12, 0, z1 - .02, x + .22, 2.5, z1 + .16], [x - .12, 2.1, z0 - .16, x + .22, 2.5, z1 + .16]] },
    { dim: 2.6, boxes: [[x + .2, 0, z0 - .12, x + 3.3, 3.5, z0], [x + .2, 0, z1, x + 3.3, 3.5, z1 + .12], [x + .2, 3.4, z0 - .12, x + 3.3, 3.5, z1 + .12], [x + .12, 2.45, z0 - .12, x + .22, 3.5, z1 + .12]] },
    { dim: 1.6, boxes: [[x + 3.2, 0, z0 - .12, x + 3.3, 3.5, z1 + .12], [x, -.1, z0, x + .75, .012, z1]] },
    { dim: 6, boxes: treads },
    { dim: 2.6, boxes: risers }
  ]
}

// The slum lane by day and by night is one set of walls, so both share these.
const lane = {
  surfaces: { ground: { kind: 'tar', metres: .5, depth: .4, gloss: .12, fade: 7 } },
  water: { part: 'ground', height: 0, roughness: .1, cool: true, edge: .06, pools: [[1.86, -1.2, .9, .6], [.04, -1.2, .5, .6], [-2.98, -.8, .5, .45], [-7.77, -.45, .6, .4], [-11.7, -.8, .7, .7], [2.76, .35, .5, .35], [1.7, 1.55, .7, .35], [3.27, 4.6, .5, .5]] },
  sway: [
    { part: 'lane', from: [-5.65, 2.6, -1.2], to: [-4.95, 3.97, 1.3], hold: 'top', amount: .05 },
    { part: 'lane', from: [-9.3, 2.8, -1.25], to: [-8.6, 4.12, 1.1], hold: 'top', amount: .05 },
    { part: 'lane', from: [-12.95, 3, -1.25], to: [-12.25, 4.36, 1.1], hold: 'top', amount: .05 },
    { part: 'lane', from: [-2.3, 3, -1.25], to: [-1.7, 4.35, 1.25], hold: 'top', amount: .04 },
    { part: 'lane', from: [1.2, 2.8, 4.25], to: [4.05, 4.2, 4.95], hold: 'top', amount: .05 }
  ]
}

export const places = {
  classroom: {
    prefix: null,
    exposure: null,
    exits: [{ at: [4.60, 4.65], label: 'Return to coaching hallway', to: 'street', spawn: coachingLanding }]
  },
  street: {
    prefix: 'exterior',
    exposure: 2.2,
    exits: [
      { at: [4.9, 5.05], label: 'Enter classroom', to: 'classroom', spawn: [4.34, 4.65, -Math.PI / 2] },
      { at: [6.6, -14.6], label: 'Take an auto', rides: true },
      { at: [6.6, -12.2], label: 'Take an auto', rides: true },
      { at: [-21.2, -12], label: 'Walk into the lane', to: 'basti', after: { office: 'basti-night' } },
      { at: [6.95, 5.25], label: 'Climb to the roof', to: 'rooftop' },
      { at: [21.1, -18.6], label: 'Continue to Station Road', to: 'road', spawn: eastBendExit.arrival }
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
    exits: [
      { at: [0, -11.25], label: 'Leave the yard', to: 'street', spawn: fromAuto },
      { at: [14.3, 1.9], label: 'Cross to the unfinished building', to: 'site', spawn: [5.96, -6.5, 0], stairs: true, afterOffer: true }
    ],
    // A gap in the east fence with the foot of the stairs behind it. Taking them is a short dark cut, not a climb.
    built: {
      open: [[14.7, .03, 1.2, 15.4, 2.15, 2.6]],
      patch: { part: 'den', wall: [-8, 1.21, 11.77, 8, 3.22, 11.77] },
      frame: stairFoot(15, 1.2, 2.6)
    },
    effects: {
      sky: { mood: 'dusk', level: .4 },
      sun: { to: [.9, -.27, .46], colour: [2.4, 1.2, .5] },
      haze: { colour: [.3, .22, .19], density: .006, start: 9, base: 0, height: 9, sun: [.75, .38, .15] },
      lamps: [[-13.3, 2.02, -8.1], [-10.3, 1.95, -7.3], [-2.55, 3.1, -5.3], [-3.95, 2.55, 1.25], [-3.69, 2.49, 5.28], [.23, 2.48, 10.3]]
        .map(at => ({ at, colour: [1, .55, .24], strength: at[2] > 5 ? .005 : .014, reach: 2.5, flicker: 'bulb' })),
      surfaces: {
        ground: { kind: 'soil', metres: 1.15, depth: .45, gloss: .1, fade: 9 },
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
        { kind: 'smoke', at: [4.2, .9, -8.6], box: [1, 4.6, 1], count: 26, colour: [.34, .24, .2], alpha: .42 },
        { kind: 'embers', at: [4.2, 1, -8.6], box: [1, 2.4, 1], count: 34, colour: [6, 2.1, .5] },
        { kind: 'litter', at: [0, .01, -5], box: [18, .15, 9], count: 14, colour: [.6, .45, .35] }
      ],
      adapt: 2.2,
      bounce: [.12, .12, .13],
      people: 1,
      look: { globalSaturation: -6, highlightsHue: 30, highlightsDensity: 30, shadowsHue: 255, shadowsDensity: 8 }
    }
  },
  site: {
    prefix: 'site',
    exposure: 2.35,
    ride: { label: 'Unfinished building', note: 'Bajrangi den' },
    exits: [
      { at: [5.96, -7.36], label: 'Leave the building', to: 'street', spawn: fromAuto },
      { at: [5.96, -7.36], label: 'Return to the junkyard', to: 'junkyard', spawn: [13.9, 1.9, -Math.PI / 2], stairs: true }
    ],
    props: [
      { name: 'bag', file: 'junkyard-bag.glb', at: [4, .006, 3], yaw: .13, shadow: [1.7, .9] },
      { name: 'handcart', file: 'junkyard-handcart.glb', at: [5.99, .006, -3.27], yaw: -Math.PI / 2, shadow: [2.4, 1.3] }
    ],
    effects: {
      sky: { mood: 'night', level: .3, tint: [.4, .6, 1], dome: true },
      sun: { to: [-4, -7, -15], colour: [.1, .15, .25] },
      haze: { colour: [.035, .035, .05], density: .006, start: 7, base: 0, height: 20 },
      lamps: [
        { at: [-1.2, 2.47, 3.68], colour: [1, .6, .29], strength: .028, reach: 3, flicker: 'bulb' },
        { at: [3.25, 2.86, -4.3], colour: [.72, .9, 1], strength: .01, reach: 2.4, flicker: 'tube' }
      ],
      surfaces: {
        structure: { kind: 'concrete', metres: .85, depth: .35, gloss: .1, fade: 10 },
        infill: { kind: 'brick', metres: 1.05, depth: .35, gloss: 0, fade: 8 },
        ground: { kind: 'concrete', metres: 1.3, depth: .24, gloss: .1, fade: 8 }
      },
      water: {
        part: 'ground', height: 0, roughness: .1, cool: true, edge: .05,
        pools: [[1.55, 1.3, 1.9, 1], [-2.2, -2.55, 1.7, .8], [5.1, 5.6, 2, 1.1], [4.6, -4.7, 1.1, .7], [-.2, 6.6, 1.7, .6], [-6.6, .3, 1.2, .7]]
      },
      motes: [
        { kind: 'insects', at: [-1.2, 2.5, 3.68], box: [.9, .7, .9], count: 18, colour: [1.5, 1, .55] },
        { kind: 'dust', at: [-1.2, 1.7, 3], box: [4, 2.4, 4], count: 140, colour: [.7, .42, .2] }
      ],
      adapt: 1.65,
      bounce: [.13, .145, .17],
      fill: { least: .21, colour: [.72, .81, 1] },
      people: 1,
      look: { highlightsHue: 30, highlightsDensity: 20, shadowsHue: 222, shadowsDensity: 13, contrast: 1.06, vignette: .26 }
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
      surfaces: lane.surfaces,
      water: lane.water,
      motes: [
        { kind: 'dust', at: [-5, 1.7, 0], box: [13, 3, 2.4], count: 320, colour: [1, .75, .45] },
        { kind: 'dust', at: [2.4, 1.7, 5], box: [3, 3, 7], count: 120, colour: [1, .75, .45] },
        { kind: 'insects', at: [-7.16, 2.15, 1.95], box: [.6, .5, .6], count: 8, colour: [1.2, .8, .4] },
        { kind: 'steam', at: [-7.1, 1.2, 1.15], box: [.16, .55, .16], count: 22, colour: [.5, .42, .34], alpha: .16 }, // the tea pot
        { kind: 'litter', at: [-5, .01, 0], box: [12, .12, 1.6], count: 8, colour: [1, .9, .75] }
      ],
      sway: lane.sway,
      people: 1.4,
      look: { globalSaturation: 4, highlightsHue: 34, highlightsDensity: 20 }
    }
  },
  // The same lane at two in the morning, for the study night of chapter 07. The desk lamp is the main light.
  'basti-night': {
    prefix: 'basti-night',
    instead: 'basti',
    exposure: 2.7,
    exits: [
      { at: [-.9, 3.4], label: 'Study till morning, then go to the exam', to: 'hall', spawn: [hall.spawn[0], hall.spawn[2], hall.spawn[3]] },
      { at: [-11.5, 0], label: 'Walk to the main road', to: 'street', spawn: [-20.6, -12, 1.65] }
    ],
    effects: {
      sky: { mood: 'night', level: .1, tint: [.4, .55, 1] },
      haze: { colour: [.065, .08, .115], density: .016, start: 1, base: 0, height: 9, room: [-1.14, 3.25, 1.76, 1.65] },
      lamps: [
        { at: [-.07, 1.34, 4.64], colour: [1, .74, .45], strength: .005, reach: 1, room: [-1.14, 3.25, 1.76, 1.65] },
        { at: [-2.1, 2.93, -1.2], colour: [.74, .88, 1], strength: .005, reach: 2, flicker: 'tube' },
        { at: [-7.16, 2.2, 1.95], colour: [1, .7, .4], strength: .006, reach: 1.6, flicker: 'bulb' }
      ],
      surfaces: lane.surfaces,
      water: lane.water,
      motes: [
        { kind: 'dust', at: [.05, 1, 4.4], box: [.9, .6, .7], count: 40, colour: [1, .75, .45] },
        { kind: 'insects', at: [-2.1, 2.85, -1.15], box: [.9, .4, .4], count: 12, colour: [.8, .95, 1.1] },
        { kind: 'insects', at: [-.05, 1.25, 4.55], box: [.4, .3, .4], count: 4, colour: [1.2, .85, .45] }
      ],
      sway: lane.sway,
      adapt: 3,
      bounce: [.085, .10, .13],
      people: 1.1,
      look: { globalSaturation: 6, shadowsHue: 225, shadowsDensity: 14, highlightsHue: 30, highlightsDensity: 42 }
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
        ground: { kind: 'tile', metres: 1.2, depth: .09, gloss: .24, fade: 8 },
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
      bounce: [.085, .105, .105],
      people: .8,
      look: { globalSaturation: -10, highlightsHue: 95, highlightsDensity: 14, shadowsHue: 150, shadowsDensity: 16, contrast: 1.12 }
    }
  },
  // The builders of the next three keep their own numbers in tools/places/<name>-effects.json.
  rooftop: {
    prefix: rooftop.prefix,
    exposure: rooftop.exposure,
    exits: [{ at: rooftop.exit, label: 'Return to coaching hallway', to: 'street', spawn: coachingLanding }],
    effects: rooftop.effects
  },
  house: {
    prefix: house.prefix,
    exposure: house.exposure,
    ride: { label: 'Ira’s house', note: 'Shoes off, best manners on' },
    exits: [{ ...house.exits[0], to: 'street', spawn: fromAuto }],
    effects: {
      ...house.effects,
      fans: [house.fan],
      fill: { least: .55, colour: [1.35, .92, .57] },
      surfaces: {
        ...house.effects.surfaces,
        curtains: { kind: 'cloth', metres: .22, depth: .12, gloss: 0, fade: 6 }
      }
    }
  },
  hall: {
    needs: 'office',
    prefix: hall.prefix,
    seat: hall.seat,
    exposure: hall.exposure,
    ride: { label: 'Exam hall', note: 'Pen, admit card, straight face' },
    exits: [{ ...hall.exits[0], to: 'street', spawn: fromAuto }],
    effects: { ...hall.effects, fans: hall.fanRotors, fill: { least: .5, colour: [1.12, 1.06, .97] } }
  },
  road: {
    ...road,
    effects: {
      ...road.effects,
      surfaces: {
        ...road.effects.surfaces,
        vehicles: {kind:'metal',metres:.58,depth:.07,gloss:.6,fade:12,areas:[[0,0,58,38]]}
      },
      water: {part:'ground',height:0,roughness:.31,strength:.56,ripple:.00075,
        pools:[[-30.8,3.1,2.3,.33],[-8,-3.2,1.55,.4],[13.5,3.25,2.7,.38],[32,-3.1,1.5,.46]]},
      motes: [
        {kind:'dust',at:[-20,1.8,0],box:[41,3.5,10],count:680,colour:[.88,.72,.51],alpha:.7},
        {kind:'dust',at:[20,1.8,0],box:[41,3.5,10],count:680,colour:[.88,.72,.51],alpha:.7},
        {kind:'litter',at:[0,0,-2.95],box:[76,.11,.62],count:21,colour:[.95,.92,.83]}
      ]
    },
    ride: { label:'Station Road', note:'The crossing by the station' },
    exits: road.exits.map(exit => exit.to === 'street' ? {...exit, ...eastBendExit, spawn:[19.5,-18.6,-Math.PI/2]} : exit)
  },
  studio: {
    ...studio,
    effects: {
      ...studio.effects,
      sky: {mood:'morning',level:.52},
      sun: {to:[.3,-.88,.42],colour:[.8,.87,1]},
      fill: {least:.41,colour:[.94,.96,1.05]},
      surfaces: {
        ...studio.effects.surfaces,
        gear: {kind:'metal',metres:.37,depth:.07,gloss:.28,fade:7},
        set: {kind:'metal',metres:.55,depth:.04,gloss:.18,fade:7}
      },
      // Key lights on the pipe grid over the anchor desk.
      shafts: [-5.3,-.4].map(x=>({at:[x,3.96,-.1],into:[0,1],size:[.58,.34],
        to:[x < -3 ? 1.9 : -1.8,-2.75,3.9],length:4.8,colour:[.76,.85,1],strength:.019})),
      motes: [{kind:'dust',at:[-2.9,2,2.6],box:[6,3.4,5],count:230,colour:[.75,.85,.93],alpha:.48}],
      water: {part:'ground',height:0,roughness:.39,strength:.34,ripple:0,pools:[[-2.9,2.4,5.5,6]]}
    },
    exits: [{...studio.exits[0], to:'road', spawn:road.exits.find(e=>e.to==='studio').arrival}]
  },
  platform: {
    ...platform,
    effects: {
      ...platform.effects,
      surfaces: {
        ...platform.effects.surfaces,
        coach: {kind:'metal',metres:.52,depth:.11,gloss:.45,fade:16,areas:[[6,0,3,42]]},
        canopy: {kind:'sheet',metres:1.25,depth:.08,gloss:.12,fade:10}
      },
      water: {part:'ground',height:0,roughness:.36,strength:.42,ripple:.0003,
        pools:[[-2.8,-14,1.25,.62],[2.24,9.6,.68,1.5]]},
      motes: [
        {kind:'dust',at:[1.8,1.8,0],box:[4.6,3.4,44],count:740,colour:[.98,.81,.58],alpha:.65},
        {kind:'litter',at:[-.5,0,12],box:[6,.09,17],count:6,colour:[1,.94,.85]}
      ]
    },
    exits: [{...platform.exits[0], to:'road', spawn:road.exits.find(e=>e.to==='platform').arrival}]
  }
}

/** Whether the player has finished the mission of this place. */
export function missionDone(name) {
  try {
    const save = name === 'site' ? readSiteProgress(localStorage) : JSON.parse(localStorage.getItem('margin.mission.' + name))
    return save?.version === 1 && save.done === true &&
      ({ house: [3, 5], site: [3], office: [4, 6] })[name]?.includes(save.progress) &&
      Number.isInteger(save.checkpoint) && save.checkpoint >= -1 && save.checkpoint <= 2
  } catch { return false }
}

/** Whether doors and autos may lead to a place now. */
export const isOpen = (place, done = missionDone) => !!place && !place.soon && (!place.needs || done(place.needs))

/** The places an auto can go to. allowed limits the list to those names, null means all of them. */
export const ridesFrom = (allowed = null, registry = places, done = missionDone) => Object.entries(registry)
  .filter(([name, place]) => place.ride && isOpen(place, done) && (!allowed || allowed.includes(name)))
  .map(([name, { ride }]) => ({ to: name, ...ride }))

export function sceneName(search, registry = places) {
  const name = new URLSearchParams(search).get('scene')
  return Object.hasOwn(registry, name) ? name : 'classroom'
}

// Where a door leads now. done(place) tells whether that place's mission is finished.
export function leadsTo(exit, done, registry = places, morning = false) {
  if (morning && exit.to === 'basti') return exit.to
  for (const [mission, next] of Object.entries(exit.after ?? {})) {
    if (done(mission) && isOpen(registry[next], done)) return next
  }
  return exit.to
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
  if (name === 'road' && exit?.to === 'street') return registry.road?.exits.find(e=>e.to===from)?.arrival
  if (exit?.to === name || Object.values(exit?.after ?? {}).includes(name)) return exit.spawn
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

// Layer order of qa/graphics/baked-detail.bin.
export const surfaceKinds = ['plaster', 'brick', 'concrete', 'metal', 'sheet', 'wood', 'cloth', 'tile', 'tar', 'soil', 'glass']

// What a place may ask for. Every field is optional. docs for authors: qa/graphics/README.md
const effectFields = {
  sky: shape({ mood: oneOf('morning', 'dusk', 'night') }, { level: number(0, 20), tint: colour, dome: flag }),
  sun: v => shape({ to: point, colour })(v) && Math.hypot(...v.to) > .1, // the way the main light travels
  haze: shape({ colour, density: number(0, .5), height: number(.1, 500) }, { base: number(-50, 50), start: number(0, 500), sun: colour, room: patch }),
  lamps: list(shape({ at: point, colour }, { strength: number(0, 1), reach: number(.1, 50), flicker: oneOf('tube', 'bulb'), room: patch }), 8),
  shafts: list(v => shape({ at: point, into: numbers(2), size: numbers(2, .05, 20), length: number(.2, 30), colour }, { to: point, strength: number(0, 1) })(v) && Math.hypot(...v.into) > .1, 6),
  surfaces: v => v !== null && typeof v === 'object' && !Array.isArray(v) && Object.values(v).every(shape(
    { kind: oneOf(...surfaceKinds), metres: number(.05, 10), depth: number(0, 2), gloss: number(0, 1), fade: number(1, 80) },
    { areas: list(patch, 8) })),
  water: shape({ part: word, height: number(-10, 50), pools: list(patch, 8) }, { roughness: number(0, 1), strength: number(0, 1), ripple: number(0, .02), cool: flag, edge: number(.002, 1) }),
  motes: list(shape({ kind: oneOf('dust', 'insects', 'litter', 'steam', 'smoke', 'embers'), at: point, box: extent, count: v => Number.isSafeInteger(v) && v > 0 && v <= 2000, colour }, { alpha: number(0, 1) }), 10),
  sway: list(v => shape({ part: word, from: point, to: point, hold: oneOf('top', 'bottom', 'ends', 'edges'), amount: number(0, .5) })(v) && between(v.from, v.to), 16),
  fans: list(shape({ part: word, pivot: point, radiansPerSecond: number(-30, 30) }), 8),
  adapt: number(1, 3),
  bounce: numbers(3, 0, .75),
  people: number(0, 5),
  fill: shape({ least: number(0, 1), colour }),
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
