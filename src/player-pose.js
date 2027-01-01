import { Matrix, Quaternion, Vector3 } from '@babylonjs/core/Maths/math.vector.js'

const clamp = (value, min, max) => Math.max(min, Math.min(max, value))
const unit = value => clamp(value, 0, 1)
const smooth = value => {
  const t = unit(value)
  return t * t * (3 - 2 * t)
}
const pulse = (phase, start, peak, end) =>
  smooth((phase - start) / (peak - start)) * smooth((end - phase) / (end - peak))

const traversal = {
  hop: { lift: .24, advance: .26, trailing: .12, lean: .18, arms: .44, peak: .42 },
  climb: { lift: .43, advance: .30, trailing: .27, lean: .32, arms: 1.05, peak: .51 },
  jump: { lift: .30, advance: .34, trailing: .23, lean: .15, arms: .70, peak: .46 },
}

export function installPlayerPose(scene, { skeleton, root }) {
  const bones = Object.fromEntries(skeleton.bones.map(bone => [bone.name, bone]))
  const { pelvis, spine_01: waist, spine_03: chest, neck_01: neck } = bones
  const limbs = ['l', 'r'].map(name => ({
    thigh: bones['thigh_' + name], knee: bones['calf_' + name], foot: bones['foot_' + name],
    shoulder: bones['upperarm_' + name], elbow: bones['lowerarm_' + name], hand: bones['hand_' + name],
    toe: bones['ball_' + name], finger: bones['middle_03_' + name],
  }))
  const absolute = new Map(skeleton.bones.map(bone => [bone, Matrix.Identity()]))
  const base = new Map()
  const parentRotation = new Quaternion()
  const localRotation = new Quaternion()
  const delta = new Quaternion()
  const turn = new Quaternion()
  const parentInverse = Matrix.Identity()
  let disposed = false
  let previousAction = null
  let previousPhase = 0
  let actionLead = 0

  // Babylon's shipped bone animations target _matrix. Save and restore that same
  // property so paused clips and blend-in both see the exact unposed transform.
  function save(bone) {
    if (!base.has(bone)) base.set(bone, bone.getLocalMatrix().clone())
  }

  function restore() {
    for (const [bone, matrix] of base) bone._matrix = matrix
    base.clear()
  }

  const beforeAnimations = scene.onBeforeAnimationsObservable.add(restore)
  root.onDisposeObservable.addOnce(() => {
    disposed = true
    restore()
    scene.onBeforeAnimationsObservable.remove(beforeAnimations)
  })

  // Character space has +Y up, -Z forward and +X to the character's left.
  // Evaluate only the ancestor chain so downstream joints see earlier edits.
  function characterMatrix(bone) {
    const matrix = absolute.get(bone)
    const parent = bone.getParent()
    const local = bone.getLocalMatrix()
    return parent ? local.multiplyToRef(characterMatrix(parent), matrix) : matrix.copyFrom(local)
  }

  const position = bone => characterMatrix(bone).getTranslation()

  function rotate(bone, rotation) {
    save(bone)
    characterMatrix(bone.getParent()).decompose(undefined, parentRotation)
    parentRotation.conjugateToRef(localRotation)
    localRotation.multiplyToRef(rotation, localRotation)
    localRotation.multiplyToRef(parentRotation, localRotation)
    localRotation.multiplyToRef(bone.getRotationQuaternion(), localRotation)
    bone.setRotationQuaternion(localRotation.normalize())
  }

  function angles(bone, pitch, yaw, roll) {
    if (pitch || yaw || roll) {
      Quaternion.RotationYawPitchRollToRef(yaw, pitch, roll, delta)
      rotate(bone, delta)
    }
  }

  function aim(bone, from, to) {
    Quaternion.FromUnitVectorsToRef(from.normalize(), to.normalize(), turn)
    rotate(bone, turn)
  }

  // Solve the ankle target with the animated segment lengths and knee plane.
  function placeFoot({ thigh, knee, foot }, target, flex, toeLift) {
    const hip = position(thigh)
    const joint = position(knee)
    const ankle = position(foot)
    const footRotation = new Quaternion()
    characterMatrix(foot).decompose(undefined, footRotation)
    const upper = joint.subtract(hip)
    const lower = ankle.subtract(joint)
    const a = upper.length()
    const b = lower.length()
    const line = target.subtract(hip)
    const distance = clamp(line.length(), Math.abs(a - b) + .0001, a + b - .0001)
    line.normalize()
    const pole = upper.subtract(line.scale(Vector3.Dot(upper, line)))
    // A forward bias keeps the knee bending forward on deep traversal poses.
    pole.z -= .12 * flex
    pole.subtractInPlace(line.scale(Vector3.Dot(pole, line)))
    if (pole.lengthSquared() < 1e-8) pole.copyFromFloats(0, 0, -1)
    const along = (a * a - b * b + distance * distance) / (2 * distance)
    const bend = Math.sqrt(Math.max(0, a * a - along * along))
    const nextUpper = line.scale(along).addInPlace(pole.normalize().scaleInPlace(bend))
    aim(thigh, upper, nextUpper)
    const nextJoint = position(knee)
    aim(knee, position(foot).subtract(nextJoint), hip.add(line.scale(distance)).subtract(nextJoint))

    save(foot)
    characterMatrix(knee).decompose(undefined, parentRotation)
    parentRotation.conjugateToRef(localRotation)
    Quaternion.RotationYawPitchRollToRef(0, toeLift, 0, delta)
    delta.multiplyToRef(footRotation, delta)
    localRotation.multiplyToRef(delta, localRotation)
    foot.setRotationQuaternion(localRotation.normalize())
  }

  // Hold the shoe outside the wall until it can land on top of the ledge.
  function clearShoe(limb, y, z, depth = Infinity) {
    if (!limb.toe) return
    const ankle = position(limb.foot), toe = position(limb.toe)
    const tip = Math.min(ankle.z,toe.z) - .055
    const sole = Math.min(ankle.y,toe.y) - .018
    const heel = Math.max(ankle.z, toe.z) + .07
    if (tip >= z || heel <= z - depth || sole >= y) return
    const step = y - sole
    if (step <= .18) ankle.y += step
    else if (ankle.z < z - depth / 2) ankle.z -= heel - (z - depth)
    else ankle.z += z - tip
    placeFoot(limb,ankle,0,0)
  }

  function plantHand({ shoulder, elbow, hand, finger }, target, grip) {
    const origin = position(shoulder)
    const joint = position(elbow)
    const upper = joint.subtract(origin)
    const lower = position(hand).subtract(joint)
    const a = upper.length(), b = lower.length()
    const line = target.subtract(origin)
    const distance = clamp(line.length(), Math.abs(a - b) + .0001, a + b - .001)
    line.normalize()
    const bend = new Vector3(0, -1, .28)
    bend.subtractInPlace(line.scale(Vector3.Dot(bend, line))).normalize()
    const along = (a * a - b * b + distance * distance) / (2 * distance)
    aim(shoulder, upper, line.scale(along).addInPlace(bend.scale(Math.sqrt(Math.max(0, a * a - along * along)))))
    const nextJoint = position(elbow)
    aim(elbow, position(hand).subtract(nextJoint), origin.add(line.scale(distance)).subtract(nextJoint))
    if (finger) {
      const open = position(finger).subtract(position(hand))
      const flat = new Vector3(0, -.017, -open.length())
      aim(hand, open, Vector3.Lerp(open, flat, grip))
    }
  }

  // The roof actors share one world-space grip. Apply the torso first so
  // both shoulder positions include this frame's pull.
  update.offerHand = (pitch = 0) => {
    const limb = limbs[0]
    angles(waist, pitch, 0, 0)
    const world = root.computeWorldMatrix(true)
    const shoulder = Vector3.TransformCoordinates(position(limb.shoulder), world)
    return { shoulder, reach(target, weight) {
      const local = Vector3.TransformCoordinates(target, Matrix.Invert(world))
      const direction = local.subtract(position(limb.shoulder)).normalize()
      const wrist = local.subtract(direction.scale(.06))
      plantHand(limb, Vector3.Lerp(position(limb.hand), wrist, weight), 0)
      const fingers = position(limb.finger).subtract(position(limb.hand))
      aim(limb.hand, fingers, Vector3.Lerp(fingers, direction.scale(fingers.length()), weight))
    } }
  }
  update.brace = (target, weight) => {
    const limb = limbs[1]
    const local = Vector3.TransformCoordinates(target, Matrix.Invert(root.computeWorldMatrix(true)))
    plantHand(limb, Vector3.Lerp(position(limb.hand), local, weight), weight)
  }
  return update
  function update({
    speed = 0, stride = 0, crouch = 0, kind = null, phase = 0,
    reach = 0, side = 1, landing = 0, rise = 0, step = 0, lookYaw = 0, lookPitch = 0, authored = false, lip = null,
  } = {}) {
    if (disposed) return
    restore()
    if (authored) {
      if (lip) {
        const y = lip.y - root.position.y, z = lip.z
        for (const limb of limbs) clearShoe(limb, y, z, lip.depth)
      }
      return
    }
    const gait = unit(speed / 1.25)
    const swing = Math.cos(stride * Math.PI * 2)
    const gaitLead = swing < 0 ? 1 : 0
    const stance = unit(crouch)
    const impact = unit(landing)
    const cloth = unit(reach)
    const hand = side < 0 ? 0 : 1
    const action = Object.hasOwn(traversal, kind) ? traversal[kind] : null
    if (action !== previousAction || phase < previousPhase) actionLead = gaitLead
    previousAction = action
    previousPhase = phase
    const air = action ? pulse(phase, .10, action.peak, .96) : 0
    const trailing = action ? pulse(phase, .20, action.peak + .12, .99) : 0
    const load = Math.max(impact, air * .65, stance)
    const grip = lip ? smooth((phase-.03)/.12) * (1-smooth((phase-.30)/.16)) : 0
    const dip = Math.min(.28, .18 * stance + .13 * impact + .26 * grip)
    const brace = lip?.depth ? rise * (1 - smooth((phase - .30) / .10)) : 0
    const terrain = clamp(step, -.22, .22) * smooth(Math.abs(swing))
    const feet = dip || air || trailing || terrain ? limbs.map(limb => position(limb.foot)) : null

    if (dip) {
      save(pelvis)
      characterMatrix(pelvis.getParent()).invertToRef(parentInverse)
      const offset = Vector3.TransformNormal(new Vector3(0, -dip, .45 * dip), parentInverse)
      pelvis.setPosition(pelvis.getPosition().addInPlace(offset))
    }

    const sweep = (hand === 0 ? 1 : -1) * cloth
    const lean = .25 * stance + .19 * impact + (action?.lean ?? 0) * air + .48 * grip + .07 * cloth
    angles(waist, -.70 * lean, -.04 * sweep, -.027 * gait * swing * stance)
    angles(chest, -.30 * lean, -.20 * sweep + .06 * gait * swing * stance + .28 * lookYaw, .11 * sweep)
    angles(neck, .65 * lean + .38 * clamp(lookPitch, -.75, .75), .12 * sweep + .72 * lookYaw, -.08 * sweep)

    for (const [index, limb] of limbs.entries()) {
      const outward = index === 0 ? 1 : -1
      const leading = index === actionLead
      const lift = (leading ? air : trailing) * (lip ? smooth((phase-.21)/.30) : 1)
      const ground = (index === gaitLead ? terrain : 0) * (1 - air)
      if (dip || lift || ground) {
        const ankle = feet[index]
        ankle.y += ground - brace + lift * (action ? leading ? action.lift : action.trailing : 0)
        ankle.z -= lift * (action ? (leading ? action.advance : -.11) : 0)
        placeFoot(limb, ankle, load, -.25 * air * Number(leading))
      }
      if (lip && (lip.depth || phase < .62)) clearShoe(limb, lip.y - root.position.y, lip.z, lip.depth)

      const reaching = index === hand ? cloth : 0
      const balancing = index === hand ? 0 : cloth
      const armDrive = air * (action?.arms ?? 0) * (leading && kind !== 'climb' ? .64 : 1)
      angles(limb.shoulder,
        armDrive + .93 * reaching - .18 * balancing + .17 * impact - .07 * swing * gait * stance * outward,
        outward * .16 * reaching,
        outward * (.55 * reaching * smooth((cloth - .20) / .80) + .25 * balancing + .27 * air + .13 * impact))
      angles(limb.elbow, .36 * air + .30 * impact + .23 * stance + .47 * reaching,
        -outward * .10 * reaching, 0)
      if (grip && limb.hand) {
        const target = new Vector3(outward * .23, lip.y - root.position.y - .005, lip.z - .04)
        plantHand(limb, Vector3.Lerp(position(limb.hand), target, grip), grip)
      }
    }
  }
}
