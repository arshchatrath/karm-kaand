// Chapter 1, Friday morning: the phone, the corridor of marksheets, the girl with the frame, then Hinge.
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
import { createCinema } from './cinema.js'
import { sounds } from './film-sound.js'
import { line, playVoice, stopVoice } from './dialogue.js'
import { loadPerson } from './people.js'
import { loadProp } from './props.js'
import { HINGE, QUESTION } from './story.js'
import './dream.css'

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
  const sound = sounds(), pressed = new Set()
  let advance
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
      clip?.addEventListener('playing', () => { clearTimeout(timer); timer = setTimeout(finish, (clip.duration || 5) * 1000 + 1500) }, { once: true })
      clip?.addEventListener('ended', () => { clearTimeout(timer); timer = setTimeout(finish, rest * 1000) }, { once: true })
      advance = finish
    })
    subtitle.hidden = true
  }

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

  // The girl pushes the same frame at more than twice the size.
  const heavy = new TransformNode('heavy frame', scene)
  const big = copy('frame', heavy)
  big.scaling.setAll(2.35)
  const back2 = CreatePlane('blank', { width: 1.25, height: 1.86, sideOrientation: 2 }, scene)
  back2.parent = heavy
  back2.position.z = -.01
  const blank = back2.material = new PBRMaterial('blank', scene)
  blank.albedoColor = new Color3(.62, .55, .45)
  blank.metallic = 0
  blank.roughness = .9
  shadows.addShadowCaster(back2)
  heavy.position.set(0, 1.0, 60)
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
    loadPerson(scene, 'ira', { ...people, iraOutfit: 'formal', brightness: .9, position: new Vector3(-9, 0, 40), yaw: 0 }),
  ])
  for (const person of [kabir, girl]) for (const mesh of person.root.getChildMeshes()) {
    if (!mesh.name.includes('shadow')) shadows.addShadowCaster(mesh, false)
  }
  girl.root.setEnabled(false)
  scene.metadata.cast = { kabir, girl }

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
  const resize = () => engine.resize()
  addEventListener('resize', resize, on)
  await scene.whenReadyAsync()
  film.shot({ at: [0, 1.1, -30.9], look: [0, 3.2, -29.9], fov: .8, fovTo: .66, seconds: 14, blur: false })
  const phoneView = html => {
    const phone = document.createElement('div')
    phone.className = 'dream-phone'
    phone.innerHTML = '<div>' + html + '</div>'
    ui.append(phone)
    return phone
  }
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
  title.innerHTML = '<p>Chapter 1</p><h2>Ek Sach Do</h2><p></p>'
  ui.append(title)
  engine.runRenderLoop(() => scene.render())
  document.body.dataset.ready = '1'
  await click(title.lastChild, 'Start')
  sound.unlock()
  title.remove()

  // A1, A2: the fan, then the phone.
  await pause(.7)
  sound.buzz()
  await pause(1.1)
  film.fromBlack(1600)
  await pause(2.4)
  sound.buzz()
  const manu = phoneView('<header>Manu<small>Friday, 7:12 AM</small></header><ol><li></li></ol><footer><div class="draft"></div></footer>')
  manu.querySelector('li').textContent = QUESTION
  await pause(1.6)
  await say('D010')
  const draft = manu.querySelector('.draft')
  const type = async words => { for (const letter of words) { draft.textContent += letter; sound.tap(); await pause(.13) } }
  await type('Theek the')
  await pause(.9)
  while (draft.textContent) { draft.textContent = draft.textContent.slice(0, -1); sound.tap(); await pause(.07) }
  await pause(.5)
  await type('38')
  const beat = setInterval(sound.heart, 1050)
  await pause(3.2)
  await film.toBlack(700)
  manu.remove()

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

  // A7: she comes from behind the camera. Only her back, the dupatta and the frame.
  mirror.setEnabled(false)
  face.dispose()
  clearInterval(beat)
  back.intensity = 150
  const spot = FRAMES[5].z + .75 // the line she pushes along, just past the 38
  kabir.lookAt(null)
  kabir.root.position.set(1.5, 0, spot + .5)
  kabir.root.rotation.y = Math.PI / 2 // facing her
  const last = frames[5]
  last.root.position.set(.95, last.y, spot - .35)
  last.root.rotation.y = Math.PI / 2
  last.lamp.setEnabled(false)
  chair.setEnabled(false)
  const key = new SpotLight('key', new Vector3(1.6, 3.4, spot - 1.8), new Vector3(-1, -1.15, .7), 1.5, 2, scene)
  key.diffuse = new Color3(1, .76, .46)
  key.intensity = 46
  girl.root.setEnabled(true)
  girl.root.rotation.set(-.2, -Math.PI / 2, 0)
  girl.play('walk')
  const gait = scene.getAnimatableByTarget(girl.skeleton)
  if (gait) gait.speedRatio = .75
  heavy.rotation.set(0, Math.PI / 2, .05)
  const push = x => {
    girl.root.position.set(x, 0, spot)
    heavy.position.set(x + .62, 1.0, spot)
  }
  push(-3.2)
  sound.scrape()
  const shove = during(5.2, t => push(-3.2 + 2.35 * t))
  film.shot({ at: [-4.1, 1.15, spot - 1.25], to: [-2.6, 1.2, spot - 1.35], look: [-1.6, 1.12, spot], lookTo: [.2, 1.18, spot], fov: .78, seconds: 5.2, sway: .016, focus: 2.1, fstop: 3 })
  const voice = say('D080', .45, 'Ladki') // her name would give the date away
  setTimeout(sound.scrape, 1700)
  setTimeout(sound.scrape, 3400)
  await Promise.all([shove, voice])

  // A8: the frame clips the 38. It drops and breaks.
  film.shot({ at: [-.6, .95, spot - 2.5], look: [.75, 1.0, spot - .3], lookTo: [.85, .35, spot - .3], fov: .74, seconds: .9, sway: .02, focus: 2.7, fstop: 3.4 })
  last.root.rotation.y = 0
  last.root.position.set(.95, last.y, spot - .5)
  for (const cord of last.cords) cord.setEnabled(false)
  const drop = last.y - .5
  during(1.1, t => push(-.85 + .7 * t))
  await during(.52, t => {
    last.root.position.y = last.y - drop * t * t
    last.root.rotation.z = -.5 * t
    last.root.rotation.x = .16 * t
  })
  sound.smash()
  film.kick(.09)
  const shards = []
  for (let i = 0; i < 26; i++) {
    const shard = CreateBox('shard', { width: .03 + Math.random() * .1, height: .02 + Math.random() * .12, depth: .006 }, scene)
    shard.material = i % 3 ? blank : string
    shard.position.set(.95 + (Math.random() - .5) * .5, .15 + Math.random() * .6, spot - .52)
    shards.push([shard, new Vector3((Math.random() - .5) * 3, 1 + Math.random() * 2.4, -Math.random() * 2.2), Math.random() * 14])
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
  await pause(.5)

  // A9: the empty frame comes at the lens and becomes the chat.
  kabir.root.setEnabled(false)
  heavy.rotation.z = 0
  girl.root.setEnabled(false)
  heavy.position.set(-.4, 1.1, spot)
  sound.scrape()
  film.shot({ at: [2.7, 1.1, spot], to: [.35, 1.1, spot], look: [-.4, 1.1, spot], fov: .8, seconds: 1.8, sway: .01, blur: false })
  key.position.set(3, 2.6, spot - .6)
  key.setDirectionToTarget(new Vector3(-.4, 1, spot))
  await pause(1.75)
  await film.toBlack(260)

  // B: Hinge. The player sends Kabir's side.
  const chat = phoneView('<header>Ira<small>Hinge · Matched</small></header><ol></ol><footer></footer>')
  const thread = chat.querySelector('ol')
  help.textContent = 'E or click to send'
  for (const [who, words] of HINGE) {
    if (who === 'Kabir') { help.hidden = false; await click(chat.querySelector('footer'), words); help.hidden = true; sound.tap() }
    else { await pause(1.3); sound.buzz() }
    const bubble = document.createElement('li')
    if (who === 'Kabir') bubble.className = 'me'
    bubble.textContent = words
    thread.append(bubble)
    await pause(.5)
  }
  await click(chat.querySelector('footer'), 'Phone band karo')
  chat.remove()
  await pause(.3)
  stopVoice()
  sound.close()
  events.abort()
  engine.stopRenderLoop()
}
