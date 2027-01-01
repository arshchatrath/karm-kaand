import { Engine } from '@babylonjs/core/Engines/engine'
import { Scene } from '@babylonjs/core/scene'
import { Vector3 as V } from '@babylonjs/core/Maths/math.vector'
import { Color3 as C, Color4 } from '@babylonjs/core/Maths/math.color'
import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight'
import { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator'
import '@babylonjs/core/Lights/Shadows/shadowGeneratorSceneComponent'
import { classroom } from './room.js'
import { mountStory, iraDestination, loadChoice, loadGuardCall, saveChoice } from './story.js'
import { createMotor } from './locomotion.js'
import { createView, mountPlayer } from './player.js'
import { createFootsteps } from './footsteps.js'
import { bedFor, createCityAmbience } from './city-ambience.js'
import { installLaundry } from './laundry.js'
import { installRooftopLanding, LANDING } from './rooftop-landing.js'
import { mountObjective, mountSaveNotice } from './objective.js'
import { mountMinimap } from './minimap.js'
import './minimap.css'
import { createBeacon, HOME } from './beacon.js'
import { prepareMeet } from './ira-meet.js'
import { mountMenu } from './menu.js'
import { consumeStoryReturn } from './levels.js'
import { createCheckpoints, isNewGame } from './checkpoints.js'
import { mountAccount } from '../website/player-account.js'
import { accountSaving } from './account-saving.js'
import '../website/player-account.css'
import { firebaseConfig } from '../website/firebase-config.js'
import { installLight } from './light.js'
import { installSky } from './sky.js'
import { installAir } from './air.js'
import { installGrade } from './grade.js'
import { installSurfaces } from './surfaces.js'
import { arrivalSpawn, leadsTo, missionDone, nearestExit, places, sceneName } from './place.js'
import { installBakedPlace } from './street.js'
import { classroomVariant, coachingFloors, coachingGlow, coachingGoal, coachingTitle, insideCentre, stairMarks, storeyWalls, walkingArrival, beyondJoin, walkingExits, doorPoint } from './coaching-access.js'
import { installProps } from './props.js'
import { mountRides, rides } from './rides.js'
import './rides-route.css'
import { mountCityGuide } from './city-guide.js'
import { atlasLocation } from './city-atlas.js'
import { cityAccess } from './city-access.js'
import { afterDream, cityRoute, travelURL, placeName, loadJourney, saveJourney, webDemo } from './city-route.js'
import { playFall } from './story-fall.js'
import { guardAt, mountGuardMeeting } from './guard-meeting.js'
import { epilogueBeat, mountExamMorning, loadStep, saveStep, scripts } from './exam-morning.js'
import { epilogue, mountEndTitle } from './epilogue.js'
import { playVoice, setVoiceEnabled } from './dialogue.js'
import { sceneSound } from './scene-sound.js'
import { controlBakedLamps, openEyes } from './live-light.js'
import { addHomeActions, awayFromHome } from './home-actions.js'
import { cameraClearance } from './chase-camera.js'
import { createInteractions, loadLife } from './interact.js'
import { addCastTalk, mountTalk } from './talk.js'
import { npcStage } from './npc-lines.js'
import { foley, setFoleyEnabled } from './foley.js'
import { residentAtDoor } from './resident-door.js'
import { addDoors } from './doors.js'
import { addSwitches, createSwitchClick } from './switches.js'
import { casts, installCast, missionCastLoader } from './cast.js'
import { installWorld, outdoorPlace } from './world.js'
import { houseGate } from './world-layout.js'
import { autoStop, cityRide, dismountAuto, hasCityRide, rideRoute } from './world-ride.js'
import { installWorldMission } from './world-mission.js'
import { createFilms } from './story-film.js'
import { storySets } from './story-sets.js'
import { mock, redPen, sheet } from './film-props.js'
import { createSwingGate, firstOpening } from './swing-gate.js'
import { bagVoice, handoff, houseVisit, mapTalk, newDeal, offer, playScene } from './story-scenes.js'
import { joins, movePeople, mover } from './joins.js'
import { installTraffic, loadAutoDriver } from './traffic.js'
import { installPlaceMission } from './missions.js'
import { needsBase, rendererName } from './quality.js'
import { onKabadi, stationArrival, stationExits } from './station-kabadi.js'
import { crossingArrival, crossingAt, crossingOpen, crossingURL, crossings } from './upper-crossing.js'
import { upperLaneHeight } from './upper-lane.js'
import { installUpperPassage } from './upper-passage.js'

function installClassroom(scene, camera, cinema, variant) {
  const sky = new HemisphericLight('bounce', new V(-.4,1,.1),scene)
  sky.diffuse=new C(.91,.96,1)
  sky.groundColor=new C(.58,.48,.34)
  sky.intensity=.62
  const sun = new DirectionalLight('sun',new V(1,-.49,.42),scene)
  sun.position=new V(-9,6,-3.74)
  sun.diffuse=new C(1,.79,.52)
  sun.intensity=13
  sun.shadowMinZ=1
  sun.shadowMaxZ=26
  sun.shadowFrustumSize=15.4
  const shadows=new ShadowGenerator(2048,sun)
  shadows.usePercentageCloserFiltering=true
  shadows.bias=.00025
  shadows.normalBias=.012
  const {obstacles, fans}=classroom(scene,shadows,variant)
  installLight(scene,sky)
  if(cinema){
    const skybox=installSky(scene)
    skybox.material.metallic=1
    skybox.material.roughness=0
    const {obstacle}=installSurfaces(scene)
    obstacles.push(obstacle)
    installGrade(scene,camera,shadows)
    installAir(scene,camera,sun)
  } else {
    installGrade(scene,camera,null,1.08,false,{contrast:1.03,vignette:.24})
  }
  return { obstacles, fans, walk: [-4.62, 4.62, -5.62, 5.62] }
}

async function start() {
  const canvas = document.querySelector('canvas')
  // index.html turns any startup error into the fallback screen.
  const probe = document.createElement('canvas').getContext('webgl2', { powerPreference: 'high-performance' })
  if(!probe) throw new Error('WebGL2 unavailable')
  const slow = needsBase(location.search, rendererName(probe))
  if (slow) {
    // Written into the address, so the menu, the G key and every trip agree on it.
    const url = new URL(location.href)
    url.searchParams.set('quality', 'base')
    history.replaceState(null, '', url)
  }
  const engine = new Engine(canvas, !slow, {powerPreference:'high-performance'})
  if (slow) {
    engine.setHardwareScalingLevel(2)
    engine.getCaps().maxMSAASamples = 1
  }
  engine.canvasTabIndex = 0 // Babylon's default is a positive tab index
  const scene = new Scene(engine)
  scene.clearColor = new Color4(1,.92,.76,1)
  const camera = new FreeCamera('scout',new V(-.38,1.56,-3.55),scene)
  camera.minZ=.04
  camera.fov=.98
  camera.setTarget(new V(.35,1.24,4))
  camera.attachControl(canvas,true)
  camera.inputs.removeByType('FreeCameraKeyboardMoveInput')
  camera.angularSensibility=1250
  const params = new URLSearchParams(location.search)
  const demo = params.get('levels') === '1'
  if (import.meta.env.DEV && params.get('scene') === 'stealth-test') {
    const { installStealthTest } = await import('./stealth-test.js')
    const paused = mountMenu()
    installStealthTest(scene, camera, { paused })
    canvas.setAttribute('aria-label', 'Stealth test. WASD to move, arrows to look, hold C to crouch, Shift to sneak, E to act.')
    document.querySelector('header small').textContent = 'DEVELOPMENT'
    document.querySelector('header h1').textContent = 'Stealth test'
    document.querySelector('#controls').textContent = 'WASD  Move   /   Arrows  Look   /   C  Crouch   /   E  Act'
    addEventListener('resize', () => engine.resize())
    scene.executeWhenReady(() => {
      document.body.dataset.ready = '1'
      engine.runRenderLoop(() => scene.render())
    })
    return
  }
  let device
  try { device = window.localStorage } catch { /* Guest play still works. */ }
  const journey = loadJourney(device)
  const readExam = () => ({
    studied: loadStep(device, 'basti-night') === scripts['basti-night'].lines.length,
    examOver: loadStep(device, 'hall') === scripts.hall.lines.length,
    endBeat: epilogueBeat(device)
  })
  const asked = sceneName(params)
  const oneWorld = params.get('world') !== '0'
  const initial = {...journey,...readExam(),choice:loadChoice(device),ira:iraDestination(device).scene,guardCalled:loadGuardCall(device),oneWorld,demo:webDemo}
  // Joined places are one scene: asking for the guest opens the host with the player standing in the guest's part.
  // In the script Manu's message is never answered; older saves that skipped the dream read the same.
  if (!initial.choice && journey.dream && saveChoice(device, 'draft')) initial.choice = 'draft'
  const { access, join: legacyJoin, gates, daylight } = cityAccess(asked, initial, missionDone, demo)
  const connected = oneWorld && Boolean(outdoorPlace(asked))
  const join = connected ? { host: 'street', ...joins.street } : legacyJoin
  // A new story opens on the dream. It ends on the street outside Kabir's PG, on his way to Ira.
  if (oneWorld && asked === 'classroom' && (params.get('level') === 'dream' || !journey.dream && !initial.choice && !demo && (!params.has('resume') || isNewGame(params.get('resume'))) && !params.has('level'))) {
    const { playDream } = await import('./dream.js')
    const { warmStreet } = await import('./warm.js')
    warmStreet()
    await playDream(engine, canvas)
    saveJourney(device, { ...journey, dream: true })
    saveChoice(device, 'draft')
    location.replace(afterDream(location.href))
    return
  }
  const name = connected ? 'street' : join ? join.host : asked
  if (access[asked] !== true) {
    const stop = cityRoute('street',initial,missionDone).next
    location.replace(travelURL(location.href,stop && stop!==asked ? stop : 'classroom'))
    return
  }
  if (name === 'rooftop' && initial.ira === 'rooftop' || worldDateReady()) params.set('meet','ira')
  function worldDateReady() { return connected && initial.ira === 'street' && Boolean(initial.choice) }
  if (params.has('meet') && (!initial.choice || initial.ira !== name || missionDone('house'))) params.delete('meet')
  const view = createView(scene,camera)
  const { prefix, instead, exposure, exits, effects, props, built } = places[name]
  const guest = join && places[join.to]
  const variant = name === 'classroom' ? classroomVariant(params) : null
  const cinema = params.get('quality') !== 'base'
  scene.metadata = { ...scene.metadata, highPolyPeople: cinema, portraitDetail: cinema }
  const phase = daylight ? 'day' : initial.job || missionDone('office') ? 'night' : initial.visited ? 'dusk' : 'day'
  const world = connected ? await installWorld(scene, asked, phase, access, cinema) : null
  const place = world ?? (prefix
    ? await installBakedPlace(scene, prefix, effects, cinema, { built, join: join && { ...join, prefix: guest.prefix, effects: guest.effects } }).catch(error => {
      if (!instead) throw error
      console.warn(`${name} is missing, so ${instead} opens:`, error)
      const url = new URL(location.href)
      url.searchParams.set('scene', instead)
      location.replace(url.href)
      return new Promise(() => {})
    })
    : installClassroom(scene, view, cinema, variant))
  const floors = coachingFloors(name, place), storeys = storeyWalls(floors)
  // Keep the canonical exits for autos. Only walking uses the doors upstairs.
  const doors = (name === 'road'
    ? stationExits
    : walkingExits(name, variant, floors)).filter(beyondJoin(join)).filter(exit =>
    (!exit.afterMission || missionDone(exit.afterMission)) && (!world || exit.rides || !outdoorPlace(exit.to)))
  const { fans = [], spawn } = place
  if (name === 'rooftop') installRooftopLanding(scene, place)
  if (name === 'rooftop' && oneWorld && place.floors)
    place.climbs = [{ ...LANDING.climb, short: true }]
  const laundry = name === 'rooftop' ? installLaundry(scene, place) : null
  if (laundry) place.obstacles=laundry.obstacles
  const map = {walk:place.walk, obstacles:place.obstacles.slice()}
  const motor = createMotor(name,place)
  if (motor.terrain.levels) scene.metadata.terrain = motor.terrain
  if (world) scene.metadata.world = world
  const { sun, look, adapt } = place.effects ?? {}
  const cityArrival = () => {
    const spawn = crossingArrival(params, name, gates) ?? (name === 'road' ? stationArrival(params) : undefined)
    return spawn && { spawn }
  }
  if (props) place.props = await installProps(scene, props, await place.live(), sun)
  if (prefix) installGrade(scene, view, null, exposure, cinema, look)
  // The doorway is only painted where E leads somewhere. After grading, for the exposure.
  if (!world && crossingOpen(gates) && (name === 'road' || (name === 'street' && join?.to === 'basti'))) installUpperPassage(scene, name)
  const { spawn: arrival, floor: arrivalFloor = 0 } = world
    ? asked === 'street' ? walkingArrival(params, name, floors, access) : {}
    : asked === name ? cityArrival() ?? walkingArrival(params, name, floors, access) : (() => {
    const move = mover(join), [x, z, yaw] = arrivalSpawn(params, asked) ?? join.arrive
    return { spawn: [...move.flat(x, z), move.yaw(yaw)] }
  })()
  const savedArrival = world ? params.get('after-scene')?.split(',').map(Number) : null
  if (savedArrival?.length === 3 && savedArrival.every(Number.isFinite) &&
      world.terrain.levels.clear(0, savedArrival[0], savedArrival[1])) {
    camera.position.set(savedArrival[0], 1.6, savedArrival[1])
    camera.rotation.set(0, savedArrival[2], 0)
  } else if (arrival) {
    const [x, z, yaw] = arrival
    camera.position.set(x, prefix ? 1.6 : 1.56, z)
    camera.rotation.set(0, yaw, 0)
  } else if (spawn) {
    const [x, y, z, yaw] = spawn
    camera.position.set(x, y, z)
    camera.rotation.set(0, yaw, 0)
  }
  if (adapt) openEyes(scene, camera, (await place.live()).at, adapt)
  let mission
  const readOnly = () => Boolean(mission && !mission.complete)
  const floorHere = () => world?.coachingFloor(motor.state.floor) ?? motor.state.floor
  const here = () => world?.getLocation(camera.position.x, camera.position.z) ??
    atlasLocation(name, join, camera.position.x, camera.position.z)
  const roadEntry = places.road.exits.findIndex(exit => exit.to === name)
  const fromRoad = roadEntry >= 0 && params.get('via') === 'road:' + roadEntry
  // The website saves a signed-in player's game by itself.
  const saving = webDemo ? accountSaving(device) : null
  const checkpoints = createCheckpoints({
    onRecord: saving?.record,
    storage: device, scene: world ? here : name, meeting: params.get('meet') === 'ira',
    fromRoad, room: variant, floor: floorHere,
    onCheckpoint: mountSaveNotice(() => document.body.dataset.guest === '1'),
    pose: () => mission || motor.busy || (motor.state.floor !== 0 && (!floors || !floorHere())) ? null : [camera.position.x, camera.position.z, camera.rotation.y, camera.rotation.x],
    navigate(entry) {
      const url = new URL(travelURL(location.href, entry.scene, entry.meet === true))
      const gate = places.road.exits.findIndex(exit => exit.to === entry.scene)
      if (entry.fromRoad && gate >= 0) url.searchParams.set('via', 'road:' + gate)
      if (entry.room === 'B') url.searchParams.set('via', 'street:6') // coaching-access.js: the door to B
      // Where the player stood or which chapter was being reviewed means nothing to a new story.
      if (isNewGame(entry.id)) for (const key of ['level', 'after-scene']) url.searchParams.delete(key)
      url.searchParams.set('resume', entry.id)
      location.replace(url.href)
    }
  })
  const storage = checkpoints.storage
  const phoneOpen=mountStory({ objective: variant === 'A', storage, onDestination(to) {
    if (!oneWorld || name === 'classroom' && to === 'street') return false
    if (world && unlocked(to)) pinned = to === here() ? undefined : to
    refreshRoute()
    return true
  } })
  const sound = createFootsteps(name)
  const storySoundEvents = new AbortController()
  const playStoryCue = sceneSound(storySoundEvents)
  const ambience = createCityAmbience(name)
  const click = createSwitchClick(scene)
  const life = loadLife(storage)
  const talk = mountTalk(scene)
  const stage = () => npcStage({ ...readExam(), chapter: route.chapter, ira: iraDestination(storage).scene })
  const missionSound = id => foley({ bag: 'zip', paper: 'paper', copy: 'paper', return: 'paper', photocopier: 'paper' }[id] ?? 'goal')
  // A short movement Kabir makes where he stands, for so many seconds.
  let gesture
  const once = (clip, seconds, loop = false) => { gesture = { clip, loop, until: performance.now() + seconds * 1000 } }
  let clearance
  const hilly = place.floors?.length || name === 'street' || name === 'road'
  const interactionView = hilly ? {
    get position() {
      const {x,y,z} = camera.position
      return {x,y:y+motor.state.height,z}
    },
    rotation:camera.rotation
  } : camera
  const interactions = createInteractions(interactionView, (...ray) => (clearance ??= cameraClearance(place))(...ray))
  const liveLamps = []
  const move = join && mover(join)
  const homeActions = oneWorld && (name.startsWith('basti') || join?.to === 'basti')
    ? addHomeActions(scene, interactions, camera, (x, z) => motor.terrain.heightAt(x, z), move, storage)
    : name === 'rooftop' ? awayFromHome(scene, storage) : null
  const residentDoor = oneWorld && (join?.to === 'basti' || name.startsWith('basti'))
    ? residentAtDoor(scene, () => world ? world.loaded.get('street') : place, move, motor.terrain.heightAt) : null
  addDoors(interactions, name, { talk, life, stage, reveal: residentDoor?.reveal })
  addSwitches(interactions, name, place.effects, { scene, life, click, liveLamps })
  if (join) {
    addDoors(interactions, join.to, { talk, life, move, stage, reveal: residentDoor?.reveal })
    addSwitches(interactions, join.to, guest.effects, { scene, life, move, click, liveLamps })
  }
  controlBakedLamps(scene, liveLamps)
  ambience.setPaused(true)
  scene.onDisposeObservable.add(() => {
    sound.dispose()
    storySoundEvents.abort()
    ambience.dispose()
  })
  const levelPlay = { device, scene: asked, meeting: params.get('meet') === 'ira', afterSite: missionDone('site') }
  const paused=mountMenu({checkpoints,levelPlay,motionBlur:scene.metadata.motionBlur,sound:{
    setEnabled(on) {
      sound.setEnabled(on)
      playStoryCue.setEnabled(on)
      setVoiceEnabled(on)
      setFoleyEnabled(on)
      ambience.setEnabled(on)
      click.setEnabled(on)
    }
  }})
  if (!demo && firebaseConfig && location.protocol !== 'game:') mountAccount(paused.playerAccount, checkpoints, firebaseConfig, saving?.hooks(checkpoints))
  else paused.playerAccount.textContent = 'Guest play · Checkpoints stay on this device.'
  let leaving = false
  const travel = (to, exit) => {
    if (readOnly()) return
    if (!exit.rides) to = leadsTo(exit, missionDone, places, daylight)
    if (to==='street' && fromRoad) to='road'
    if (!unlocked(to) || motor.busy || floorHere() !== (exit.floor ?? 0)) return
    const url = new URL(location.href)
    url.searchParams.delete('meet')
    url.searchParams.delete('resume')
    url.searchParams.set('scene', to)
    url.searchParams.set('via', exit.via ?? name + ':' + exits.indexOf(exit))
    if (!exit.stairs) return location.replace(url.href)
    url.searchParams.set('stairs', '1')
    if (leaving) return
    leaving = true
    const dark = document.createElement('div')
    dark.className = 'stairs-cut'
    document.body.append(dark)
    // The next floor starts loading while the steps are heard.
    for (const file of ['.json', '.bin']) fetch(import.meta.env.BASE_URL + places[to].prefix + file).catch(() => {})
    for (let i = 0; i < 5; i++) setTimeout(() => sound.step(), 350 + i * 330)
    setTimeout(() => location.replace(url.href), 2000)
  }
  let riding = false, rideCar, pickup='street'
  const available = (from=pickup) => rides(daylight,Boolean(world && from!=='street'))
    .filter(ride => unlocked(ride.to) && (!world || (hasCityRide(ride.to) && ride.to!==from)))
  const hail = from => { pickup=from; auto.open() }
  const auto = mountRides(async to => {
    if (!world) return travel(to, exits.find(exit => exit.to === to || exit.after?.office === to) ?? exits.find(exit => exit.rides))
    if (!unlocked(to) || riding || readOnly()) return
    const {x,z}=camera.position
    const boarding=pickup==='street' ? [x,Math.min(-17.65,z)] : autoStop(pickup)
    const path = rideRoute(pickup,to,boarding)
    if (path.length < 2) return
    const start=camera.position.clone(), startLook=camera.rotation.clone()
    const arrive = () => {
      const parked=rideCar
      rideCar=undefined
      riding=false
      if (parked) {
        const exit=dismountAuto(world.terrain,parked.traffic.pose)
        if (exit) {
          camera.position.set(exit.x,start.y,exit.z)
          camera.rotation.set(0,exit.yaw,0)
        } else {
          camera.position.copyFrom(start)
          camera.rotation.copyFrom(startLook)
        }
        setTimeout(parked.dispose,1700)
      }
      motor.reset(camera.position)
      motor.state.yaw=camera.rotation.y
      refreshRoute()
    }
    riding = true
    motor.stop()
    const driver=await loadAutoDriver(scene).catch(error => console.warn('Auto driver unavailable:',error.message))
    const trip = cityRide(world, camera, path, arrive, height => { motor.state.height = height })
    rideCar = await installTraffic(scene, 'road', place, camera, trip, driver)
    if (!rideCar) {
      driver?.dispose()
      arrive()
    }
  }, available)
  const meeting = await prepareMeet(scene, camera, place, name, params, storage).catch(error => {
    console.warn('Ira meeting unavailable', error)
    return null
  })
  const worldGuard = world ? world.move('junkyard').flat(...guardAt) : guardAt
  const near = ([x,z],radius=1.7) => !motor.busy && motor.state.floor === 0 && Math.hypot(camera.position.x-x,camera.position.z-z) <= radius
  const endingHere = initial.examOver && epilogue[initial.endBeat]?.scene === name
  const readingName = endingHere ? initial.endBeat : name
  const lateCast = []
  let readingStep = loadStep(storage, readingName)
  const seat = places[name].seat
  const studySpot = seat?.approach ?? [-.9, 3.4]
  const studyAt = () => epilogue[readingName]?.lines[readingStep]?.[4] ?? studySpot
  const readingReach = () => near(studyAt(), 1.12)
  const morning = mountExamMorning({
    name: readingName, missionDone, storage, inReach: readingReach,
    onAdvance(step) {
      readingStep = step
      if (readingName === 'results') once('dance', 6, true)
      for (const { root, fromLine } of lateCast) root.setEnabled(readingStep >= fromLine)
      if (readingName === 'results' && step === epilogue.results.lines.length) playStoryCue('siren')
      refreshRoute()
    },
    onFinish() {
      refreshRoute()
      if (readingName === 'call') mountEndTitle()
    }
  })
  const getRoute = () => {
    const route = cityRoute(world ? here() : name, {
      ...journey, ...phoneOpen.progress(), ...readExam(), oneWorld, demo: webDemo, meeting: Boolean(meeting?.available),
      reading: Boolean(morning?.isConnected && readingReach())
    }, missionDone)
    return route
  }
  let pinned
  let route=getRoute()
  const unlocked = id => route.destinations.some(item=>item.id===id && !item.locked)
  const refreshRoute = () => {
    route=getRoute()
    if (pinned) route = { ...route, next: pinned, objective: 'Walk to ' + placeName(pinned), mode: 'travel' }
    if (meeting?.task) route = { ...route, objective: meeting.task }
    document.body.dataset.nextPlace = route.next ?? ''
  }
  const remember = step => {
    journey[step] = true
    saveJourney(storage, journey)
    refreshRoute()
  }
  function storyCut() {
    const url = new URL(location.href)
    url.searchParams.set('scene', here())
    url.searchParams.delete('resume')
    url.searchParams.delete('via')
    url.searchParams.set('after-scene', [camera.position.x, camera.position.z, camera.rotation.y].map(n => n.toFixed(3)).join(','))
    location.replace(url.href)
  }
  const guardOpen = mountGuardMeeting({name, missionDone, inReach:()=>near(guardAt) && route.mode === 'guard', onFinish: () => remember(missionDone('site') ? 'deal' : 'job')})
  const guardOffer = document.querySelector('#guard-offer')
  if (guardOffer) guardOffer.hidden=true
  let guide
  const modal = () => leaving || riding || residentDoor?.busy() || phoneOpen() || auto.isOpen() || meeting?.open() ||
    talk.open || scene.filming || guardOpen() || guide?.isOpen() || Boolean(document.querySelector('dialog[open]'))
  // The unfinished building has one doorway serving two stairs.
  const cameUp = params.get('via') === 'junkyard:1'
  const down = () => unlocked('junkyard') && (cameUp || route.next === 'junkyard')
  const usableExit = exit => {
    if (readOnly()) return false
    if (floorHere() !== (exit.floor ?? 0)) return false
    if (exit.afterOffer && !journey.job && !missionDone('site')) return false
    if (name === 'site' && Boolean(exit.stairs) !== down()) return false
    return exit.rides ? available('street').length > 0 :
      unlocked(exit.to === 'street' && fromRoad ? 'road' : leadsTo(exit, missionDone, places, daylight))
  }
  const floor = prefix ? await place.live().catch(() => null) : null
  const pointAt = ([x, z]) => [x, (world ? motor.terrain.heightAt(x, z) : floor?.at(x, z).height ?? 0) + 1.45, z]
  for (const exit of doors) interactions.add({
    label: exit.to === 'street' && fromRoad ? 'Return to Station Road' : exit.label,
    reach: 1.5,
    edge: .38,
    point: () => hilly ? doorPoint(exit, motor.terrain, world?.floorFor) : pointAt(exit.at),
    available: () => usableExit(exit),
    run: () => exit.rides ? hail('street') : travel(exit.to, exit),
  })
  if (world) for (const id of new Set(rides(daylight).map(ride=>ride.to))) {
    if (!hasCityRide(id) || !unlocked(id)) continue
    interactions.add({
      label:'Take an auto',reach:1.6,edge:.38,point:()=>pointAt(autoStop(id)),
      available:()=>!readOnly() && floorHere()===0 && rides(daylight).some(ride=>ride.to===id) && available(id).length>0,
      run:()=>hail(id)
    })
  }
  // Upper Lane and Kabadi Road meet at a shut end: E loads the other side.
  if (!world && Object.hasOwn(crossings, name)) {
    const crossingState = () => ({ ...gates, scene: name, at: [camera.position.x, camera.position.z], floor: motor.state.floor,
      busy: leaving || motor.busy || modal() || readOnly() })
    interactions.add({
      label: crossings[name].label, reach: 1.5, edge: .38,
      point: () => crossingAt(crossingState()).point,
      available: () => Boolean(crossingAt(crossingState())),
      run() {
        const url = crossingURL(location.href, { ...crossingState(), yaw: camera.rotation.y })
        if (!url) return
        leaving = true
        location.replace(url)
      },
    })
  }
  if (meeting) interactions.add({
    get label() { return meeting.label || 'Talk to Ira' }, reach: 1.7, available: () => meeting.available && (meeting.floor ?? 0) === motor.state.floor,
    point: () => meeting.floor ? [meeting.at[0], LANDING.y + 1.45, meeting.at[1]] : pointAt(meeting.at), run: () => meeting.start(),
  })
  // The sunset ends in his room the next day, with the mock paper and the pen on the desk.
  const room = mover(joins.street)
  if (meeting && oneWorld) meeting.after = () => {
    if (demo) return
    const url = new URL(travelURL(location.href, 'basti'))
    for (const key of ['meet', 'via', 'resume', 'level']) url.searchParams.delete(key)
    const [x, z] = room.flat(-.45, 2.75)
    url.searchParams.set('after-scene', [x, z, room.yaw(.3)].map(n => n.toFixed(3)).join(','))
    leaving = true
    location.replace(url.href)
  }
  let storyGuard, playEnding, nextFilm
  if (guardOffer) interactions.add({
    label: 'Talk to the guard', reach: 1.7, point: () => pointAt(guardAt),
    available: () => route.mode === 'guard',
    run() {
      guardOffer.click()
      if (!guardOpen() || !storyGuard) return
      storyGuard.engage(camera.position)
      document.querySelector('#guard-meeting').addEventListener('close', () => storyGuard.engage(null), { once: true })
    },
  })
  if (world) {
    const films = createFilms(scene, view, { world, camera, floor, storage, sunDirection: sun && V.FromArray(sun.to) })
    const sets = storySets(scene)
    /** The filmed scene, or its words alone if something in it will not load. */
    const show = async (name, finish, plain, options) => {
      let shown
      try { shown = await films.play(sets[name], options) } catch { return plain() }
      if (shown) finish(shown)
    }
    playEnding = finish => show('fall', () => playFall(journey.zip, finish, true), () => playFall(journey.zip, finish))
    // The next scene's people load while he is still walking there.
    const ready = new Set()
    nextFilm = () => {
      const name = route.mode === 'guard' ? missionDone('house') ? 'mapTalk' : missionDone('site') ? journey.zip ? 'newDeal' : 'handoff' : 'offer' :
        phase === 'day' && !journey.visited && near(atDoor, 24) ? 'houseVisit' : null
      if (!name || ready.has(name) || name !== 'houseVisit' && here() !== 'junkyard') return
      ready.add(name)
      films.prepare(sets[name])
    }
    const atDoor = world.move('house').flat(-2.6, -2.9)
    const visitDue = () => phase === 'day' && !journey.visited && !missionDone('house')
    const visitIra = () => {
      const finish = () => {
        remember('visited')
        // The website's last chapter ends here, in the dark the film leaves behind.
        if (webDemo) mountEndTitle('CHAPTER 3 IS COMING SOON').addEventListener('close', storyCut, { once: true })
        else storyCut()
      }
      show('houseVisit', finish, () => playScene({ title: 'Sunday afternoon', cues: houseVisit, finish }))
    }
    if (world.loaded && unlocked('house')) {
      let gate, asked = false
      const walkIn = firstOpening(visitDue, visitIra)
      const arrive = scene.onBeforeRenderObservable.add(() => {
        if (asked || Math.hypot(camera.position.x - houseGate.at[0], camera.position.z - houseGate.at[2]) > 60) return
        asked = true
        scene.onBeforeRenderObservable.remove(arrive)
        createSwingGate(scene, houseGate, { floor, sun, barriers: world.barriers, held: () => scene.filming,
          where: () => [camera.position.x, camera.position.z] }).then(made => { gate = made })
      })
      interactions.add({
        label: 'Gate kholo', reach: 1.7, point: () => pointAt(gate.middle),
        available: () => Boolean(gate?.shut) && floorHere() === 0,
        run() { gate.open(); walkIn() }
      })
    }
    if (phase === 'day' && !demo && !journey.visited && !journey.packed && !missionDone('house') && initial.ira === 'house') {
      const desk = ([x, y, z]) => V.FromArray(room.point([x, y, z]))
      const paper = sheet(scene, 'mock on the desk', [.215, .3], [512, 714], mock(), .6, true), pen = redPen(scene)
      paper.position = desk([.02, .824, 4.2]); paper.rotation.y = room.yaw(.12)
      pen.position = desk([.19, .832, 4.17]); pen.rotation.y = room.yaw(.4)
      interactions.add({
        label: 'Mock paper aur red pen uthao', reach: 1.9, point: () => { const [x, z] = room.flat(-.25, 3.02); return [x, floor.at(x, z).height + 1.3, z] },
        available: () => !journey.packed,
        run() {
          foley('paper')
          gesture = { clip: 'pickup', until: performance.now() + 900 }
          paper.dispose(false, true); pen.dispose(false, true)
          remember('packed')
        }
      })
    }
    const shamsher = world.move('junkyard').flat(...guardAt)
    // For a gate that already stands open, one that did not load, or a visit he left early.
    interactions.add({
      label: 'Talk to Ira', reach: 2.1, point: () => pointAt(atDoor),
      available: () => visitDue() && Boolean(world.loaded.get('house')),
      run: visitIra
    })
    const talkAgain = photo => {
      const finish = () => {
        remember('micOffer')
        const url = new URL(travelURL(location.href, 'house'))
        for (const key of ['resume', 'after-scene', 'level']) url.searchParams.delete(key)
        location.replace(url.href)
      }
      show('newDeal', finish, () => playScene({ title: 'Shamsher changes the deal', cues: newDeal, finish }), { photo })
    }
    interactions.add({
      label: 'Talk to Shamsher', reach: 1.8, point: () => pointAt(shamsher),
      available: () => here() === 'junkyard' && route.mode === 'guard',
      run() {
        if (missionDone('house')) {
          const finish = () => { remember('deal'); storyCut() }
          show('mapTalk', finish, () => playScene({ title: 'The map', cues: mapTalk, finish }))
        } else if (missionDone('site')) {
          if (journey.zip) return talkAgain()
          const keep = (zip, photo) => { journey.zip = zip; saveJourney(storage, journey); talkAgain(photo) }
          show('handoff', ({ value, photo }) => keep(value, photo), () => playScene({ title: 'The handoff', cues: handoff, finish: () => playScene({
            title: 'What is in the bag', cues: bagVoice,
            choice: [['Zip khuli chhodo', 'open'], ['Zip band karo', 'closed']],
            choiceTimeout: { value: 'closed', ms: 5000 },
            finish: zip => keep(zip)
          }) }))
        } else {
          const finish = () => { remember('job'); storyCut() }
          show('offer', finish, () => playScene({ title: 'Shamsher’s offer', cues: offer, finish }))
        }
      }
    })
  }
  if (morning) interactions.add({
    label: endingHere ? 'Continue the scene' : name === 'hall' ? 'Continue exam morning' : 'Continue studying',
    reach: 1.12,
    point: () => pointAt(studyAt()),
    available: () => morning.isConnected,
    run: () => {
      if (!morning.open) morning.open = true
      else morning.querySelector('button').click()
    },
  })
  let selected
  const fallbackPrompt = () => {
    selected = modal() || paused() || motor.busy || mission?.busy ? null : interactions.pick()
    return motor.state.hint.startsWith('Space  ') ? motor.state.hint : selected ? 'E  ' + selected.label : ''
  }
  // While a place has an unfinished mission, the mission moves the player and writes the prompt.
  mission = world || endingHere ? null : await installPlaceMission(scene, camera, name, place, {
    storage, motor, loadPerson: missionCastLoader(name), playCue: playStoryCue,
    noCatch: demo,
    paused: () => paused() || modal(),
    sunDirection: sun && V.FromArray(sun.to),
    idlePrompt: fallbackPrompt,
    onProgress: id => { missionSound(id); if (['bag','paper','copy','return'].includes(id)) once('pickup', .87) },
    onComplete: () => {
      refreshRoute()
      const exit = nearestExit(doors.filter(usableExit), camera.position.x, camera.position.z)
      if (exit?.to) travel(exit.to, exit)
    }
  }).catch(error => { console.warn('Mission left out:', error); return null })
  let region, enteringMission, ending = false
  function updateWorldStory() {
    if (!world || scene.filming) return
    nextFilm()
    const current = here()
    if (!ending && current !== 'office' && missionDone('office') && !readExam().examOver && !modal()) {
      ending = true
      playEnding(() => {
        saveStep(storage, 'basti-night', scripts['basti-night'].lines.length)
        saveStep(storage, 'hall', scripts.hall.lines.length)
        for (const [beat, scene] of Object.entries(epilogue)) saveStep(storage, beat, scene.lines.length)
        storyCut()
      })
    }
    if (region === current) return
    region = current
    if (pinned === current) pinned = undefined
    refreshRoute()
    if (current !== 'office' && current !== 'site' && (current !== 'house' || !journey.micOffer)) return
    if (demo || mission || enteringMission || missionDone(current)) return
    enteringMission = installWorldMission(scene, camera, world, motor, current, {
      storage, noCatch: demo, playCue: playStoryCue,
      paused: () => modal() || paused(),
      idlePrompt: fallbackPrompt,
      onProgress: id => {
        missionSound(id)
        if (['bag','paper','copy','return','photocopier'].includes(id)) once('pickup', .87)
        if (id === 'mic') playVoice('MH010')
      },
      onComplete: () => queueMicrotask(() => {
        mission?.dispose()
        mission = null
        refreshRoute()
      })
    }).then(active => {
      if (here() === current) mission = active
      else active?.dispose()
    }).catch(error => console.warn('Could not start mission', current, error)).finally(() => { enteringMission = null })
  }
  // The people who live here. src/cast.js leaves out whoever does not load, and nobody is listed for the classroom.
  const seen = [] // everyone the small map shows
  if (prefix && !world) {
    const guests = join ? movePeople((casts[join.to] ?? []).map((part, castIndex) =>
      ({ ...part, home: join.to, castIndex })), move) : []
    guests.push(...epilogue[readingName]?.cast ?? [])
    await installCast(scene, name, { ...place, guests, live: () => floor, onPerson(person, details) {
      const fromLine = details.part.fromLine
      if (fromLine) {
        lateCast.push({ root: person.root, fromLine })
        person.root.setEnabled(readingStep >= fromLine)
      }
      seen.push({ root: person.root, part: details.part })
      if (name === 'junkyard' && details.part.appearance === 'corrupt-guard') storyGuard = person
      addCastTalk(interactions, person, details, { camera, talk, life, stage, available: () => !readOnly() &&
          !(name === 'junkyard' && details.part.appearance === 'corrupt-guard' && route.mode === 'guard') })
    } }, camera)
  }
  const worldCast = new Map()
  function syncWorldCast() {
    if (!world) return
    for (const [id, active] of worldCast) {
      if (world.loaded.get(id) === active.place) continue
      worldCast.delete(id)
      active.cast?.dispose()
    }
    for (const part of world.loaded.loaded()) {
      if (access[part.id] !== true || worldCast.has(part.id)) continue
      const active = { place: part }
      worldCast.set(part.id, active)
      const residents = (id, move) => movePeople((casts[id] ?? []).map((person, castIndex) =>
        ({ ...person, home: id, castIndex })), move)
      const people = residents(part.id, part.forward)
      if (part.id === 'house' && phase === 'day' && !journey.micOffer && !missionDone('house')) {
        // She waits at her door. The scene itself brings its own people.
        people.push(...movePeople([{ person: 'ira', at: [-2.6, -2.9], facing: [-2.95, -6], talk: false, obstacle: false }], part.forward))
      }
      if (part.join) {
        const nested = mover(part.join)
        people.push(...residents(part.join.to, { flat: (...at) => part.forward.flat(...nested.flat(...at)) }))
      }
      installCast(scene, 'city-' + part.id, {
        guests: people, walk: part.map.walk, obstacles: part.map.obstacles, live: () => floor,
        onPerson(person, details) {
          const item = { root: person.root, part: details.part }
          seen.push(item)
          const remove = addCastTalk(interactions, person, details, {
            camera, talk, life, stage, available: () => !readOnly() &&
              !(details.part.appearance === 'corrupt-guard' && route.mode === 'guard')
          })
          person.root.onDisposeObservable.addOnce(() => {
            const index = seen.indexOf(item)
            if (index >= 0) seen.splice(index, 1)
            remove()
          })
        }
      }, camera).then(cast => {
        if (worldCast.get(part.id) === active) active.cast = cast
        else cast.dispose()
      })
    }
  }
  if (name === 'road') await installTraffic(scene, name, place, camera)
  const busy = () => !document.body.dataset.ready || paused() || motor.busy
  guide = mountCityGuide({ name, getRoute: () => {
    const step = mission?.objective
    const route = getRoute()
    return step ? { ...route, objective: step.label, missionPlace: step.place ?? name } : route
  }, busy, getLocation: here, getPosition: () => world && { x: camera.position.x, z: camera.position.z, yaw: camera.rotation.y }, readOnly, go(id) {
    if (busy() || readOnly()) return
    const route = getRoute()
    if (id === 'continue') {
      const { mode, next } = route
      if (mode === 'stay' || mode === 'walk' || (mode === 'date' && name===next)) return
      if (mode === 'read' && morning) {
        morning.open = true
        return morning.querySelector('button').focus()
      }
      if (mode === 'guard' && name === 'junkyard') return guardOffer?.click()
      if (mode === 'call' && name === 'street') return phoneOpen.open('ira')
      if (mode === 'match' && ['street','classroom','rooftop'].includes(name)) return phoneOpen.open('ira')
      if (mode === 'date' && !world) return location.replace(travelURL(location.href, next, true))
      id = next
    }
    if (world) {
      if (id && unlocked(id)) { pinned = id; refreshRoute() }
      return
    }
    if (oneWorld && outdoorPlace(id)) {
      if (unlocked(id)) { pinned = id; refreshRoute() }
      return
    }
    if ((id !== here() || variant === 'B') && route.destinations.some(place => place.id === id && !place.locked)) {
      location.replace(travelURL(location.href, id))
    }
  }})
  refreshRoute()
  document.querySelector('#story-phone').addEventListener('close', refreshRoute)
  document.querySelector('#ira-meet')?.addEventListener('close', refreshRoute)
  try { document.body.classList.toggle('solid-panels', localStorage.getItem('margin.panels')==='solid') } catch {}
  addEventListener('keydown',e=>{
    if(e.code!=='KeyT'||e.repeat||e.ctrlKey||e.altKey||e.metaKey) return
    const solid=document.body.classList.toggle('solid-panels')
    try { localStorage.setItem('margin.panels',solid?'solid':'glass') } catch {}
  })
  addEventListener('keydown', event=>{
    if(event.code!=='KeyG'||event.repeat||modal()||event.ctrlKey||event.altKey||event.metaKey) return
    const url=new URL(location.href)
    url.searchParams.set('quality',cinema?'base':'cinema')
    location.replace(url.href)
  })
  const pressed=new Set()
  addEventListener('keydown',e=>{
    if(e.ctrlKey||e.altKey||e.metaKey||modal()||paused()||!document.body.dataset.ready) return
    if(e.code==='Space' && !e.repeat && !e.target.closest?.('button, summary, input, textarea')) {
      e.preventDefault()
      if(!mission || mission.grounded) motor.jump()
    }
    if(e.code.startsWith('Arrow')) e.preventDefault()
    if(!e.repeat || pressed.has(e.code)) pressed.add(e.code)
  })
  addEventListener('keyup',e=>pressed.delete(e.code))
  addEventListener('blur',()=>pressed.clear())
  addEventListener('resize',()=>engine.resize())
  const axis=(a,b)=>Number(pressed.has(a))-Number(pressed.has(b))
  const clear = motor.clear
  let startFloor = arrivalFloor
  if (params.has('resume')) {
    const saved = checkpoints.list()[0]
    if (!mission && saved?.id === params.get('resume') && saved.scene === (world ? asked : name) && saved.pose) {
      const [x,z,yaw,pitch] = saved.pose
      // An upstairs pose is only good on its own storey. Anything unsafe keeps the arrival spawn.
      const level = saved.floor ?? 0
      if ((!level || floors) && clear(x,z,world ? world.floorFor('street', level) : level)) {
        startFloor = level
        camera.position.x = x
        camera.position.z = z
        camera.rotation.set(Math.max(-1.3, Math.min(1.3, pitch)), yaw, 0)
      }
    }
    const url = new URL(location.href)
    url.searchParams.delete('resume')
    history.replaceState(null, '', url)
  }
  const prompt = document.querySelector('#door-prompt')
  const objective = mountObjective({name, camera, exits: doors, guardAt, studyAt, meeting, map, floors: storeys,
    localGoal: floors && coachingGoal, directGoal: world && ((id, at, mode) =>
      mode === 'guard' && id === here() ? worldGuard : id === 'street' && meeting?.available
        ? meeting.at : world.destination(id) ?? at)})
  // Kabir's own door glows, in the lane and seen from the street that opens onto it.
  const ownDoor = name.startsWith('basti') ? HOME : join?.to === 'basti' ? mover(join).flat(...HOME) : null
  const minimapTitle = variant ? 'Classroom ' + variant : name.startsWith('basti') ? 'Vijay Nagar' : placeName(name === 'street' ? name : asked)
  const minimap = mountMinimap({
    camera, map, mapAt: world?.mapAt, exits: [...doors, ...stairMarks(floors), ...world?.mapExits ?? []], people: seen, title: minimapTitle, home: ownDoor, seat, floors: storeys,
    titleAt: world ? ([x, z]) => {
      if (floorHere()) return coachingTitle(floorHere())
      const here = world.getLocation(x, z)
      if (here === 'road' && onKabadi(...world.move('road').local(x, z))) return 'Kabadi Road'
      if (here === 'street' && upperLaneHeight(x, z) !== undefined) return 'Upper Lane'
      return placeName(here)
    } : name === 'road' ? ([x, z]) => onKabadi(x, z) ? 'Kabadi Road' :
        placeName(join?.to === 'platform' && join.inside(x, z) ? 'platform' : 'road') : name === 'street' ? ([x, z]) => {
      if (floors && motor.state.floor) return coachingTitle(motor.state.floor)
      if (join?.to === 'basti' && upperLaneHeight(x, z) !== undefined) return 'Upper Lane'
      if (join?.to === 'basti' && join.inside(x, z)) return 'Vijay Nagar'
      return insideCentre(x, z) ? 'Coaching Centre' : minimapTitle
    } : undefined
  })
  const onFloor = ([x, z]) => [x, floors || name === 'road' ? motor.terrain.heightAt(x,z,motor.state.floor) : floor?.at(x, z).height ?? 0, z]
  if (ownDoor) createBeacon(scene, 'home', '#ffb02e', 2.3).set(onFloor(ownDoor))
  const goalLight = createBeacon(scene, 'goal', '#ff5a36')
  let lit
  const writePrompt = label => {
    if (prompt.textContent !== label) prompt.textContent = label
  }
  addEventListener('keydown', event => {
    if (event.code !== 'KeyE' || event.repeat || event.ctrlKey || event.altKey ||
        event.metaKey || !document.body.dataset.ready) return
    if (modal() || paused() || motor.busy || mission?.busy) return
    if (!selected || selected !== interactions.pick()) return
    event.preventDefault()
    event.stopImmediatePropagation()
    const action = selected
    selected = null
    once('interact', 2)
    writePrompt('')
    action.run()
  }, true)
  scene.onBeforeRenderObservable.add(()=>{
    const dt=Math.min(.05,engine.getDeltaTime()/1000)
    for(const fan of fans) fan.rotation.y+=dt*3.8
    if(modal()) { pressed.clear(); motor.stop(); return }
    if(mission || homeActions?.busy) return
    camera.rotation.y+=axis('ArrowRight','ArrowLeft')*dt*1.6
    camera.rotation.x+=axis('ArrowDown','ArrowUp')*dt*1.6
    camera.rotation.x=Math.max(-1.3,Math.min(1.3,camera.rotation.x))
    const yaw=camera.rotation.y
    const garlands = readingName === 'results' && morning?.isConnected ? Math.min(2, readingStep) : 0
    const pace = motor.busy ? dt : dt * (1 - .16 * garlands)
    motor.update(camera.position, pace, {yaw,right:axis('KeyD','KeyA'),forward:axis('KeyW','KeyS'),
      crouch:pressed.has('KeyC'), slow:pressed.has('KeyC')||pressed.has('ShiftLeft')||pressed.has('ShiftRight'), fast:pressed.has('KeyR')})
  })
  // The anchor is eye height relative to the floor. Both views add motor.state.height.
  motor.reset(camera.position, world ? world.floorFor('street', startFloor) : startFloor)
  world?.tick(camera.position.x, camera.position.z, motor.state.floor)
  await mountPlayer({scene,anchor:camera,view,place,motor,laundry,meeting,guardOpen,guardAt,modal,sound,homeActions,residentDoor,
    ride:()=>rideCar,act:()=>talk.open ? {clip:'talk'} : mission?.act ?? (gesture && performance.now()<gesture.until ? gesture : null)})
  scene.executeWhenReady(()=>{
    document.querySelector('#controls').textContent='WASD  Move   /   Drag or arrows  Look   /   '+(mission?'Hold C  Crouch   /   E  Act':'Hold R  Sprint   /   Space  Jump   /   Hold C  Crouch   /   E  Interact')
    document.body.dataset.ready='1'
    const arrivalUrl = new URL(location.href)
    if (arrivalUrl.searchParams.has('after-scene')) {
      arrivalUrl.searchParams.delete('after-scene')
      history.replaceState(history.state, '', arrivalUrl.href)
    }
    if (consumeStoryReturn(arrivalUrl)) history.replaceState(history.state, '', arrivalUrl.href)
    else checkpoints.arrive()
    let wasPaused=false, muted=true
    engine.runRenderLoop(()=>{
      const quiet = paused() || modal()
      // The place keeps sounding under a conversation. Only the pause menu stops it.
      if (paused() !== muted) {
        muted = paused()
        ambience.setPaused(muted)
      }
      ambience.setLevel(scene.filming && scene.filmHush ? .06 : meeting?.hush ? .25 : 1)
      ambience.setPlace(riding ? 'auto' : meeting?.open() && here() === 'street' ? 'chai' : bedFor(here(), {
        night: phase === 'night' || name === 'basti-night', floor: floorHere(), roof: coachingTitle(floorHere()) === 'Roof landing' }))
      if (quiet || motor.busy) writePrompt('')
      else if (!mission || mission.complete) writePrompt(fallbackPrompt())
      if(morning?.isConnected) morning.hidden=!readingReach()
      if (!scene.filming) world?.tick(camera.position.x, camera.position.z, motor.state.floor)
      updateWorldStory()
      syncWorldCast()
      const level = floors || place.floors ? floorHere() : 0
      const step = mission?.objective
      const routeGoal = objective(route, quiet || readOnly() || Boolean(morning?.isConnected&&!morning.hidden), floors ? level : 0)
      const goal = step?.at ?? routeGoal
      minimap(goal, quiet, floors ? level : 0)
      const glow = step ? step.glow !== false && step.floor === motor.state.floor && step.at : floors ? coachingGlow(goal, level) : goal
      if (glow !== lit) {
        lit = glow
        goalLight.set(glow && (step ? [glow[0], motor.terrain.heightAt(...glow, step.floor), glow[1]] : onFloor(glow)))
      }
      if(paused()){
        mission?.syncPause()
        motor.stop()
        pressed.clear()
        wasPaused=true
        return
      }
      if(wasPaused) {
        pressed.clear()
        wasPaused=false
      }
      scene.render()
      if (motor.busy || quiet) writePrompt('')
    })
  })
}

start().catch(error => { setTimeout(() => { throw error }, 0) })
