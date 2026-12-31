# First scene · integration

The workspace started with one PNG. The original remains unchanged. The [full request](BRIEF.md) is archived. Later instructions limit work to a classroom test and reserve implementation for Claude with GPT coordination.

Environment and engine survey recorded. Nine surface maps acquired and registered. Candidate rigs, props and room tone remain under review. Four story unit tests and ten asset checks passed. Initial build attempted before the room module existed and failed import resolution. See PERFORMANCE.md for integrated results.

The test camera, one phone choice and local answer checkpoint are separate from the planned third-person slice. No protagonist, NPC performances, ambient audio, cross-device saves or subsequent levels are approved as complete. No deployment or purchase.

## Integrated graphics test

The missing room import was resolved. Both presets render on the laptop RTX 3050. All four story tests and 22 asset checks passed in the local environment. The fallback view appeared with WebGL2 disabled. The first scene now includes a versioned phone answer and glass interface. Press T for solid panels. G switches graphics profiles and resets the camera. The room is still an environment study.

The local design gate ended OPEN with 19 findings, zero waivers. Seven concern Babylon shader template tokens before engine preprocessing. Others concern landing-page copy, CTA, visual detection, entrance, hero layout, container margins, fallback and a fixed control over the canvas. The HUD intentionally overlays the scene. Keep gameplay free of promotional sections. Manual checks showed a 34 px gap between the objective and footer at 320 and 390 CSS pixels before the final typography change. The gate has not certified this game. Actual rendering and interaction are tested separately.

The local Codex harness hooks and Claude token-saving modules were present. Input routing and browser image reduction were recorded. Savings estimates are not bills. Avoid concurrent checks on dist. For an isolated Windows build use npm run build -- --outDir node_modules/.margin-release --emptyOutDir then node tools/package.cjs --isolated.

The integrated handset includes a chat, home view and mock score. The pause menu is independent and suspends rendering. Tested navigation, replay and close in Edge, including 320 and 390 CSS pixel widths. The production smoke test checked Escape handling, movement, glass/solid switching, aura, both reply paths and reloads. The Windows archive started successfully on the local RTX 3050. The private web archive uses relative paths. No later scene has been created.

## Realistic classroom pass

Bounced light is path traced in Blender Cycles and shipped as a lightmap (`public/room-light.*`, loaded by `src/light.js`). The sun stays real time. **After changing geometry or tints in `src/room.js`, run `python tools/bake.py`**; a mismatched bake is skipped with a console warning. `python tools/angles.py` photographs seven fixed viewpoints into `qa/angles/`. SSAO was removed because the bake replaces it. Characters and other moving meshes are lit by the sun, the hemispheric light and the HDR environment, not the bake. Walls, floor, benches and door use new CC0 Poly Haven scans; stains and peeling paint are added in the wall shader.

## Props and team workflow · 27 December 2026

