import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { loadPerson } from './people.js'
import { rememberMeeting } from './story.js'
import './ira-meet.css'
import { splashReveal } from './splash.js'
import { createDateStage, TABLE } from './date-stage.js'

import captions from './voiced-lines.json' with { type: 'json' }
import { awayFromHome } from './home-actions.js'
import { createRoofFilm, FACE_SUN } from './roof-film.js'
import { LANDING } from './rooftop-landing.js'
import { line, loadVoices, playVoice, stopVoice } from './dialogue.js'
import { mountPhone } from './phone-mount.js'
import { foley } from './foley.js'
import { webDemo } from './city-route.js'
import { mountEndTitle } from './epilogue.js'

const voiced = (id, expression) => {
  const { speaker, text } = line(id)
  return [speaker, text, expression, null, id]
}
// outcome: 'on' moves the date along, 'again' asks the same question, 'shak' also makes her suspicious.
const reply = (outcome, ...cues) => ({
  label: line(cues[0]).text, advances: outcome === 'on', shak: outcome === 'shak', beats: cues.map(id => voiced(id))
})
const choices = (step, replies) => ['Kabir', '', null, replies, undefined, step]
const date = [
  voiced('C010'), voiced('C020'), voiced('C030'), voiced('C040'), voiced('C040a', 'half-smile'), voiced('C040b'), voiced('C050', 'half-smile'),
  choices('round 1', [reply('on', 'C061', 'C061a', 'C061b', 'C062', 'C067', 'C068'), reply('again', 'C063', 'C064'), reply('again', 'C065', 'C066')]),
  choices('round 2', [reply('shak', 'C071', 'C072'), reply('on', 'C073', 'C074', 'C077', 'C078'), reply('shak', 'C075', 'C076')]),
  ['Phone', 'Mummy calling', null, [
    { label: 'Call uthao', advances: true, beats: ['C080', 'C081', 'C082', 'C083'].map(id => voiced(id)) },
    { label: 'Call rehne do', advances: true, beats: [['Mummy · SMS', line('C080').text]] }
  ], undefined, 'call'],
  voiced('C084'), voiced('C085'), voiced('C086', 'half-smile'),
  choices('round 3', [reply('shak', 'C091', 'C092'), reply('on', 'C093', 'C094'), reply('shak', 'C095', 'C096')]),
  ['Margin | All Batches', 'Kal mock discussion apne batch mein hoga. Original paper le aana.'],
  ...['C100', 'C110', 'C120', 'C120a', 'C120b', 'C130', 'C140', 'C150', 'C160'].map(id => voiced(id)),
]
const ROUND_1 = date.findIndex(beat => beat[5] === 'round 1')
const SHAK_LIMIT = 2
const roof = ['RF010', 'RF020', 'RF030', 'RF040', 'RF050', 'RF060', 'RF070', 'RF080', 'RF090', 'RF100', 'RF110', 'RF120']
  .map(id => voiced(id))

