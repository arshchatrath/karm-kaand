// The filmed scenes of chapters 2 to 5: who stands where, each camera, each line. Words and directions: docs/story/SCRIPT.md.
// Every position is in the place's own metres, [x, z] on the floor or [x, y, z] in the air. src/story-film.js plays them.
import { PARTS } from './chapters.js'
import { chai, phone } from './date-stage.js'
import { book, booklet, opening, phoneBody, copied, microphone, mock, plan, redPen, sheet } from './film-props.js'
import { loadProp } from './props.js'
import { textureProp } from './scan-tiles.js'

const YARD = [.64, .39, .18] // the yard's own lamp on people, as in cast.js
const DEN = [.95, .68, .42]
const shamsher = { person: 'corrupt-guard', light: YARD }
// Loose models have no lamp of their own, so they carry a little of the room's light.
const lit = (node, [r, g, b]) => {
  for (const { material } of node.getChildMeshes()) {
    if (!material) continue
    // The grain of a scanned surface is grey, so the colour still comes from the material.
    if (material.albedoTexture) material.emissiveTexture = material.albedoTexture
    const colour = material.albedoColor
    material.emissiveColor.set(colour.r * r, colour.g * g, colour.b * b)
  }
  return node
}
const CUP = [.2, .14, .08]
const wrote = (stage, seconds, draw) => { let t = 0; const stop = stage.each(dt => { t = Math.min(1, t + dt / seconds); draw(t); if (t === 1) stop() }) }
const later = (stage, seconds, act) => { let t = 0; const stop = stage.each(dt => { if ((t += dt) >= seconds) { stop(); act() } }) }

