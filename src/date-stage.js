// The Chai Point date as a film set: table, chairs, chai, two phones, Kabir and Ira, and every camera on them.
// ira-meet.js keeps the script and the choices; this file only shows them. Shots: docs/story/CHAPTER-1-SHOTS.md.
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder.js'
import { CreatePlane } from '@babylonjs/core/Meshes/Builders/planeBuilder.js'
import { CreateLathe } from '@babylonjs/core/Meshes/Builders/latheBuilder.js'
import { createCinema } from './cinema.js'
import { sounds } from './film-sound.js'
import { loadPerson } from './people.js'
import { installProps } from './props.js'

export const TABLE = [-.4, -12]
const SEAT = .8, TOP = .8
// Everything is measured from the table's middle on the pavement: +x towards Ira, -z towards the road.
// Every camera stays on the road side of the two of them, so Kabir always looks right and Ira left.
export const SHOTS = {
  wide: { at: [-1.6, 1.5, -8.2], to: [-1.1, 1.4, -6.4], look: [.9, 1.45, 0], fov: .5, seconds: 7, blur: false },
  enter: { at: [-1.35, .98, -.7], look: [1.5, .78, -.35], lookTo: [.9, .84, -.2], fov: .56, seconds: 3, focus: 2.3 },
  reveal: { at: [-1.1, 1.06, -.5], look: [.5, .82, -.05], lookTo: [.84, 1.17, 0], fov: .5, fovTo: .4, seconds: 2.4 },
  ira: { at: [-1.42, 1.34, -.52], to: [-1.3, 1.32, -.5], look: [.84, 1.1, 0], fov: .47, seconds: 9 },
  kabir: { at: [1.42, 1.34, -.52], to: [1.3, 1.32, -.5], look: [-.84, 1.14, 0], fov: .47, seconds: 9 },
  closeIra: { at: [-.55, 1.2, -.6], look: [.84, 1.16, 0], fov: .4, fovTo: .33, seconds: 8 },
  closeKabir: { at: [.5, 1.2, -.4], look: [-.84, 1.18, 0], fov: .44, fovTo: .35, seconds: 14 },
  two: { at: [.7, 1.12, -2.05], to: [.35, 1.12, -1.95], look: [0, .98, 0], fov: .76, seconds: 12 },
  phone: { at: [-.62, 1.32, -.5], look: [-.3, .8, -.06], fov: .5, fovTo: .42, seconds: 5 },
  phones: { at: [0, 1.62, -.62], to: [0, 1.5, -.52], look: [0, .8, -.05], fov: .56, seconds: 5 },
  smile: { at: [.42, 1.19, -.44], look: [-.84, 1.19, 0], fov: .42, fovTo: .33, seconds: 5 },
  fail: { at: [-2.2, 1.7, -6.6], to: [-2.6, 1.9, -7.8], look: [.2, 1, 0], fov: .56, seconds: 8, blur: false },
}
const CLOSE = { C050: 'closeIra', C062: 'closeIra', C074: 'closeIra', C140: 'closeIra', C040: 'closeKabir', C150: 'closeKabir',
  C080: 'closeKabir', C081: 'closeKabir', C082: 'closeKabir', C083: 'closeKabir', C061b: 'closeKabir', C085: 'closeKabir', C068: 'closeIra', C086: 'closeIra', C077: 'two', C078: 'two', C093: 'two', C094: 'two', C010: 'reveal', C097: 'closeIra' }

/** Which shot a beat of the script is seen in. */
export function shotFor({ cue, who, choosing = false, step }) {
  if (cue && CLOSE[cue]) return CLOSE[cue]
  if (who.startsWith('Margin')) return 'phones'
  if (who === 'Phone' || who.startsWith('Mummy')) return 'phone' // her calls are voiced and sit in CLOSE; this is the text
  if (choosing) return step === 'round 3' ? 'two' : 'kabir'
  return who === 'Ira' ? 'ira' : 'kabir'
}