export async function prepareMeet(scene, camera, place, name, params, storage) {
  const roofDay = name === 'rooftop'
  if (params.get('meet') !== 'ira' || (!roofDay && name !== 'street')) return null
  const script = roofDay ? roof : date
  let [x,z] = roofDay ? [-6.6,-4.5] : TABLE
  const floor = await place.live()
  let position = new Vector3(x,floor.at(x,z).height,z)
  // Both talks are filmed: a stage owns the actors and the camera, so neither depends on where the player looked.
  const stage = roofDay ? null : await createDateStage(scene, scene.activeCamera, place, floor)
  const actor = stage?.ira ?? await loadPerson(scene,'ira',{
    iraOutfit: 'casual',
    brightness: 1.65, terrain: {}, // she sits over the slab's edge; no terrain means no fall
    position, yaw: FACE_SUN, // she is already watching the sunset when he comes up
    assetRoot: import.meta.env.BASE_URL + 'people/',
    sunDirection: Vector3.FromArray(place.effects.sun.to)
  })
  let film
  if (roofDay) {
    const kabir = await loadPerson(scene,'kabir',{
      portrait: true, terrain: {}, position,
      assetRoot: import.meta.env.BASE_URL + 'people/',
      sunDirection: Vector3.FromArray(place.effects.sun.to)
    })
    await awayFromHome(scene, storage).mount(kabir, import.meta.env.BASE_URL + 'people/')
    kabir.root.setEnabled(false)
    for (const person of [actor,kabir]) floor.follow(person.root,{shadow:false})
    film = createRoofFilm(scene,scene.activeCamera,actor,kabir)
  }
  const body = roofDay ? [x,z,.4,.4] : [x,z,2.5,.8]
  place.obstacles.push(body)
  const dialog = document.createElement('dialog')
  dialog.id = 'ira-meet'
  dialog.setAttribute('aria-label', roofDay ? 'On the coaching rooftop' : 'First date with Ira')
  dialog.innerHTML = `
    <small></small>
    <div class="date-shak" hidden><span aria-hidden="true">Shak</span><div class="shak-bar" role="meter" aria-label="Shak" aria-valuemin="0" aria-valuemax="${SHAK_LIMIT}" aria-valuenow="0">${'<i></i>'.repeat(SHAK_LIMIT)}</div></div>
    <section><div aria-live="polite" aria-atomic="true"><b></b><p></p></div>
      <nav><button type="button">Back</button><button type="button" autofocus>Next</button></nav>
      <div class="date-replies lettered" hidden></div>
    </section>
    <button class="leave-date" type="button">Leave</button>
    <div class="date-fail" role="alert" hidden><strong>KAAND HO GAYA</strong><button type="button">Phir se try karo</button></div>
    <div class="shak-intro" hidden>
      <div role="group" aria-labelledby="shak-title" aria-describedby="shak-rules">
        <h2 id="shak-title">Shak meter</h2>
        <p id="shak-rules">Shak shows how suspicious Ira is. The first question is practice. After that, each wrong answer fills one segment. Two wrong answers end the date.</p>
        <button type="button">Continue</button>
      </div>
    </div>`
  dialog.classList.add('film')
  document.body.append(dialog)
  const [back,next,leave] = dialog.querySelectorAll('button')
  const replies = dialog.querySelector('.date-replies')
  const lines = dialog.querySelector('section'), card = dialog.querySelector('.date-fail')
  const shakMeter = dialog.querySelector('.date-shak'), intro = dialog.querySelector('.shak-intro')
  const begin = intro.querySelector('button'), bar = shakMeter.querySelector('.shak-bar')
  let introduced = false
  let shak = 0
  const phone = stage && mountPhone(dialog, { subtitle: lines, onCall: action => take(script[i][3][action === 'answer' ? 0 : 1]) })
  const take = reply => {
    answer = reply
    beat = 0
    draw()
    if (!next.hidden) next.focus()
  }
  if (stage) loadVoices(Object.keys(captions).filter(id => /^C\d/.test(id)))
  let answer, beat = 0
  const heading = dialog.querySelector('small')
  heading.textContent = roofDay ? 'THE NEXT DAY  /  BETWEEN BATCHES' : '5 PM  /  CHAI POINT'
  // Let an expression settle between lines instead of snapping to the new pose.
  let i = 0, expression, amount = 0
  const motion = scene.onBeforeRenderObservable.add(() => {
    const target = shak === SHAK_LIMIT || answer && !answer.advances ? 'suspicious' : script[i][2]
    const dt = Math.min(.05, scene.getEngine().getDeltaTime()/1000)
    if (amount < .015) expression = target
    const goal = !target || expression !== target ? 0 : target === 'half-smile' ? .52 : .32
    if (amount === goal) return
    amount += (goal - amount) * (1 - Math.exp(-dt * 12))
    if (Math.abs(goal - amount) < .005) amount = goal
    actor.express(expression, amount)
  })
  // A line lasts as long as its voice. Without one it lasts as long as it takes to read.
  let timer, skip, closing = false, lost = false, over = false
  const autoplay = (clip, words) => {
    clearTimeout(timer)
    const after = ms => { clearTimeout(timer); timer = setTimeout(() => dialog.open && !next.hidden && next.click(), ms) }
    const reading = 1500 + words.length * 62
    after(clip ? 6000 + reading : reading) // a voice still on its way gets time to arrive
    clip?.addEventListener('error', () => after(reading), { once: true })
    clip?.addEventListener('playing', () => after((Number.isFinite(clip.duration) ? clip.duration : 6) * 1000 + 1500), { once: true })
    clip?.addEventListener('ended', () => after(420), { once: true })
  }
  const hold = seconds => new Promise(done => {
    const end = () => { clearTimeout(timer); skip = undefined; done() }
    clearTimeout(timer)
    timer = setTimeout(end, seconds * 1000)
    skip = end
  })
  const roll = async fresh => {
    lines.hidden = true
    card.hidden = true
    await stage.open(fresh)
    if (fresh) {
      if (dialog.open) await hold(3.4)
      if (dialog.open) { stage.enter(); await hold(2.1) }
      if (dialog.open) { stage.sitDown(); await hold(.9) }
    }
    if (!dialog.open) return
    lines.hidden = false
    draw()
    if (!next.hidden) next.focus()
  }
  const url = new URL(location.href)
  url.searchParams.delete('meet')
  url.searchParams.delete('via')
  const draw = () => {
    const choices = script[i][3]
    const failed = over
    const choosing = Boolean(choices && !answer)
    const [who, words, , , cue] = failed ? voiced('C097') : answer?.beats[beat] ?? script[i]
    dialog.querySelector('b').textContent = who
    dialog.querySelector('p').textContent = words
    const clip = playVoice(choosing ? undefined : cue)
    const calling = choosing && script[i][5] === 'call', message = Boolean(stage) && who === 'Mummy · SMS'
    if (stage) {
      // Her father's office changes what Kabir is here for.
      const started = i > ROUND_1 || i === ROUND_1 && Boolean(answer?.advances) && beat >= answer.beats.findIndex(([, , , , id]) => id === 'C067')
      heading.textContent = started ? 'Baatein nikalwao' : 'Date enjoy karo'
      stage.show({ cue, who, words, choosing, step: script[i][5] }, clip)
      if (calling) {
        phone.open('call', { caller: 'Mummy', time: '5:26', date: 'Friday', navigation: false })
        phone.element.querySelector('[data-pf-action="answer"]').focus()
      } else if (message) {
        phone.open('home', { time: '5:26', date: 'Friday', navigation: false })
        phone.notification({ sender: 'Mummy', text: words })
      } else phone.close()
    } else film.show({ who, step: i, last: i === script.length - 1 }, clip)
    if (message) clearTimeout(timer) // her text stays up until the player has read it
    else if (!choosing) autoplay(clip, words)
    back.hidden = !roofDay
    back.disabled = i === 0
    next.hidden = choosing
    replies.hidden = !choosing || calling
    dialog.classList.toggle('reading', message)
    // The meter stays visible from the practice question through the end of the date.
    shakMeter.hidden = roofDay || i < ROUND_1
    bar.setAttribute('aria-valuenow', shak)
    bar.dataset.level = shak
    replies.replaceChildren()
    if (choosing && !calling) {
      for (const reply of choices) {
        const button = document.createElement('button')
        button.type = 'button'
        button.dataset.letter = ''
        button.textContent = reply.label
        button.onclick = () => {
          foley('click')
          take(reply)
        }
        replies.append(button)
      }
      replies.firstElementChild.focus()
    }
    next.textContent = stage || failed ? 'Next' : i < script.length-1 ? 'Next' :
      'Sunday · Visit Ira'
  }
  let completed = false, rooftopFloor = 0, crossing = false, helped = false
  // Across the open roof to the foot of the slab, where she waits for his hand.
  const WAIT = [-2.75, 4.15]
  const cross = () => {
    crossing = false
    const path = [[-5.4, .6], WAIT].map(([a, b]) => new Vector3(a, 0, b))
    actor.lookAt(null)
    actor.moveTo(path[0])
    const walk = scene.onBeforeRenderObservable.add(() => {
      const { x: a, z: b } = actor.root.position
      x = body[0] = a; z = body[1] = b
      if (dialog.open) return scene.onBeforeRenderObservable.remove(walk)
      if (Math.hypot(a - path[0].x, b - path[0].z) > .05) return
      position = path.shift()
      if (path.length) return actor.moveTo(path[0])
      scene.onBeforeRenderObservable.remove(walk)
      actor.root.rotation.y = Math.PI
    })
  }
  const finish = async () => {
    if (stage) {
      lines.hidden = true
      stopVoice()
      stage.leave()
      await hold(3.8)
      if (!dialog.open) return
    }
    try { rememberMeeting(storage ?? window.localStorage, name) } catch { /* Storage itself may be blocked. */ }
    if (params.get('world') !== '0') {
      completed = true
      return dialog.close()
    }
    url.searchParams.set('scene',roofDay ? 'house' : 'rooftop')
    if (!roofDay) url.searchParams.set('meet','ira')
    location.replace(url.href)
  }
  next.onclick = () => {
    if (next.hidden) return
    if (over) {
      if (!stage) return dialog.close()
      clearTimeout(timer)
      lost = lines.hidden = true
      card.hidden = false
      stage.fail()
      return card.querySelector('button').focus()
    }
    if (answer && beat < answer.beats.length - 1) {
      beat++
      // The first question is practice. Suspicion starts with the second.
      if (answer.shak && beat === answer.beats.length - 1) shak++
      return draw()
    }
    if (shak === SHAK_LIMIT) {
      over = true // her answer has been heard; now the line she leaves on
      return draw()
    }
    if (i === script.length - 1) return finish()
    if (roofDay && params.get('world') !== '0' && i === 2) {
      i++
      rooftopFloor = 1
      crossing = true
      return dialog.close()
    }
    if (!answer || answer.advances) i++
    answer = undefined
    draw()
  }
  back.onclick = () => { if (i) { i--; draw(); if (!i) next.focus() } }
  leave.onclick = () => dialog.close()
  begin.onclick = () => {
    introduced = true
    intro.hidden = true
    heading.hidden = leave.hidden = false
    roll(true)
  }
  card.querySelector('button').onclick = () => {
    i = shak = 0
    answer = undefined
    lost = over = false
    roll(false)
  }
  let saved
  dialog.onclose = async () => {
    stopVoice()
    phone?.close()
    clearTimeout(timer)
    skip?.()
    if (stage) {
      if (introduced) {
        closing = true
        await stage.close()
        closing = false
      }
      intro.hidden = true
    } else {
      closing = true
      await film.close()
      closing = false
      if (completed) actor.root.setEnabled(false)
      else {
        actor.root.position.copyFrom(position)
        actor.play('idle')
        if (crossing) cross()
      }
    }
    if (stage && completed && webDemo) mountEndTitle('CHAPTER 2 IS COMING SOON')
    if (shak === SHAK_LIMIT) {
      i = shak = 0
      answer = undefined
      lost = over = false
    }
    camera.position.copyFrom(saved[0])
    camera.rotation.copyFrom(saved[1])
    camera.fov = saved[2]
    camera.attachControl(document.querySelector('canvas'),true)
    document.body.classList.remove('on-date')
    if (roofDay && completed) meeting.after?.()
  }
  dialog.onkeydown = e => {
    if (e.code === 'Escape' || e.code === 'Tab') return
    e.stopPropagation()
    if (['KeyE','ArrowRight','ArrowLeft'].includes(e.code)) {
      e.preventDefault()
      if (e.repeat) return
      if (!intro.hidden && e.code !== 'ArrowLeft') return begin.click()
      if (skip) return skip()
      if (!lines.hidden && !lost) (e.code === 'ArrowLeft' ? back : next).click()
    }
  }
  const meeting = {
    /** Her father's job lands: the stall goes quiet around it. */
    get hush() { return dialog.open && answer?.beats[beat]?.[4] === 'C062' },
    get at() { return [x,z] },
    get floor() { return rooftopFloor },
    get task() { return rooftopFloor && !completed ? 'Ira ke saath tanki wali chhat par chadho, phir usse haath do.' : undefined },
    get label() { return stage ? 'Table par baitho' : rooftopFloor ? 'Haath do' : undefined },
    open: () => dialog.open || closing,
    get available() { return !completed },
    start() {
      if (dialog.open || closing || completed) return
      saved = [camera.position.clone(),camera.rotation.clone(),camera.fov]
      camera.detachControl()
      if (stage) {
        document.body.classList.add('on-date')
        if (!introduced) {
          heading.hidden = leave.hidden = lines.hidden = true
          dialog.showModal()
          // The street goes dark and the meter's card splashes in over it.
          splashReveal({ parent: dialog, seconds: 1.3, enter: 260, seed: 21, covered: () => { if (dialog.open) { intro.hidden = false; begin.focus() } } })
          return
        }
        dialog.showModal()
        return roll(!i)
      }
      document.body.classList.add('on-date')
      lines.hidden = true
      dialog.showModal()
      const hand = rooftopFloor && !helped ? film.help() : Promise.resolve()
      helped ||= Boolean(rooftopFloor)
      hand.then(() => film.open(rooftopFloor ? 'slab' : 'floor')).then(() => {
        if (!dialog.open) return
        lines.hidden = false
        draw()
        next.focus()
      })
    }
  }
  return meeting
}
