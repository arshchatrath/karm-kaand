import { Engine } from '@babylonjs/core/Engines/engine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { ArcRotateCamera } from '@babylonjs/core/Cameras/arcRotateCamera.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { Color3, Color4 } from '@babylonjs/core/Maths/math.color.js'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js'
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { loadPerson } from './people.js'
import { characters, groups } from './characters.js'

const quality = { close: 'Face close-up', talk: 'Conversation distance', street: 'Passing by' }
const number = new Intl.NumberFormat()
const moveNames = {
  idle: 'Idle', walk: 'Walk', habit: 'Habit', stand: 'Stand', stroll: 'Stroll', jog: 'Jog', sprint: 'Sprint',
  crouch: 'Crouch', sneak: 'Sneak', cover: 'Hide in cover', jump: 'Jump', freehang: 'Freehang climb', hardland: 'Hard landing', roll: 'Roll',
  talk: 'Talk', interact: 'Reach out', pickup: 'Pick up', push: 'Push cart', fix: 'Kneel and fix',
  sitdown: 'Sit down', sit: 'Sit', sittalk: 'Sit and talk', standup: 'Stand up', hit: 'Get hit', punch: 'Punch', dance: 'Dance',
}

/** Every move this skeleton has, in the order above, as [clip, label]. Unlisted clips keep their own name at the end. */
export function movesOf(ranges) {
  const order = Object.keys(moveNames)
  const place = name => order.includes(name) ? order.indexOf(name) : order.length
  return ranges.map(range => range.name).sort((a, b) => place(a) - place(b)).map(name => [name, moveNames[name] ?? name])
}

/** Seconds to show a move in Play all: a one-off once through, a loop for at least two and a half seconds. */
export const showFor = ({ from, to }) => Math.max(2.5, (to - from) / 30)

// Babylon's FOV is vertical. Fit the nearer edge of the subject in both axes.
export function fitRadius(height, width, depth, aspect, fov) {
  const vertical = Math.tan(fov / 2)
  return Math.max(height / vertical, width / (vertical * aspect)) * .5 + depth * .5
}

function measure(person) {
  const isModel = mesh => mesh.skeleton === person.skeleton
  const meshes = person.root.getChildMeshes().filter(isModel)
  const { min, max } = person.root.getHierarchyBoundingVectors(true, isModel)
  const center = min.add(max).scaleInPlace(.5)
  const size = max.subtract(min)
  const head = person.skeleton.bones.find(bone => /(^|[:_])head$/i.test(bone.name))
  const headPosition = head?.getAbsolutePosition(meshes[0])
  const crown = headPosition && max.y - headPosition.y
  const face = crown > size.y * .04 && crown < size.y * .24
    ? new Vector3(headPosition.x, headPosition.y + crown * .25, headPosition.z)
    : new Vector3(center.x, max.y - size.y * .075, center.z)
  const faceHeight = Math.max(max.y - face.y, size.y * .065) * 2

  const triangles = meshes.reduce((sum, mesh) => sum + mesh.getTotalIndices() / 3, 0)
  const textures = new Set(meshes.flatMap(mesh => mesh.material?.getActiveTextures() ?? []))
  const largest = [...textures].map(texture => texture.getSize())
    .reduce((best, size) => size.width * size.height > best.width * best.height ? size : best, { width: 0, height: 0 })
  return { center, size, face, faceHeight, triangles, largest }
}

