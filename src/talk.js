import style from './ira-meet.css?inline'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'

// Reuse the styling of the story conversations, including its narrow and short layouts.
export function mountTalk(scene) {
  const dialog = document.createElement('dialog')
  dialog.id = 'life-talk'
  const sheet = document.createElement('style')
  sheet.textContent = style.replaceAll('#ira-meet', '#life-talk')
  document.head.append(sheet)
  dialog.setAttribute('aria-label', 'Conversation')
  dialog.innerHTML = '<section><div aria-live="polite" aria-atomic="true"><b></b><p></p></div><nav><button type="button" autofocus></button></nav></section><button type="button" class="leave-date">Leave</button>'
  document.body.append(dialog)
  const [next, leave] = dialog.querySelectorAll('button')
  const name = dialog.querySelector('b'), text = dialog.querySelector('p')
  let lines, index, done, cancel
  function draw() {
    ;[name.textContent, text.textContent] = lines[index]
    next.textContent = index === lines.length - 1 ? 'Done' : 'Next'
  }
  next.onclick = () => {
    if (++index < lines.length) return draw()
    const finish = done
    dialog.close()
    finish?.()
  }
  leave.onclick = () => dialog.close()
  dialog.addEventListener('close', () => {
    cancel?.()
    cancel = null
  })
  dialog.onkeydown = event => {
    event.stopPropagation()
    if (event.code !== 'KeyE' || event.ctrlKey || event.altKey || event.metaKey) return
    event.preventDefault()
    if (!event.repeat) next.click()
  }
  scene.onDisposeObservable.addOnce(() => { dialog.remove(); sheet.remove() })
  return {
    get open() { return dialog.open },
    start(words, onDone, onClose) {
      if (document.querySelector('dialog[open]')) return
      lines = words
      index = 0
      done = onDone
      cancel = onClose
      draw()
      dialog.showModal()
      return true
    },
  }
}

const student = ['Rotation ka doubt hai. Class ke baad?', 'Kal se pakka time pe aaunga.', 'Aaj notes ghar pe chhoot gaye. Phir se.']
const profiles = {
  'spice seller': ['spice seller', ['Haldi chahiye? Abhi peesi hai.', 'Lal mirch thodi si lena. Bahut teekhi hai.', 'Jeera is dibbe mein hai.']],
  'pot seller': ['pot seller', ['Matka chahiye? Iska dhakkan bhi hai.', 'Utha ke dekh lo. Paani bharke bhaari hoga.', 'Gamle neeche rakhe hain.']],

  guard: ['guard', ['Haan ji? Kise dhoond rahe ho?', 'Gate ke saamne mat khade ho, beta.', 'Apna bag apne paas rakho.']],
  police: ['constable', ['Side se jaana, bhai.', 'Station jaana hai? Seedha jao.', 'Yahan zyada der mat rukna.']],
  'student-phone': ['student', student],
  'student-strap': ['student with the backpack', ['Bag mein poora syllabus hai. Dimaag mein aadha.', 'Class shuru hui kya?', 'Tu jaa, main bottle bhar ke aata hoon.']],
  shopkeeper: ['shopkeeper', ['Chhutta ho toh dena, beta.', 'Ek minute, pehle yeh hisaab kar loon.', 'Haan bhai, kya chahiye?']],
}
const local = {
  'street:shopkeeper': ['chai seller', ['Chai bana doon? Adrak wali?', 'Do minute, nayi chai chadhai hai.', 'Class khatam? Aaj badi jaldi bhej diya.']],
  'basti:shopkeeper': ['lane shopkeeper', ['Udhar ka hisaab kal dekhte hain, beta.', 'Doodh subah ka hi hai.', 'Gali mein cycle sambhaal ke.']],
  'site:goon-boss': ['Lala', ['Udhaar kal se band. Kal kabhi aata nahi.']],
  'junkyard:shopkeeper': ['scrap dealer', ['Jo tolna hai idhar rakh do.', 'Aaj ka hisaab band ho gaya.', 'Raddi hai? Kagaz alag rakhna.']],
  'platform:shopkeeper': ['vendor', ['Chai? Train aane se pehle mil jayegi.', 'Aaj platform pe badi bheed hai.', 'Cup wapas dene ki zaroorat nahi.']],
  'hall:shopkeeper': ['invigilator', ['Admit card ready rakhna.', 'Seat number bahar ki list mein hai.', 'Bell ke baad baat nahi, please.']],
  'rooftop:student-phone': ['student', ['Neeche bahut shor hai. Yahan thoda chain hai.', 'Hawa mein notes ud jaayenge.', 'Main bas do minute ka break le rahi hoon.']],
}

export function addCastTalk(interactions, person, { id, place, part }, { camera, talk, life, chapter, mission, available }) {
  const [role, lines] = profiles[part.role] ?? local[place + ':' + part.person] ?? profiles[part.police ? 'police' : part.person] ?? profiles.shopkeeper
  const reaction = part.person === 'guard' && mission
  const label = role.charAt(0).toUpperCase() + role.slice(1)
  return interactions.add({
    label: reaction ? 'Get the guard’s attention' : 'Talk to the ' + role,
    available,
    reach: part.person === 'shopkeeper' ? 2.6 : 1.9,
    point: () => {
      const { x, y, z } = person.root.position
      return [x, y + 1.5 * person.root.scaling.y, z]
    },
    run() {
      const memory = life.talk[id]
      const now = Date.now()
      const repeat = Number.isFinite(memory?.at) && now - memory.at >= 0 && now - memory.at < 60000
      const count = repeat && Number.isInteger(memory?.count) ? Math.min(10, memory.count + 1) : 1
      const words = reaction ? ['Back up. Keep moving.', 'Ruko. Haath neeche.', 'Bas. Aage mat aana.'] : [
        ...lines,
        ...(count >= 3 ? ['Haan, phir se? Kuch aur poochna tha?', 'Abhi kaam hai. Baad mein milte hain.'] : []),
        ...(part.person.startsWith('student') && chapter() >= 7 ? ['Paper ki baat ab ghar jaake karte hain.'] : []),
      ]
      const last = words.indexOf(memory?.line)
      const start = (count >= 3 && !reaction ? lines.length : 0)
      const index = ((last < start ? start : last + 1) % words.length)
      life.talk[id] = { at: now, count, line: words[index] }
      life.save()
      const eye = camera.position
      person.engage(new Vector3(eye.x, eye.y - .12, eye.z))
      talk.start([[label, words[index]]], null, () => person.engage(null))
    },
  })
}