export function phone(scene, name) {
  const root = new TransformNode(name, scene)
  const body = CreateBox(name, { width: .072, height: .008, depth: .15 }, scene)
  body.parent = root
  const shell = body.material = new PBRMaterial(name, scene)
  shell.albedoColor = new Color3(.02, .02, .025)
  shell.metallic = .2
  shell.roughness = .3
  const glass = CreatePlane(name + ' screen', { width: .066, height: .142 }, scene)
  glass.rotation.x = Math.PI / 2
  glass.position.y = .0046
  glass.parent = root
  const picture = new DynamicTexture(name, { width: 330, height: 710 }, scene, true)
  const lit = glass.material = new PBRMaterial(name + ' screen', scene)
  lit.albedoColor = Color3.Black()
  lit.emissiveTexture = picture
  lit.emissiveColor = Color3.White()
  lit.metallic = 0
  lit.roughness = .35
  const c = picture.getContext()
  const show = (title, words, call) => {
    c.fillStyle = call ? '#12302a' : words ? '#ece5dc' : '#050506'
    c.fillRect(0, 0, 330, 710)
    if (words) {
      c.textAlign = 'center'
      c.fillStyle = call ? '#fff' : '#15553f'
      if (!call) { c.fillRect(0, 0, 330, 96); c.fillStyle = '#fff' }
      c.font = '600 32px Hind'
      c.fillText(title, 165, call ? 210 : 62, 310)
      if (!call) { c.fillStyle = '#fff'; c.beginPath(); c.roundRect(16, 122, 298, 250, 16); c.fill(); c.fillStyle = '#1c1c1c' }
      c.font = '30px Hind'
      let row = '', y = call ? 262 : 168
      for (const word of words.split(' ')) {
        if (row && c.measureText(row + ' ' + word).width > 268) { c.fillText(row, 165, y); row = word; y += 40 } else row += (row && ' ') + word
      }
      c.fillText(row, 165, y)
      if (call) for (const [x, colour] of [[90, '#d3392f'], [240, '#2fae55']]) { c.fillStyle = colour; c.beginPath(); c.arc(x, 580, 42, 0, 7); c.fill() }
    }
    picture.update()
  }
  show()
  return { root, show }
}

export function chai(scene) {
  const glass = CreateLathe('chai glass', { shape: [[0, .004], [.022, .004], [.024, .03], [.031, .088], [.0295, .088], [.0225, .031], [0, .01]].map(([x, y]) => new Vector3(x, y, 0)), tessellation: 20, sideOrientation: 2 }, scene)
  const clear = glass.material = new PBRMaterial('chai glass', scene)
  clear.albedoColor = new Color3(.85, .9, .88)
  clear.alpha = .34
  clear.metallic = 0
  clear.roughness = .08
  const tea = CreateLathe('chai', { shape: [[0, .011], [.0215, .012], [.0232, .032], [.0278, .072], [0, .072]].map(([x, y]) => new Vector3(x, y, 0)), tessellation: 20, sideOrientation: 2 }, scene)
  const brew = tea.material = new PBRMaterial('chai', scene)
  brew.albedoColor = new Color3(.45, .2, .075)
  brew.metallic = 0
  brew.roughness = .3
  const plate = CreateLathe('steel plate', { shape: [[0, .002], [.045, .002], [.064, .011], [.066, .011]].map(([x, y]) => new Vector3(x, y, 0)), tessellation: 28, sideOrientation: 2 }, scene)
  const steel = plate.material = new PBRMaterial('steel plate', scene)
  steel.albedoColor = new Color3(.62, .62, .6)
  steel.metallic = .55
  steel.roughness = .34
  const root = new TransformNode('chai cup', scene)
  for (const mesh of [glass, tea, plate]) mesh.parent = root
  return root
}

