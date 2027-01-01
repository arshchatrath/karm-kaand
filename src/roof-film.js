// The rooftop talks are filmed. The low sun is always in the picture, wherever the player stood or looked.
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { createCinema } from './cinema.js'
import { foley } from './foley.js'
import { LANDING, ROOF } from './rooftop-landing.js'
import { installPlayerPose } from './player-pose.js'

const SUN = [Math.sin(LANDING.facing), Math.cos(LANDING.facing)]
/** The yaw that turns someone on the roof towards the low sun. */
export const FACE_SUN = Math.atan2(-SUN[0], -SUN[1]) // people face -z at yaw 0
const ease = value => {
  const t = Math.max(0, Math.min(1, value))
  return t * t * (3 - 2 * t)
}

export function createRoofFilm(scene, view, ira, kabir) {
  let film, spot, running, voice, speaker
  const eyes = (person) => person.root.position.add(new Vector3(0, spot.eyes, 0))
  const sunset = person => eyes(person).add(new Vector3(SUN[0] * 30, 6, SUN[1] * 30))
  const cut = name => {
    if (running === name) return
    running = name
    film.shot(spot[name])
  }
  scene.onBeforeRenderObservable.add(() => {
    if (!spot) return
    const heard = Boolean(voice && !voice.paused && !voice.ended)
    ira.speak(heard && speaker === 'Ira')
    kabir.speak(heard && speaker === 'Kabir')
  })
  return {
    /** He is up on the slab. He reaches down, she takes his hand and steps up beside him. */
    async help() {
      film ??= createCinema(scene, view)
      await film.toBlack(300)
      film.bars(true)
      const [x] = LANDING.foot, up = LANDING.y
      const helper = installPlayerPose(scene, kabir), climber = installPlayerPose(scene, ira)
      kabir.root.position.set(x - .42, up, 5.24)
      kabir.root.rotation.y = -.36
      ira.root.position.set(x + .14, 0, 4.56)
      ira.root.rotation.y = Math.PI
      for (const person of [kabir, ira]) { person.root.setEnabled(true); person.play('idle') }
      kabir.play('crouch')
      spot = { eyes: 1.4 }
      kabir.lookAt(eyes(ira)); ira.lookAt(eyes(kabir))
      film.shot({ at: [-2.55, 2.05, 1.48], to: [-2.05, 2.42, 1.65], look: [-2, 1.48, 4.85], lookTo: [-2, 2.18, 5.28], fov: .66, seconds: 4.6 })
      await new Promise(done => setTimeout(done, 550))
      await film.fromBlack(450)
      let t = 0
      // Mixamo's "Climbing To Top" carries her root up and over; its ledge is higher than this slab, so the rise is scaled down.
      const track = ira.skeleton?.metadata?.traversal?.climbtop
      await new Promise(done => {
        let standing = false, contact = false
        const climb = scene.onBeforeRenderObservable.add(() => {
          if (track) {
            t = Math.min(1, t + scene.getEngine().getDeltaTime() / (track.seconds * 1000))
            const at = t * (track.path.length - 1), i = Math.min(track.path.length - 2, Math.floor(at)), f = at - i
            const [px, py, pz] = [0, 1, 2].map(k => track.path[i][k] + (track.path[i + 1][k] - track.path[i][k]) * f)
            ira.root.position.set(x + .14 - px, py * up / track.path.at(-1)[1], 4.56 - pz)
          } else {
            t = Math.min(1, t + scene.getEngine().getDeltaTime() / 1500)
            ira.root.position.set(x + .14, up * ease(t * 1.5), 4.56 + .94 * ease((t - .35) / .65))
          }
          const grip = ease(t / .13) * ease((.94 - t) / .15)
          const pull = ease((t - .22) / .4)
          if (!contact && t >= .13) { contact = true; foley('knock') }
          if (!standing && t >= .62) { standing = true; kabir.play('idle') }
          kabir.root.rotation.y = -.36 - 1.38 * ease((t - .44) / .38)
          if (grip) {
            const a = helper.offerHand((.1 + .3 * pull - .4 * ease((t - .6) / .15)) * grip)
            const b = climber.offerHand()
            const clasp = Vector3.Lerp(a.shoulder, b.shoulder, .5)
            clasp.y -= .11
            clasp.z -= .16
            a.reach(clasp, grip)
            b.reach(clasp, grip)
            // Her free palm pushes on the slab until her knee clears it.
            const brace = ease(t / .18) * ease((.56 - t) / .2)
            if (brace) climber.brace(new Vector3(x + .44, up + .04, LANDING.walk[2]), brace)
          }
          if (t < 1) return
          scene.onBeforeRenderObservable.remove(climb)
          done()
        })
        ira.play(track ? 'climbtop' : 'walk')
      })
      ira.play('idle')
      kabir.play('idle')
      await new Promise(done => setTimeout(done, 500))
    },
    async open(where) {
      film ??= createCinema(scene, view)
      await film.toBlack(300)
      spot = ROOF[where]
      running = undefined
      film.bars(true)
      const north = Math.sign(spot.ira[1] - spot.kabir[1]) // which side of him she is on
      for (const [person, [x, z], side] of [[ira, spot.ira, north], [kabir, spot.kabir, -north]]) {
        person.root.position.set(x, spot.y, z)
        person.root.rotation.y = FACE_SUN - side * spot.turn // a little towards each other
        person.root.setEnabled(true)
        person.play(spot.clip)
        person.lookAt(sunset(person))
      }
      cut('two')
      await new Promise(done => setTimeout(done, 550)) // clips ease in; let them settle in the dark
      await film.fromBlack(900)
    },
    show({ who, step, last }, clip) {
      voice = clip
      speaker = who
      // They talk to each other; the first and last words belong to the view.
      ira.lookAt(last || step === 3 ? sunset(ira) : eyes(kabir))
      kabir.lookAt(last ? sunset(kabir) : eyes(ira))
      cut(who === 'Ira' && !last && step % 3 === 0 && step !== 3 ? 'near' : 'two')
    },
    async close() {
      voice = null
      await film.toBlack(350)
      film.release()
      film.bars(false)
      spot = undefined
      kabir.root.setEnabled(false)
      film.fromBlack(600)
    }
  }
}
