import { Engine } from '@babylonjs/core/Engines/engine'
import { Scene } from '@babylonjs/core/scene'
import { Vector3 as V } from '@babylonjs/core/Maths/math.vector'
import { Color3 as C, Color4 } from '@babylonjs/core/Maths/math.color'
import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight'
import { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator'
import '@babylonjs/core/Lights/Shadows/shadowGeneratorSceneComponent'
import { classroom } from './room'
import { mountStory } from './story'
import { mountMenu } from './menu'
import { installLight } from './light'
import { installSky } from './sky'
import { installAir } from './air'
import { installGrade } from './grade'
import { installSurfaces } from './surfaces'
import { arrivalSpawn, canWalk, nearestExit, places, sceneName } from './place'
import { installBakedPlace } from './street'
import { installProps } from './props'
import { mountRides, rides } from './rides'
import { openEyes } from './live-light'
import { installCast } from './cast'
import { installPlaceMission } from './missions.js'
import { needsBase, rendererName } from './quality'

function installClassroom(scene, camera, cinema) {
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
  const {obstacles, fans}=classroom(scene,shadows)
  installLight(scene,sky)
  if(cinema){
    const skybox=installSky(scene)
    skybox.material.metallic=1
    skybox.material.roughness=0
    const {obstacle}=installSurfaces(scene)
    obstacles.push(obstacle)
    installGrade(scene,camera,shadows)
    installAir(scene,camera,sun)
  }
  return { obstacles, fans, walk: [-4.62, 4.62, -5.62, 5.62] }
}

async function start() {
  const canvas = document.querySelector('canvas')
  // index.html turns any startup error into the fallback screen.
  const probe = document.createElement('canvas').getContext('webgl2')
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
  const camera = new FreeCamera('scout',new V(-.38,1.56,-4.6),scene)
  camera.minZ=.04
  camera.fov=.98
  camera.setTarget(new V(.35,1.24,4))
  camera.attachControl(canvas,true)
  camera.inputs.removeByType('FreeCameraKeyboardMoveInput')
  camera.angularSensibility=1250
  const params = new URLSearchParams(location.search)
  if (import.meta.env.DEV && params.get('scene') === 'stealth-test') {
    const { installStealthTest } = await import('./stealth-test.js')
    const paused = mountMenu()
    installStealthTest(scene, camera, { paused })
    canvas.setAttribute('aria-label', 'Stealth test. WASD to move, arrows to look, Shift to sneak, E to act.')
    document.querySelector('header small').textContent = 'DEVELOPMENT'
    document.querySelector('header h1').textContent = 'Stealth test'
    document.querySelector('#controls').textContent = 'WASD  Move   /   Arrows  Look   /   Shift  Sneak   /   E  Act'
    addEventListener('resize', () => engine.resize())
    scene.executeWhenReady(() => {
      document.body.dataset.ready = '1'
      engine.runRenderLoop(() => scene.render())
    })
    return
  }
  const name = sceneName(params)
  const { prefix, exposure, exits, effects, props } = places[name]
  const cinema = params.get('quality') !== 'base'
  const place = prefix
    ? await installBakedPlace(scene, prefix, effects, cinema)
    : installClassroom(scene, camera, cinema)
  const { obstacles, fans = [], walk, spawn } = place
  const { sun, look, adapt } = place.effects ?? {}
  if (props) place.props = await installProps(scene, props, await place.live(), sun)
  if (prefix) installGrade(scene, camera, null, exposure, cinema, look)
  const arrival = arrivalSpawn(params, name)
  if (arrival) {
    const [x, z, yaw] = arrival
    camera.position.set(x, prefix ? 1.6 : 1.56, z)
    camera.rotation.set(0, yaw, 0)
  } else if (spawn) {
    const [x, y, z, yaw] = spawn
    camera.position.set(x, y, z)
    camera.rotation.set(0, yaw, 0)
  }
  if (adapt) openEyes(scene, camera, (await place.live()).at, adapt)
  const phoneOpen=mountStory()
  const paused=mountMenu()
  const travel = (to, exit) => {
    const url = new URL(location.href)
    url.searchParams.set('scene', to)
    url.searchParams.set('via', name + ':' + exits.indexOf(exit))
    location.replace(url.href)
  }
  const auto = mountRides(to => travel(to, exits.find(exit => exit.rides)))
  const modal = () => phoneOpen() || auto.isOpen()
  const doorHere = () => nearestExit(exits.filter(exit => exit.rides ? rides().length : !places[exit.to].soon), camera.position.x, camera.position.z)
  const doorLabel = exit => exit ? 'E  ' + exit.label : ''
  // While a place has an unfinished mission, the mission moves the player and writes the prompt.
  const mission = await installPlaceMission(scene, camera, name, place, {
    paused: () => paused() || modal(),
    sunDirection: sun && V.FromArray(sun.to),
    idlePrompt: () => doorLabel(doorHere()),
    onComplete: () => {
      const exit = doorHere()
      if (exit?.to) travel(exit.to, exit)
    }
  }).catch(error => { console.warn('Mission left out:', error); return null })
  // The people who live here. src/cast.js leaves out whoever does not load, and nobody is listed for the classroom.
  if (prefix) await installCast(scene, name, place)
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
  addEventListener('keydown',e=>pressed.add(e.code))
  addEventListener('keyup',e=>pressed.delete(e.code))
  addEventListener('blur',()=>pressed.clear())
  addEventListener('resize',()=>engine.resize())
  const axis=(a,b)=>Number(pressed.has(a))-Number(pressed.has(b))
  const clear = (x, z) => canWalk(x, z, walk, obstacles)
  const prompt = document.querySelector('#door-prompt')
  const activeExit = () => modal() || paused() || mission?.busy ? null : doorHere()
  const syncPrompt = () => {
    const label = doorLabel(activeExit())
    if (prompt.textContent !== label) prompt.textContent = label
  }
  addEventListener('keydown', event => {
    if (event.code !== 'KeyE' || event.repeat || event.ctrlKey || event.altKey ||
        event.metaKey || !document.body.dataset.ready) return
    const exit = activeExit()
    if (!exit) return
    event.preventDefault() // the same key press must not reach the list it opens
    exit.rides ? auto.open() : travel(exit.to, exit)
  })
  scene.onBeforeRenderObservable.add(()=>{
    const dt=Math.min(.05,engine.getDeltaTime()/1000)
    for(const fan of fans) fan.rotation.y+=dt*3.8
    if(mission||modal()) { pressed.clear(); return }
    camera.rotation.y+=axis('ArrowRight','ArrowLeft')*dt*1.6
    camera.rotation.x+=axis('ArrowDown','ArrowUp')*dt*1.6
    camera.rotation.x=Math.max(-1.3,Math.min(1.3,camera.rotation.x))
    const yaw=camera.rotation.y
    const move=new V(axis('KeyD','KeyA'),0,axis('KeyW','KeyS')).normalize().scale(dt*2.6)
    const pos=camera.position
    const x=pos.x+move.x*Math.cos(yaw)+move.z*Math.sin(yaw)
    const z=pos.z+move.z*Math.cos(yaw)-move.x*Math.sin(yaw)
    if(clear(x,pos.z)) pos.x=x
    if(clear(pos.x,z)) pos.z=z
  })
  scene.executeWhenReady(()=>{
    document.querySelector('#controls').textContent='WASD  Move   /   Drag or arrows  Look   /   '+(mission?'Shift  Sneak   /   E  Act':'G  '+(cinema?'Cinema':'Base'))
    document.body.dataset.ready='1'
    let wasPaused=false
    engine.runRenderLoop(()=>{
      if(!mission||mission.complete) syncPrompt()
      if(paused()){
        mission?.syncPause()
        pressed.clear()
        wasPaused=true
        return
      }
      if(wasPaused) {
        pressed.clear()
        wasPaused=false
      }
      scene.render()
    })
  })
}

start().catch(error => { setTimeout(() => { throw error }, 0) })
