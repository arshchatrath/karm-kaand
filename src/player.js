import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { loadPerson } from './people.js'
import { installPlayerPose } from './player-pose.js'
import { autoView, shoulderView } from './chase-camera.js'
import { turnTowards } from './locomotion.js'
import { eyeDrop, homeRoom } from './home-camera.js'
import { mover } from './joins.js'
import { sceneName } from './place.js'

export function createView(scene, anchor) {
  const view = new FreeCamera('shoulder',anchor.position.clone(),scene)
  view.minZ=.04
  scene.activeCamera=view
  // The original first-person camera still owns drag input, aim and interaction
  // coordinates. Only the render camera is pulled behind the player.
  scene.onBeforeRenderObservable.add(()=>anchor.update())
  return view
}

/** Which downloaded clip fits what the player is doing, and how fast it runs so the feet do not slide. */
export function chooseMove({ speed = 0, crouch = 0, kind = null, push = false }, moves, last) {
  if (kind === 'fall') return { clip:'jump', rate:1, loop:false }
  if (kind === 'jump') return { clip:'jump', rate:3.2, loop:false }
  const low = crouch > .7
  if (speed <= .1) return { clip:low ? 'crouch' : 'stand', rate:1 }
  const clip = low ? 'sneak' : push && moves.push ? 'push' : moves.sprint && speed > (last === 'sprint' ? 3 : 3.4) ? 'sprint' : speed > (last === 'jog' ? 1.3 : 1.6) ? 'jog' : 'stroll'
  return { clip, rate:Math.min(1.7,Math.max(.45,speed/moves[clip])) }
}

