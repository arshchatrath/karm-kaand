// Chapter 1, Friday morning: the phone, the corridor of marksheets, the girl who pushes the picture away, then Hinge.
// It is its own small scene, so nothing of the city loads behind it. Shots: docs/story/CHAPTER-1-SHOTS.md.
import { Scene } from '@babylonjs/core/scene.js'
import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { Color3, Color4 } from '@babylonjs/core/Maths/math.color.js'
import { SpotLight } from '@babylonjs/core/Lights/spotLight.js'
import { PointLight } from '@babylonjs/core/Lights/pointLight.js'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight.js'
import { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator.js'
import '@babylonjs/core/Lights/Shadows/shadowGeneratorSceneComponent.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder.js'
import { CreatePlane } from '@babylonjs/core/Meshes/Builders/planeBuilder.js'
import { CreateCylinder } from '@babylonjs/core/Meshes/Builders/cylinderBuilder.js'
import { RenderTargetTexture } from '@babylonjs/core/Materials/Textures/renderTargetTexture.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { ImageProcessingConfiguration } from '@babylonjs/core/Materials/imageProcessingConfiguration.js'
import { Space } from '@babylonjs/core/Maths/math.axis.js'
import { createCinema } from './cinema.js'
import { PICTURE, WALK_IN, GRIP, LET_GO, END as BLACK, JOLT, HEAVE_STARTS, heave, lensAt, smooth } from './dream-push.js'
import { sounds } from './film-sound.js'
import { line, playVoice, stopVoice } from './dialogue.js'
import { loadPerson } from './people.js'
import { loadProp } from './props.js'
import { HINGE, QUESTION } from './story.js'
import './dream.css'
import { PHONE_CONTACTS } from './phone-frame.js'
import { mountPhone } from './phone-mount.js'
import { createCityAmbience } from './city-ambience.js'
import { soundEnabled } from './foley.js'
import { chapterTitle } from './chapters.js'

// Each frame hangs lower than the last and on the other side. `y` is its middle.
export const FRAMES = [
  { title: 'Class 10', score: '91%', voice: 'D020' },
  { title: 'Class 12', score: '74%', voice: 'D030' },
  { title: 'Mock 1', score: '61/180', voice: 'D040' },
  { title: 'Mock 2', score: '52/180', voice: 'D050' },
  { title: 'Nakul Sethi', score: 'AIR 9', voice: 'D060', poster: true },
  { title: 'Mock 3', score: '38/180' },
].map((frame, i) => ({ ...frame, z: 4 + i * 3.1, x: i === 5 ? .62 : i % 2 ? .82 : -.82, y: 2.02 - i * .14 }))
const END = FRAMES[5].z + 2.1, MIRROR = END + 1.9
const BASE = import.meta.env?.BASE_URL ?? './'

function paper(scene, { title, score, poster }) {
  const texture = new DynamicTexture('sheet ' + score, { width: 512, height: 758 }, scene, true)
  const c = texture.getContext()
  const text = (words, y, font, colour) => { c.fillStyle = colour; c.font = font; c.fillText(words, 256, y, 460) }
  c.textAlign = 'center'
  c.fillStyle = poster ? '#c9471f' : '#efe5cf'
  c.fillRect(0, 0, 512, 758)
  if (poster) {
    c.fillStyle = '#f4c04e'
    c.beginPath(); c.arc(256, 340, 190, 0, 7); c.fill()
    c.fillStyle = '#3a1c14' // a graduate cut out of paper
    c.beginPath(); c.arc(256, 292, 66, 0, 7); c.fill()
    c.beginPath(); c.ellipse(256, 486, 140, 128, 0, Math.PI, 0); c.fill()
    c.fillStyle = '#c9471f'
    c.fillRect(60, 486, 392, 60)
    text('MARGIN COACHING', 74, '600 38px Hind', '#fff3da')
    text(title, 584, '64px "Yatra One"', '#fff3da')
    text(score, 700, '600 110px Hind', '#ffd667')
  } else {
    c.strokeStyle = '#8b7450'; c.lineWidth = 3
    c.strokeRect(22, 22, 468, 714); c.strokeRect(32, 32, 448, 694)
    text('MARKSHEET', 96, '600 34px Hind', '#5b4527')
    text(title, 172, '58px "Yatra One"', '#2c2114')
    c.lineWidth = 1.5
    for (let row = 0; row < 7; row++) {
      const y = 232 + row * 38
      c.beginPath(); c.moveTo(60, y); c.lineTo(452, y); c.stroke()
      c.fillStyle = '#80694a'; c.fillRect(74, y + 13, 120 + row * 37 % 90, 8); c.fillRect(384, y + 13, 44, 8)
    }
    text(score, 646, '600 ' + (score.length > 4 ? 122 : 156) + 'px Hind', parseInt(score) > 70 && score.includes('%') ? '#1d6b3a' : '#b3202c')
    c.strokeStyle = '#b3202c'; c.lineWidth = 6
    c.beginPath(); c.ellipse(256, 602, 208, 84, -.06, 0, 7); c.stroke()
  }
  texture.update()
  return texture
}

/** Plays from the phone to Hinge. Resolves when Kabir's last message has its answer. */
export async function playDream(engine, canvas) {
  document.body.classList.add('dreaming')
  const ui = document.createElement('div')
  ui.id = 'dream'
  ui.innerHTML = '<p id="dream-line" aria-live="polite" hidden></p><p id="dream-help" hidden></p>'
  document.body.append(ui)
  const subtitle = ui.querySelector('#dream-line'), help = ui.querySelector('#dream-help')
  const sound = sounds(), pressed = new Set(), room = createCityAmbience('fan')
  room.setEnabled(soundEnabled())
  let advance, sent
  const phone = mountPhone(ui, { subtitle, onSend: () => sent?.() })
  const events = new AbortController(), on = { signal: events.signal, capture: true }
  addEventListener('keydown', e => {
    pressed.add(e.code)
    if (['KeyE', 'Enter', 'Space'].includes(e.code) && advance && !e.repeat) {
      e.preventDefault()
      advance()
    }
    if (e.code.startsWith('Arrow') || e.code === 'Space') e.preventDefault()
  }, on)
  addEventListener('keyup', e => pressed.delete(e.code), on)
  addEventListener('blur', () => pressed.clear(), on)
  canvas.addEventListener('pointerdown', () => advance?.(), on)

  const pause = seconds => new Promise(done => {
    const timer = setTimeout(finish, seconds * 1000)
    function finish() { clearTimeout(timer); if (advance === finish) advance = undefined; done() }
    advance = finish
  })
  // The voice decides how long a line lasts. A silent or missing clip falls back to reading speed.
  const say = async (id, rest = .45, name) => {
    const { speaker, text } = line(id)
    subtitle.innerHTML = '<small></small><span></span>'
    subtitle.firstChild.textContent = name ?? speaker
    subtitle.lastChild.textContent = text
    subtitle.hidden = false
    const clip = playVoice(id)
    await new Promise(done => {
      const finish = () => { clearTimeout(timer); if (advance === finish) advance = undefined; stopVoice(); done() }
      let timer = setTimeout(finish, 1400 + text.length * 62)
      clip?.addEventListener('playing', () => { clearTimeout(timer); timer = setTimeout(finish, (Number.isFinite(clip.duration) ? clip.duration : 5) * 1000 + 1500) }, { once: true })
      clip?.addEventListener('ended', () => { clearTimeout(timer); timer = setTimeout(finish, rest * 1000) }, { once: true })
      advance = finish
    })
    subtitle.hidden = true
  }

  // A7 to A9 play on a black stage in front of the corridor. Made first, so anything that falls back to the newest scene finds the corridor.
  const stage = new Scene(engine)
  stage.clearColor = new Color4(0, 0, 0, 1)
  stage.metadata = { highPolyPeople: true }
  Object.assign(stage.imageProcessingConfiguration, { toneMappingEnabled: true, toneMappingType: 1, contrast: 1.22, exposure: 1.55, vignetteEnabled: true, vignetteWeight: 1.8 })
  const scene = new Scene(engine)
  scene.clearColor = new Color4(.006, .005, .008, 1)
  scene.metadata = { highPolyPeople: true, portraitDetail: true }
  scene.fogMode = Scene.FOGMODE_EXP2
  scene.fogColor = new Color3(.012, .010, .014)
  scene.fogDensity = .052
  const camera = new FreeCamera('scout', new Vector3(0, 1.5, 0), scene)
  camera.minZ = .05
  camera.maxZ = 60
  const film = createCinema(scene, camera, { grade: true })
  Object.assign(film.pipeline, { bloomEnabled: true, bloomThreshold: .72, bloomWeight: .34, bloomScale: .5, grainEnabled: true })
  film.pipeline.grain.intensity = 7
  film.pipeline.grain.animated = true
  Object.assign(film.pipeline.imageProcessing, { toneMappingEnabled: true, toneMappingType: 1, contrast: 1.22, exposure: 1.55, vignetteEnabled: true, vignetteWeight: 1.8 })
  film.bars(true)

  const load = (file, u, v, linear) => {
    const texture = new Texture(BASE + file, scene)
    texture.uScale = u
    texture.vScale = v
    texture.gammaSpace = !linear
    texture.anisotropicFilteringLevel = 8
    return texture
  }
  const surface = (name, u, v, tint, roughness) => {
    const material = new PBRMaterial(name, scene)
    material.albedoTexture = load(name + '_Diffuse.jpg', u, v)
    material.bumpTexture = load(name + '_nor_gl.jpg', u, v, true)
    material.albedoColor = new Color3(...tint)
    material.metallic = 0
    material.roughness = roughness
    material.maxSimultaneousLights = 8
    return material
  }
  const wall = surface('white_plaster_02', 3, 2, [.52, .47, .44], .82)
  const long = surface('white_plaster_02', 2, 9, [.52, .47, .44], .82) // a box turns its texture on the side faces
  const floor = surface('granite_tile', 5, 22, [.42, .37, .34], .28)
  const slab = (name, size, at, material) => {
    const mesh = CreateBox(name, { width: size[0], height: size[1], depth: size[2] }, scene)
    mesh.position.set(...at)
    mesh.material = material
    mesh.receiveShadows = true
    return mesh
  }
  const LENGTH = 24, ROOM = MIRROR - 4.6 // the corridor opens into a wider dark room before the mirror
  slab('floor', [9, .1, LENGTH + 8], [0, -.05, LENGTH / 2 - 2], floor)
  for (const side of [-1, 1]) {
    slab('wall', [.2, 4, ROOM + 6], [side * 1.75, 2, (ROOM - 6) / 2], long)
    slab('room side', [.2, 4, 5.4], [side * 4.4, 2, ROOM + 2.6], wall)
    slab('room lip', [2.7, 4, .2], [side * 3.1, 2, ROOM], wall)
  }
  slab('end', [9, 4, .2], [0, 2, MIRROR + .14], wall)

  scene.ambientColor = Color3.Black()
  const sky = new HemisphericLight('sky', Vector3.Up(), scene)
  sky.intensity = .34
  sky.diffuse = new Color3(.55, .62, .9)
  sky.groundColor = new Color3(.16, .1, .08)
  // A cold window light from the far end throws every shadow towards the player.
  const back = new SpotLight('back', new Vector3(0, 3.5, MIRROR - .4), new Vector3(0, -.24, -1), 1.35, 3, scene)
  back.diffuse = new Color3(.58, .7, 1)
  back.intensity = 130
  back.shadowMinZ = .5
  back.shadowMaxZ = 28
  const shadows = new ShadowGenerator(2048, back)
  shadows.usePercentageCloserFiltering = true
  shadows.bias = .0006
  shadows.normalBias = .01

  const node = await loadProp(scene, { name: 'dream', file: 'props/dream.glb', at: [0, -50, 0] })
  const parts = Object.fromEntries(node.getChildMeshes().map(mesh => [mesh.name.replace('dream ', ''), mesh]))
  for (const mesh of Object.values(parts)) {
    mesh.material.metallic = Math.min(.35, mesh.material.metallic ?? 0)
    mesh.material.maxSimultaneousLights = 6
  }
  const copy = (name, parent) => {
    const mesh = parts[name].clone(name, parent)
    mesh.receiveShadows = true
    shadows.addShadowCaster(mesh)
    return mesh
  }
  const string = new PBRMaterial('string', scene)
  string.albedoColor = new Color3(.2, .14, .09)
  string.metallic = 0
  string.roughness = 1
  const hang = (frame, scale) => {
    const root = new TransformNode('frame ' + frame.score, scene)
    root.position.set(frame.x, frame.y, frame.z)
    copy('frame', root).scaling.setAll(scale)
    const sheet = CreatePlane('sheet', { width: .53 * scale, height: .784 * scale }, scene)
    sheet.position.z = -.006 * scale
    sheet.parent = root
    const material = sheet.material = new PBRMaterial('sheet', scene)
    material.albedoTexture = paper(scene, frame)
    material.metallic = 0
    material.roughness = .75
    material.maxSimultaneousLights = 6
    shadows.addShadowCaster(sheet)
    const height = 3.9 - frame.y - .42 * scale
    const cords = [-1, 1].map(side => {
      const cord = CreateCylinder('cord', { diameter: .012, height, tessellation: 6 }, scene)
      cord.position.set(side * .2 * scale, .42 * scale + height / 2, .01)
      cord.material = string
      cord.parent = root
      return cord
    })
    const lamp = new SpotLight('lamp ' + frame.score, new Vector3(frame.x * .5, 3.4, frame.z - 1.5), new Vector3(frame.x * .5, frame.y - 3.4, 1.5), .95, 14, scene)
    lamp.diffuse = new Color3(1, .72, .4)
    lamp.intensity = 46 - frame.dim * 3.4
    lamp.includedOnlyMeshes = [...root.getChildMeshes(), ...scene.meshes.filter(m => ['floor', 'wall'].includes(m.name))]
    lamp.range = 6
    return { ...frame, root, lamp, cords }
  }
  // Two lamps reach any one wall at a time, so only the nearest ones are on.
  const frames = FRAMES.map((frame, i) => hang({ ...frame, dim: i }, i === 5 ? 1.12 : 1))
  const chair = copy('chair', null)
  chair.position.set(-1.15, 0, FRAMES[5].z + .35)
  chair.rotation.y = -.7
  // Where the scooter stood: an oil stain and the dust round its stand.
  const stain = CreatePlane('scooter mark', { width: 1.5, height: .75 }, scene)
  stain.rotation.set(Math.PI / 2, .2, 0)
  stain.position.set(-1.1, .006, FRAMES[5].z - 1.05)
  const mark = new DynamicTexture('scooter mark', { width: 512, height: 256 }, scene, true)
  const ink = mark.getContext()
  for (const [x, y, r, a] of [[230, 140, 74, .85], [288, 122, 44, .7], [190, 166, 34, .6]]) {
    const glow = ink.createRadialGradient(x, y, 2, x, y, r)
    glow.addColorStop(0, `rgba(9,7,6,${a})`)
    glow.addColorStop(1, 'rgba(9,7,6,0)')
    ink.fillStyle = glow
    ink.fillRect(0, 0, 512, 256)
  }
  ink.strokeStyle = 'rgba(190,176,150,.45)'
  ink.lineWidth = 9
  ink.strokeRect(24, 22, 464, 212)
  mark.hasAlpha = true
  mark.update()
  const flat = stain.material = new PBRMaterial('scooter mark', scene)
  flat.albedoTexture = mark
  flat.useAlphaFromAlbedoTexture = true
  flat.transparencyMode = PBRMaterial.PBRMATERIAL_ALPHABLEND
  flat.metallic = 0
  flat.roughness = .5
  const papa = new PointLight('empty chair', new Vector3(-1, 1.9, FRAMES[5].z - .3), scene)
  papa.diffuse = new Color3(1, .72, .42)
  papa.intensity = 14
  papa.range = 4
  papa.includedOnlyMeshes = [chair, stain, ...scene.meshes.filter(m => ['floor', 'wall'].includes(m.name))]
  const fan = new TransformNode('fan', scene)
  const blades = copy('fan-blades', fan)
  copy('fan', fan)
  fan.position.set(0, 3.2, -30)
  const ceiling = slab('ceiling', [6, .1, 6], [0, 3.26, -30], wall)
  const bedside = new PointLight('phone glow', new Vector3(.5, 1.3, -29.4), scene)
  bedside.diffuse = new Color3(.72, .82, 1)
  bedside.intensity = 9
  bedside.includedOnlyMeshes = [ceiling, ...fan.getChildMeshes()]
  const mirror = copy('mirror', null)
  mirror.scaling.setAll(2.1)
  mirror.position.set(0, 1.62, MIRROR)
  const people = { assetRoot: BASE + 'people/', sunDirection: new Vector3(.35, -.55, -.8) }
  const [kabir, girl] = await Promise.all([
    loadPerson(scene, 'kabir', { ...people, portrait: true, brightness: 1, position: new Vector3(0, 0, .6), yaw: Math.PI }),
    loadPerson(stage, 'ira', { ...people, iraOutfit: 'formal', brightness: .9, position: new Vector3(-9, 0, 0), yaw: 0 }),
  ])
  for (const mesh of kabir.root.getChildMeshes()) {
    if (!mesh.name.includes('shadow')) shadows.addShadowCaster(mesh, false)
  }
  scene.metadata.cast = { kabir, girl }

  // The picture: the corridor's own camera, grade and all, renders into it, so it looks like the screen until it moves.
  const picture = new RenderTargetTexture('picture', { width: engine.getRenderWidth(), height: engine.getRenderHeight() }, scene, false, true, 0, false, Texture.BILINEAR_SAMPLINGMODE)
  picture.wrapU = picture.wrapV = Texture.CLAMP_ADDRESSMODE
  const lens = new FreeCamera('stage lens', new Vector3(0, 1, 0), stage)
  lens.fov = PICTURE.fov
  lens.minZ = .05
  const lead = new TransformNode('picture corner', stage) // the bottom front corner it leads with
  const glass = CreatePlane('picture', { size: 1 }, stage)
  const shown = glass.material = new StandardMaterial('picture', stage)
  shown.diffuseColor = Color3.Black()
  shown.specularColor = Color3.Black()
  shown.emissiveTexture = picture
  shown.disableLighting = true
  shown.imageProcessingConfiguration = new ImageProcessingConfiguration()
  shown.imageProcessingConfiguration.isEnabled = false // graded once already, in the corridor
  const rim = CreateBox('picture edge', { size: 1 }, stage)
  const paint = rim.material = new StandardMaterial('picture edge', stage)
  paint.diffuseColor = new Color3(.62, .56, .48)
  paint.specularColor = new Color3(.04, .04, .04)
  for (const mesh of [glass, rim]) mesh.parent = lead
  const board = new HemisphericLight('picture edge', new Vector3(-.7, .5, -.5), stage)
  board.intensity = .8
  board.includedOnlyMeshes = [rim]
  const spill = new PointLight('picture spill', Vector3.Zero(), stage) // the corridor's light on her
  spill.parent = lead
  spill.diffuse = new Color3(1, .78, .52)
  spill.intensity = 2.4
  spill.range = 3.5
  spill.excludedMeshes = [glass, rim]

  const tick = new Set()
  scene.onBeforeRenderObservable.add(() => {
    const dt = Math.min(.05, engine.getDeltaTime() / 1000)
    blades.rotation.y += dt * 2.1
    for (const act of [...tick]) act(dt)
  })
  const during = (seconds, act) => new Promise(done => {
    let t = 0
    const step = dt => {
      t = Math.min(1, t + dt / seconds)
      act(t, dt)
      if (t === 1) { tick.delete(step); done() }
    }
    tick.add(step)
  })
  const resize = () => {
    engine.resize()
    if (picture.getInternalTexture()) picture.resize({ width: engine.getRenderWidth(), height: engine.getRenderHeight() }) // gone after A9
  }
  addEventListener('resize', resize, on)
  await Promise.all([scene.whenReadyAsync(), stage.whenReadyAsync()])
  film.shot({ at: [0, 1.1, -30.9], look: [0, 3.2, -29.9], fov: .8, fovTo: .66, seconds: 14, blur: false })
  const click = (parent, words) => new Promise(done => {
    const button = document.createElement('button')
    button.type = 'button'
    button.textContent = words
    const go = () => { if (!button.isConnected) return; advance = undefined; button.remove(); done() }
    button.onclick = go
    advance = go
    parent.append(button)
    button.focus()
  })

  // Title. The first press also lets the browser play sound.
  await film.toBlack(0)
  const title = document.createElement('div')
  title.id = 'dream-title'
  title.innerHTML = `<p>Chapter 1</p><h2>${chapterTitle(1)}</h2><p></p>`
  ui.append(title)
  if (document.body.dataset.guest) title.lastChild.insertAdjacentHTML('beforebegin', '<small>Not signed in: your progress is not kept after this visit. Sign in from the Menu to save it.</small>')
  stage.render() // under the title, so her shaders are built before she is needed
  engine.runRenderLoop(() => scene.render())
  document.body.dataset.ready = '1'
  await click(title.lastChild, 'Start')
  sound.unlock()
  title.remove()

  // A1, A2: the fan, then the phone.
  await pause(.5)
  sound.buzz()
  await pause(.7)
  film.splash({ seconds: 1.9 })
  await pause(2.4)
  phone.open('chat', { ...PHONE_CONTACTS.manu, time: '7:12', date: 'Friday', editable: false, sendable: false, navigation: false })
  phone.showMessage(QUESTION)
  await pause(1.6)
  await say('D010')
  await phone.type('Theek the', { interval: 130 })
  await pause(.9)
  await phone.type('', { erase: true, interval: 70 })
  await pause(.5)
  await phone.type('38', { interval: 130 })
  const beat = setInterval(sound.heart, 1050)
  await pause(3.2)
  await film.toBlack(700)
  phone.close()
  room.setPlace('room')

  // A3 to A5: the corridor. The player walks and the voices come with the frames.
  let walked = .6, speed = 0, stride = 0, walking = true, moving = false, reached = -1, speaking = Promise.resolve()
  const lamps = z => frames.forEach(({ lamp, z: at }) => lamp.setEnabled(Math.abs(at - z - 1.2) < 5))
  lamps(0)
  film.shot({ at: [.55, .75, -2.6], look: [0, 1.35, 5], fov: .82, seconds: 1, sway: .008, focus: 4, fstop: 4 })
  help.textContent = 'Hold W to walk'
  help.hidden = false
  film.fromBlack(1500)
  const arrived = new Promise(done => {
    const walk = dt => {
      if (!walking) return
      const wish = pressed.has('KeyW') || pressed.has('ArrowUp') ? 1.12 - .07 * Math.max(0, reached) : 0
      speed += (wish - speed) * (1 - Math.exp(-dt * 7))
      if (speed < .03) speed = 0
      if (Boolean(speed) !== moving) {
        moving = Boolean(speed)
        kabir.play(moving ? 'walk' : 'idle')
        if (moving) help.hidden = true
      }
      const clip = scene.getAnimatableByTarget(kabir.skeleton)
      if (clip) clip.speedRatio = moving ? Math.max(.35, speed / .98) : 1
      walked = Math.min(END, walked + speed * dt)
      stride += speed * dt
      if (stride > .66) { stride = 0; sound.step() }
      kabir.root.position.z = walked
      lamps(walked)
      const next = frames[reached + 1]
      if (next && walked > next.z - 2) {
        reached++
        if (next.voice) speaking = speaking.then(() => say(next.voice))
      }
      // Low and wide at first, then closer and longer as the marks fall.
      const near = Math.min(1, walked / END), side = Math.sin(walked * .5) * .16
      const eye = [.34 - near * .5 + side * .5, // between the frames, never through one
        .8 + near * .75, walked - 3.3 + near * 1.1]
      const watch = next ?? frames[5]
      film.follow({ at: eye, look: [watch.x * .32, 1.42 + (watch.y - 1.5) * .3, walked + 3.2], fov: .86 - near * .2, sway: .008, focus: 2.6 + near * .6, fstop: 3.6 }, dt)
      // A frame sways as he passes under it.
      for (const f of frames) f.root.rotation.z = Math.sin(performance.now() / 900 + f.z) * .012
      if (walked === END) { walking = false; tick.delete(walk); kabir.play('idle'); done() }
    }
    tick.add(walk)
  })
  await arrived
  await speaking
  help.hidden = true
  // A5: silence. His father's chair and the place where the scooter stood.
  film.shot({ at: [.75, .62, FRAMES[5].z - 2.4], to: [.35, .72, FRAMES[5].z - 2], look: [-.55, .5, FRAMES[5].z + .1], lookTo: [.05, 1.05, FRAMES[5].z], fov: .72, seconds: 5, focus: 2.4 })
  await pause(4.6)

  // A6: what the mirror sees.
  kabir.root.position.set(0, 0, MIRROR - 1.15)
  mirror.rotation.y = Math.PI
  mirror.position.set(0, 1.66, MIRROR - .62)
  mirror.scaling.setAll(1.12)
  const face = new PointLight('mirror light', new Vector3(.55, 1.95, MIRROR - .35), scene)
  face.diffuse = new Color3(1, .82, .62)
  face.intensity = 1.6
  face.includedOnlyMeshes = kabir.root.getChildMeshes()
  back.intensity = 40
  film.shot({ at: [0, 1.6, MIRROR + .02], to: [0, 1.6, MIRROR - .1], look: [0, 1.57, MIRROR - 1.15], fov: .72, fovTo: .62, seconds: 8, sway: .003, focus: 1.0, fstop: 5 })
  kabir.lookAt(new Vector3(0, 1.6, MIRROR))
  await pause(2.6)
  await say('D070', 1)

  // A7: the corridor holds. Then it turns out to be a picture, and she walks in beside it. Her back, the dupatta, her hands.
  mirror.setEnabled(false)
  face.dispose()
  clearInterval(beat)
  back.intensity = 150
  const spot = FRAMES[5].z + .75 // where Kabir stands, just past the 38
  kabir.lookAt(null)
  kabir.root.position.set(1.5, 0, spot + .5)
  kabir.root.rotation.y = Math.PI / 2 // facing the left of the picture, where she will be
  const last = frames[5]
  last.root.position.set(.95, last.y, spot - .35)
  last.root.rotation.y = Math.PI / 2
  last.lamp.setEnabled(false)
  chair.setEnabled(false)
  const key = new SpotLight('key', new Vector3(1.6, 3.4, spot - 1.8), new Vector3(-1, -1.15, .7), 1.5, 2, scene)
  key.diffuse = new Color3(1, .76, .46)
  key.intensity = 46
  film.shot({ at: [-1.6, 1.3, spot - 1.5], to: [-1.5, 1.3, spot - 1.45], look: [1.2, 1.15, spot + .1], fov: .72, seconds: 12, sway: .008, focus: 3.6, fstop: 3.4 })
  // Draw the corridor into the picture once a frame while it holds, so every material is ready for it before the swap.
  picture.renderList = scene.meshes
  const warm = scene.onAfterRenderObservable.add(() => picture.render())
  await during(.6, () => {})
  scene.onAfterRenderObservable.remove(warm)

  // A8: the 38 is knocked off its cords inside the picture, and breaks into 38 pieces.
  const shards = []
  const breakSheet = async () => {
    for (const cord of last.cords) cord.setEnabled(false)
    const drop = last.y - .5
    await during(.52, t => {
      last.root.position.y = last.y - drop * t * t
      last.root.rotation.z = -.5 * t
      last.root.rotation.x = .16 * t
    })
    sound.smash()
    film.kick(.09)
    const [paper, wood] = ['sheet', 'frame'].map(name => last.root.getChildMeshes().find(mesh => mesh.name === name).material)
    for (let i = 0; i < 38; i++) {
      const shard = CreateBox('shard', { width: .03 + Math.random() * .1, height: .02 + Math.random() * .12, depth: .006 }, scene)
      shard.material = i % 3 ? paper : wood
      shard.position.set(.95 + (Math.random() - .5) * .3, .15 + Math.random() * .6, spot - .35 + (Math.random() - .5) * .5)
      shards.push([shard, new Vector3(.4 - Math.random() * 2.6, 1 + Math.random() * 2.4, (Math.random() - .5) * 3), Math.random() * 14])
    }
    await during(1.25, (t, dt) => {
      last.root.rotation.x = .16 + 1.36 * Math.min(1, t * 2.4) ** 2
      last.root.position.y = .5 - .46 * Math.min(1, t * 2.4) ** 2
      for (const [shard, v, spin] of shards) {
        if (shard.position.y < .012) { shard.position.y = .008; shard.rotation.x = Math.PI / 2; continue }
        v.y -= 9.8 * dt
        shard.position.addInPlace(v.scale(dt))
        shard.rotation.x += spin * dt
        shard.rotation.z += spin * .7 * dt
      }
    })
  }

  // From here the corridor's camera films into `picture`, which stands on the stage exactly where the screen was.
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches
  const skin = girl.root.getChildMeshes().find(mesh => mesh.skeleton)
  const bone = name => girl.skeleton.bones.find(b => b.name === name)
  const arms = ['l', 'r'].map(side => ['upperarm_', 'lowerarm_', 'hand_'].map(part => bone(part + side)))
  const head = bone('head')
  const gait = girl.skeleton.getAnimationRange('walk'), span = gait.to - gait.from
  const loop = (girl.skeleton.metadata?.walkSpeed ?? 1.25) * span / 30 // metres one walk loop covers, so her feet keep up
  const turn = 1, toward = new Vector3(Math.cos(turn), 0, Math.sin(turn)) // into the picture, away from the lens
  const right = new Vector3(toward.z, 0, -toward.x), down = new Vector3(0, -1, 0)
  const refresh = node => { if (node.parent) refresh(node.parent); node.computeWorldMatrix(true) }
  const onPicture = (x, y, z) => Vector3.TransformCoordinates(new Vector3(x, y, z), lead.getWorldMatrix())
  // Turns `part` so the bone after it points at `goal`.
  const aim = (part, tip, goal) => {
    const from = part.getAbsolutePosition(skin), was = tip.getAbsolutePosition(skin).subtract(from).normalize()
    const want = goal.subtract(from).normalize(), axis = Vector3.Cross(was, want), sin = axis.length()
    if (sin < 1e-4) return
    const angle = Math.atan2(sin, Vector3.Dot(was, want))
    axis.scaleInPlace(1 / sin)
    part.rotate(axis, angle, Space.WORLD, skin)
    const now = tip.getAbsolutePosition(skin).subtract(from).normalize()
    if (Vector3.Dot(now, want) < Vector3.Dot(was, want)) part.rotate(axis, -2 * angle, Space.WORLD, skin)
  }
  // Two bones: the elbow bends towards `pole` and the hand lands on `goal`.
  const reach = ([upper, lower, hand], goal, pole) => {
    const s = upper.getAbsolutePosition(skin), e = lower.getAbsolutePosition(skin)
    const a = Vector3.Distance(s, e), b = Vector3.Distance(e, hand.getAbsolutePosition(skin)), to = goal.subtract(s)
    const d = Math.min(a + b - .001, Math.max(.01, to.length())), dir = to.normalize()
    const along = (a * a - b * b + d * d) / (2 * d), out = Math.sqrt(Math.max(0, a * a - along * along))
    const bend = pole.subtract(dir.scale(Vector3.Dot(pole, dir))).normalize()
    aim(upper, lower, s.add(dir.scale(along)).addInPlace(bend.scaleInPlace(out)))
    aim(lower, hand, goal)
  }
  let u = 0, trod = 0, steps = 0, placed = false, letGo, voice, broken, finish
  const fired = new Set(), ended = new Promise(done => { finish = done })
  const once = (name, at, act) => { if (u >= at && !fired.has(name)) { fired.add(name); act() } }
  const push = () => {
    u += Math.min(.05, engine.getDeltaTime() / 1000)
    const aspect = engine.getAspectRatio(lens), h = 2 * PICTURE.depth * Math.tan(PICTURE.fov / 2), w = h * aspect
    const { shift, roll, yaw } = heave(u, still)
    lead.position.set(w / 2 + shift * w, 0, PICTURE.depth)
    lead.rotation.set(0, yaw, -roll) // it tips onto the corner it leads with
    glass.position.set(-w / 2, h / 2, 0)
    glass.scaling.set(w, h, 1)
    rim.position.set(-w / 2, h / 2, PICTURE.thick / 2 + .003)
    rim.scaling.set(w, h, PICTURE.thick)
    spill.position.set(-w + .6, 1.3, -.7)
    refresh(lead)
    const at = lensAt(u, aspect, still)
    lens.position.set(at.x, h / 2, at.z)
    lens.setTarget(new Vector3(at.x, h / 2, at.z + 1))

    // An arm's length from its leading edge, or walking there, or the few steps after she lets go.
    const edge = onPicture(-w, 0, 0)
    edge.y = 0
    let place = edge.subtract(toward.scale(PICTURE.reach))
    place.subtractInPlace(toward.scale(1.6 * (1 - smooth((u - WALK_IN[0]) / WALK_IN[1]))))
    if (u >= LET_GO) {
      letGo ??= place
      place = letGo.add(new Vector3(.4 * smooth((u - LET_GO) / .9), 0, 0))
    }
    if (placed) trod += Vector3.Distance(girl.root.position, place)
    placed = true
    girl.root.position.copyFrom(place)
    if (u > LET_GO + 1) girl.play('idle')
    else girl.play('walk', { frame: trod / loop % 1 * span })
    if (trod > (steps + 1) * loop / 2) { steps++; sound.step() }
    const grip = smooth((u - GRIP) / .45) * (1 - smooth((u - LET_GO) / .35))
    girl.root.rotation.set(-.22 * grip, -Math.PI / 2 - turn, 0)
    refresh(skin)
    if (grip > 0) arms.forEach((arm, i) => {
      // Her right hand flat on the front by the edge, her left on the edge itself.
      const goal = i ? onPicture(-w + .05, 1.18, -.015) : onPicture(-w - .015, 1.36, .05)
      const side = i ? right : right.negate()
      reach(arm, Vector3.Lerp(arm[2].getAbsolutePosition(skin), goal, grip), side.scale(.6).addInPlace(down).subtractInPlace(toward.scale(.3)))
    })
    head.rotate(Vector3.Up(), -.85, Space.WORLD, skin) // her face turned further away

    HEAVE_STARTS.forEach((start, i) => once('heave ' + i, start, () => { sound.scrape(); film.kick(.03) }))
    once('voice', GRIP + .3, () => { voice = say('D080', .45, 'Ladki') }) // her name would give the date away
    once('look', HEAVE_STARTS[0] + .3, () => kabir.lookAt(new Vector3(-2.2, 1.5, spot - 2)))
    once('jolt', JOLT, () => { broken = breakSheet() })
    once('slide', LET_GO, () => sound.scrape(1.1))
    once('gone', BLACK, finish)
  }
  const show = () => stage.render()
  stage.onBeforeRenderObservable.add(push)
  camera.outputRenderTarget = picture
  engine.runRenderLoop(show)
  await ended
  await Promise.all([voice, broken])

  // A9: the black behind the picture becomes the chat.
  await film.toBlack(260)
  engine.stopRenderLoop(show)
  camera.outputRenderTarget = null
  girl.dispose()
  stage.dispose()
  picture.dispose()
  for (const [shard] of shards) shard.dispose()

  // B: Hinge. The player sends Kabir's side.
  phone.open('chat', { ...PHONE_CONTACTS.ira, app: 'Hinge · Matched', time: '7:31', date: 'Friday', editable: false, navigation: false })
  help.textContent = 'E or click the arrow to send'
  for (const [who, words] of HINGE) {
    if (who === 'Kabir') {
      const answered = new Promise(done => { sent = done })
      await phone.type(words, { interval: 38 })
      help.hidden = false
      advance = phone.send
      await answered
      advance = sent = undefined
      help.hidden = true
    } else {
      await pause(1.3)
      phone.showMessage(words)
    }
    await pause(.5)
  }
  const shut = document.createElement('div')
  shut.id = 'dream-shut'
  ui.append(shut)
  await click(shut, 'Phone band karo')
  phone.dispose()
  await pause(.3)
  stopVoice()
  sound.close()
  room.dispose()
  events.abort()
  engine.stopRenderLoop()
}
