// A narrow boom follows the player. Consult nearby triangles only, so low
// benches can pass under the camera but walls and high shelves stop it.
const CELL = 2
const key = (x,z) => x*4096+z
const clearanceCache = new WeakMap()
export function cameraClearance(place) {
  if (typeof place.cameraClearance === 'function') return place.cameraClearance
  // A scene may still move a baked piece or add a floor after the first caller (the rooftop tanks do).
  // Everyone holds the same function, so it is refilled rather than replaced.
  const shape = () => [place.walk, place.floors, ...place.parts?.map(part => part.cameraPositions ?? part.positions) ?? []]
  const cached = clearanceCache.get(place)
  if (cached) {
    const now = shape()
    if (now.length !== cached.shape.length || now.some((item, i) => item !== cached.shape[i])) {
      cached.shape = now
      cached.fill()
    }
    return cached.clearance
  }
  let ray
  const entry = { shape: shape(), fill: () => { ray = clearanceOf(place) }, clearance: (...line) => ray(...line) }
  entry.fill()
  clearanceCache.set(place, entry)
  return entry.clearance
}

function clearanceOf(place) {
  const {parts,walk,floors} = place
  const minY = floors?.length ? .18 : .65
  const grid = new Map()
  const walks = [walk, ...floors?.map(floor => floor.walk) ?? []]
  const left = Math.min(...walks.map(w => w[0])), right = Math.max(...walks.map(w => w[1]))
  const back = Math.min(...walks.map(w => w[2])), front = Math.max(...walks.map(w => w[3]))
  const top = floors?.length ? Math.max(...floors.map(floor => floor.y)) : place.join?.to === 'basti' ? 3.41 : 0
  const maxY = top + 4.4
  for(const {name,positions,cameraPositions,cameraSpan,cameraSkip,indices,cuts} of parts ?? []) {
    if(name==='sky') continue
    const p=cameraPositions ?? positions
    for(let i=0;i<indices.length;i+=3) {
      if(cameraSkip && i>=cameraSkip[0]*3 && i<cameraSkip[1]*3) continue // too thin to hide anything
      const a=indices[i]*3, b=indices[i+1]*3, c=indices[i+2]*3
      if(Math.max(p[a+1],p[b+1],p[c+1])<minY || Math.min(p[a+1],p[b+1],p[c+1])>maxY) continue
      const x0=Math.floor(Math.max(left-4,Math.min(p[a],p[b],p[c]))/CELL)
      const x1=Math.floor(Math.min(right+4,Math.max(p[a],p[b],p[c]))/CELL)
      const span=cameraSpan?.get(i/3)
      const z0=Math.floor(Math.max(back-4,span?.[0] ?? Math.min(p[a+2],p[b+2],p[c+2]))/CELL)
      const z1=Math.floor(Math.min(front+4,span?.[1] ?? Math.max(p[a+2],p[b+2],p[c+2]))/CELL)
      for(let x=x0;x<=x1;x++) for(let z=z0;z<=z1;z++) {
        const id=key(x,z)
        if(!grid.has(id)) grid.set(id,[])
        grid.get(id).push(p,a,b,c,cuts)
      }
    }
  }
  return (x,y,z,dx,dy,dz) => {
    let hit=1
    if(!parts) {
      // The classroom is procedural. Its desks are below the shoulder.
      if(dx) hit=Math.min(hit,((dx>0?right:left)-x)/dx)
      if(dz) hit=Math.min(hit,((dz>0?front:back)-z)/dz)
    }
    const X=Math.floor((x+dx)/CELL), Z=Math.floor((z+dz)/CELL)
    const baseX=Math.floor(x/CELL),baseZ=Math.floor(z/CELL)
    for(let u=Math.min(baseX,X);u<=Math.max(baseX,X);u++) for(let v=Math.min(baseZ,Z);v<=Math.max(baseZ,Z);v++) {
      const cell=grid.get(key(u,v))
      if(!cell) continue
      for(let i=0;i<cell.length;i+=5) {
        const p=cell[i],a=cell[i+1],b=cell[i+2],c=cell[i+3]
        const ex=p[b]-p[a],ey=p[b+1]-p[a+1],ez=p[b+2]-p[a+2]
        const fx=p[c]-p[a],fy=p[c+1]-p[a+1],fz=p[c+2]-p[a+2]
        const hx=dy*fz-dz*fy,hy=dz*fx-dx*fz,hz=dx*fy-dy*fx
        const det=ex*hx+ey*hy+ez*hz
        if(Math.abs(det)<1e-8) continue
        const rx=x-p[a],ry=y-p[a+1],rz=z-p[a+2]
        const s=(rx*hx+ry*hy+rz*hz)/det
        if(s<0||s>1) continue
        const qx=ry*ez-rz*ey,qy=rz*ex-rx*ez,qz=rx*ey-ry*ex
        const t=(dx*qx+dy*qy+dz*qz)/det
        if(t<0||t+s>1) continue
        const along=(fx*qx+fy*qy+fz*qz)/det
        if(!(along>.002&&along<hit)) continue
        // What an opening does not draw does not stop the camera either.
        const at=[x+dx*along,y+dy*along,z+dz*along]
        if(cell[i+4]?.some(cut=>at.every((n,k)=>n>cut[k]&&n<cut[k+3]))) continue
        hit=along
      }
    }
    return Math.max(0,hit<1 ? hit-.13/Math.hypot(dx,dy,dz) : 1)
  }
}

