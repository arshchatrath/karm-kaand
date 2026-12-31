// A7 to A9 of the dream: the girl pushes the whole picture off the screen. Times are seconds after it becomes a picture.
// The picture stands `depth` in front of its lens, so it fills the view exactly until something moves.
export const PICTURE = { depth: 2.43, fov: .78, thick: .2, pull: .45, room: .85, reach: .68 }
export const WALK_IN = [.3, 1.6], GRIP = 1.75, LET_GO = 7.7, SLIDE = 1.4, END = 9.3
// [start, seconds, share of its width, which way it twists]. Uneven on purpose: it is heavy.
const HEAVES = [[2.3, .8, .09, 1], [3.5, .85, .12, -1], [4.75, .6, .07, 1], [5.75, .9, .15, 1], [7, .7, .2, -1]]
export const JOLT = HEAVES[1][0] + HEAVES[1][1] // this one knocks the 38 down
export const HEAVE_STARTS = HEAVES.map(([at]) => at)
const clamp = t => Math.min(1, Math.max(0, t))
export const smooth = t => (t = clamp(t)) * t * (3 - 2 * t)

/** How far the picture has moved, in widths, and how it rocks on its leading corner, in radians. */
export function heave(u, still = false) {
  if (still) return { shift: 1.13 * smooth((u - HEAVES[0][0]) / (LET_GO + SLIDE - HEAVES[0][0])), roll: 0, yaw: 0 }
  const slid = clamp((u - LET_GO) / SLIDE)
  let shift = .5 * (1 - (1 - slid) ** 3), roll = 0, yaw = .03 * smooth(slid)
  for (const [at, seconds, share, twist] of HEAVES) {
    const t = (u - at) / seconds, after = u - at - seconds
    shift += share * smooth(t)
    yaw += twist * .018 * smooth(t)
    if (t > 0 && t < 1) roll += .02 * Math.sin(Math.PI * t)
    else if (after >= 0 && after < .3) roll -= .007 * Math.sin(Math.PI * after / .3) // and it drops back down
  }
  return { shift, roll, yaw }
}

/** Where the lens stands: it backs off a little, and to the left, so she can walk in beside the picture. */
export function lensAt(u, aspect, still = false) {
  const { fov, pull, room } = PICTURE, across = Math.tan(fov / 2) * aspect
  const k = still ? Number(u >= .1) : smooth((u - .1) / 1.9) // a cut, not a move, for reduced motion
  return { x: (pull * across - room) * k, z: -pull * k, across }
}
