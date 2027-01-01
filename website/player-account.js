import { firebaseConfig } from './firebase-config.js'
import { noteSignedIn, noteSignedOut, forgetAccount } from './account-note.js'

// Optional web feature. No SDK, requests or popups until the player opts in.
const sdk = name => import(/* @vite-ignore */ 'https://www.gstatic.com/firebasejs/13.5.1/firebase-' + name + '.js')

export const MIN_AGE = 16
export const GENDERS = ['Woman', 'Man', 'Non-binary', 'Other']

/** What the player typed, cleaned up, or an error to show. Optional answers left blank are not stored at all.
 * firestore.rules checks the same limits. */
export function readProfile({ name, age, gender, location }) {
  const clean = value => String(value ?? '').replace(/\s+/g, ' ').trim()
  const years = Number(clean(age) || NaN)
  if (!clean(name)) return { error: 'Add your name.', field: 'name' }
  if (clean(name).length > 40) return { error: 'Use 40 characters or fewer for your name.', field: 'name' }
  if (!Number.isInteger(years) || years < 1 || years > 120) return { error: 'Add your age in years.', field: 'age' }
  if (years < MIN_AGE) return { error: `Karm Kaand is for players aged ${MIN_AGE} and over.`, field: 'age' }
  if (clean(location).length > 60) return { error: 'Use 60 characters or fewer for your location.', field: 'location' }
  const profile = { name: clean(name), age: years }
  if (GENDERS.includes(gender)) profile.gender = gender
  if (clean(location)) profile.location = clean(location)
  return { profile }
}

export async function connectGoogle(config, load = sdk) {
  const [app, auth] = await Promise.all([load('app'), load('auth')])
  const client = app.getApps().length ? app.getApp() : app.initializeApp(config)
  const session = auth.getAuth(client)
  await session.authStateReady()
  return {
    current: () => session.currentUser,
    login: () => auth.signInWithPopup(session, new auth.GoogleAuthProvider()),
    logout: () => auth.signOut(session),
    async profile() {
      const uid = session.currentUser?.uid
      if (!uid) throw new Error('Sign in first')
      const db = await load('firestore-lite')
      const store = db.getFirestore(client)
      const ref = db.doc(store, 'profiles', uid)
      return {
        async read() {
          const snap = await db.getDoc(ref)
          return snap.exists() ? snap.data() : null
        },
        write: profile => db.setDoc(ref, { ...profile, updated: db.serverTimestamp() })
      }
    },
    /** Everything this game holds about the player: profile, cloud save and the sign-in record. */
    async erase() {
      const user = session.currentUser
      if (!user) throw new Error('Sign in first')
      const db = await load('firestore-lite')
      const store = db.getFirestore(client)
      await Promise.all(['profiles', 'players'].map(name => db.deleteDoc(db.doc(store, name, user.uid))))
      // Google asks for a fresh sign-in before removing an older session's record. The data above is gone either way.
      try { await auth.deleteUser(user) } catch { await auth.signOut(session) }
    },
    async saveSlot() {
      const uid = session.currentUser?.uid
      if (!uid) throw new Error('Sign in first')
      const db = await load('firestore-lite')
      const ref = db.doc(db.getFirestore(client), 'players', uid)
      const check = () => { if (session.currentUser?.uid !== uid) throw new Error('Account changed') }
      return {
        async read() {
          check()
          const snap = await db.getDoc(ref)
          check()
          return snap.exists() ? JSON.parse(snap.data().checkpoint) : null
        },
        async write(entry) {
          check()
          await db.setDoc(ref, {checkpoint: JSON.stringify(entry), updated: db.serverTimestamp()})
        }
      }
    }
  }
}

/** Asks for name and age, and offers gender and location. Gives the profile, 'delete', or null when closed. */
function askProfile(user, saved) {
  const dialog = document.createElement('dialog')
  dialog.className = 'player-profile'
  dialog.setAttribute('aria-labelledby', 'profile-title')
  dialog.innerHTML = `<form novalidate>
    <h2 id="profile-title">Your profile</h2>
    <label>Name <input name="name" maxlength="40" autocomplete="name" required></label>
    <label>Age <input name="age" type="number" inputmode="numeric" min="${MIN_AGE}" max="120" required aria-describedby="profile-age"></label>
    <small id="profile-age">You need to be ${MIN_AGE} or over.</small>
    <label>Gender (optional) <select name="gender"><option value="">Prefer not to say</option>${GENDERS.map(g => `<option>${g}</option>`).join('')}</select></label>
    <label>Location (optional) <input name="location" maxlength="60" autocomplete="address-level2" placeholder="City or state"></label>
    <p role="alert"></p>
    <p>Only you and the game’s makers can see this. You can change or delete it at any time. Saving means you accept the <a href="https://kaand.live/terms.html" target="_blank" rel="noopener">terms</a>.</p>
    <div><button type="submit">Save profile</button><button type="button" value="close">${saved ? 'Close' : 'Cancel sign-in'}</button>${saved ? '<button type="button" value="delete">Delete profile</button>' : ''}</div>
  </form>`
  const form = dialog.querySelector('form')
  form.elements.name.value = saved?.name ?? user.displayName?.slice(0, 40) ?? ''
  form.elements.age.value = saved?.age ?? ''
  form.elements.gender.value = saved?.gender ?? ''
  form.elements.location.value = saved?.location ?? ''
  document.body.append(dialog)
  return new Promise(resolve => {
    let answer = null
    // Typing a name must not walk the player around the room behind the menu.
    for (const type of ['keydown', 'keyup']) dialog.addEventListener(type, event => event.stopPropagation())
    form.addEventListener('submit', event => {
      event.preventDefault()
      const { profile, error, field } = readProfile(Object.fromEntries(new FormData(form)))
      for (const input of form.elements) input.removeAttribute('aria-invalid')
      form.querySelector('[role=alert]').textContent = error ?? ''
      if (error) {
        form.elements[field].setAttribute('aria-invalid', 'true')
        return form.elements[field].focus()
      }
      answer = profile
      dialog.close()
    })
    dialog.querySelector('[value=close]').addEventListener('click', () => dialog.close())
    dialog.querySelector('[value=delete]')?.addEventListener('click', () => {
      if (!confirm('Delete your profile and cloud save? Checkpoints on this device stay.')) return
      answer = 'delete'
      dialog.close()
    })
    dialog.addEventListener('close', () => { dialog.remove(); resolve(answer) })
    dialog.showModal()
  })
}

