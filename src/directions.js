// One static map per objective. The movement controller still handles live
// pedestrians and vehicles. Never treat the moving camera as the player's feet.
export function directions({walk, obstacles}, target) {
  const [left,right,back,front] = walk
  const [gx,gz] = target
  const step = .24
  const cols = Math.ceil((right-left)/step) + 2
  const rows = Math.ceil((front-back)/step) + 2
  const next = new Int32Array(cols*rows).fill(-1)
  const queue = new Int32Array(next.length)
  const col = x => Math.round((x-left)/step) + 1
  const row = z => Math.round((z-back)/step) + 1
  const X = i => left + (i%cols-1)*step
  const Z = i => back + (Math.floor(i/cols)-1)*step
  // Inflate walls by the same .22 m used by canWalk plus a small margin for turns.
  for (const [x,z,w,d] of obstacles) {
    const x0 = Math.max(1,col(x-w/2-.19)), x1 = Math.min(cols-2,col(x+w/2+.19))
    const z0 = Math.max(1,row(z-d/2-.19)), z1 = Math.min(rows-2,row(z+d/2+.19))
    if (x0>x1) continue
    for (let r=z0;r<=z1;r++) next.fill(-2,r*cols+x0,r*cols+x1+1)
  }
  let n=0
  // Doors may sit just beyond the walk bounds. Seed the space in front of them.
  for (let i=0;i<next.length;i++) {
    const x = X(i), z = Z(i)
    if (x<=left || x>=right || z<=back || z>=front || i%cols===cols-1 || i>=next.length-cols) next[i]=-2
    if (next[i]===-1 && (x-gx)**2+(z-gz)**2 < .88**2) {
      next[i]=i
      queue[n++]=i
    }
  }
  const offsets = [-1,1,-cols,cols]
  for (let j=0;j<n;j++) {
    const i=queue[j]
    for (const delta of offsets) {
      const k=i+delta
      if (next[k]!==-1) continue
      next[k]=i
      queue[n++]=k
    }
  }

  function visible(x,z,u,v) {
    const samples = Math.ceil(Math.hypot(u-x,v-z)/(step*.4))
    for (let i=1;i<=samples;i++) {
      const k=row(z+(v-z)*i/samples)*cols+col(x+(u-x)*i/samples)
      if (next[k]===-2) return false
    }
    return true
  }
  return (x,z) => {
    if (Math.hypot(x-gx,z-gz)<1 || visible(x,z,gx,gz)) return target
    const cell=row(z)*cols+col(x)
    let i=cell
    if (next[i]<0) {
      // A player can stand closer to a wall than the centre of a guide cell.
      i=offsets.map(d=>cell+d).find(k=>next[k]>=0)
      if (i==null) return target
    }
    let point = [X(i),Z(i)]
    while (next[i]!==i) {
      i=next[i]
      if (!visible(x,z,X(i),Z(i))) break
      point=[X(i),Z(i)]
    }
    return point
  }
}
