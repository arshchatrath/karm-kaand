import { canWalk } from './place.js'
import { createTerrain } from './terrain.js'
import { climbLip, floorSurface, sampleMotion } from './levels3d.js'

const clamp = (value, lo, hi) => Math.max(lo,Math.min(hi,value))
export const turnTowards = (angle,target,speed) =>
  angle + clamp(Math.atan2(Math.sin(target-angle),Math.cos(target-angle)), -speed,speed)

export function createMotor(name, place) {
  const ground = place.terrain ?? createTerrain(name, place)
  const { levels, nextFloor } = ground
  const clear = (x,z,floor=state.floor) => levels
    ? levels.clear(floor,x,z) && floorSurface(levels.floors[floor],x,z)
    : canWalk(x,z,place.walk,ground.obstacles)
  let clips = {}
  let coverYaw = null
  let coverTime = 0
  let landingCrouch = 0
  const heightAt = (x,z) => ground.heightAt(x,z,state.floor)
  let vx=0, vz=0, action, buffer=0, cooldown=0, elapsed=0, goal
  const state = { kind:null, phase:0, speed:0, stride:0, landing:0, step:0,
    crouch:0, height:0, yaw:null, hint:'', rise:0, floor:0, frame:null, cover:false }
  function reset(pos,floor=0) {
    vx=vz=buffer=cooldown=elapsed=0
    action=goal=null
    coverYaw=null
    coverTime=landingCrouch=0
    state.floor=levels?.floors[floor] ? floor : 0
    Object.assign(state,{speed:0,kind:null,phase:0,landing:0,step:0,height:heightAt(pos.x,pos.z),
      rise:0,hint:'',frame:null,cover:false,lip:null,crouch:0,crossing:null})
  }
  function begin(pos,route) {
    const y0=heightAt(pos.x,pos.z), y1=heightAt(route.x,route.z)
    action={...route,x0:pos.x,z0:pos.z,y0,y1}
    state.crossing = route.crossing ?? null
    state.lip = route.lip ? { ...route.lip, depth: route.depth } : null
    if(route.height>.5) action.duration=Math.max(route.duration,.83)
    state.kind=route.kind
    if(Math.hypot(route.x-pos.x,route.z-pos.z)>.01) state.yaw=Math.atan2(route.x-pos.x,route.z-pos.z)
    elapsed=buffer=vx=vz=0
    goal=null
  }
  function beginClimb(pos, route) {
    const { top:[x,z], yaw, to } = route
    const y0 = heightAt(pos.x,pos.z), y1 = ground.heightAt(x,z,to)
    const clip = clips.freehang, scale = route.short ? .55 : 1
    const lip = climbLip(levels.floors[to], route.foot, route.top)
    const sin = Math.sin(yaw), cos = Math.cos(yaw)
    let fitX = 0, fitY = 0, fitZ = 0
    if (clip) fitY = -clip.lip[1] * scale
    if (clip && lip) {
      const [right,,back] = clip.lip
      fitX = lip[0] - (x - (cos * right + sin * back) * scale)
      fitZ = lip[1] - (z + (sin * right - cos * back) * scale)
    }
    action = { kind:'freehang', x,z,to,yaw,scale,x0:pos.x,z0:pos.z,y0,y1,clip,fitX,fitY,fitZ }
    state.kind = action.kind
    state.lip = lip ? { x:lip[0], z:lip[1], y:y1, yaw } : null
    state.yaw = yaw
    elapsed=buffer=vx=vz=0
    goal=null
  }

  function beginDrop(pos, route, yaw, running) {
    const [x,z] = route.land, y0 = state.height
    const y1 = ground.heightAt(x,z,route.to), drop = y0 - y1
    const kind = drop < 1 ? 'fall' : running ? 'roll' : 'hardland'
    const clip = clips[kind]
    const impact = clip?.impact
    // The standing clip starts in the air. For shorter drops enter it at
    // the matching height, keeping every frame of impact and recovery.
    let start = impact ?? 0
    while (start > 0 && clip.path[start - 1][1] <= drop) start--
    action = { kind,x,z,to:route.to,yaw,x0:pos.x,z0:pos.z,y0,y1,clip,start,
      air:Math.sqrt(2 * Math.max(0,drop) / 9.81) }
    state.kind = kind
    state.yaw = yaw
    elapsed=buffer=vx=vz=0
    goal=null
  }

  function finish(pos, a, x=a.x, z=a.z) {
    pos.x=x
    pos.z=z
    state.floor=a.to
    state.height=a.y1
    state.kind=null
    state.frame=null
    state.lip=null
    state.phase=0
    action=null
    cooldown=.16
  }

  const smooth = t => { t=clamp(t,0,1); return t*t*(3-2*t) }
  function special(pos,a,dt) {
    elapsed+=dt
    state.rise=state.step=0
    const {clip,yaw}=a, sin=Math.sin(yaw), cos=Math.cos(yaw)
    if (a.kind === 'freehang') {
      const reach = .36 * a.scale
      const phase = clamp((elapsed-reach)/((clip?.seconds ?? 3.87) * a.scale),0,1)
      const fraction = smooth(elapsed/reach)
      const frame = phase * ((clip?.path.length ?? 2) - 1)
      const [right, up, back] = clip ? sampleMotion(clip.path, frame).map(n => n * a.scale) : [0, -(a.y1-a.y0)*(1-phase), 0]
      const contact = 1 - smooth((phase-.23)/.44)
      const settle = clip ? 1 : smooth(phase)
      const x = a.x0 + (a.x-a.x0)*settle - cos*right - sin*back + a.fitX*contact
      const z = a.z0 + (a.z-a.z0)*settle + sin*right - cos*back + a.fitZ*contact
      pos.x=a.x0+(x-a.x0)*fraction
      pos.z=a.z0+(z-a.z0)*fraction
      state.height=a.y0+(a.y1+up+a.fitY*contact-a.y0)*fraction
      state.frame=clip ? frame : null
      state.phase=phase
      if (phase===1) finish(pos,a)
      return
    }

    if (elapsed < a.air) {
      const t=elapsed/a.air
      pos.x=a.x0+(a.x-a.x0)*t
      pos.z=a.z0+(a.z-a.z0)*t
      state.height=a.y0+(a.y1-a.y0)*t*t
      state.frame=clip?.impact ? a.start+(clip.impact-a.start)*t : null
      return
    }
    if (!a.landed) {
      pos.x=a.x
      pos.z=a.z
      a.landed = true
    }
    state.floor=a.to
    state.height=a.kind==='roll' ? ground.heightAt(pos.x,pos.z,a.to) : a.y1
    const recovery = elapsed-a.air
    const frame = (clip?.impact ?? 0) + recovery*30
    if (a.kind === 'roll' && clip) {
      const [right,,back] = sampleMotion(clip.path, frame)
      const x=a.x-cos*right-sin*back, z=a.z+sin*right-cos*back
      const distance=Math.hypot(x-pos.x,z-pos.z)
      // Stop the root at the first obstruction, including a second hole.
      const steps=Math.ceil(distance/.08)
      const x0=pos.x, z0=pos.z
      for (let i=1; !a.rollBlocked && i<=steps; i++) {
        const u=x0+(x-x0)*i/steps, v=z0+(z-z0)*i/steps
        const height = ground.heightAt(u,v,a.to)
        if (!clear(u,v,a.to) || Math.abs(height-state.height)>.26) a.rollBlocked=true
        else {pos.x=u; pos.z=v; state.height=height}
      }
    }
    state.frame=clip ? Math.min(frame,clip.path.length-1) : null
    const duration = clip ? clip.seconds-(clip.impact ?? 0)/30 : a.kind==='fall' ? 0 : .65
    if (recovery>=duration) {
      finish(pos,{...a,y1:state.height},pos.x,pos.z)
      state.landing=a.kind==='fall' ? .3 : 0
    }
  }

  function cover(pos,dt,yaw,crouch,hidden) {
    const clip = clips.cover
    const target = clip && crouch && ground.coverAt(pos.x,pos.z,state.floor)
    if (!clip || (!target && !hidden)) {
      state.cover=false
      coverYaw=null
      return
    }
    const along=target?.yaw ?? yaw
    const heading=Math.cos(along-yaw) >= 0 ? along : along+Math.PI
    if (coverYaw===null || Math.cos(heading-coverYaw)<.5) {
      coverTime=0
      coverYaw=heading
    }
    coverTime=Math.min(clip.seconds,coverTime+dt)
    state.cover=true
    state.frame=coverTime*30
    state.yaw=coverYaw+Math.PI/2
  }

  function update(pos,dt,{forward=0,right=0,yaw,crouch=false,slow=crouch,fast=false,mission=false,hidden=false,blocked=false}) {
    const x=pos.x,z=pos.z
    const len=Math.hypot(forward,right)
    const dx=(forward*Math.sin(yaw)+right*Math.cos(yaw))/(len||1)
    const dz=(forward*Math.cos(yaw)-right*Math.sin(yaw))/(len||1)
    const fx=len?dx:Math.sin(yaw), fz=len?dz:Math.cos(yaw)
    landingCrouch = Math.max(0, landingCrouch - dt)
    crouch ||= landingCrouch > 0
    const top=crouch?.82:slow?1.15:fast?4.4:2.6
    const ease=(rate)=>1-Math.exp(-rate*dt)
    const stance = action?.crossing === 'wall' ? 0 : hidden || crouch ? 1 : slow ? .55 : 0
    state.crouch+=(stance-state.crouch)*ease(13)
    state.landing=Math.max(0,state.landing-dt*4.6)
    state.hint=''
    state.frame=null
    cooldown=Math.max(0,cooldown-dt)
    if(hidden||blocked) {
      if (!levels) reset(pos)
      vx=vz=buffer=0
      state.speed=0
      cover(pos,dt,yaw,crouch,hidden)
      return state
    }
    const attempt = (nx,nz,airborne=false) => {
      if (clear(nx,nz)) {
        // The roof head is narrower than the last flight. Both sides of a
        // handover must support the player, including a jump's landing.
        const to = nextFloor?.(state.floor,nx,nz)
        return to === undefined || to === state.floor || clear(nx,nz,to)
      }
      if (!levels || action) return false
      const route = levels.dropAt(state.floor,pos.x,pos.z,nx,nz)
      const boxes = levels.obstaclesAt(state.floor)
      if (route && canWalk(nx,nz,[-Infinity,Infinity,-Infinity,Infinity],boxes)) {
        const yaw=Math.atan2(fx,fz)
        const running=!slow && Math.max(state.speed,Math.hypot(vx,vz))>1.6
        if (airborne) {
          begin(pos,{kind:'jump',x:nx,z:nz,height:.32,duration:.34,dropRoute:route,yaw,running})
        } else beginDrop(pos,route,yaw,running)
      }
      return false
    }
    if(!action && !goal && !cooldown) {
      const climb=!crouch && ground.climbAt(state.floor,x,z,state.height,yaw)
      const approach=state.floor===0 && !climb && ground.approach(x,z,fx,fz)
      const curb=state.floor===0 && len && !slow && (name==='street'||name==='road') && ground.actionAt(x,z,fx,fz)
      const wall = approach?.action?.lip
      if(climb || wall && !slow) state.hint='Space  ' + (approach?.action?.label ?? 'Climb')
      else if(approach && !wall) state.hint='Space  Vault over'
      if (climb && buffer>0 && !crouch) {
        goal={...climb, climb:true}
        buffer=0
      } else if(!slow && (buffer>0 || len)) {
        if (approach && (buffer>0 || (!wall && len && !mission && approach.gap<.35))) goal=approach
        else if (curb) begin(pos,curb)
        else if(buffer>0 && (!mission || levels)) {
          let reach=0
          if(len) for(let i=1;i<=16;i++) {
            if(!attempt(x+fx*i*.08,z+fz*i*.08,true)) break
            reach=i*.08
          }
          if (!action) begin(pos,{kind:'jump',x:x+fx*reach,z:z+fz*reach,height:.32,duration:.52})
        }
      }
    }
    buffer=Math.max(0,buffer-dt)
    if(goal) {
      const d=Math.hypot(goal.a-x,goal.b-z)
      const t=Math.min(1,dt*2.9/(d||1))
      pos.x+=(goal.a-x)*t
      pos.z+=(goal.b-z)*t
      if(t===1 || !d) {
        if (goal.climb) beginClimb(pos,goal)
        else begin(pos,goal.action)
      }
    }
    if(action?.to !== undefined) special(pos,action,dt)
    else if(action) {
      const a=action
      // Hold C once both hands are on the boundary wall to wait at the lip.
      if (!(a.crossing === 'wall' && crouch && state.phase >= .24 && state.phase < .31)) elapsed+=dt
      const t=state.phase=Math.min(1,elapsed/a.duration)
      const travel = a.lip ? smooth((t-(a.crossing ? .31 : .29))/.56) : t
      if (a.crouch) {
        state.crouch = Math.max(state.crouch, smooth((t-.22)/.24))
        // Use the tuck and shoulder roll, then settle directly into crouch.
        // The full running clip travels over five metres and stands up again.
        if (clips.roll && t >= .52) state.frame = 16 + 24 * (t-.52)/.48
      }
      pos.x=a.x0+(a.x-a.x0)*travel
      pos.z=a.z0+(a.z-a.z0)*travel
      if (nextFloor) state.floor=nextFloor(state.floor,pos.x,pos.z)
      state.height=a.y0+(a.y1-a.y0)*t
      state.rise=a.lip ? (a.lip.y - state.height + .035) * smooth((t-.20)/(a.crossing ? .31 : .34)) *
          (1-smooth((t-(a.crossing ? .79 : .74))/(a.crossing ? .21 : .26)))
        : 4*t*(1-t)*a.height
      state.step=a.y1-a.y0
      if(t===1 && a.dropRoute) beginDrop(pos,a.dropRoute,a.yaw,a.running)
      else if(t===1) {
        if (a.crouch) landingCrouch = 1.1
        state.landing=a.lip ? .6 : Math.min(1,a.height*1.8)
        state.kind=null
        state.lip=null
        state.crossing=null
        action=null
        cooldown=.16
        vx=dx*top*.65
        vz=dz*top*.65
      }
    } else if(!goal) {
      const gain=mission?1:ease(len?15:24)
      vx+=(dx*top-vx)*gain
      vz+=(dz*top-vz)*gain
      // Suppress residual drift only after release. During a long, nearly
      // straight walk the small sideways component is intentional.
      if(!len && Math.abs(vx)<.01) vx=0
      if(!len && Math.abs(vz)<.01) vz=0
      if(attempt(x+vx*dt,z)) pos.x+=vx*dt
      else vx=0
      if(!action && attempt(pos.x,z+vz*dt)) pos.z+=vz*dt
      else vz=0
      if (!action) {
        if (nextFloor) state.floor=nextFloor(state.floor,pos.x,pos.z)
        const groundY=heightAt(pos.x,pos.z)
        state.height+=(groundY-state.height)*ease(27)
        state.step=heightAt(pos.x+fx*.22,pos.z+fz*.22)-state.height
      }
    }
    const distance=Math.hypot(pos.x-x,pos.z-z)
    if(distance>.0001 && !action && !state.cover) state.yaw=Math.atan2(pos.x-x,pos.z-z)
    if (!action && !goal) cover(pos,dt,yaw,crouch,hidden)
    else {state.cover=false;coverYaw=null}
    state.speed=distance/Math.max(dt,.001)
    state.stride=(state.stride+distance/1.32)%1
    return state
  }
  return { update, reset, clear, state, terrain:{...ground, get currentFloor(){return state.floor}},
    setTraversal(traversal){clips=traversal ?? {}}, jump(){if(!action&&!goal)buffer=.17},
    stop(){vx=vz=buffer=0;state.speed=0}, get busy(){return !!(action||goal)} }
}
