// The rooftop talks are filmed. The low sun is always in the picture, wherever the player stood or looked.
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { createCinema } from './cinema.js'
import { LANDING, ROOF } from './rooftop-landing.js'

const SUN = [Math.sin(LANDING.facing), Math.cos(LANDING.facing)]
const FACE_SUN = Math.atan2(-SUN[0], -SUN[1]) // people face -z at yaw 0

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
