import assert from 'node:assert/strict'
import { createMotor } from '../src/locomotion.js'
import { movePlayer, walkSpeed } from '../src/mission.js'

// Replay the same timing-sensitive route with the player motor. The final
// fraction of a step stops at the waypoint instead of overshooting a corner.
export function missionWalk(name, level, start) {
  const motor = createMotor(name, level)
  const pos = {x:start[0], z:start[1]}
  motor.reset(pos)
  return (at, x, z, dt, slow) => {
    const dx=x-at[0], dz=z-at[1], speed=walkSpeed(slow)
    const seconds=Math.min(dt,Math.hypot(dx,dz)/speed)
    const fraction=seconds*speed/Math.hypot(dx,dz)
    const expected = movePlayer(level, ...at, dx*fraction, dz*fraction)
    motor.update(pos,seconds,{forward:1, yaw:Math.atan2(dx,dz), slow, mission:true})
    assert.ok(Math.hypot(pos.x-expected[0],pos.z-expected[1])<1e-6,
      name+' movement diverged at '+at+' toward '+[x,z])
    assert.equal(motor.busy,false)
    return [pos.x,pos.z]
  }
}
