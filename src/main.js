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

const canvas = document.querySelector('canvas')
// index.html turns any startup error into the fallback screen.
if(!document.createElement('canvas').getContext('webgl2')) throw new Error('WebGL2 unavailable')
const engine = new Engine(canvas, true, {powerPreference:'high-performance'})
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
const cinema=new URLSearchParams(location.search).get('quality')!=='base'
const {obstacles, fans}=classroom(scene,shadows)
installLight(scene,sky)
if(cinema){
  const skybox=installSky(scene)
  skybox.material.metallic=1
  skybox.material.roughness=0
  const {obstacle}=installSurfaces(scene)
  obstacles.push(obstacle)
  installGrade(scene,camera,sun,shadows)
  installAir(scene,camera,sun)
}
const modal=mountStory()
const paused=mountMenu()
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
const clear=(x,z)=>Math.abs(x)<4.62 && Math.abs(z)<5.62 &&
  obstacles.every(([a,b,w,d])=>Math.abs(x-a)>w/2+.22 || Math.abs(z-b)>d/2+.22)
scene.onBeforeRenderObservable.add(()=>{
  const dt=Math.min(.05,engine.getDeltaTime()/1000)
  for(const fan of fans) fan.rotation.y+=dt*3.8
  if(modal()) return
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
  document.querySelector('footer').textContent='WASD  Move   /   Drag or arrows  Look   /   G  '+(cinema?'Cinema':'Base')
  document.body.dataset.ready='1'
  let wasPaused=false
  engine.runRenderLoop(()=>{
    if(paused()){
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