- `tools/fetch_sketchfab.py` downloads CC BY and CC0 models to `C:/dev/karm-assets` (or `KARM_ASSETS`). `tools/props.py` shrinks them with Blender into `src/props/*.json` and `public/prop-*.jpg`, then writes the credits. Raw models never enter git.
- The almirah, fan, backpacks, bottles and the apartment block outside the windows are now real models.
- `tools/bake.py` bakes bounced light into `public/room-light.*`. Moving or adding fixed geometry in `src/room.js` makes that bake stale and needs a new one.
- `tools/angles.py` photographs the room into `qa/angles/` for review.
- Known weak spots: green dustbin, very clean posters, flat ground outside, dark almirah corner, teacher's chair.
- Coaching centre street: in the game. Press E at the classroom door, or open `?scene=street`. 136,000 triangles in 7 draw pieces, 14 MB, all light baked into `public/exterior-*.webp`. This is above the 120,000 triangle and 12 MB limits in `CITY_PLAN.md`; drawing is still fast, so trim it only if loading suffers. After changing the street, run `python tools/coaching.py scene`, then `python tools/coaching.py ship 4096 96` (18 to 25 minutes; `ship 1024 8` is a two-minute test).
- Added 28 December: auto, motorcycle, scooter, cycles, painted Hindi wall adverts, washing, masala stall and pot stall (Quixel Bazaar pieces).
- `tools/frame_time.py`, 1080p on the RTX 3050 laptop: street draws in 2.1 ms (median), classroom in 5.6 ms. `tools/smoke_street.py dist` checks walking, the door both ways and missing files.
- Street weak spots: no people, dark empty shops, plain sky.
- New places: add an entry to `places` in `src/place.js` and ship `<prefix>.json`, `.bin` and `-*.webp` in the street's format.
- Face study: removed on 28 December. It never entered the game; the last version is in commit 10c9a28.
- Story and place order: [story draft](STORY_DRAFT.md), [city plan](CITY_PLAN.md).
- Working with a teammate: [prompt for their AI](TEAMMATE_PROMPT.md).

## Morning of 28 December 2026, 7:52 AM

Ten Claude workers are building. Claude ran out about 4:50 and came back 7:40; GPT comes back at 9:30. Orders: `qa/briefs/00-night-orders.md`. The user has not reviewed any of this yet.

| Work | State | Orchestrator's review |
| --- | --- | --- |
| Coaching street | in the game, final bake 5:10 (127,707 triangles, 11.7 MB) | good; realism round running |
| Junkyard and den | in the game, final bake 5:50 (118,114 triangles, 11.2 MB) | good mood; heaps look plastic, realism round running |
| Unfinished building | in the game, final bake 4:31 (57,021 triangles, 9.4 MB) | good; more detail being added |
| Exam office and storehouse | in the game, final bake 5:32 (117,286 triangles, 11.1 MB) | strong; accepted by the orchestrator |
| Slum lane and PG room | in the game with a test bake (102,161 triangles) | one of the best; last fixes, then final bake |
| Coaching rooftop | not in the game | look is very good; polish, then bake |
| Exam hall | not in the game | sent back: too dark, wrong chairs, bare walls and floor |
| Ira's house | not in the game | sent back: study good, living and dining nearly black and empty |
| Missions 2 and 3 | play in the real game with guards, noticed meter and caught screen | one failing test: the handcart clips a wall; being fixed |
| Mission 1 | waits for Ira's house | |
| Guard, shopkeeper, two students | in the game files | accepted for street distance; faces plain close up |
| People standing in the places | being built (`src/cast.js`) | |
| Ira and her father, close-up | started 7:48 | |
| Effects | in every place that is in the game; guide in `qa/graphics/README.md` | |

Nothing here is committed.

## GPT workers resumed · 28 December 2026

- Restarted the original Sol workers for the exam hall, Ira's house, the coaching street, Basti, and background people. The hall and house have registry entries and still need public bakes. Basti and the street retain their playable bakes during this pass.
- The rooftop has a registry entry and a bake on disk. An in-game smoke check is pending.
- The exam office has its final bake. `node --test tests/missions.test.js` passed all 12 checks, including the junkyard handcart route.
- The unfinished building and junkyard remain playable. Their visual polish is pending. With about 1 GB of RAM free during worker startup, no other workers were started in this batch. All places still await user review.

The refreshed Basti day and chapter 07 night test bakes both passed their route and asset budget checks. The night test leaves the almirah and far lane hard to see. A lighting pass is underway before the final bake, the chapter 07 connection and in-game verification.

## Afternoon of 28 December 2026, 1:15 PM

The user asked for Opus agents, two or three at a time. Running: Ira's house, exam hall, and integration (title, effects, people and missions checked in the game). Next, one by one: Ira, Ira's father, slum lane at night, street round, junkyard and unfinished building round.

