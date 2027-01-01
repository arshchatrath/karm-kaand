import { Matrix, Quaternion, Vector3 } from '@babylonjs/core/Maths/math.vector.js'

const clamp = (value, limit) => Math.max(-limit, Math.min(limit, value))
const smooth = t => t * t * (3 - 2 * t)

// Middle of the pull, how far it moves a vertex, and how wide it is felt. Kabir's mouth, in metres.
const SMILE = [[[.027, 1.655, -.156], [.004, .0065, .0025], .012], [[.041, 1.684, -.145], [.002, .0035, -.0015], .017]]

/** The same head with the corners of the mouth lifted. Nothing away from the mouth and cheeks moves. */
export function smileShape(positions) {
  const out = Float32Array.from(positions)
  for (let i = 0; i < out.length; i += 3) {
    const [x, y, z] = [positions[i], positions[i + 1], positions[i + 2]]
    if (y < 1.6 || y > 1.74 || z > -.08) continue
    const side = Math.sign(x)
    for (const [at, pull, width] of SMILE) {
      const far = ((Math.abs(x) - at[0]) ** 2 + (y - at[1]) ** 2 + (z - at[2]) ** 2) / width ** 2
      const share = Math.exp(-far)
      out[i] += side * pull[0] * share
      out[i + 1] += pull[1] * share
      out[i + 2] += pull[2] * share
    }
  }
  return out
}

function gazeJoint(bone) {
  const inverseBind = bone.getAbsoluteInverseBindMatrix()
  const toJoint = new Quaternion()
  const rest = bone.getRestMatrix()
  const neutral = new Quaternion()
  inverseBind.decompose(undefined, toJoint)
  rest.decompose(undefined, neutral)
  return { bone, inverseBind, rest, fromJoint: toJoint.conjugate(), base: neutral.multiply(toJoint), yaw: 0, pitch: 0 }
}

