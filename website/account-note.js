// Remembers that this browser is signed in, so the game knows before Google's tool has loaded.
// It is not a credential: Google still decides who is signed in, and firestore.rules who may read a save.
export const ACCOUNT_KEY = 'karm-kaand:account'
const device = () => { try { return globalThis.localStorage } catch { return null } }

/** {uid, synced, out}. synced is the time stamp of the cloud save this browser last matched, 0 for never. */
export function readAccount(storage = device()) {
  try {
    const note = JSON.parse(storage.getItem(ACCOUNT_KEY))
    return note?.v === 1 && typeof note.uid === 'string' ? note : null
  } catch { return null }
}

export function writeAccount(note, storage = device()) {
  try { storage.setItem(ACCOUNT_KEY, JSON.stringify({ synced: 0, ...note, v: 1 })) } catch { /* this page only */ }
}

export function noteSignedIn(uid, storage = device()) {
  const note = readAccount(storage)
  if (note?.uid !== uid) writeAccount({ uid }, storage)
  else if (note.out) writeAccount({ uid, synced: note.synced }, storage)
}

export function noteSignedOut(storage = device()) {
  const note = readAccount(storage)
  if (note) writeAccount({ ...note, out: true }, storage)
}

/** After the profile and cloud save are deleted: this browser's progress belongs to no account again. */
export function forgetAccount(storage = device()) {
  try { storage.removeItem(ACCOUNT_KEY) } catch { /* nothing to forget */ }
}