- Coaching rooftop: accepted by the orchestrator from the 8:08 pictures; final bake running (`qa/bakes/rooftop-full.log`), slum lane final bake after it.
- Exam hall: sent back for Indian chairs, brighter morning light, floor and wall detail.
- Ira's house: sent back for lived-in detail, a lighter wooden sofa, afternoon sun and a real city view.
- Tests at 1:12 PM: 134 Python and 45 JavaScript pass. The user has not reviewed any place yet.
- 2:25 PM: slum lane final bake done (108,298 triangles, 11.7 MB). Its night version for chapter 07 is accepted by the orchestrator from previews (`qa/places/basti-night-*.jpg`), not baked or in the game yet.
- 2:25 PM: rooftop final bake failed at 1:41 PM on a graphics driver error and is queued again; the game has the 8:13 AM test bake.
- Up to three GPT agents at once on the API key (limit 1 million tokens a minute): Ira, Ira's father, junkyard and unfinished building. Next: coaching street.
- Page check: finish checks of several agents rebuild the shared `dist` folder and can break each other's page test. Test a private build (`npx vite build --base=./ --outDir <folder>`).
- 4:15 PM: final bakes done for rooftop (9.7 MB), slum lane by day (11.7 MB) and night (7.1 MB), exam hall (87,640 triangles, 9.5 MB). Ira's house has a second test bake; its agent starts the final one after an in-game check.
- Missions 1, 2 and 3 play from start to finish in the browser. Mission 1 was played on the house test bake and must be replayed on the final one before the house opens. Repeat with `tools/smoke_house.py` and `tools/smoke_missions.py`.
- The slum lane at night opens after the office mission. The hall is being opened after it, with an invigilator and students.
- Ira and her father are in `public/people`. Both are accepted for normal distance, not for dialogue close-ups; the user is asked whether to make their faces in MetaHuman Creator.
- Office: 5.2 to 7.8 ms a frame against a 5 ms target; left for later.
- Tests at 4:12 PM: 179 Python and 51 JavaScript pass. The user has not reviewed any place yet.
- 4:52 PM: Blender is baking Ira's house at 4096 px and 48 samples. The public test package passed all eight texture checks and four mission tests. Keep the house gated until the new package is verified and Mission 1 is replayed. See `qa/house-readiness.md`.
- The website and game now have loading cards. All 56 JavaScript tests passed. Edge dismissed the built game card on a simulated ready signal. The live gameplay check is still pending.
- 5:02 PM: All ten locations now have distinct loading backgrounds and 56 JavaScript tests passed again. The office comparison is queued through the Blender and browser locks using the earlier isolated build. Check `qa/office-probe.log` and `qa/office-probe.err` before changing reflections. No runtime quality change yet.
- House final export at 5:02 PM supersedes the test bake in `qa/house-readiness.md`. Eight 4096 px atlases, 48 samples, 89,205 triangles, 8 parts and 8,973,759 bytes. All ten files match the isolated build. Mission 1 passed including detection, retry, hiding and return. Opened the house and verified travel across ten places and the night fallback. User review pending.
- 5:17 PM: The phone now leads from either Manu reply to Ira's Hinge match, first date on the street and rooftop conversation, then Mission 1. The first date and rooftop are subtitled. Both paths reached the house in Edge. See `tools/smoke_date.py`. 60 JS tests and six place tests passed.
- Ira and her father use updated face and eye colour maps plus gaze and lid animation. Four maps save 45,190 bytes combined. See `qa/skin-study/credits.json`. The game still needs a character timing pass on an idle GPU. Three Gnani voice tests for Manu are in `qa/gnani/index.html` only. Do not distribute without confirming rights.
- 5:19 PM: Mission replays passed at the house, junkyard and office. The new date test passed on the final private build with the truth branch, including Back and both stage saves. The lie branch reached Mission 1 in the preceding Cinema build.
- 5:28 PM: Coaching street 4096/48 export has 132,801 triangles, 8 parts and 11,912,303 bytes. Added credits for the rooftop tank and Blue Brick Building. Recorded the internal face masks under derivedFrom with their existing licences. All 179 Python and 60 JavaScript tests passed.
- Office at 1080p on the RTX 3050, three run medians from `qa/office-probe.log`. Stock 4.3/4.5/5.1 ms, smaller live mirror 4.6/4.7/4.6 ms, frozen diagnostic 3.7/3.9/4.3 ms. Kept the live full-size reflection. Reducing resolution gave no consistent improvement. One stock run exceeded the 5 ms target.

