// The rooftop talks are filmed. The low sun is always in the picture, wherever the player stood or looked.
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { createCinema } from './cinema.js'
import { foley } from './foley.js'
import { LANDING, ROOF } from './rooftop-landing.js'

const SUN = [Math.sin(LANDING.facing), Math.cos(LANDING.facing)]
/** The yaw that turns someone on the roof towards the low sun. */
export const FACE_SUN = Math.atan2(-SUN[0], -SUN[1]) // people face -z at yaw 0
const CLIMB_RISE = .8 // the clip climbs about 1.3 m, the slab is 1.06 m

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
      const [x, z] = LANDING.foot, up = LANDING.y
      kabir.root.position.set(x - .5, up, 6.05) // back from the edge, out of her way and out of the camera's line to her
      kabir.root.rotation.y = 0
      ira.root.position.set(x, 0, 4.25)
      ira.root.rotation.y = Math.PI
      for (const person of [kabir, ira]) { person.root.setEnabled(true); person.play('idle') }
      kabir.play('crouch')
      spot = { eyes: 1.4 }
      kabir.lookAt(eyes(ira)); ira.lookAt(eyes(kabir))
      film.shot({ at: [-5.9, 2.1, 2], to: [-5.6, 2.2, 2.3], look: [-2, 1.6, 4.75], lookTo: [-2, 1.85, 4.95], fov: .66, seconds: 3.4 })
      await new Promise(done => setTimeout(done, 550))
      await film.fromBlack(450)
      kabir.play('interact')
      foley('knock')
      let t = 0
      // Mixamo's "Climbing To Top" carries her root up and over; its ledge is higher than this slab, so the rise is scaled down.
      const track = ira.skeleton?.metadata?.traversal?.climbtop
      await new Promise(done => {
        const climb = scene.onBeforeRenderObservable.add(() => {
          if (track) {
            t = Math.min(1, t + scene.getEngine().getDeltaTime() / (track.seconds * 1000))
            const at = t * (track.path.length - 1), i = Math.min(track.path.length - 2, Math.floor(at)), f = at - i
            const [px, py, pz] = [0, 1, 2].map(k => track.path[i][k] + (track.path[i + 1][k] - track.path[i][k]) * f)
            ira.root.position.set(x + .2 - px, py * CLIMB_RISE, 4.6 - pz) // she faces +z, the clip's forward is -z
          } else {
            t = Math.min(1, t + scene.getEngine().getDeltaTime() / 1500)
            const rise = Math.min(1, t * 1.5), on = Math.max(0, (t - .35) / .65), ease = n => n * n * (3 - 2 * n)
            ira.root.position.set(x - .25 * ease(on), up * ease(rise), 4.25 + .6 * ease(on))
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
