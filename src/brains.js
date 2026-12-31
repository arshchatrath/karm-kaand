// NPC movement uses the same axis-aligned footprints as player collision.
export function boxHit(x, z, u, v, [a, b, w, d], padding = .22) {
  let enter = 0, leave = 1
  for (const [from, to, middle, half] of [[x, u, a, w / 2 + padding], [z, v, b, d / 2 + padding]]) {
    const step = to - from
    if (!step) {
      if (Math.abs(from - middle) > half) return Infinity
      continue
    }
    const begin = (middle - half - from) / step, end = (middle + half - from) / step
    enter = Math.max(enter, Math.min(begin, end))
    leave = Math.min(leave, Math.max(begin, end))
    if (enter > leave) return Infinity
  }
  return enter
}

export function nextStep(x, z, u, v, bounds, obstacles, own, player) {
  const inBounds = (a, b) => !bounds ||
    (a > bounds[0] + .22 && a < bounds[1] - .22 && b > bounds[2] + .22 && b < bounds[3] - .22)
  const playerBox = player && Math.abs(player.y - own.y) < 2 ? [player.x, player.z, .65, .65] : null
  let first = Infinity, block
  const consider = (box, a, b) => {
    const hit = boxHit(x, z, a, b, box)
    // Allow leaving an overlap (for example, the player walked up while we were idle).
    if (hit === 0 && boxHit(a, b, a, b, box) === Infinity) return Infinity
    return hit
  }
  const visit = check => {
    for (const box of obstacles) if (box !== own) check(box)
    if (playerBox) check(playerBox)
  }
  visit(box => {
    const hit = consider(box, u, v)
    if (hit < first) { first = hit; block = box }
  })
  if (!block) return inBounds(u, v) ? [u, v] : null
  const [a, b, w, d] = block
  let best = null, cost = Infinity
  // Pick a reachable corner that still leaves a route towards the patrol point.
  for (const dx of [-1, 1]) for (const dz of [-1, 1]) {
    const i = a + dx * (w / 2 + .32), j = b + dz * (d / 2 + .32)
    const length = Math.hypot(i - x, j - z)
    if (length < .13 || !inBounds(i, j) || consider(block, i, j) !== Infinity) continue
    const score = length + Math.hypot(i - u, j - v) + (boxHit(i, j, u, v, block) < Infinity ? 2 : 0)
    if (score >= cost) continue
    let open = true
    visit(box => { if (open && consider(box, i, j) !== Infinity) open = false })
    if (open) { best = [i, j]; cost = score }
  }
  return best
}


// Pick the nearest face of a low obstacle and a point on its walkable side.
export function nearestCover(x, z, obstacles, distance, low = () => true) {
  let best = null
  for (const box of obstacles) {
    const [cx, cz, w, d] = box
    const dx = x - cx, dz = z - cz
    const gapX = Math.abs(dx) - w / 2, gapZ = Math.abs(dz) - d / 2
    const gap = Math.hypot(Math.max(0, gapX), Math.max(0, gapZ))
    if (gap > distance || gap === 0 || (best && best.gap <= gap)) continue
    const side = gapX > gapZ
    const sx = side ? Math.sign(dx) : 0, sz = side ? 0 : Math.sign(dz)
    const ix = side ? cx : cx + Math.max(-w / 2 + .04, Math.min(w / 2 - .04, dx))
    const iz = side ? cz + Math.max(-d / 2 + .04, Math.min(d / 2 - .04, dz)) : cz
    const ox = ix + sx * (w / 2 + .34), oz = iz + sz * (d / 2 + .34)
    if (low(box, ox, oz, ix, iz)) best = { at:[ox, oz], gap, yaw: side ? 0 : Math.PI / 2 }
  }
  return best
}
