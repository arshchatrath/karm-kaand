# Player saves

Open **Esc → Checkpoints** to continue, select an earlier checkpoint, save now or start a new playthrough. Confirming a restore moves that checkpoint to the top. Starting over clears the active story and mission flags but retains previous checkpoints and graphics preferences.

The device retains the latest 48 automatic checkpoints and eight manual saves. Each snapshot contains versioned story state and a destination. During missions, the safe retry point and objective progress take priority over the camera. During free exploration the camera returns to its saved position if the position is still walkable. Saving on the walk to Ira keeps the meeting available. Finishing the conversation saves the next story objective. Entering a location from Station Road also saves the return route.

A short **Saved** notice follows a successful checkpoint write at mission milestones, meetings and completed exam sequences. The sound setting, graphics settings and sign-in details stay on the device when progress is restored.

The browser keeps local history per origin and browser profile. The offline Windows app has separate local storage. Clearing site data also clears the local history. There is no account requirement for guest play.

## Optional Google profile

Google sign-in is optional; guests can play without it. Windows blocks all remote requests. Google sign-in is for the website and HTTPS browser build only.

The browser loads the Firebase sign-in modules in the background, so one click on **Sign in with Google** opens the Google window. A player who signed in before is recognised on the next visit. If the modules cannot load, guest play is unaffected. In the game, **Back up latest** copies one checkpoint to the signed-in player's private cloud slot after confirmation. **Load cloud save** restores it after confirmation. Signing out preserves device saves. On shared devices, local progress is accessible to other people using the same browser profile. There is no background upload or automatic replacement of a cloud save.

After signing in the player fills in a profile: name and age are required, age must be 16 or over, gender and location are optional. It is stored at `profiles/<uid>`; the form (`website/player-account.js`) and `firestore.rules` hold the same limits. Closing the first form removes the sign-in record. **Delete profile** removes the profile and cloud save. Guest play asks for nothing.

## Activation checklist

1. After owner sign-in, use a dedicated free Firebase project. Keep billing disabled. Register a web app and enable [Google sign-in](https://firebase.google.com/docs/auth/web/google-signin). Authorize the exact production hostnames `kaand.live` and `karm-kaand.vercel.app` and the browser game's hostname when it is known.
2. Create the default Firestore database in production mode. Verify the project ID before applying the dedicated [document rules](../firestore.rules). Do not overwrite rules for an unrelated app. Check that unauthenticated requests, listing the collection, oversized writes and cross-account reads are denied. See [Firebase rule conditions](https://firebase.google.com/docs/firestore/security/rules-conditions).
3. Put only the web app's public `apiKey`, `authDomain`, `projectId` and `appId` in [firebase-config.js](../website/firebase-config.js). Keep all OAuth client secrets, service-account keys and CLI credentials out of both builds.
4. Rebuild, then test Google sign-in, cancellation, backup, restore on another browser, sign-out and account switching before enabling public use. Check guest play with networking blocked. The automated account tests use a mock provider.

## Live project (28 December 2026)

Firebase project `karm-kaand-game`, no billing, Firestore `(default)` in `asia-south1` (Mumbai, permanent). Rules are deployed; requests without a sign-in were checked and refused. Redeploy rules with `firebase deploy --only firestore:rules --project karm-kaand-game`; always pass the project, the same login holds unrelated ones. The Google provider and the three site domains are on, and sign-in is published on kaand.live. The browser game's hostname must be added when it has one.