export function storySets(scene) {
  const paper = (name, draw, glow) => sheet(scene, name, [.215, .3], [512, 714], draw, glow, true)
  const turned = (draw, glow) => sheet(scene, 'plan', [.44, .33], [800, 600], draw, glow, true)

  // ---------------------------------------------------------------- Chapter 2
  const houseVisit = {
    title: 'Sunday afternoon', when: 'SUNDAY  /  IRA’S HOUSE', place: 'house', also: ['junkyard', 'road'],
    lamps: { key: [1, .88, .7], rim: [1, .9, .74], keyPower: 3, rimPower: 2.1, sky: 1 },
    look: { exposure: .9, contrast: 1.06, highlightsHue: 36, highlightsDensity: 12, shadowsHue: 200, shadowsDensity: 14, vignette: .9 },
    air: [{ kind: 'dust', at: [1.6, 1.5, -1.4], box: [6, 2.4, 5], count: 130, colour: [1, .9, .7], alpha: .5 }],
    cast: { Kabir: { person: 'kabir' }, Ira: { person: 'ira', outfit: 'casual' }, Rao: { person: 'ira-father' }, Shamsher: { person: 'corrupt-guard' } },
    shots: {
      door: { at: [-2.5, 1.62, -6.7], to: [-2.58, 1.58, -6.1], look: [-2.94, 1.38, -3], fov: .62, seconds: 4, blur: false },
      table: { at: [-.35, 1.55, -2.85], to: [-.2, 1.52, -2.7], look: [2.5, 1.12, -1.4], fov: .78, seconds: 9 },
      rao: { at: [2.45, 1.5, -.5], look: [4.45, 1.48, 1.25], fov: .52, fovTo: .46, seconds: 6 },
      circle: { at: [2.5, 1.4, -1.2], to: [2.5, 1.32, -1.24], look: [2.5, .8, -1.5], fov: .42, seconds: 5 },
      ask: { at: [1.95, 1.34, -2.5], look: [2.76, 1.1, -1.17], fov: .5, fovTo: .43, seconds: 7, key: 2.4 },
      pen: { at: [2.72, 1.36, -1.75], look: [1.2, 1.56, -1.75], fov: .5, fovTo: .46, seconds: 5, key: 1.7 },
      think: { at: [-3.95, 1.56, -9.1], look: [-3.3, 1.5, -7.6], fov: .46, fovTo: .36, seconds: 5, alone: true },
      porch: { at: [-.9, 1.6, -9.5], to: [-1.1, 1.58, -9.3], look: [-3, 1.3, -7.4], fov: .62, seconds: 5, alone: true },
    },
    build(stage) {
      const pen = stage.pen = redPen(scene)
      pen.scaling.setAll(.75)
      stage.set(pen, [2.66, .822, -1.5], .5)
      stage.set(book(scene), [2.5, .783, -1.5], .1)
      stage.mine = stage.set(paper('Kabir mock', mock(), .66), [2.5, .803, -1.5], Math.PI + .1)
      stage.set(book(scene, '#37505a'), [1.98, .783, -2.14], -.1)
      stage.set(paper('Ira mock', mock(), .66), [1.98, .803, -2.14], -.1)
    },
    beats: [
      { shot: 'door', hold: 3.4, before(stage) {
        stage.hide('Rao'); stage.hide('Shamsher')
        stage.put('Kabir', [-3.02, -4.75], [-2.95, 0])
        stage.put('Ira', [-2.5, -1.3], [-2.95, -4])
        stage.look('Ira', 'Kabir'); stage.look('Kabir', 'Ira')
        later(stage, .5, () => stage.foley('door-open'))
        later(stage, .7, () => stage.walk('Ira', [-2.85, -3.05], { face: [-3.02, -4.75] }))
      } },
      { shot: 'table', cue: 'IH010', fade: true, look: { Ira: 'Rao', Kabir: 'Rao' }, before(stage) {
        stage.put('Kabir', [1.95, -2.4], [1.95, 0], 'sit')
        stage.put('Ira', [2.8, -1.16], [2.8, -3], 'sit')
        stage.put('Rao', [5.3, 1.7], [4.3, 1.2])
        stage.walk('Rao', [4.4, 1.2], { speed: .9, face: [2.6, -1.4] })
      } },
      { shot: 'rao', cue: 'IH020', after(stage) { stage.walk('Rao', [5.35, 1.75], { speed: .95 }) } },
      { shot: 'circle', title: 'A few hours later', when: 'SUNDAY EVENING  /  IRA’S HOUSE', hold: 4, look: { Ira: [2.5, .8, -1.5], Kabir: [2.5, .8, -1.5] }, before(stage) {
        stage.hide('Rao')
        stage.foley('paper')
        wrote(stage, 1.5, t => {
          stage.mine.redraw(mock({ circle: t }))
          const turn = -2.4 + t * 6.5
          stage.set(stage.pen, [2.5 - Math.cos(turn) * .07 + .03, .85, -1.525 + Math.sin(turn) * .014], .6)
          stage.pen.rotation.x = 2.5
        })
      } },
      { shot: 'ask', cue: 'IH030', before(stage) { stage.put('Kabir', [1.18, -1.8], [2.8, -1.3]) } },
      { shot: 'pen', cue: 'IH040' },
      { shot: 'ask', cue: 'IH050', then(stage) { stage.actors.Ira.express('half-smile', .6) } },
      { shot: 'porch', hold: 2.4, fade: true, before(stage) {
        stage.put('Ira', [-2.4, -7.5], [-4.5, -14]); stage.put('Kabir', [-3.3, -7.6], [-4.5, -14])
        stage.look('Ira', [-5, 1.5, -14]); stage.look('Kabir', 'Ira')
      }, then(stage) { later(stage, 1, () => stage.look('Kabir', [-5, 1.5, -14])) } },
      { shot: 'gate', cue: 'IH060', place: 'junkyard', who: 'Ira', when: '', before(stage) {
        stage.put('Shamsher', [1.7, -13], [.2, -10])
        stage.walk('Shamsher', [-.5, -7.2], { speed: 1.25, face: [-2, -3] })
      } },
      { shot: 'gate', cue: 'IH065', who: 'Ira' },
      // His own thought: his lips stay still (no `who` among the cast).
      { shot: 'think', cue: 'IH070', place: 'house', who: 'thought', name: 'Kabir · mann mein', look: { Kabir: [-5, 1.5, -14] }, before(stage) {
        stage.hide('Shamsher'); stage.hide('Ira')
        stage.put('Kabir', [-3.3, -7.6], [-4.5, -14])
      }, then: stage => stage.wait(1.2) },
    ]
  }
  houseVisit.end = { at: [-2.95, -8.04], yaw: Math.PI / 2 } // outside her door, looking along the pavement: facing the road would put the camera in the gateway
  houseVisit.shots.gate = { at: [-2.6, 1.7, -3.4], to: [-2.5, 1.65, -3.8], look: [.1, 1.25, -10], fov: .5, seconds: 7 }

  // ---------------------------------------------------------------- Chapter 3
  const S = [-1.75, -3.55], K = [-1.2, -4.95]
  const offer = {
    title: 'Shamsher’s offer', when: 'SUNDAY EVENING  /  JUNKYARD', place: 'junkyard',
    lamps: { key: [1, .66, .36], rim: [1, .5, .24], keyPower: 3.4, rimPower: 3.4, sky: .7 },
    look: { contrast: 1.1, highlightsHue: 28, highlightsDensity: 30, shadowsHue: 212, shadowsDensity: 30, vignette: 1.3 },
    air: [
      { kind: 'dust', at: [-1.5, 1.4, -4.5], box: [8, 2.6, 8], count: 340, colour: [1, .66, .36], alpha: .6 }
    ],
    cast: { Kabir: { person: 'kabir', bag: true, light: [.72, .5, .32] }, Shamsher: shamsher },
    shots: {
      wide: { at: [-3.9, 1.75, -.7], to: [-3.7, 1.65, -1.2], look: [-.9, 1.2, -6.2], fov: .8, seconds: 6, blur: false },
      two: { at: [-4.1, 1.5, -3.3], to: [-3.9, 1.48, -3.4], look: [-1.45, 1.3, -4.3], fov: .58, seconds: 14 },
      sham: { at: [-.7, 1.62, -5.75], to: [-.75, 1.6, -5.6], look: [-1.75, 1.5, -3.55], fov: .5, seconds: 9 },
      kabir: { at: [-1.5, 1.62, -2.6], to: [-1.48, 1.6, -2.75], look: [-1.2, 1.48, -4.95], fov: .48, seconds: 10 },
      bag: { at: [-.35, 1.5, -6.1], to: [-.45, 1.48, -6], look: [-1.2, 1.28, -4.95], fov: .52, seconds: 4 },
      near: { at: [-1.85, 1.57, -3.75], look: [-1.2, 1.5, -4.95], fov: .45, fovTo: .36, seconds: 8 },
      face: { at: [-1.2, 1.55, -4.6], look: [-1.75, 1.55, -3.55], fov: .5, fovTo: .42, seconds: 8 },
    },
    beats: [
      { shot: 'wide', hold: 4, before(stage) {
        stage.put('Shamsher', [-.4, -7.2], S); stage.put('Kabir', [.1, -8.9], S)
        stage.walk('Shamsher', S, { speed: 1, face: K }); stage.walk('Kabir', K, { speed: 1.02, face: S })
      } },
      { shot: 'two', cue: 'JY010', after: stage => stage.wait(1.1) },
      { shot: 'kabir', cue: 'JY020' },
      { shot: 'sham', cue: 'JY030' },
      { shot: 'kabir', cue: 'JY035' },
      { shot: 'face', cue: 'JY036' },
      { shot: 'bag', hold: 2.2, look: { Kabir: [-1.1, .9, -4.4] } },
      { shot: 'sham', cue: 'JY037' },
      { shot: 'near', hold: 1.8, look: { Kabir: 'Shamsher' } },
      { shot: 'near', cue: 'JY040' },
      { shot: 'sham', cue: 'JY070' },
      { shot: 'near', cue: 'JY080' },
      { shot: 'face', cue: 'JY090' },
      { shot: 'kabir', cue: 'JY100' },
      { shot: 'face', cue: 'JY110' },
      { shot: 'near', hold: 2, before(stage) { stage.actors.Kabir.express('half-smile', .7); later(stage, 1.1, () => stage.actors.Kabir.express('neutral')) } },
      { shot: 'face', cue: 'JY115' },
      { shot: 'two', hold: 2.4, before(stage) { stage.walk('Shamsher', [-4.9, 1.1], { speed: 1.05 }); stage.look('Kabir', 'Shamsher') } },
    ]
  }

  const X = -5.05, B = [-4, -2.15] // the scrap heap ends at x -4.5, so he comes round it and in through the door at a slant
  const bagAt = (stage, x, z, turn = 0) => { stage.set(stage.cart, [x, .006, z], turn - Math.PI / 2); stage.set(stage.bag, [x, .54, z], turn - Math.PI / 2) }
  const push = (stage, to, speed, then) => {
    const from = stage.local('Kabir'), turn = Math.atan2(to[0] - from[0], to[1] - from[1])
    stage.walk('Kabir', to, { speed, clip: 'push', then, carry() {
      const [x, z] = stage.local('Kabir')
      bagAt(stage, x + Math.sin(turn) * 1.4, z + Math.cos(turn) * 1.4, turn)
    } })
  }
  const handoff = {
    title: 'The handoff', when: 'SUNDAY NIGHT  /  JUNKYARD', place: 'junkyard',
    lamps: { key: [1, .7, .42], rim: [.5, .68, 1], keyPower: 2.9, rimPower: 3, sky: .6 },
    look: { contrast: 1.1, highlightsHue: 30, highlightsDensity: 24, shadowsHue: 205, shadowsDensity: 34, vignette: 1.5 },
    air: [
      { kind: 'smoke', at: [-3.2, 1.5, 1.1], box: [3.4, 1.7, 2.4], count: 16, colour: [.42, .27, .14], alpha: .14 },
      { kind: 'dust', at: [-3.9, 1.5, 0], box: [6, 2.4, 7], count: 220, colour: [1, .66, .36], alpha: .55 }
    ],
    cast: { Kabir: { person: 'kabir', light: DEN }, Shamsher: shamsher, Nakul: { person: 'manu', light: [.9, .66, .45] } },
    shots: {
      arrive: { at: [-1.1, 1.65, -3.5], to: [-1.3, 1.6, -3.2], look: [-3.9, 1, -.9], fov: .72, seconds: 7 },
      sham: { at: [-3.7, 1.58, -1.6], look: [-3.3, 1.48, .45], fov: .5, fovTo: .44, seconds: 6 },
      kabir: { at: [-3, 1.6, .2], look: [B[0], 1.42, B[1]], fov: .48, seconds: 6 },
      push: { at: [-2.1, 1.7, -2.3], to: [-2.3, 1.68, -2], look: [-4.5, 1.05, .9], fov: .74, seconds: 6 },
      snap: { at: [-3.6, 1.5, -.7], look: [X + .1, 1, 1.9], fov: .62, seconds: 3, sway: .002 },
      inside: { at: [-6.35, 1.55, 3.95], to: [-6.3, 1.5, 3.8], look: [X, .9, 2.5], fov: .66, seconds: 7 },
      bag: { at: [-4.32, 1.72, 2.02], to: [-4.38, 1.66, 2.08], look: [X, .78, 3], fov: .66, seconds: 6 },
      nakul: { at: [-4.95, 1.42, 2.12], to: [-4.98, 1.38, 2.18], look: [X, 1.1, 2.95], fov: .48, seconds: 8 },
      above: { at: [-5.75, 1.3, 3.2], look: [X, 1.5, 1.95], fov: .52, fovTo: .45, seconds: 9 },
    },
    async build(stage) {
      stage.bag = await loadProp(scene, { name: 'film bag', file: 'junkyard-bag.glb', at: [0, 0, 0] })
      await textureProp(stage.bag)
      lit(stage.bag, [.8, .56, .34])
      stage.cart = await loadProp(scene, { name: 'film cart', file: 'junkyard-handcart.glb', at: [0, 0, 0] })
      await textureProp(stage.cart)
      lit(stage.cart, [.3, .2, .12])
      stage.slit = stage.set(opening(scene), [X, .985, 2.95])
      stage.slit.setEnabled(false)
      stage.handset = phone(scene, 'Shamsher phone').root
      stage.set(stage.handset, [-3.72, 1.42, .1], .9).setEnabled(false)
    },
    beats: [
      { shot: 'arrive', hold: 2.2, before(stage) {
        stage.hide('Nakul')
        stage.put('Shamsher', [-3.3, .45], [-3.9, -2]); stage.put('Kabir', [-3.7, -3.7], B, 'push')
        push(stage, B, .75, 'push')
        later(stage, 2.1, () => { stage.actors.Kabir.rest = 'idle' })
      } },
      { shot: 'kabir', cue: 'JY210', before(stage) { stage.actors.Kabir.rest = 'idle' } },
      { shot: 'sham', cue: 'JY220' },
      { shot: 'push', hold: 3.2, look: { Shamsher: [X, 1, 1.9] }, before(stage) {
        push(stage, [X, 1.9], .95)
        later(stage, 1.6, () => { stage.handset.setEnabled(true); stage.handset.rotation.x = -Math.PI / 2 })
      } },
      { shot: 'snap', hold: 1.5, then: async stage => {
        stage.handset.setEnabled(false)
        stage.actors.Shamsher.root.setEnabled(false)
        await stage.wait(.5)
        stage.photo = await stage.snap()
        stage.sound.tap(); stage.flash()
      } },
      { shot: 'bag', hold: 2.4, before(stage) {
        stage.actors.Shamsher.root.setEnabled(true)
        stage.put('Kabir', [X, 1.8], [X, 3]); bagAt(stage, X, 2.95)
        stage.look('Kabir', [X, .8, 2.95])
        scene.filmHush = true
        let t = 0 // it moves
        stage.shake = stage.each(dt => { t += dt; const kick = Math.max(0, Math.sin(t * 2.1)) ** 6; stage.bag.rotation.z = Math.sin(t * 31) * .035 * kick; stage.bag.position.y += Math.sin(t * 27) * .0012 * kick })
        later(stage, .7, () => stage.sound.step()); later(stage, 1.1, () => stage.sound.step())
      } },
      { shot: 'inside', cue: 'BG010', who: 'Nakul', look: { Kabir: [X, .8, 2.95], Shamsher: null, Nakul: null } },
      { shot: 'bag', before(stage) { stage.look('Kabir', [X, .8, 2.95]) }, then: stage => stage.hold('Hold to open the zip', 1.5), after(stage) {
        stage.shake()
        stage.put('Nakul', [X, 2.95, -.36], [X + .1, 2.1])
        stage.slit.setEnabled(true)
        stage.look('Nakul', 'Kabir')
      } },
      { shot: 'nakul', hold: 1.9, before(stage) { stage.poster() } },
      { shot: 'above', cue: 'BG020', look: { Kabir: [X, 1, 2.95], Nakul: 'Kabir', Shamsher: null } },
      { shot: 'nakul', cue: 'BG030', look: { Nakul: 'Kabir', Kabir: [X, 1, 2.95], Shamsher: null } },
      { shot: 'above', cue: 'BG040', look: { Kabir: [X, 1, 2.95], Nakul: 'Kabir', Shamsher: null } },
      { shot: 'nakul', cue: 'BG050', look: { Nakul: 'Kabir', Kabir: [X, 1, 2.95], Shamsher: null } },
      { shot: 'nakul', choice: { options: [['Zip khuli chhodo', 'open'], ['Zip band karo', 'closed']], seconds: 5, other: 'closed' }, after(stage, zip) {
        if (zip !== 'closed') return
        stage.foley('zip'); stage.hide('Nakul'); stage.slit.setEnabled(false)
      } },
      { shot: 'above', hold: 2.4, look: { Kabir: [X, 1, 2.95] } },
    ]
  }

  const T = [-3.15, -1.1]
  const newDeal = {
    title: 'Shamsher changes the deal', when: 'SUNDAY NIGHT  /  JUNKYARD', place: 'junkyard',
    lamps: { key: [1, .7, .42], rim: [.5, .68, 1], keyPower: 2.9, rimPower: 3, sky: .6 },
    look: { contrast: 1.1, highlightsHue: 30, highlightsDensity: 24, shadowsHue: 205, shadowsDensity: 34, vignette: 1.5 },
    air: [
      { kind: 'smoke', at: [-3.2, 1.5, 1.1], box: [3.4, 1.7, 2.4], count: 16, colour: [.42, .27, .14], alpha: .14 },
      { kind: 'dust', at: [-3.9, 1.5, 0], box: [6, 2.4, 7], count: 220, colour: [1, .66, .36], alpha: .55 }
    ],
    cast: { Kabir: { person: 'kabir', light: DEN }, Shamsher: shamsher },
    shots: {
      wide: { at: [-.9, 1.65, -3.6], to: [-1.1, 1.6, -3.3], look: [-3.5, 1.15, -.3], fov: .68, seconds: 7 },
      sham: { at: [-2.45, 1.58, -2.75], to: [-2.5, 1.56, -2.6], look: [-3.3, 1.4, -.1], fov: .52, seconds: 9 },
      kabir: { at: [-3.75, 1.6, .55], to: [-3.7, 1.58, .4], look: [-3.1, 1.45, -2.15], fov: .48, seconds: 9 },
      near: { at: [-3.5, 1.56, -.75], look: [-3.1, 1.5, -2.15], fov: .46, fovTo: .36, seconds: 8 },
      table: { at: [-2.75, 1.3, -1.75], to: [-2.8, 1.25, -1.65], look: [-3.15, .8, -1.1], fov: .44, seconds: 6 },
      phone: { at: [-3.15, 1.43, -1.62], look: [-3.15, 1.3, -.98], fov: .4, fovTo: .32, seconds: 6, focus: .6 },
    },
    async build(stage) {
      const table = await loadProp(scene, { name: 'yard table', file: 'props/chai-table.glb', at: [0, 0, 0] })
      for (const mesh of table.getChildMeshes()) if (mesh.name.endsWith('chair')) mesh.setEnabled(false); else mesh.material.albedoColor.set(.42, .34, .26)
      lit(table, [.25, .17, .1])
      stage.set(table, [T[0], 0, T[1]])
      stage.mic = stage.set(microphone(scene), [-3.02, .815, -1.16], .3)
      stage.mic.setEnabled(false)
      const shown = stage.photo
      stage.picture = stage.set(sheet(scene, 'photo on his phone', [.142, .066], [640, 298], (c, w, h) => {
        c.fillStyle = '#0c0a09'; c.fillRect(0, 0, w, h)
        if (shown) c.drawImage(shown, 0, 30, 640, 298, 0, 0, w, h)
        else { c.fillStyle = '#c98a4a'; c.fillRect(190, 30, 260, 268); c.fillStyle = '#1b1210'; c.beginPath(); c.arc(300, 110, 28, 0, 7); c.fill(); c.fillRect(268, 140, 66, 158); c.fillRect(330, 210, 110, 60) }
      }, .62), [-3.15, 1.3, -.9865])
      stage.picture.rotation.x = -Math.PI / 2
      phoneBody(scene, stage.picture)
      stage.picture.setEnabled(false)
    },
    beats: [
      { shot: 'wide', hold: 2.2, before(stage) {
        stage.put('Shamsher', [-3.3, -.1], [-3.1, -2.2]); stage.put('Kabir', [-2.6, -3.6], [-3.1, -2])
        stage.walk('Kabir', [-3.1, -2.15], { speed: .9, face: [-3.3, -.1] })
        stage.look('Shamsher', [-3.2, 1, -.7])
      } },
      { shot: 'sham', cue: 'JY230', look: { Shamsher: [-3.2, 1, -.7] } },
      { shot: 'near', hold: 1.1 },
      { shot: 'near', cue: 'JY240' },
      { shot: 'sham', cue: 'JY250' },
      { shot: 'table', hold: 2, look: { Kabir: [-3.02, .8, -1.16] }, before(stage) {
        stage.mic.setEnabled(true)
        let y = .95; const stop = stage.each(dt => { y = Math.max(.815, y - dt * .45); stage.set(stage.mic, [-3.02, y, -1.16], .3); if (y === .815) { stop(); stage.sound.tap() } })
      } },
      { shot: 'kabir', cue: 'JY260' },
      { shot: 'sham', cue: 'JY270' },
      { shot: 'near', cue: 'JY280' },
      { shot: 'phone', hold: 2.6, look: { Kabir: [-3.15, 1.3, -1] }, before(stage) { stage.picture.setEnabled(true) } },
      { shot: 'sham', cue: 'JY290', before(stage) { stage.picture.setEnabled(false) } },
      { shot: 'near', hold: 2.6, look: { Kabir: [6, 1.5, -12] }, then(stage) { later(stage, 1.4, () => stage.look('Kabir', [-3.02, .8, -1.16])) } },
      { shot: 'table', hold: 1.3, then(stage) { later(stage, .6, () => { stage.foley('glass-down'); stage.mic.setEnabled(false) }) } },
      { shot: 'sham', cue: 'JY300' },
    ]
  }

  // ---------------------------------------------------------------- Chapter 4
  const M = [-4.05, 4.75], TOP = .795
  const mapTalk = {
    title: 'The map', when: 'SUNDAY NIGHT  /  SHAMSHER’S ROOM', place: 'junkyard',
    lamps: { key: [1, .7, .42], rim: [.5, .68, 1], keyPower: 3.4, rimPower: 3, sky: .7, side: -1 },
    look: { contrast: 1.1, highlightsHue: 30, highlightsDensity: 24, shadowsHue: 205, shadowsDensity: 34, vignette: 1.5 },
    air: [
      { kind: 'smoke', at: [-3.9, 1.35, 5], box: [3, 1.3, 2.4], count: 16, colour: [.46, .3, .16], alpha: .17 },
      { kind: 'steam', at: [-3.85, .89, 4.98], box: [.03, .3, .03], count: 14, colour: [.2, .15, .1], alpha: .1 },
      { kind: 'dust', at: [-4, 1.6, 4.4], box: [5, 1.8, 4.4], count: 150, colour: [1, .68, .38], alpha: .55 }
    ],
    cast: { Kabir: { person: 'kabir', light: DEN }, Shamsher: { person: 'corrupt-guard', light: [.8, .55, .32] } },
    shots: {
      wide: { at: [-6.7, 1.6, 2.5], to: [-6.5, 1.55, 2.7], look: [-4, 1.05, 4.7], fov: .76, seconds: 8 },
      sham: { at: [-4.5, 1.58, 3.15], to: [-4.45, 1.56, 3.3], look: [-3.95, 1.42, 6], fov: .5, seconds: 9 },
      kabir: { at: [-3.4, 1.58, 5.9], to: [-3.45, 1.56, 5.75], look: [-4.15, 1.42, 3.35], fov: .5, seconds: 9, key: 1.7 },
      cups: { at: [-4.45, 1.3, 3.95], look: [-4.12, .82, 4.72], fov: .6, fovTo: .54, seconds: 5 },
      map: { at: [-4.05, 1.42, 4.28], to: [-4.05, 1.3, 4.4], look: [-4.05, .78, 4.66], fov: .5, seconds: 12 },
      phone: { at: [-3.95, 1.25, 4.2], look: [-3.74, .8, 4.6], fov: .42, seconds: 5 },
    },
    build(stage) {
      stage.cups = [stage.set(lit(chai(scene), CUP), [-4.4, TOP, 5.02]), stage.set(lit(chai(scene), CUP), [-3.85, TOP, 4.98])]
      stage.map = stage.set(turned(plan, .6), [M[0], TOP + .004, 4.66])
      stage.map.scaling.set(.34, 1, .5)
      const face = phone(scene, 'Shamsher phone').root
      stage.set(lit(face, [1.3, 1, .7]), [-3.72, TOP + .006, 4.62], .4).rotation.z = Math.PI
    },
    beats: [
      { shot: 'wide', hold: 2.6, before(stage) {
        stage.put('Shamsher', [-3.95, 6], [-4.1, 3.4]); stage.put('Kabir', [-5.1, 2], [-4.2, 3.2])
        stage.walk('Kabir', [-4.2, 3.3], { speed: 1, face: [-3.95, 6] }); stage.look('Shamsher', 'Kabir')
      } },
      { shot: 'cups', hold: 2, before(stage) {
        let z = 5.02; stage.sound.glass()
        const stop = stage.each(dt => { z = Math.max(4.5, z - dt * .5); stage.set(stage.cups[0], [-4.4, TOP, z]); if (z === 4.5) stop() })
      } },
      { shot: 'kabir', cue: 'MP010' },
      { shot: 'sham', cue: 'MP020' },
      { shot: 'kabir', cue: 'MP030' },
      { shot: 'map', hold: 2.2, look: { Kabir: [-4.05, .8, 4.7], Shamsher: [-4.05, .8, 4.7] }, before(stage) {
        stage.foley('paper'); wrote(stage, 1, t => stage.map.scaling.set(.34 + .66 * t, 1, .5 + .5 * t))
      } },
      { shot: 'map', cue: 'MP040', look: { Kabir: [-4.05, .8, 4.7], Shamsher: [-4.05, .8, 4.7] } },
      { shot: 'kabir', cue: 'MP050' },
      { shot: 'sham', cue: 'MP060' },
      { shot: 'phone', hold: 1.7, look: { Kabir: [-3.62, .8, 4.72] }, before(stage) { stage.foley('paper'); stage.map.setEnabled(false) } },
      { shot: 'kabir', cue: 'MP070' },
      { shot: 'sham', cue: 'MP080' },
      { shot: 'kabir', hold: 2.2, look: { Kabir: 'Shamsher' } },
      { shot: 'cups', hold: 1.9, before(stage) {
        stage.foley('paper'); stage.set(stage.map, [-4.1, 1.02, 4.3], .2)
        wrote(stage, 1.2, t => stage.map.scaling.set(1 - .66 * t, 1, 1 - .5 * t))
      } },
      { title: PARTS[5][0], over: 'Chapter 5', when: '' },
    ]
  }

  // ---------------------------------------------------------------- Chapter 5
  const result = news => (c, w, h) => {
    c.fillStyle = '#f3f6f4'; c.fillRect(0, 0, w, h)
    c.fillStyle = '#14533c'; c.fillRect(0, 0, w, 150)
    c.textAlign = 'center'; c.fillStyle = '#fff'; c.font = '600 46px Hind'; c.fillText('SANJEEVANI', w / 2, 70); c.font = '34px Hind'; c.fillText('Result', w / 2, 118)
    c.fillStyle = '#222'; c.font = '42px Hind'; c.fillText('KABIR', w / 2, 270)
    c.fillStyle = '#14533c'; c.font = '600 84px Hind'; c.fillText('AIR', w / 2, 420); c.font = '600 300px Hind'; c.fillText('1', w / 2, 690)
    if (!news) return
    const y = -190 + 210 * news
    c.fillStyle = '#1c1c1f'; c.beginPath(); c.roundRect(14, y, w - 28, 190, 26); c.fill()
    c.textAlign = 'left'; c.fillStyle = '#ff6a5e'; c.font = '600 30px Hind'; c.fillText('BREAKING NEWS', 42, y + 50)
    c.fillStyle = '#fff'; c.font = '600 38px Hind'; c.fillText('Sanjeevani paper leak:', 42, y + 102); c.fillText('police at exam office', 42, y + 148)
  }
  const fall = {
    title: 'The fall', when: 'TUESDAY  /  BEFORE DAWN', place: 'basti', also: ['hall', 'studio', 'house', 'road'], locked: true, stay: true,
    lamps: { key: [1, .84, .66], rim: [.5, .7, 1], keyPower: 2.5, rimPower: 2.8, sky: .65 },
    look: { contrast: 1.09, globalSaturation: -4, highlightsHue: 36, highlightsDensity: 12, shadowsHue: 214, shadowsDensity: 32, vignette: 1.5 },
    air: [
      { kind: 'dust', at: [0, 1.5, 3.2], box: [4, 2, 3], count: 90, colour: [1, .8, .55], alpha: .5 },
      { kind: 'dust', place: 'hall', at: [-1.1, 1.6, 2], box: [6, 2.4, 6], count: 150, colour: [1, .9, .7], alpha: .5 }
    ],
    cast: { Kabir: { person: 'kabir' }, Anchor: { person: 'anchor' }, Rao: { person: 'ira-father' }, Police: { person: 'constable' } },
    shots: {
      room: { at: [-1.55, 1.5, 2.25], to: [-1.35, 1.42, 2.5], look: [.1, .98, 4.15], fov: .72, seconds: 5 },
      copy: { at: [.08, 1.36, 3.98], to: [.06, 1.28, 4.04], look: [.06, .82, 4.21], fov: .5, seconds: 5 },
      seat: { at: [-2.35, 1.55, 2.5], to: [-2.15, 1.5, 2.3], look: [-1.1, 1.05, 1.5], fov: .62, seconds: 4 },
      exam: { at: [-1.04, 1.34, 1.56], to: [-1.03, 1.24, 1.62], look: [-1.03, .79, 1.8], fov: .5, seconds: 5 },
      result: { at: [-.02, 1.07, 4.08], to: [-.02, 1.03, 4.1], look: [-.02, .83, 4.2], fov: .48, seconds: 5, focus: .26 },
      tv: { at: [-2.9, 1.5, .5], to: [-2.9, 1.48, 1.1], look: [-2.9, 1.28, 4.4], fov: .56, seconds: 6 },
      arrest: { at: [-.6, 1.55, -12.2], to: [-.9, 1.5, -11.8], look: [-2.8, 1.35, -7.6], fov: .6, seconds: 8, alone: true },
      note: { at: [-2.55, 1.58, -5.6], to: [-2.7, 1.55, -4.7], look: [-2.9, 1.5, -3.5], fov: .5, seconds: 5 },
      words: { at: [-2.88, 1.52, -4.25], to: [-2.88, 1.5, -4.05], look: [-2.88, 1.5, -3.5], fov: .5, seconds: 5 },
      door: { at: [-2.45, 1.6, -3.95], to: [-2.5, 1.58, -4.05], look: [-3, 1.5, -5.3], fov: .5, fovTo: .42, seconds: 12, alone: true, key: 1.4 },
    },
    build(stage) {
      stage.copy = stage.set(paper('the copy', copied, .6), [.05, .824, 4.2])
      stage.old = stage.set(paper('his mock', mock({ circle: 1 }), .58), [.31, .822, 4.25], .25)
      stage.set(redPen(scene), [-.1, .832, 4.17], .3)
      stage.place = 'hall'
      stage.answer = stage.set(paper('exam booklet', booklet(0), .68), [-1.03, .793, 1.79])
      stage.answer.scaling.setAll(1.2)
      stage.place = 'house'
      stage.note = stage.set(paper('repaired mock', mock({ circle: 1, note: 'Tumhe aata tha.', torn: true }), .5), [-2.88, 1.5, -3.515])
      stage.note.rotation.x = -Math.PI / 2
      stage.mic = stage.set(microphone(scene), [-2.7, 1.52, -3.522])
      stage.mic.rotation.x = -Math.PI / 2
      stage.place = 'basti'
      stage.handset = phone(scene, 'Kabir phone').root
      stage.screen = sheet(scene, 'result', [.066, .142], [500, 1076], result(0), .55)
      for (const who of ['Anchor', 'Rao', 'Police']) stage.hide(who)
    },
    beats: [
      { shot: 'room', title: PARTS[5][1], over: 'Chapter 5', hold: 3, before(stage) {
        stage.put('Kabir', [.06, 3.68], [.06, 6], 'sit'); stage.look('Kabir', [.05, .82, 4.2])
        stage.foley('paper')
      }, then(stage) { wrote(stage, 6, t => { stage.card.hidden = false; stage.card.style.cssText = `inset:0;background:rgb(40 92 190 / ${t * .2})` }) }, loose: true },
      { shot: 'copy', hold: 3, before(stage) { stage.actors.Kabir.root.setEnabled(false) } },
      { shot: 'seat', place: 'hall', when: 'TUESDAY  /  EXAM MORNING', hold: 1.7, before(stage) {
        stage.card.hidden = true
        stage.put('Kabir', [-1.1, 1.24], [-1.1, 4], 'sit'); stage.look('Kabir', [-1.1, .78, 1.8])
      } },
      { shot: 'exam', hold: 2.6, before(stage) { stage.actors.Kabir.root.setEnabled(false); later(stage, .8, () => wrote(stage, .9, t => stage.answer.redraw(booklet(t)))) } },
      { shot: 'result', place: 'basti', when: 'WEDNESDAY  /  RESULTS', hold: 4.2, before(stage) {
        stage.copy.setEnabled(false)
        stage.set(stage.handset, [-.02, .829, 4.2]); stage.set(stage.screen, [-.02, .8345, 4.2])
        later(stage, 2.2, () => { stage.sound.buzz(); wrote(stage, .35, t => stage.screen.redraw(result(t))) })
      } },
      { shot: 'tv', place: 'studio', when: '', hold: 2.6, before(stage) {
        stage.put('Anchor', [-2.9, 4.48], [-2.9, 0]); stage.look('Anchor', [-2.9, 1.5, 0])
        stage.card.hidden = false; stage.card.style.cssText = 'inset:0 0 11vh'
        stage.card.innerHTML = '<div class="film-news"><b>BREAKING</b>SANJEEVANI PAPER LEAK</div>'
      } },
      { shot: 'arrest', place: 'house', cue: 'END005', before(stage) {
        stage.card.hidden = true; stage.card.innerHTML = ''
        stage.foley('siren')
        stage.hide('Anchor')
        stage.put('Rao', [-2.92, -6.5], [-2.7, -12]); stage.put('Police', [-2.3, -7.7], [-2, -12])
        stage.walk('Rao', [-2.3, -11.2], { speed: .62 }); stage.walk('Police', [-3.2, -11.6], { speed: .62 })
        stage.put('Kabir', [-6, -30], [0, 0])
      } },
      { shot: 'note', fade: true, when: 'IRA’S DOOR', hold: 2.4, before(stage) {
        stage.hide('Rao'); stage.hide('Police')
        stage.put('Kabir', [-3.15, -5.05], [-2.9, -3]); stage.look('Kabir', [-2.88, 1.5, -3.5])
      } },
      { shot: 'words', hold: 3.4, before(stage) { stage.actors.Kabir.root.setEnabled(false) } },
      { shot: 'door', before(stage) { stage.actors.Kabir.root.setEnabled(true); stage.look('Kabir', [-2.9, 1.1, -4.3]); stage.sound.buzz() },
        then: stage => stage.call('Ghar') },
      { shot: 'door', cue: 'END010', look: { Kabir: [-2.5, 1.5, -3.9] } },
      { shot: 'door', cue: 'END020', look: { Kabir: [-2.9, 1.1, -4] } },
      { shot: 'door', choice: { speaker: 'Kabir', options: [['Papa, maine…', 1], ['Papa, yeh jhooth bol rahi hai.', 2]] } },
      { shot: 'door', hold: .9 },
    ]
  }
  for (const set of [houseVisit, offer, handoff, newDeal, mapTalk]) set.stay = true // the page or the next scene takes over in the dark
  return { houseVisit, offer, handoff, newDeal, mapTalk, fall }
}