## 28 December 2026, connected city and website

- The [promotional website](https://karm-kaand.vercel.app/) is live on Vercel. The agent checked all 23 public files. The downloaded homepage also matched the local SHA-256 independently. Game downloads remain private. Website credits and game loading stills have separate inventories in the asset manifest.
- M opens the city guide. The phone and both Manu replies lead to the Hinge match, first chai date, rooftop reveal and Ira's house. After the house, Ira's message leads to the guard. His two conversations link the junkyard to the office. The office opens the night lane and exam hall. F talks to the guard, N advances the last two scenes. Chapter 8 still awaits the user's ending.
- All ten destinations passed street travel in Edge. Day and night routes, returns, and the missing night lane fallback worked. Both first date branches passed in Cinema mode. The city story test used mission completion fixtures and exercised guide controls and the guard and exam scenes. See `qa/city-story/`. The separate house replay passed capture, checkpoint recovery, hiding, street return and free revisit.
- 80 Node and 192 Python tests passed. The isolated release build and packaged Windows app passed local checks. Electron now permits scene changes within its local entry page. Both ZIPs match all 342 game files. See `qa/hosting-preflight.md`. Older packages were deleted on 28 December; the newest is `qa/release-Jovfpk/`. Clean-machine testing and browser offline restart are pending.

## 28 December 2026, player saves and Cinema characters

- [Checkpoints and Google account setup](PLAYER_SAVES.md). The pause menu keeps 48 automatic and eight manual checkpoints. The desktop smoke test uses an isolated profile. It creates a manual save, moves to the street, selects the earlier classroom save through the menu and checks the restored ID. Google authorization was deferred by the user. Public sign-in, Firestore rules and the website update are pending.
- Kabir, Ira, Manu and the guard now mix everyday Hindi and English with light slang. The first date and rooftop reveal retain their timing. This change covers game and website scripts. No new voice audio was synthesized.
- Both junkyard and site have updated 4096/48 exports. See `qa/places/site-junkyard-report.md`. Earlier replays completed all three missions and confirmed free revisits. They preceded these revised bakes.
- Character sourcing began in `C:/dev/karm-assets/people`, including the MPFB base meshes, bodyparts06 and faceunits01. Reviewed [MPFB licensing](https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md), [Fab character options](https://www.fab.com/listings/aabd121a-9560-4d28-a3c7-e32f1a0b03cc), Sketchfab and [Mixamo](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html). External characters would require retargeting our expressions, wardrobe and animation clips. Kept the six credited rigs. Geometry is refined at runtime in Cinema mode, so source hashes and Base geometry are unchanged.
- The Cinema pass curves skin and garment edges and interpolates the existing joint weights, texture coordinates and face shapes. Triangle counts from the shipped rigs are 119,528 for Ira, 111,363 for her father, 50,650 for the guard, 45,523 for the shopkeeper and 39,665 / 47,164 for the two students. Headless mesh checks passed. Close-up visual review and frame-time comparison remain pending.
- 90 Node tests and 192 Python tests passed. The browser SDK paths were checked against the hosted files. Google sign-in and cloud save behavior have only been tested with a mock account.

## 28 December 2026, movement and city integration

- The shared chapter checks cover the guide, autos, doors and direct scene requests. The city guide tracks seven chapters across thirteen stops. Station Road connects Coaching Street to the house, site, junkyard, office, hall, station and news studio. After the exam, the last two locations are available for exploration. The ending and the person in the bag remain undecided.
- WASD moves, drag or arrows steer, Shift sneaks, Space jumps or vaults, V switches views and E interacts. F starts the guard conversation in reach. N advances the night and exam sequences at the desk and seat 15. The guide and the world arrow direct the player to the next task. Manual saves retain the road entrance and unfinished walk to meet Ira.
- Kabir currently uses a recoloured student with a backpack until the teammate's original rig arrives. The player layers assisted vaults, small climbs, landing, crouch and hand movement on the shipped skeleton. The six rooftop garment groups and clips move along the line. Baked shadows stay fixed. The close camera now checks the actual moving mesh.
- Sourcing began in the local library at C:/dev/karm-assets and the user's Desktop resources. The Quaternius locomotion clips and [Mixamo](https://helpx.adobe.com/creative-cloud/help/animate-characters-mixamo.html) use different rigs. [Fab traversal](https://www.fab.com/listings/1b38ac26-45ed-428d-8b5f-bbe2c3f8117d) also lacked the exact runtime contacts. The [rooftop reuse review](../qa/rooftop-reuse.md) compares local assets and Sketchfab alternatives. We kept the original garment geometry and animated its existing vertices. The [road](../qa/road/README.md) and [studio](../qa/studio/README.md) reports cover source searches and model edits. The credits and hashes for the auto, footsteps, fabric, impacts, city recordings and new guide and loading art are in assets.json.
- [Playtest route and controls](PLAYTEST.md). 138 JavaScript and 250 Python tests passed on the integration snapshot. CPU checks replayed all three stealth missions with the new motor. Following the directions from spawn reached the five story prompts and each of the eight road gates from the crossing.
- Hidden Electron runs exercised classroom movement, jumps, the guide, both approaches to Ira, both laundry lines, a site vault, the guard prompt, study night and the exam. The door test placed the player at each entrance, used E in both directions and verified the road coordinates on return. See `qa/station-door-results.log`. Setting the SVG lens URL before attaching the image resolved the Electron error. The desktop launcher now applies a script policy for the packaged page. These checks used software rendering, with intermediate exports for Station Road and the platform. Final exports, the revised shirt and package verification remain pending. No sign-in, deployment or purchase.

## Evening of 28 December

- Ten Mixamo characters fitted to roles (`tools/mixamo_cast.py`, `src/characters.js`). Not placed in scenes yet; the user approves that. Raw files are in `C:/dev/karm-assets/people/mixamo-characters`.
- Characters screen added to the pause menu (`src/cast-menu.js`).
- Website is a scroll walkthrough: street, coaching doors, classroom, exam office. Rebuild frames with `tools/walkthrough.py` then `tools/walkthrough_pack.py`. Published to karm-kaand.vercel.app on 28 December with the user's approval.
- Google sign-in is coded and waits for a Firebase project (`docs/PLAYER_SAVES.md`).
- `docs/story/` holds the writer pack, one file per chapter, zipped as `docs/story/pack-sent-to-writer.zip`. Chapter 8 is open.
- Old builds and the unused face study were deleted.

## Joined places · 29 December 2026

- Coaching Street and Kabir's lane are one walkable place, with no loading. So are Station Road and the railway platform.
- The junkyard has a gap in its east fence with stairs. After the junkyard mission they lead to the third floor of the unfinished building and back: a short dark cut with footsteps instead of a loading card.
- Walked with real keys in both directions. The user still has to review each one.
- Waiting for the Codex limit: bazaar rebuild, facade kit, effects in every place. Briefs are in `qa/bazaar`, `qa/facades` and `qa/graphics`. Ira from the Amber model is also queued (`qa/ira-amber`): the user has the maker's direct permission; file the written copy before a public release.
