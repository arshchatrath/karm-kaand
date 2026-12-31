// The street's Copy bay opens into a book arcade with a right turn at the rear.
export function insideCoaching(x, z) {
  return (x > -5.65 && x < -.35 && z > -7.37 && z < 6) ||
    (x >= -.35 && x < 9 && z > 3 && z < 6)
}

// Step heights and leading edges measured from the exterior's three risers.
export function coachingHeight(x, z) {
  if (insideCoaching(x, z)) return .6
  if (x < -5.65 || x > -.35 || z < -10.158 || z > -7.37) return undefined
  if (z < -9.858) return .3
  if (z < -9.558) return .45
  return .6
}
