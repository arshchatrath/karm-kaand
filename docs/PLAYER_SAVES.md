# Player saves

Open **Esc → Checkpoints** to continue, select an earlier checkpoint, save now or start a new playthrough. Confirming a restore moves that checkpoint to the top. Starting over clears the active story and mission flags but retains previous checkpoints and graphics preferences.

The device retains the latest 48 automatic checkpoints and eight manual saves. Each snapshot contains versioned story state and a destination. During missions, the safe retry point and objective progress take priority over the camera. During free exploration the camera returns to its saved position if the position is still walkable. Saving on the walk to Ira keeps the meeting available. Finishing the conversation saves the next story objective. Entering a location from Station Road also saves the return route.

A short **Saved** notice follows a successful checkpoint write at mission milestones, meetings and completed exam sequences. The sound setting, graphics settings and sign-in details stay on the device when progress is restored.

## Desktop app

The offline Windows app saves on the device, as above. It has no sign-in and makes no network request.

## Website: sign in to keep progress

On kaand.live only a signed-in player's progress is kept.

- **Guests** can play everything the website offers. Progress lasts one visit: moving between places, reloading and signing in all keep it, and opening the game again (the Play link, or an old address in a new tab) starts at the first scene. The title card, the pause menu and the save notice say so. Settings (sound, graphics, panels) stay.
- **Saves already in the browser** are never deleted. The first guest visit copies them to a kept slot (`karm-kaand:kept-save`), and the first account to sign in is offered them.
- **Signed-in players** are saved automatically: each new checkpoint is written to their private cloud slot. A visit that starts signed in loads the cloud save if it changed on another device, and uploads this browser's progress if only this browser moved on (for instance after playing offline).
- **Nothing newer is overwritten unasked.** When sign-in finds more than one game (account, kept slot, what is being played), the player picks one from a lettered list or decides later. The others stay under Menu → Checkpoints. If another device saves while this one is playing, automatic saving stops and the menu says to use **Load cloud save** or **Back up latest**.
- **Blocked storage or bad data** never stops the game. A kept slot that cannot be read is moved aside, not written over; a cloud save that cannot be read is left alone.
- If Google's sign-in tool cannot load, a signed-in browser keeps playing its own progress and catches up later.

`src/visit.js` holds these rules and `tests/visit.test.js` checks them with a mock account. `website/account-note.js` remembers which account this browser is signed in to; it is not a credential. The cloud slot is the same `players/<uid>` document as before, so `firestore.rules` is unchanged and nothing needs deploying there. Automatic saving stays on the free plan: a checkpoint costs one read and one write.

## Google profile

Google sign-in is for the website and HTTPS browser build only. The button sits in the top right corner of kaand.live and in the game's pause menu.

The browser loads the Firebase sign-in modules in the background, so one click on **Sign in with Google** opens the Google window. A player who signed in before is recognised on the next visit. Signing out keeps this visit's progress and returns to guest rules. **Back up latest** and **Load cloud save** in the pause menu copy one checkpoint by hand, after confirmation.

After signing in the player fills in a profile: name and age are required, age must be 16 or over, gender and location are optional. It is stored at `profiles/<uid>`; the form (`website/player-account.js`) and `firestore.rules` hold the same limits. Closing the first form removes the sign-in record. **Delete profile** removes the profile and cloud save. Guest play asks for nothing.

## Activation checklist

1. After owner sign-in, use a dedicated free Firebase project. Keep billing disabled. Register a web app and enable [Google sign-in](https://firebase.google.com/docs/auth/web/google-signin). Authorize the exact production hostnames `kaand.live` and `karm-kaand.vercel.app` and the browser game's hostname when it is known.
2. Create the default Firestore database in production mode. Verify the project ID before applying the dedicated [document rules](../firestore.rules). Do not overwrite rules for an unrelated app. Check that unauthenticated requests, listing the collection, oversized writes and cross-account reads are denied. See [Firebase rule conditions](https://firebase.google.com/docs/firestore/security/rules-conditions).
3. Put only the web app's public `apiKey`, `authDomain`, `projectId` and `appId` in [firebase-config.js](../website/firebase-config.js). Keep all OAuth client secrets, service-account keys and CLI credentials out of both builds.
4. Rebuild, then test Google sign-in, cancellation, automatic saving, restore on another browser, sign-out and account switching before enabling public use. Check guest play with networking blocked. The automated account tests use a mock provider.

## Live project (28 December 2026)

Firebase project `karm-kaand-game`, no billing, Firestore `(default)` in `asia-south1` (Mumbai, permanent). Rules are deployed; requests without a sign-in were checked and refused. Redeploy rules with `firebase deploy --only firestore:rules --project karm-kaand-game`; always pass the project, the same login holds unrelated ones. The Google provider and the three site domains are on, and sign-in is published on kaand.live. The browser game's hostname must be added when it has one.
