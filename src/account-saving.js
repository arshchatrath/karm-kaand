// Joins the pause menu's sign-in to automatic saving, on the website only.
import { createAutoSave, syncAccount } from './visit.js'
import { chooseSave } from './save-choice.js'
import { readAccount } from '../website/account-note.js'

export function accountSaving(storage) {
  let auto
  return {
    record: entry => { auto?.push(entry) },
    hooks: checkpoints => ({
      guest: 'Guest play · Progress is not kept unless you sign in.',
      async signedIn(account) {
        const uid = account.current().uid
        const slot = await account.saveSlot()
        // A browser that has matched this account before was brought up to date when the visit began.
        if (!readAccount(storage)?.synced) {
          const entry = await syncAccount({ storage, uid, slot, choose: chooseSave })
          if (entry && checkpoints.importSave(entry)) return
        }
        delete document.body.dataset.guest
        auto = createAutoSave({ storage, uid, slot, onConflict: () => {
          document.querySelector('#player-account small')?.replaceChildren(
            'Your account holds a different game. Use Load cloud save or Back up latest.')
        } })
        auto.push(checkpoints.list()[0])
      },
      signedOut() {
        auto?.stop()
        auto = null
        document.body.dataset.guest = '1'
      },
      wrote: entry => { auto?.settle(entry) }
    })
  }
}