const GOOGLE_MARK = '<i aria-hidden="true"><svg viewBox="0 0 48 48" width="16" height="16"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg></i>'

/** hooks are the website game's automatic saving: guest (the line shown to guests), signedIn(account),
 * signedOut(), and wrote(entry) after the player picks a cloud or a device save by hand. */
export function mountAccount(root, checkpoints, config = firebaseConfig, hooks = {}) {
  if (!root) return
  const web = location.protocol === 'https:' || ['127.0.0.1','localhost'].includes(location.hostname)
  if (!web || !config?.appId || !config.authDomain || !config.apiKey || !config.projectId) {
    if (checkpoints) root.textContent = hooks.guest ?? 'Guest play · Checkpoints stay on this device.'
    return
  }
  let account, profile, connecting, busy = false, announced
  // Loaded ahead of the click: browsers only allow the Google window straight from a tap.
  const connect = () => connecting ??= connectGoogle(config).then(ready => account = ready, error => { connecting = null; throw error })
  const note = document.createElement('small')
  note.setAttribute('role','status')
  async function run(fn) {
    busy = true
    root.classList.add('signed')
    for (const b of root.querySelectorAll('button')) b.disabled = true
    note.textContent = 'Connecting…'
    try { await fn() } catch (error) {
      note.textContent = ['auth/popup-closed-by-user', 'auth/cancelled-popup-request'].includes(error.code) ? 'Sign-in cancelled.' :
        error.code === 'auth/popup-blocked' ? 'Your browser blocked the Google window. Tap again.' :
        'Could not connect. Check your connection and try again.'
    } finally {
      busy = false
      for (const b of root.querySelectorAll('button')) b.disabled = false
    }
  }
  function button(label, fn) {
    const el = document.createElement('button')
    el.type = 'button'
    el.textContent = label
    el.addEventListener('click', () => run(fn))
    root.append(el)
    return el
  }
  // Nobody stays signed in without a name and an age.
  async function enter() {
    if (!account.current()) return render()
    const store = await account.profile()
    profile = await store.read()
    if (!profile) {
      const answer = await askProfile(account.current(), null)
      if (!answer) { await account.erase(); return render('Sign-in cancelled. Nothing was saved.') }
      await store.write(answer)
      profile = answer
    }
    render()
  }
  async function edit() {
    const answer = await askProfile(account.current(), profile)
    if (answer === 'delete') {
      await account.erase()
      forgetAccount()
      hooks.signedOut?.()
      profile = announced = null
      return render('Profile deleted.')
    }
    if (answer) { await (await account.profile()).write(answer); profile = answer }
    render(answer ? 'Profile saved.' : '')
  }
  function render(message = '') {
    const signedIn = account?.current() && profile
    root.replaceChildren(note)
    const uid = signedIn && account.current().uid
    if (uid) {
      noteSignedIn(uid)
      if (announced !== uid) {
        announced = uid
        Promise.resolve(hooks.signedIn?.(account)).catch(() => {})
      }
    }
    note.textContent = message || (!signedIn && hooks.guest) || ''
    root.classList.toggle('signed', !!signedIn || !!message)
    if (!signedIn) {
      const google = button('', async () => {
        if (!account) await connect()
        await account.login()
        await enter()
      })
      google.className = 'google'
      google.setAttribute('aria-label', 'Sign in with Google')
      google.innerHTML = GOOGLE_MARK + '<span>Sign in<span class="long"> with Google</span></span>'
    } else {
      const identity = document.createElement('strong')
      identity.textContent = profile.name
      root.prepend(identity)
      button('Profile', edit)
      if (checkpoints) {
        button('Back up latest', async () => {
          const entry = checkpoints.list()[0]
          if (!entry) return render('Save a checkpoint first.')
          const slot = await account.saveSlot()
          if (!confirm('Back up “' + entry.label + '” to this Google profile? This replaces the previous cloud checkpoint.')) return render()
          await slot.write(entry)
          hooks.wrote?.(entry)
          render('Checkpoint backed up.')
        })
        button('Load cloud save', async () => {
          const entry = await (await account.saveSlot()).read()
          if (!entry) return render('No cloud checkpoint yet.')
          if (!confirm('Restore this cloud checkpoint? Save your current progress locally first.')) return render()
          hooks.wrote?.(entry)
          if (!checkpoints.importSave(entry)) render('This checkpoint could not be restored.')
        })
      }
      button('Sign out', async () => {
        await account.logout()
        noteSignedOut()
        hooks.signedOut?.()
        profile = announced = null
        render('Signed out.')
      })
    }
  }
  render()
  // Someone who signed in before is recognised without a click. Offline, the button simply tries again.
  connect().then(async () => {
    if (busy || !account.current()) return
    const known = await (await account.profile()).read()
    if (known && !busy && !profile) { profile = known; render() }
  }).catch(() => {})
}
