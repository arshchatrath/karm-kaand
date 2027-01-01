# Kabir’s phone

Run `npm run dev` and open `/tools/phone_preview.html`. Append `#chat`, `#home` or `#call` for a direct view. **Type reply**, **Replay SMS** and **Ring again** act on the selected screen. The initial view is silent. Click a preview control to hear the effects.

## API

```js
import { createPhoneFrame, PHONE_CONTACTS } from './phone-frame.js'
import './phone-frame.css'

const phone = createPhoneFrame(sceneOverlay, {
  subtitle: subtitleElement,
  onSend: text => onReply(text),
  onCall: action => onCallDecision(action), // 'answer' or 'decline'
})

phone.open('chat', { ...PHONE_CONTACTS.manu, time: '7:12' })
phone.showMessage('Oye Kabir, mock ka result aa gaya na? Kitne marks aaye?')
await phone.type('Theek the')
phone.close()

phone.open('home', { time: '5:26' })
phone.notification() // Mummy’s scooter and fees SMS
phone.open('call', { caller: 'Mummy' })
```

Mount once, before the scene’s first click, in a positioned overlay that fills the scene. Pass the subtitle or subtitle container. The phone reserves space above its measured bounds, with a default lower band when captions are hidden. A host can raise the reserve with `--pf-subtitle-clearance` when no subtitle node is supplied.

| Method | Options and behavior |
| --- | --- |
| `open(view, options)` | `home`, `chat` or `call`. All accept `time`, `date`, `focus` and `navigation`. Chat also accepts `name`, `photo`, `app`, `editable`, `sendable`, `keyboard` and `keepThread`. Call accepts `caller`, `photo` and `sound`. |
| `showMessage(text, options)` | Add a chat bubble. `from: 'self'` puts it on Kabir’s side. `time` defaults to the status time. `sound: false` silences the incoming cue. |
| `type(text, options)` | Type into the draft. `erase: true` deletes the current draft, one character at a time. `interval` is in milliseconds. Returns `false` if interrupted by a screen change, typing or closing. Reduced motion applies the full edit at once. |
| `send()` | Submit the draft when Send is enabled. Calls `onSend`, including when invoked by a scene binding. |
| `notification(options)` | On Home, drop in a banner. Override `sender`, `text`, `time` or `sound`. The default story text is C080. |
| `close()` / `dispose()` | Hide and cancel the active typing and ring. `dispose()` also removes the DOM and releases listeners and audio. Call it when the scene is torn down. |

## Integration points

Line numbers are for the shared checkout at the time of this handoff. Match the named anchors if a concurrent edit shifts them.

- `src/dream.js:32` next to `import './dream.css'`. Import `createPhoneFrame`, `PHONE_CONTACTS` and `./phone-frame.css`. At `:89–92` instantiate with `ui` and `subtitle`, before the player presses Start. Give `onSend` the same scene promise resolver as `advance` for the scripted Ira replies. At `:93–99`, allow events originating within the phone to reach its controls before the dream’s global Space and Enter interception. Keep `E` as a scene shortcut where intended.
- `src/dream.js:354–360` (`phoneView`). Remove that helper. Keep `click` for the title and scene buttons. At `:391–406` (`A1, A2`), replace the second `sound.buzz()` and local Manu DOM with `phone.open('chat', { ...PHONE_CONTACTS.manu, editable: false, sendable: false, navigation: false })` and `phone.showMessage(QUESTION, { time: '7:12' })`. Keep the breath before it, `say('D010')`, the dramatic pauses and the heartbeat. Replace the loops with `phone.type('Theek the', { interval: 130 })`, `phone.type('', { erase: true, interval: 70 })` and `phone.type('38', { interval: 130 })`. Call `phone.close()` at `manu.remove()`.
- `src/dream.js:630–644` (`B: Hinge`). Open chat with `PHONE_CONTACTS.ira`, `app: 'Dori Post'`, `editable: false` and `navigation: false`. Keep the existing dialogue and timings. Set the promise resolved by `onSend` before typing each Kabir line, then bind `advance` to `phone.send()` and wait for the send or E. Use `phone.showMessage(words)` after the existing pause for each Ira line. Place the final “Phone band karo” button in the scene help area, then close the phone. Call `phone.dispose()` by `sound.close()` at `:647`.
- `src/dream.css:10–12` (`#dream button`). Limit the button rules to scene controls using `#dream button:not(.pf-screen button)` and the corresponding focus selector. Remove the `.dream-phone` styles and the old phone-only keyframes at `:12–26` after the two scenes use the component.
- `src/ira-meet.js:69–73` (date dialog element selection). Mount the phone inside the dialog after binding the existing buttons, only for `stage`, using `lines` as the reserved caption element. At `:124–164` (`draw`), open call when `who === 'Phone' && choosing`. From `onCall`, set `answer` to `choices[0]` for Answer or `choices[1]` for Decline, set `beat = 0`, and run `draw()`. Skip the duplicate choice buttons for that beat. When `who === 'Mummy · SMS'`, call `open('home')` and `notification({ sender: 'Mummy', text: words })` once on entering the SMS beat. Close on the other beats. Close the frame at `:228` (`dialog.onclose`) and dispose it wherever the meeting dialog is destroyed. Narrow the `#ira-meet` and film CSS selectors for `section`, `small`, `button` and `p` to the existing scene UI. Keep the table phones in `src/date-stage.js:245–257` and their established camera cues.

The older `#story-phone` menu mounted in `src/story.js` and styled in `src/phone.css` owns progression, scoring and replay. Its styles informed the handset chrome. It has no dependency on this new component.

## Handset and sound

The local smallbigsquare model was checked first. Its 182 triangles and single material are suited to a distant prop. Searches covered Poly Pizza, Poly Haven, ambientCG, Sketchfab, Fab and Grab3D. The higher-detail generic option requires a sign-in to download. [devOMAR’s Generic Smartphone](https://sketchfab.com/3d-models/generic-smartphone-game-ready-pbr-asset-21afd26fd39944adaeb31ec43bb87e11)

The shipped still uses the freely downloadable Grab3D smartphone, which has distinct glass and housing geometry and modeled side keys. The Blender script takes the original GLB path and an output PNG path after `--`. The runtime loads the painted WebP, contact crops and wallpaper locally, with no new dependency. [Asset records](./assets.json), under `bundledImages`.

| Cue | Material and layers | Trigger and relative level |
| --- | --- | --- |
| Draft key | Existing film glass tick plus a low fingertip thud against the frame | At the draft edit and key highlight. Quietest. |
| Message or SMS | Short vibration motor pulse with a filtered aluminum rattle, twice | At the new bubble or first drop-in frame. Mid-level. |
| Call | Paired speaker pulses with filtered grille noise | At the incoming screen, every 1.75 s until dismissed. Loudest. |

The effects share the trusted-event activation pattern from `footsteps.js` and reuse the glass cue in `film-sound.js`. The handset has no ambience bed. Leave scene ambience and its crossfade to the scene’s mixer.