export function createFaceMotion(skeleton, faceMesh, morphs, name) {
  const bones = skeleton.bones
  const look = bones.find(bone => bone.name === 'look')
  const eyes = ['eye_l', 'eye_r'].map(key => bones.find(bone => bone.name === key))
    .filter(bone => bone && bone.getParent() === look).map(gazeJoint)
  const head = look && gazeJoint(look)
  const ancestors = []
  for (let bone = look?.getParent(); bone; bone = bone.getParent()) ancestors.push(bone)

  const world = new Matrix(), neutralWorld = new Matrix(), posedHead = new Matrix(), worldToAim = new Matrix()
  const direction = new Vector3(), rotation = new Quaternion()
  const eyeCenter = new Vector3()
  for (const eye of eyes) eyeCenter.addInPlace(eye.rest.getTranslation())
  if (eyes.length) eyeCenter.scaleInPlace(1 / eyes.length)
  const blinkTargets = morphs.get('blink') ?? []
  const lidTargets = morphs.get('lids-down') ?? []
  const speech = ['ira', 'kabir'].includes(name) ? ['viseme-aa', 'viseme-m', 'viseme-ee', 'viseme-oo'].flatMap(
    key => morphs.has(key) ? [morphs.get(key)] : [],
  ) : []
  let speechTime = 0, spoke = false

  let elapsed = 0, blinkStart = name === 'ira' ? 1.6 : 2.35
  let reopening = .12, paired = false
  let fixationEnds = .65, idleYaw = 0, idlePitch = 0, lidFollow = 0
  let seed = name === 'ira' ? 2719 : 9311
  function random() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 4294967296
  }

  function blinkAmount() {
    const closing = .06, closed = .035
    const time = elapsed - blinkStart
    if (time < 0) return 0
    if (time < closing) return smooth(time / closing)
    if (time < closing + closed) return 1
    const open = (time - closing - closed) / reopening
    if (open < 1) return 1 - smooth(open)
    const doubleBlink = !paired && random() < .13
    blinkStart += closing + closed + reopening + (doubleBlink ? .10 : 2.2 + random() * 3)
    paired = doubleBlink
    reopening = .105 + random() * .045
    return 0
  }

  function aim(joint, target, center) {
    // Measure angles in the model's bind-pose viewing axes (-Z forward),
    // carried along by the animated parent.
    if (center) Vector3.TransformCoordinatesToRef(center, neutralWorld, direction)
    else neutralWorld.getTranslationToRef(direction)
    target.subtractToRef(direction, direction)
    joint.inverseBind.multiplyToRef(neutralWorld, worldToAim)
    worldToAim.invert()
    Vector3.TransformNormalToRef(direction, worldToAim, direction)
    if (direction.lengthSquared() < .000001) direction.set(0, 0, -1)
  }

  function turn(joint, yaw, pitch, ease) {
    joint.yaw += (yaw - joint.yaw) * ease
    joint.pitch += (pitch - joint.pitch) * ease
    Quaternion.RotationYawPitchRollToRef(joint.yaw, joint.pitch, 0, rotation)
    joint.base.multiplyToRef(rotation, rotation)
    rotation.multiplyToRef(joint.fromJoint, rotation)
    joint.bone.setRotationQuaternion(rotation)
  }

  return (dt, target, talking = false) => {
    elapsed += dt
    if (elapsed >= fixationEnds) {
      fixationEnds = elapsed + .75 + random() * 1.35
      idleYaw = (random() - .5) * .072
      idlePitch = (random() - .62) * .043
    }
    const blink = blinkAmount()
    let eyePitch = 0
    if (head) {
      // The clip drives the head's ancestors. Compose just that chain so the
      // renderer still evaluates the full skeleton once.
      world.copyFrom(faceMesh.computeWorldMatrix())
      const pose = skeleton.getPoseMatrix()
      if (pose) pose.multiplyToRef(world, world)
      for (let i = ancestors.length - 1; i >= 0; i--) {
        ancestors[i].getLocalMatrix().multiplyToRef(world, world)
      }
      head.rest.multiplyToRef(world, neutralWorld)
      if (target) aim(head, target, eyeCenter)
      const yaw = target ? Math.atan2(-direction.x, -direction.z) : idleYaw
      const pitch = target ? Math.atan2(direction.y, Math.hypot(direction.x, direction.z)) : idlePitch
      turn(head, clamp(yaw * .65, .46), clamp(pitch * .60, .24), -Math.expm1(-5 * dt))
      look.getLocalMatrix().multiplyToRef(world, posedHead)

      const eyeEase = -Math.expm1(-32 * dt)
      for (const eye of eyes) {
        eye.rest.multiplyToRef(posedHead, neutralWorld)
        if (target) aim(eye, target)
        const yaw = target ? Math.atan2(-direction.x, -direction.z) : idleYaw - head.yaw
        const pitch = target ? Math.atan2(direction.y, Math.hypot(direction.x, direction.z)) : idlePitch - head.pitch
        turn(eye, clamp(yaw, .27), clamp(pitch, .22), eyeEase)
        eyePitch += eye.pitch
      }
    }
    // The down-look morph is a partial copy of blink. Fade it out during
    // closure so their shared deltas cannot push the lids past a full blink.
    const down = eyes.length ? Math.min(1, Math.max(0, -eyePitch / (eyes.length * .27))) : 0
    lidFollow += (down - lidFollow) * -Math.expm1(-20 * dt)
    for (const morph of blinkTargets) morph.influence = blink
    for (const morph of lidTargets) morph.influence = (1 - blink) * lidFollow
    if (speech.length && (talking || spoke)) {
      speechTime = talking ? speechTime + dt : 0
      const beat = speechTime * 4.5
      const syllable = Math.floor(beat)
      const amount = Math.sin(Math.PI * (beat - syllable)) * .56
      const shape = (syllable * 3 + Math.floor(syllable / 7)) % speech.length
      for (const [i, targets] of speech.entries()) {
        for (const morph of targets) morph.influence = talking && i === shape && syllable % 7 !== 6 ? amount : 0
      }
      spoke = talking
    }
  }
}