function createStage(stage, installGrade) {
  const canvas = document.createElement('canvas')
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Character in 3D')
  stage.prepend(canvas)
  let engine
  try {
    engine = new Engine(canvas, true)
    const scene = new Scene(engine)
    scene.clearColor = new Color4(.096, .073, .058, 1)
    scene.fogMode = Scene.FOGMODE_LINEAR
    // StandardMaterial applies fog before converting to linear for the grade.
    scene.fogColor = new Color3(.096, .073, .058).toGammaSpace()
    scene.fogStart = 5
    scene.fogEnd = 15
    const camera = new ArcRotateCamera('character camera', -1.64, 1.48, 3.2, new Vector3(0, .9, 0), scene)
    camera.minZ = .035
    camera.lowerBetaLimit = .95
    camera.upperBetaLimit = 1.72
    camera.panningSensibility = 0
    camera.wheelDeltaPercentage = .035
    camera.pinchDeltaPercentage = .008
    camera.inputs.removeByType('ArcRotateCameraKeyboardMoveInput')
    camera.attachControl(canvas, false)
    installGrade(scene, camera, null, 1, false, { contrast: 1, vignette: 0 })

    const floor = CreateGround('character floor', { width: 200, height: 200 }, scene)
    floor.material = new StandardMaterial('character floor', scene)
    floor.material.disableLighting = true
    floor.material.emissiveColor = new Color3(.32, .26, .22)
    const rim = new DirectionalLight('character rim', new Vector3(.6, -.55, -1), scene)
    rim.diffuse = new Color3(1, .81, .62)
    rim.intensity = .74

    const motion = matchMedia('(prefers-reduced-motion: reduce)')
    let model
    let framed
    let base = 0
    function frame(view, reset) {
      if (!model) return
      const { center, size, face, faceHeight } = model
      const bodyWidth = Math.hypot(size.x, size.z)
      const close = view === 'face'
      const lead = model.kabir && close
      const zoom = !reset && framed ? camera.radius / framed : 1
      framed = close
        ? fitRadius(faceHeight * 1.5, faceHeight * 1.1, faceHeight * .6, engine.getAspectRatio(camera), camera.fov)
        : fitRadius((size.y + .13) * 1.09, bodyWidth + .25, bodyWidth * .65, engine.getAspectRatio(camera), camera.fov)
      camera.lowerRadiusLimit = framed * (close ? .65 : .9)
      camera.upperRadiusLimit = framed * 1.9
      camera.setTarget(lead ? face.add(new Vector3(0, -.028, 0)) : close ? face.clone() : center.clone())
      base = camera.target.y
      if (reset) {
        camera.alpha = lead ? -1.41 : -1.64
        camera.beta = close ? 1.53 : 1.50
        camera.inertialAlphaOffset = camera.inertialBetaOffset = camera.inertialRadiusOffset = 0
      }
      camera.radius = framed * zoom
    }

    let view
    const resize = new ResizeObserver(() => {
      engine.resize()
      frame(view, false)
    })
    resize.observe(stage)
    engine.runRenderLoop(() => {
      camera.inertia = motion.matches ? 0 : .78
      scene.animationsEnabled = !motion.matches
      scene.render()
    })
    const context = canvas.getContext(engine.webGLVersion === 2 ? 'webgl2' : 'webgl')
    return {
      scene,
      motion,
      show(next, nextView) {
        model = next
        view = nextView
        rim.intensity = model.kabir ? .40 : .74
        frame(view, true)
      },
      lift(height) { camera.target.y = base + height },
      dispose() {
        resize.disconnect()
        engine.stopRenderLoop()
        scene.dispose()
        engine.dispose()
        context?.getExtension('WEBGL_lose_context')?.loseContext()
        canvas.remove()
      },
    }
  } catch (error) {
    engine?.dispose()
    canvas.remove()
    throw error
  }
}

