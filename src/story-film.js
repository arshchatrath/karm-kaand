// Plays the filmed story scenes of chapters 2 to 5. src/story-sets.js says who stands where, what is said and from which camera.
import { offerChoices } from './choices.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import style from './ira-meet.css?inline'
import './story-film.css'
import { createCinema } from './cinema.js'
import { lightPerson } from './cast.js'
import { cueForCaption, line, loadVoices, playVoice, stopVoice } from './dialogue.js'
import { sounds } from './film-sound.js'
import { filmAir, filmGrade, filmLamps } from './film-look.js'
import { foley } from './foley.js'
import { awayFromHome } from './home-actions.js'
import { joins, mover } from './joins.js'
import { loadPerson } from './people.js'
import { mountPhone } from './phone-mount.js'
import { sections } from './world-layout.js'

const sleep = ms => new Promise(done => setTimeout(done, ms))

/** A place's own metres, in the joined city. */
export function placeFrame(place) {
  const layout = place === 'basti' ? joins.street : sections[place]
  const move = mover(layout), base = layout.at[1]
  return { to: ([x, y, z]) => { const [a, b] = move.flat(x, z); return [a, base + y, b] }, yaw: move.yaw, move }
}

export function createFilms(scene, view, { world, camera, floor, storage, sunDirection }) {
  const assetRoot = import.meta.env.BASE_URL + 'people/'
  const people = new Map(), sound = sounds()
  let film
  const person = (who, { person: name, outfit, light, bag }) => {
    const key = [who, name, outfit, light, bag].join()
    if (!people.has(key)) people.set(key, loadPerson(scene, name, {
      portrait: name === 'kabir' || name === 'corrupt-guard', police: name === 'constable', terrain: {}, assetRoot, sunDirection,
      position: new Vector3(0, -50, 0), ...(outfit && { iraOutfit: outfit })
    }).then(async actor => {
      if (bag) await awayFromHome(scene, storage).mount(actor, assetRoot)
      if (light) lightPerson(actor.root, light)
      floor.follow(actor.root, { shadow: false })
      actor.root.setEnabled(false)
      actor.root.metadata = { ...actor.root.metadata, film: true }
      return actor
    }))
    return people.get(key)
  }
  const places = set => [...new Set([set.place, ...(set.also ?? [])])].map(id => id === 'basti' ? 'street' : id)
  const load = async set => {
    loadVoices(set.beats.flatMap(beat => beat.cue ?? []))
    const [cast] = await Promise.all([
      Promise.all(Object.entries(set.cast).map(async ([who, part]) => [who, await person(who, part)])),
      ...places(set).map(id => world.loaded.load(id))
    ])
    return Object.fromEntries(cast)
  }

  /** Resolves with the choice (or true), or null when the player leaves the scene early. */
  async function play(set, { photo } = {}) {
    if (scene.filming || document.querySelector('dialog[open]')) return null
    scene.filming = true
    const dialog = document.createElement('dialog')
    dialog.id = 'story-film'
    dialog.className = 'film'
    dialog.setAttribute('aria-label', set.title)
    dialog.innerHTML = '<small></small><section hidden><div aria-live="polite" aria-atomic="true"><b></b><p></p></div><nav><button type="button" autofocus>Next</button></nav><div class="date-replies lettered" hidden></div></section><button class="leave-date" type="button">Leave</button><div class="film-flash"></div><div class="film-card" hidden></div>'
    const sheet = document.createElement('style')
    sheet.textContent = style.replaceAll('#ira-meet', '#story-film')
    dialog.prepend(sheet)
    const lines = dialog.querySelector('section'), next = dialog.querySelector('nav button'), replies = dialog.querySelector('.date-replies')
    const leave = dialog.querySelector('.leave-date'), card = dialog.querySelector('.film-card'), flash = dialog.querySelector('.film-flash')
    dialog.querySelector('small').textContent = set.when ?? ''
    leave.hidden = Boolean(set.locked)
    const saved = [camera.position.clone(), camera.rotation.clone(), camera.fov]
    let left = false, alone = false, skip, voice, speaker, place = set.place, frame = placeFrame(place), tickers = new Set(), hidden = new Set(), phone, lamps, undress = []
    const made = [], actors = {}
    const wait = seconds => new Promise(done => {
      if (left) return done()
      const end = () => { clearTimeout(timer); skip = undefined; done() }
      const timer = setTimeout(end, seconds * 1000)
      skip = end
    })
    const press = () => { if (skip && !dialog.querySelector('.date-replies:not([hidden])')) skip() }
    next.onclick = press
    dialog.onclick = event => { if (event.target === dialog || event.target === card) press() }
    const quit = () => { if (!set.locked) { left = true; skip?.() } }
    leave.onclick = quit
    dialog.oncancel = event => { event.preventDefault(); quit() }
    dialog.onkeydown = event => {
      if (event.code === 'Tab' || event.code === 'Escape') return
      event.stopPropagation()
      if (['KeyE', 'ArrowRight'].includes(event.code) && replies.hidden) {
        event.preventDefault()
        if (!event.repeat) press()
      }
    }

    const has = (actor, clip) => Boolean(actor.skeleton.getAnimationRange(clip))
    const move = () => placeFrame(place).move
    const stage = {
      actors, sound, foley, card, dialog, photo, get left() { return left },
      get place() { return place },
      set place(id) { place = id; frame = placeFrame(id) },
      to: at => frame.to(at),
      wait,
      /** Keeps something a scene made, standing in the place's own metres, until the scene is over. */
      set(node, at, yaw = 0) {
        if (!made.includes(node)) made.push(node)
        node.position.fromArray(frame.to(at))
        node.rotation.y = frame.yaw(yaw)
        node.setEnabled(true)
        if (!node.metadata?.castShadow) {
          node.metadata = { ...node.metadata, film: true, castShadow: true }
          lamps?.add(node)
        }
        return node
      },
      each(step) { tickers.add(step); return () => tickers.delete(step) },
      /** Stands an actor at [x, z] or [x, z, y], turned towards a point. */
      put(who, at, face, clip = 'idle') {
        const actor = actors[who], [x, y, z] = frame.to([at[0], at[2] ?? 0, at[1]])
        actor.walking?.()
        actor.root.position.set(x, y, z)
        if (face) { const [u, , v] = frame.to([face[0], 0, face[1]]); actor.root.rotation.y = Math.atan2(x - u, z - v) }
        actor.root.setEnabled(true)
        actor.rest = actor.now = clip
        actor.play(has(actor, clip) ? clip : 'idle')
      },
      hide(who) { actors[who].walking?.(); actors[who].root.setEnabled(false) },
      walk(who, at, { speed = 1.05, face, clip = 'walk', then = 'idle', carry } = {}) {
        const actor = actors[who], root = actor.root, goal = Vector3.FromArray(frame.to([at[0], at[2] ?? 0, at[1]]))
        actor.walking?.()
        actor.play(has(actor, clip) ? clip : 'walk')
        actor.rest = clip
        root.rotation.y = Math.atan2(root.position.x - goal.x, root.position.z - goal.z)
        const stop = stage.each(dt => {
          const gap = goal.subtract(root.position), length = gap.length()
          if (length <= dt * speed) {
            root.position.copyFrom(goal)
            actor.walking()
            if (face) { const [u, , v] = frameNow.to([face[0], 0, face[1]]); root.rotation.y = Math.atan2(goal.x - u, goal.z - v) }
            actor.rest = actor.now = then
            actor.play(has(actor, then) ? then : 'idle')
          } else root.position.addInPlace(gap.scale(dt * speed / length))
          carry?.(root)
        }), frameNow = frame
        actor.walking = () => { stop(); actor.walking = undefined }
      },
      eyes(who) {
        const actor = actors[who]
        return actor.root.position.add(new Vector3(0, ['sit', 'sittalk'].includes(actor.rest) ? 1.17 : 1.56, 0))
      },
      look(who, at) { actors[who].lookAt(!at ? null : typeof at === 'string' ? stage.eyes(at) : Vector3.FromArray(frame.to(at))) },
      cut(shot) {
        const wide = { ...shot, at: frame.to(shot.at), look: frame.to(shot.look) }
        for (const key of ['to', 'lookTo']) if (shot[key]) wide[key] = frame.to(shot[key])
        alone = Boolean(shot.alone)
        lamps?.aim(wide.at, wide.look, shot.side, shot.key)
        film.shot(wide)
      },
      flash() { flash.classList.remove('on'); flash.offsetWidth; flash.classList.add('on') },
      dark: ms => film.toBlack(ms),
      light: ms => film.fromBlack(ms),
      /** An actor's [x, z] in the place's own metres. */
      local(who) {
        const { x, z } = actors[who].root.position
        return move().local(x, z)
      },
      /** Rings until he picks up. */
      call(caller) {
        return new Promise(done => {
          const ring = setInterval(() => sound.buzz(), 2200)
          phone = mountPhone(dialog, { subtitle: lines, onCall() { clearInterval(ring); phone.close(); next.focus(); done() } })
          phone.open('call', { caller, time: '8:12', date: 'Wednesday', navigation: false })
          phone.element.querySelector('[data-pf-action="answer"]')?.focus()
        })
      },
      /** The topper poster of his dream, for a blink. */
      poster() {
        card.hidden = false
        card.style.cssText = 'inset:0;background:#c9471f'
        card.innerHTML = '<div class="film-poster"><small>MARGIN COACHING</small><i></i><b>Nakul Sethi</b><strong>AIR 9</strong></div>'
        setTimeout(() => { card.hidden = true; card.replaceChildren() }, 420)
      },
      /** What the camera sees now, for a phone to show later. */
      snap() {
        return new Promise(done => scene.onAfterRenderObservable.addOnce(() => {
          const canvas = scene.getEngine().getRenderingCanvas(), copy = document.createElement('canvas')
          copy.width = 640; copy.height = 360
          copy.getContext('2d').drawImage(canvas, 0, 0, 640, 360)
          done(copy)
        }))
      },
      /** A button that has to be held, by mouse, touch or E. */
      hold(label, seconds) {
        return new Promise(done => {
          lines.hidden = false
          caption('', '')
          const button = document.createElement('button')
          button.type = 'button'
          button.className = 'film-hold'
          button.innerHTML = '<i></i><span></span>'
          button.querySelector('span').textContent = label
          replies.hidden = false
          replies.replaceChildren(button)
          button.focus()
          let held = false, full = 0
          const grip = on => event => {
            if (event.type.startsWith('key') && !['KeyE', 'Enter', 'Space'].includes(event.code)) return
            event.preventDefault()
            if (on && !held) foley('zip')
            held = on
          }
          button.onpointerdown = button.onkeydown = grip(true)
          button.onpointerup = button.onpointerleave = button.onkeyup = button.onblur = grip(false)
          const stop = stage.each(dt => {
            full = Math.max(0, Math.min(1, full + (held ? dt / seconds : -dt)))
            button.firstChild.style.width = full * 100 + '%'
            if (full < 1 && !left) return
            stop()
            replies.hidden = true
            replies.replaceChildren()
            next.focus()
            done()
          })
        })
      }
    }
    const caption = (who, words) => {
      dialog.querySelector('b').textContent = who
      dialog.querySelector('p').textContent = words
    }
    // Everyone of the city who would stand in the picture, or is in the scene himself.
    const names = Object.values(set.cast).map(part => part.person)
    const clear = () => {
      const [x, , z] = view.position.asArray()
      for (const root of scene.rootNodes) {
        if (!root.position || !root.isEnabled() || root.metadata?.film || !root.getChildMeshes) continue
        const far = Math.hypot(root.position.x - x, root.position.z - z)
        if (far > 16 || !(alone || names.includes(root.name) || far < 3.2)) continue
        if (!root.getChildMeshes().some(mesh => mesh.name === 'person contact shadow')) continue
        hidden.add(root)
        root.setEnabled(false)
      }
    }
    const tick = scene.onBeforeRenderObservable.add(() => {
      const dt = Math.min(.05, scene.getEngine().getDeltaTime() / 1000)
      if (film?.active) clear()
      for (const step of [...tickers]) step(dt)
      const heard = Boolean(voice && !voice.paused && !voice.ended)
      for (const [who, actor] of Object.entries(actors)) {
        const speaking = heard && speaker === who
        actor.speak(speaking)
        // Hands join in while someone stands and talks.
        const clip = speaking && actor.rest === 'idle' && has(actor, 'talk') ? 'talk' : actor.rest
        if (!actor.walking && actor.now !== clip) { actor.now = clip; actor.play(has(actor, clip) ? clip : 'idle') }
      }
    })
    const choose = ({ options, seconds, other, speaker: replySpeaker }) => new Promise(done => {
      let timer
      const finish = value => { clearTimeout(timer); replies.hidden = true; replies.replaceChildren(); done(value) }
      replies.hidden = false
      replies.replaceChildren(...options.map(([label, value]) => {
        const button = document.createElement('button')
        button.type = 'button'
        button.dataset.letter = ''
        button.textContent = label
        button.onclick = async () => {
          foley('click')
          const cue = replySpeaker && cueForCaption(`${replySpeaker} · ${label}`)
          if (cue) {
            clearTimeout(timer)
            replies.hidden = true
            speaker = replySpeaker
            caption(speaker, label)
            lines.hidden = false
            voice = playVoice(cue)
            await spoken(voice, label)
          }
          finish(value)
        }
        return button
      }))
      if (seconds) {
        const bar = document.createElement('i')
        bar.className = 'film-timer'
        bar.style.animationDuration = seconds + 's'
        replies.append(bar)
        timer = setTimeout(() => finish(other), seconds * 1000)
      }
      offerChoices(replies)
    })

    let result = true, failed
    try {
      document.body.classList.add('on-date')
      camera.detachControl()
      document.body.append(dialog)
      dialog.showModal()
      film ??= createCinema(scene, view)
      sound.unlock()
      const loading = load(set)
      await film.toBlack(350)
      film.bars(true)
      Object.assign(actors, await loading)
      if (scene.metadata?.highPolyPeople !== false) {
        lamps = filmLamps(scene, set.lamps)
        for (const actor of Object.values(actors)) lamps.add(actor.root)
        undress.push(() => lamps.dispose(), filmGrade(scene, set.look))
        if (set.air) undress.push(filmAir(scene, set.air.map(({ place: where = place, ...cloud }) => {
          const there = placeFrame(where)
          return { ...cloud, at: there.to(cloud.at), box: there.move.size(cloud.box) }
        })))
      }
      await set.build?.(stage)
      let first = true, shot
      for (const beat of set.beats) {
        if (left) break
        if (beat.place && beat.place !== place || beat.fade) {
          if (!first) await film.toBlack(beat.place && !beat.fade ? 120 : 350)
          if (beat.place) stage.place = beat.place
          shot = undefined
        }
        const fresh = first || beat.fade || beat.title || shot === undefined
        if (beat.when !== undefined) dialog.querySelector('small').textContent = beat.when
        voice = null
        stopVoice()
        lines.hidden = true
        if (beat.title) { // time passes: words on black, and the next picture splashes in
          if (!first) await film.toBlack(450)
          shot = undefined
          card.hidden = false
          card.style.cssText = 'inset:0'
          card.innerHTML = '<p class="film-later" role="status"><small></small><span></span></p>'
          card.querySelector('small').textContent = beat.over ?? ''
          card.querySelector('span').textContent = beat.title
          await wait(2.1)
          if (!beat.shot) continue // the last words of a scene: they stay until the next page takes over
        }
        const before = beat.before?.(stage)
        if (beat.shot && beat.shot !== shot) stage.cut(set.shots[shot = beat.shot])
        await before
        if (fresh) {
          await sleep(550) // clips ease into each other; let them settle in the dark
          if (beat.title) {
            card.hidden = true
            card.replaceChildren()
            film.splash({ seconds: 1.5, seed: 12 })
          } else film.fromBlack(first ? 700 : 350)
          first = false
        }
        const row = beat.cue ? line(beat.cue) : null
        if (row) {
          speaker = beat.who ?? row.speaker
          for (const who of Object.keys(actors)) {
            const at = beat.look && who in beat.look ? beat.look[who] : who !== speaker && actors[speaker] ? speaker :
              Object.keys(actors).find(other => other !== who && actors[other].root.isEnabled())
            stage.look(who, at)
          }
          caption(beat.name ?? row.speaker, row.text)
          lines.hidden = false
          voice = playVoice(beat.cue)
        } else for (const [who, at] of Object.entries(beat.look ?? {})) stage.look(who, at)
        const after = beat.then?.(stage)
        if (beat.choice) result = await choose(beat.choice)
        else if (row) await spoken(voice, row.text)
        else if (beat.hold) await wait(beat.hold)
        if (after && !beat.loose) await after
        await beat.after?.(stage, result)
      }
    } catch (error) {
      console.warn('Scene left out:', error)
      failed = error
    }
    async function spoken(clip, words) {
      const reading = 1.5 + words.length * .062
      if (!clip) return wait(reading)
      let over
      const ended = new Promise(done => { over = done })
      clip.addEventListener('ended', () => setTimeout(over, 420), { once: true })
      clip.addEventListener('error', () => setTimeout(over, reading * 1000), { once: true })
      await Promise.race([ended, wait(Number.isFinite(clip.duration) ? clip.duration + 2.5 : 5 + reading)])
      skip?.()
    }
    stopVoice()
    await film?.toBlack(set.locked ? 700 : 400)
    scene.onBeforeRenderObservable.remove(tick)
    for (const actor of Object.values(actors)) { actor.walking?.(); actor.now = undefined; actor.speak(false); actor.express('neutral'); actor.root.setEnabled(false) }
    for (const undo of undress) undo()
    for (const node of made) node.dispose(false, true)
    for (const root of hidden) if (!root.isDisposed()) root.setEnabled(true)
    phone?.dispose()
    camera.position.copyFrom(saved[0])
    camera.rotation.copyFrom(saved[1])
    camera.fov = saved[2]
    if (set.end && !left && !failed) {
      const [x, , z] = frame.to([set.end.at[0], 0, set.end.at[1]])
      camera.position.x = x
      camera.position.z = z
      camera.rotation.y = placeFrame(place).yaw(set.end.yaw)
    }
    film?.release()
    film?.bars(false)
    dialog.close()
    dialog.remove()
    camera.attachControl(document.querySelector('canvas'), true)
    document.body.classList.remove('on-date')
    scene.filming = false
    film?.[set.stay && !left && !failed ? 'toBlack' : 'fromBlack'](500)
    if (failed) throw failed
    return left ? null : { value: result, photo: stage.photo }
  }
  return { play, prepare: set => { load(set).catch(error => console.warn('Scene not ready early:', error)) } }
}