/** Builds the set on the pavement. The two actors stay hidden until open(). */
export async function createDateStage(scene, view, place, floor) {
  const [cx, cz] = TABLE, ground = floor.at(cx, cz).height
  const world = ([x, y, z]) => [cx + x, ground + y, cz + z]
  const point = (x, y, z) => Vector3.FromArray(world([x, y, z]))
  const { 'chai table': set } = await installProps(scene, [{ name: 'chai table', file: 'props/chai-table.glb', at: world([0, 0, 0]), shadow: [2.6, 1.3] }], floor, place.effects.sun)
  if (!set) throw new Error('The table is missing')
  const chair = set.getChildMeshes().find(mesh => mesh.name.endsWith('chair'))
  set.getChildMeshes().find(mesh => mesh.name.endsWith('table')).material.albedoColor.set(.42, .4, .4) // an old table, not a varnished one
  const seats = [chair, chair.clone('ira chair', set)]
  seats[0].position.x = -SEAT - .1
  seats[0].rotation.y = -Math.PI / 2
  seats[1].position.x = SEAT + .1
  seats[1].rotation.y = Math.PI / 2
  const cups = [chai(scene), chai(scene)]
  cups[0].position = point(-.3, TOP, .16)
  cups[1].position = point(.3, TOP, .14)
  const phones = [phone(scene, 'Kabir phone'), phone(scene, 'Ira phone')]
  phones[0].root.position = point(-.24, TOP + .005, -.08)
  phones[1].root.position = point(.2, TOP + .005, -.1)
  phones[0].root.rotation.set(0, .35, Math.PI) // face down, as she noticed
  phones[1].root.rotation.y = -.3

  // Everything on the table stands in the light the table got.
  const extras = [seats[1], ...cups.flatMap(cup => cup.getChildMeshes()), ...phones.flatMap(({ root }) => root.getChildMeshes())]
  for (const light of scene.lights) if (light.includedOnlyMeshes.includes(chair)) light.includedOnlyMeshes.push(...extras)

  // No terrain: both only move where the shots put them, and a kerb must not make her stumble out of her chair.
  const options = { terrain: {}, assetRoot: import.meta.env.BASE_URL + 'people/', sunDirection: Vector3.FromArray(place.effects.sun.to) }
  const [kabir, ira] = await Promise.all([
    loadPerson(scene, 'kabir', { ...options, portrait: true, position: point(-SEAT, 0, 0), yaw: -Math.PI / 2 }),
    loadPerson(scene, 'ira', { ...options, iraOutfit: 'formal', position: point(SEAT, 0, 0), yaw: Math.PI / 2 }),
  ])
  for (const person of [kabir, ira]) {
    floor.follow(person.root, { shadow: false })
    person.root.setEnabled(false)
  }

  const sound = sounds()
  let film, running, active = false, voice, speaker, hidden = new Set(), walk
  // Passers-by keep off the set, and out of the lens.
  const clear = () => {
    for (const root of scene.rootNodes) {
      if (!root.isEnabled() || root === kabir.root || root === ira.root || !root.position) continue
      const x = root.position.x - cx, z = root.position.z - cz
      if (x < -5 || x > 4.2 || z < -9 || z > 1.6 || !root.getChildMeshes().some(mesh => mesh.name === 'person contact shadow')) continue
      hidden.add(root)
      root.setEnabled(false)
    }
  }
  const eyes = person => person.root.position.add(new Vector3(0, 1.17, 0))
  const seat = (person, side) => {
    person.root.position.copyFrom(point(side * SEAT, 0, 0))
    person.root.rotation.y = side * (Math.PI / 2 - .16) // both open a little towards the lens
    person.root.setEnabled(true)
    person.play('sit')
  }
  scene.onBeforeRenderObservable.add(() => {
    if (!active) return
    clear()
    walk?.(Math.min(.05, scene.getEngine().getDeltaTime() / 1000))
    const heard = Boolean(voice && !voice.paused && !voice.ended)
    ira.speak(heard && speaker === 'Ira')
    kabir.speak(heard && speaker === 'Kabir')
  })
  // Clips ease into each other, so a person needs a moment in the dark to reach the chair.
  const settle = () => new Promise(done => setTimeout(done, 550))
  const cut = name => {
    if (running === name) return
    running = name
    const shot = SHOTS[name]
    film.shot({ ...shot, at: world(shot.at), look: world(shot.look), ...(shot.to && { to: world(shot.to) }), ...(shot.lookTo && { lookTo: world(shot.lookTo) }) })
  }
  const stage = {
    kabir, ira, sound,
    /** Takes the picture. The camera, both actors and the bars are this scene's until close(). */
    async open(fresh) {
      film ??= createCinema(scene, view)
      await film.toBlack(350)
      walk = voice = undefined // a retry follows fail(), which leaves her walking away
      active = true
      film.bars(true)
      sound.unlock()
      seat(kabir, -1)
      kabir.express('neutral')
      phones[0].root.rotation.z = Math.PI
      for (const each of phones) each.show()
      running = undefined
      if (!fresh) {
        seat(ira, 1)
        stage.look()
        cut('two')
        await settle()
        await film.fromBlack(500)
        return
      }
      ira.root.setEnabled(false)
      kabir.lookAt(point(-.24, TOP, -.08))
      cut('wide')
      await settle()
      await film.fromBlack(1100)
    },
    /** Mustard comes into the frame, a chair scrapes, and she is sitting down. */
    enter() {
      ira.root.setEnabled(true)
      ira.root.rotation.y = Math.PI / 2
      ira.play('walk')
      let x = 3.1
      walk = dt => {
        x = Math.max(1.05, x - dt * 1.05)
        ira.root.position.copyFrom(point(x, 0, -.62 + Math.max(0, 1.7 - x) * .5))
        if (x === 1.05) walk = undefined
      }
      cut('enter')
      kabir.lookAt(eyes(ira))
    },
    sitDown() {
      walk = undefined
      sound.chair()
      seat(ira, 1)
      stage.look()
    },
    look() {
      kabir.lookAt(eyes(ira))
      ira.lookAt(eyes(kabir))
    },
    /** One beat: who is on screen, and whose voice moves her lips. */
    show(beat, clip) {
      const name = shotFor(beat)
      voice = clip
      speaker = beat.who
      stage.look()
      phones[0].root.setEnabled(name !== 'phone') // he has picked it up: ira-meet.js shows the handset itself
      if (name === 'phone' || name === 'phones') {
        phones[0].root.rotation.z = 0
        const phoneAt = point(-.24, TOP, -.08)
        if (beat.who === 'Phone') phones[0].show('Mummy', 'calling', true)
        else if (name === 'phone') phones[0].show('Mummy', beat.words)
        else {
          for (const each of phones) each.show(beat.who, beat.words)
          ira.lookAt(point(.2, TOP, -.1))
        }
        kabir.lookAt(phoneAt)
        if (name === 'phones') sound.buzz() // the handset on screen makes its own sound
      }
      cut(name)
    },
    /** She goes. The camera stays with him. */
    async leave() {
      voice = null
      ira.root.position.copyFrom(point(1.15, 0, -.6))
      ira.root.rotation.y = -Math.PI / 2
      ira.lookAt(null)
      ira.play('walk')
      sound.chair()
      walk = dt => { ira.root.position.x += dt * 1.05 }
      kabir.lookAt(point(3, 1.3, -.8))
      cut('smile')
      let smile = 0 // it arrives after she has gone
      const move = walk
      walk = dt => { move(dt); smile = Math.min(1, smile + dt * .55); kabir.express('half-smile', smile * smile * (3 - 2 * smile)) }
    },
    /** The table from far away, with one person at it. */
    fail() {
      voice = null
      ira.root.position.copyFrom(point(1.2, 0, -.6))
      ira.root.rotation.y = -Math.PI / 2
      ira.lookAt(null)
      ira.play('walk')
      sound.glass()
      setTimeout(sound.chair, 420)
      walk = dt => { ira.root.position.x += dt * 1.2 }
      kabir.lookAt(point(-.3, TOP, .1))
      cut('fail')
    },
    async close() {
      await film.toBlack(450)
      active = false
      walk = voice = undefined
      ira.speak(false)
      film.release()
      film.bars(false)
      for (const person of [kabir, ira]) person.root.setEnabled(false)
      for (const root of hidden) root.setEnabled(true)
      hidden = new Set()
      film.fromBlack(700) // not waited for: the street camera has to be back before the picture is
    },
  }
  return stage
}