export function mountCastMenu(pauseMenu) {
  const trigger = pauseMenu.querySelector('[data-act="characters"]')
  const dialog = document.createElement('dialog')
  dialog.id = 'cast-menu'
  dialog.setAttribute('aria-labelledby', 'cast-title')
  dialog.innerHTML = `
    <header class="cast-header">
      <h2 id="cast-title">Characters</h2>
      <button type="button" data-back autofocus>Back</button>
    </header>
    <nav class="cast-roster" aria-label="Character roster"></nav>
    <section class="cast-viewer" aria-label="Character viewer">
      <div class="cast-stage">
        <p class="cast-message" role="status"></p>
      </div>
      <div class="cast-toolbar">
        <div role="group" aria-label="View">
          <button type="button" data-view="body" aria-pressed="true">Full body</button>
          <button type="button" data-view="face" aria-pressed="false">Face</button>
        </div>
        <div role="group" aria-label="Animation">
          <select aria-label="Move"></select>
          <button type="button" data-all aria-pressed="false">Play all</button>
        </div>
      </div>
    </section>
    <section class="cast-details" aria-labelledby="cast-name">
      <h3 id="cast-name"></h3>
      <p data-detail="role"></p>
      <dl>
        <dt>Seen at</dt><dd data-detail="where"></dd>
        <dt>Status</dt><dd data-detail="status"></dd>
        <dt>Holds up</dt><dd data-detail="quality"></dd>
        <dt>Triangles</dt><dd data-detail="triangles"></dd>
        <dt>Largest texture</dt><dd data-detail="texture"></dd>
      </dl>
    </section>`
  pauseMenu.after(dialog)
  const roster = dialog.querySelector('.cast-roster')
  const stage = dialog.querySelector('.cast-stage')
  const message = dialog.querySelector('.cast-message')
  const name = dialog.querySelector('#cast-name')
  const fields = Object.fromEntries([...dialog.querySelectorAll('[data-detail]')].map(node => [node.dataset.detail, node]))
  const entries = []
  for (const group of groups) {
    const section = document.createElement('section')
    const heading = document.createElement('h3')
    const label = document.createElement('span')
    label.textContent = group
    heading.append(label)
    section.append(heading)
    roster.append(section)
    for (const character of characters.filter(character => character.group === group)) {
      const button = document.createElement('button')
      button.type = 'button'
      button.textContent = character.name
      const entry = { button, character }
      entries.push(entry)
      section.append(button)
      button.addEventListener('click', () => {
        if (entry !== selected) select(entry)
      })
    }
  }

  const controls = [...dialog.querySelectorAll('[data-view]')]
  const moveList = dialog.querySelector('.cast-toolbar select')
  const allButton = dialog.querySelector('[data-all]')
  let tour
  let selected
  let request = 0
  let session
  let viewer
  let person
  let model
  let view = 'body'
  let clip = 'idle'
  function updateControls() {
    for (const button of controls) {
      button.disabled = !person
      button.setAttribute('aria-pressed', String(button.dataset.view === view))
    }
    moveList.disabled = allButton.disabled = !person
    moveList.value = clip
    allButton.setAttribute('aria-pressed', String(tour !== undefined))
  }
  function stopTour() {
    clearTimeout(tour)
    tour = undefined
  }
  function playAll(index = 0) {
    const option = moveList.options[index % moveList.length]
    clip = option.value
    play()
    tour = setTimeout(playAll, showFor(person.skeleton.getAnimationRange(clip)) * 1000, index + 1)
    updateControls()
  }
  // A climb or a fall carries the whole body. In the game the motor does that; here the floor is where the move starts or ends.
  function follow() {
    const path = person?.skeleton.metadata?.traversal?.[clip]?.path
    const animation = path && viewer.scene.getAnimatableByTarget(person.skeleton)
    let height = 0
    if (animation) {
      const frame = Math.round(animation.masterFrame - person.skeleton.getAnimationRange(clip).from)
      const at = path[Math.min(path.length - 1, Math.max(0, frame))][1]
      height = at - Math.min(...path.map(point => point[1]))
    }
    if (person) person.root.position.y = height
    viewer.lift(height)
  }
  function play() {
    person.play(clip, { loop: true })
    const animation = viewer.scene.getAnimatableByTarget(person.skeleton)
    if (viewer.motion.matches) {
      // Show the selected pose without playing a loop.
      animation?.pause()
      const { from } = person.skeleton.getAnimationRange(clip)
      for (const bone of person.skeleton.bones) {
        const track = bone.animations.find(track => track.targetProperty === '_matrix')
        if (!track) continue
        bone.getLocalMatrix().copyFrom(track.evaluate(from))
        bone.markAsDirty()
      }
    } else animation?.restart()
  }
  async function select(entry) {
    const token = ++request
    const active = session
    const { character, button } = entry
    if (selected) {
      selected.button.removeAttribute('aria-current')
      selected.button.tabIndex = -1
    }
    selected = entry
    button.setAttribute('aria-current', 'true')
    button.tabIndex = 0
    name.textContent = character.name
    fields.role.textContent = character.role
    fields.where.textContent = character.where
    fields.status.textContent = character.placed ? 'In the game' : 'Ready, not placed yet'
    fields.quality.textContent = quality[character.holds]
    fields.triangles.textContent = fields.texture.textContent = '—'
    stopTour()
    person?.dispose()
    person = model = undefined
    clip = 'idle'
    updateControls()
    message.textContent = 'Loading character…'
    try {
      const current = await active
      if (token !== request) return
      const next = await loadPerson(current.scene, character.person, {
        assetRoot: import.meta.env.BASE_URL + 'people/',
        sunDirection: character.person === 'kabir' ? new Vector3(.91, -.47, .63) : new Vector3(.50, -.65, 1),
        brightness: .88,
        portraitLighting: character.person === 'kabir',
        ...character.options,
      })
      if (token !== request) {
        next.dispose()
        return
      }
      person = next
      model = { ...measure(person), kabir: character.person === 'kabir' }
      fields.triangles.textContent = number.format(model.triangles)
      const { width, height } = model.largest
      fields.texture.textContent = width ? `${width} × ${height} px` : '—'
      current.show(model, view)
      moveList.replaceChildren(...movesOf(person.skeleton.getAnimationRanges()).map(([name, label]) => new Option(label, name)))
      play()
      updateControls()
      message.textContent = ''
    } catch {
      if (token !== request) return
      person?.dispose()
      person = model = undefined
      message.textContent = viewer ? 'Model unavailable.' : '3D viewer unavailable.'
    }
  }

  for (const button of controls) button.addEventListener('click', () => {
    view = button.dataset.view
    viewer.show(model, view)
    updateControls()
  })
  moveList.addEventListener('change', () => {
    stopTour()
    clip = moveList.value
    play()
    updateControls()
  })
  allButton.addEventListener('click', () => {
    if (tour === undefined) return playAll()
    stopTour()
    updateControls()
  })

  let motionChange
  function release() {
    ++request
    session = undefined
    stopTour()
    person?.dispose()
    person = model = undefined
    viewer?.motion.removeEventListener('change', motionChange)
    viewer?.dispose()
    viewer = undefined
    if (pauseMenu.open) trigger.focus()
  }
  function close() {
    if (!dialog.open) return
    dialog.close()
    release()
  }
  dialog.querySelector('[data-back]').addEventListener('click', close)
  dialog.addEventListener('cancel', event => {
    event.preventDefault()
    close()
  })
  dialog.addEventListener('close', () => {
    if (!dialog.open && session) release()
  })
  dialog.addEventListener('keydown', event => {
    event.stopPropagation()
    if (event.repeat && (event.key === 'Enter' || event.key === ' ')) event.preventDefault()
    const direction = { ArrowUp: -1, ArrowDown: 1, ArrowLeft: -1, ArrowRight: 1 }[event.key]
    if (!direction || !roster.contains(event.target)) return
    event.preventDefault()
    const index = entries.indexOf(selected)
    const entry = entries[(index + direction + entries.length) % entries.length]
    select(entry)
    entry.button.focus()
  })
  dialog.addEventListener('keyup', event => event.stopPropagation())
  for (const { button } of entries) button.tabIndex = -1

  function open() {
    if (dialog.open) return
    dialog.showModal()
    view = 'body'
    const active = import('./grade.js').then(({ installGrade }) => {
      if (session !== active) return
      viewer = createStage(stage, installGrade)
      motionChange = () => { if (person) play() }
      viewer.motion.addEventListener('change', motionChange)
      viewer.scene.onBeforeRenderObservable.add(follow)
      return viewer
    })
    session = active
    select(selected ?? entries[0])
  }
  return { open, close, isOpen: () => dialog.open }
}