export async function mountPlayer({scene,anchor,view,place,motor,laundry,meeting,guardOpen,guardAt,modal,sound,homeActions,residentDoor,ride,act}) {
  let actor
  try {
    actor = await loadPerson(scene,'kabir',{
      portrait:true,
      assetRoot:import.meta.env.BASE_URL+'people/',position:anchor.position.clone(),
      sunDirection:place.effects?.sun && Vector3.FromArray(place.effects.sun.to)
    })
  } catch (error) { console.warn('Character unavailable, using the eye camera',error) }
  homeActions?.mount(actor)
  const root=actor?.root
  const pose=actor && installPlayerPose(scene,actor)
  const atHome=homeRoom(sceneName(location.search),place.join,place.join && mover(place.join))
  // The eye height the anchor stands at; C is measured down from it.
  const standing=anchor.position.y
  const follow=actor && shoulderView(view,place,atHome?.wall ? [atHome.wall] : [])
  const moves=actor?.skeleton.metadata?.moves
  motor.setTraversal(actor?.skeleton.metadata?.traversal)
  let clip,move,acting
  // Share of the running loop. Its left foot lands at .1 and the right one at .6.
  const beat=()=>{
    const range=clip && actor.skeleton.getAnimationRange(move.clip)
    return range ? (clip.masterFrame-range.from)/(range.to-range.from) : 0
  }
  let heading=anchor.rotation.y
  if (root) {
    root.name='Kabir'
    const classroomShadow = scene.getLightByName('sun')?.getShadowGenerator()
    for (const mesh of root.getChildMeshes()) {
      if (['solid','strands','curls'].includes(mesh.name)) classroomShadow?.addShadowCaster(mesh,false)
    }
    const light=await place.live?.()
    light?.follow(root,{shadow:false})
  }
  const contact=root?.getChildMeshes().find(m=>m.name==='person contact shadow')
  const body=root?.getChildMeshes().find(m=>m.name==='solid')
  const bodyIndices=body?.getIndices()
  let withoutBag, seated=false, previousCar
  const rideView=autoView(view,place)
  const seatOffset=new Vector3(0,-.36,.27)
  function setSeated(on) {
    seated=on
    homeActions?.setRiding(on)
    if (contact) contact.setEnabled(!on)
    if (!bodyIndices) return
    // The packed body orders the backpack and its two straps together.
    // Cinema subdivision preserves that order, multiplying every triangle equally.
    const multiplier=bodyIndices.length/33303
    if (![1,4,16].includes(multiplier)) return
    if (on && !withoutBag) {
      const start=9511*3*multiplier, end=11101*3*multiplier
      withoutBag=new Uint32Array(bodyIndices.length-end+start)
      withoutBag.set(bodyIndices.slice(0,start))
      withoutBag.set(bodyIndices.slice(end),start)
    }
    body.setIndices(on ? withoutBag : bodyIndices,body.getTotalVertices())
  }
  const guardTarget = new Vector3(guardAt[0],1.52,guardAt[1])
  let perspective=true
  // home: in Kabir's room now. leaving: share of the way back out to the shoulder camera.
  let home=false, leaving=1
  addEventListener('keydown',e=>{
    if(e.code==='KeyV' && !home && !e.repeat && !e.altKey && !e.ctrlKey && !e.metaKey && !modal() &&
      !document.querySelector('dialog[open]')) perspective=!perspective
  })
  scene.onBeforeRenderObservable.add(()=>{
    const dt=Math.min(.05,scene.getEngine().getDeltaTime()/1000)
    const car=ride?.()
    if (car) {
      rideView(car.traffic.pose,dt,car!==previousCar)
      previousCar=car
      if (root) {
        if (!seated) setSeated(true)
        root.setEnabled(true)
        const seat=car.passengerSeat
        Vector3.TransformCoordinatesToRef(seatOffset,seat.computeWorldMatrix(true),root.position)
        root.rotation.set(0,car.traffic.pose.yaw+Math.PI,0)
        root.scaling.y=.76
        actor.play('sit',{frame:15,snap:true})
        pose({authored:true})
      }
      return
    }
    const dismount=Boolean(previousCar)
    previousCar=undefined
    if (seated) {
      setSeated(false)
      root.scaling.y=1
      heading=anchor.rotation.y
      move=acting=null
    }
    const resting = homeActions?.update()
    const m=motor.state, {x,z}=anchor.position
    if (guardOpen()) {
      // Across the table, along the guard's eyeline. Leave Kabir at the spot
      // where the player approached so closing the conversation is reversible.
      root?.setEnabled(false)
      view.position.set(guardAt[0]+1.42,1.58,guardAt[1]-1.36)
      view.setTarget(guardTarget)
      view.fov=.53
      return
    }
    const talking=meeting?.open()
    home=Boolean(atHome?.(x,z) && !m.floor)
    scene.indoors=home // beacon.js drops its light shaft in his room
    const show=actor && perspective && !talking && !home && !residentDoor?.busy()
    const eye=()=>{
      view.position.copyFrom(anchor.position)
      if(!talking) view.position.y+=m.height+m.rise*.8-eyeDrop(m.crouch,standing,anchor.position.y)
      view.rotation.copyFrom(anchor.rotation)
      view.fov=anchor.fov
    }
    if(!show) eye()
    if(home) leaving=0
    const driven=m.frame!==null && (m.cover || m.kind)
    if(!talking && m.yaw!==null) {
      heading=driven && (m.phase>0 || m.kind==='roll' || m.kind==='hardland') ? m.yaw :
        turnTowards(heading,m.yaw,dt*10.5)
    }
    const hands=talking ? null : laundry?.update(x,z,heading,dt,show ? anchor.rotation.y : undefined)
    let visible=show && follow(anchor,m,dt,dismount)
    // Out of the door, ease from the eye back to the shoulder instead of cutting through the facade.
    if(show && leaving<1) {
      leaving=Math.min(1,leaving+dt*2.5)
      const {x:px,y:py,z:pz}=view.position, pitch=view.rotation.x, fov=view.fov
      eye()
      const {position:p,rotation:r}=view
      p.set(p.x+(px-p.x)*leaving,p.y+(py-p.y)*leaving,p.z+(pz-p.z)*leaving)
      r.x+=(pitch-r.x)*leaving
      view.fov+=(fov-view.fov)*leaving
      // Still within his own head for the first part of the way.
      visible=visible && leaving>.35
    }
    if(root) root.setEnabled(Boolean(visible))
    if(talking) return
    const stepping=moves && move && move.clip in moves
    if(!modal()) sound.update({...m,...(stepping && {stride:(beat()+.9)%1}),reach:hands?.amount},dt)
    if(!actor) return
    root.rotation.set(0, heading+Math.PI, 0)
    root.position.set(x,m.height+m.rise,z)
    if(contact) {
      contact.setEnabled(!m.kind || !['freehang','hardland','fall'].includes(m.kind))
      contact.position.y=.008-m.rise
      contact.material.alpha=1-.7*Math.min(1,m.rise)
    }
    const walking=m.speed>.1 && !modal()
    const traversalClip = m.cover ? 'cover' : m.kind === 'climb' && driven ? 'roll' : m.kind
    if(driven && actor.skeleton.getAnimationRange(traversalClip)) {
      actor.play(traversalClip,{frame:m.frame})
      move=null
      const lip=m.lip && (m.kind==='freehang' || m.kind==='climb') ? {
        y:m.lip.y, depth:m.lip.depth,
        z:-(m.lip.x-x)*Math.sin(heading)-(m.lip.z-z)*Math.cos(heading),
      } : null
      pose({authored:true,lip})
      return
    }
    // Something to do on the spot: talk, sit, pick up. Walking off ends it.
    const wish=moves && !m.kind && (resting ?? act?.())
    if(wish && wish.clip && !walking) {
      if(acting!==wish.clip) clip=actor.play(acting=wish.clip,{loop:wish.loop!==false})
      if(clip) clip.speedRatio=1
      if(wish.at) {
        root.position.x=wish.at[0]
        root.position.z=wish.at[1]
        root.rotation.y=wish.yaw+Math.PI
        root.rotation.x=wish.pitch ?? 0
        root.position.y+=wish.height ?? 0
      }
      move=null
      pose({authored:true})
      return
    }
    acting=null
    if(moves) {
      const next=chooseMove(walking ? {...m,push:wish?.push} : {...m,speed:0},moves,move?.clip)
      if(next.clip!==move?.clip) {
        clip=actor.play(next.clip,{loop:next.loop,snap:dismount,from:stepping && next.clip in moves ? beat() : 0})
      }
      move=next
      // Vaults and climbs are posed on top of a slowed stride.
      if (clip) clip.speedRatio=m.kind && m.kind!=='jump' ? .45 : move.rate
    } else {
      actor.play(walking?'walk':'idle')
      const clip=scene.getAnimatableByTarget(actor.skeleton)
      if(clip && walking) clip.speedRatio=m.kind ? .45 : Math.min(2.2,Math.max(.42,m.speed/(actor.skeleton.metadata?.walkSpeed??1.25)))
    }
    const glance = turnTowards(heading,anchor.rotation.y,.85)-heading
    const glanceWeight = Math.max(0,(m.crouch-.55)/.45)
    const lip = m.kind === 'climb' && m.lip ? {
      y: m.lip.y, depth: m.lip.depth,
      z: -(m.lip.x-x)*Math.sin(heading)-(m.lip.z-z)*Math.cos(heading)
    } : null
    pose({...m, lip,
      // The clips already crouch, step and jump. Only what they lack is posed on top.
      ...(moves && {crouch:m.kind==='climb' ? m.crouch : m.crouch>.7 ? 0 : m.crouch*.35, speed:0, kind:m.kind==='jump' ? null : m.kind}),
      lookYaw:glance*glanceWeight,
      lookPitch:anchor.rotation.x*glanceWeight,reach:hands?.amount,side:hands?.side})
  })
}