export function autoView(view,place) {
  const clearance=cameraClearance(place)
  let heading, side=1
  return ({x,y,z,yaw},dt,first) => {
    const previous=first ? yaw : (heading ?? yaw)
    const turn=Math.atan2(Math.sin(yaw-previous),Math.cos(yaw-previous))
    heading=previous+turn*(1-Math.exp(-9*dt))
    const aims=[side,-side].map(sign => {
      const dx=sign*3.75*Math.cos(heading)+.68*Math.sin(heading)
      const dz=-sign*3.75*Math.sin(heading)+.68*Math.cos(heading)
      const room=clearance(x,y+1.22,z,dx,.30,dz)
      return {dx,dz,room,sign}
    })
    const {dx,dz,room,sign}=aims[0].room>=.65 || aims[0].room>=aims[1].room ? aims[0] : aims[1]
    side=sign
    if (room<.24) {
      // In a tight crossing, try an overhead boom before getting near the canopy.
      const lift=clearance(x,y+1.64,z,0,2.1,0)
      view.position.set(x,y+1.75+lift*1.95,z)
    } else view.position.set(x+dx*room,y+1.22+.30*room,z+dz*room)
    view.rotation.set(Math.atan2(view.position.y-y-.92,Math.hypot(view.position.x-x,view.position.z-z)),
      Math.atan2(x-view.position.x,z-view.position.z),0)
    view.fov=.84+.2*(1-room)
  }
}

export function shoulderView(view,place,extraWalls=[]) {
  const clearance=cameraClearance(place)
  const walls=[...place.join?.cameraWalls ?? [],...extraWalls]
  const siteStandingEye=place.siteBoards ? place.spawn?.[1] : undefined
  let distance=1, dropOffset=0
  return (anchor,motion,dt,snap=false) => {
    const {x,y,z}=anchor.position
    if (motion.crossing === 'window' && motion.lip) {
      // Keep the roll readable when the shoulder boom would hit the lintel.
      // Both directions use the courtyard side of the same opening.
      const windowZ = motion.lip.z + Math.sign(Math.cos(motion.yaw)) * motion.lip.depth / 2
      const cx = motion.lip.x + .78, cz = windowZ + 1.96, cy = motion.height + 1.70
      const aimY = motion.height + .84 + motion.rise * .44
      view.position.set(cx, cy, cz)
      view.rotation.set(Math.atan2(cy - aimY, Math.hypot(x - cx, z - cz)), Math.atan2(x - cx, z - cz), 0)
      view.fov = 1.05
      return true
    }
    const yaw=anchor.rotation.y, pitch=Math.max(-.68,Math.min(.76,anchor.rotation.x+.19))
    const sin=Math.sin(yaw),cos=Math.cos(yaw)
    const boom=2.85*Math.cos(pitch)
    const dropping=['fall','hardland','roll'].includes(motion.kind)
    // Keep the boom below the slab lip while the player drops through it.
    dropOffset=dropping ? .55 : dropOffset*Math.exp(-12*dt)
    // The site mission also moves the input camera vertically. Use Kabir's
    // footing and stance for the boom so that lift is only applied once.
    const eye=siteStandingEye === undefined ? y : siteStandingEye-.32*motion.crouch
    const pivot=eye-.47+motion.height+motion.rise*.46-motion.crouch*.12-dropOffset
    const dx=-sin*boom+.54*cos,dz=-cos*boom-.54*sin
    const lift = .24
    const dy=Math.max(.76-pivot,2.85*Math.sin(pitch)+.12)
    const rise = dy - lift
    let room=clearance(x,pivot+lift,z,dx,rise,dz)
    for(const [x0,z0,x1,z1] of walls) {
      const wx=x1-x0,wz=z1-z0
      const cross=dx*wz-dz*wx
      if(Math.abs(cross)<1e-8) continue
      const ox=x0-x,oz=z0-z
      const along=(ox*wz-oz*wx)/cross
      const across=(ox*dz-oz*dx)/cross
      if(along>=0 && along<1 && across>=0 && across<=1) {
        room=Math.min(room,Math.max(0,along-.13/Math.hypot(dx,rise,dz)))
      }
    }
    distance=snap ? room : Math.min(room,distance+(room-distance)*(1-Math.exp(-9*dt)))
    view.position.set(x+dx*distance,pivot+lift+rise*distance,z+dz*distance)
    view.rotation.set(pitch,yaw,0)
    view.fov=.97+.13*(1-distance)
    return distance>.3
  }
}
