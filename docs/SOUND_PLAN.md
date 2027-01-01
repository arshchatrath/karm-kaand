# Karm Kaand sound plan

Scope is the five chapters in [the final script](story/SCRIPT.md) plus playable locations and route variants. I read the code and measured decoded audio. I did not judge anything by ear or run the game.

**Inventory** · **193 needed, 123 with existing playback, 66 with a source candidate, and four still missing a source or essential layer.** There are **81 downloaded files** and **113 shipped audio files** (99 dialogue, 12 movement/Foley, two ambience). A cue can use several files, and a file can cover several cues. Each numbered row counts once, plus each of the 99 voice IDs.

- **E** · Existing playback, with weak or legacy-only implementations marked in the row.
- **D** · A downloaded or reusable local candidate covers the missing playback. Editing and implementation remain.
- **M** · A suitable source or an essential layer remains missing.

## Rules for every cue

Align the weight transient with the first frame the object stops, with crack at fracture and grit after contact. The table specifies material, layers and event timing. References to a scene or state transition identify proposed hook points where the physical contact is unstaged. A 5 ms lead measurement below helps find the trim point and does not identify the exact audible transient. Keep authored sounds tied to animation and state so pause, skip, retries and reduced motion do not double-trigger.

Cue levels are starting **mixed sample peaks in dBFS** after gain and layering. Bed levels are **RMS dBFS**. Start normal dialogue around −20 to −18 LUFS short-term where measurable and around −9 dBFS peak, with whispers and off-mic dialogue lower. Leave overall headroom and use a −1 dBTP final ceiling. A quiet click and a story impact should have clearly different levels.

Use the listed quiet bed continuously under each scene unless staging explicitly calls for silence. Build one bed from the named layers, crossfade the loop ends over 0.5–2 s, and fade between places over 0.6–1.2 s. Duck beds during foreground dialogue. Avoid obvious repeated horns, phrases, or peaks. Shipped road/rail already have 3 s overlaps baked into the files. [Asset manifest](assets.json)

Unlock every cue from the first trusted mouse, touch or keyboard activation and retry failed resumes on the next gesture. Share the saved Sound setting across music, voice, ambience and effects. Browser behavior depends on activation and media type. [MDN autoplay guide](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Autoplay) · [MDN user activation](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/User_activation)

| Current audio path | Static gesture and lifetime check |
| --- | --- |
| Dream/date, src/film-sound.js | Dream awaits Start then calls unlock at dream.js:380–386. Date calls unlock after a 350 ms fade at date-stage.js:189–195. The helper checks running state immediately after resume and drops the cue if resume is pending. Resume rejection has no handler. Film effects have no shared mute. Dream closes its context. Date closes the cinematic but does not call sound.close(). |
| Footsteps/city ambience | footsteps.js:37–73 and city-ambience.js:74–93 listen to trusted, non-repeated keydown, mouse pointerdown and pointerup, honor prior activation and can retry. Contacts before decode are silent. Main Sound toggle controls both. Test actual mobile touch activation. |
| Mission cues/switches | scene-sound.js:12–29 unlocks only once on keydown. Pointer-only play can miss all cues and a failed first resume has no retry. switches.js:29–50 resumes in the switch action with its own context and honors mute. |
| Dialogue | dialogue.js:19–39 uses local HTMLAudio, suppresses rejected play, and has no activation retry. main.js:315–321 wires the city Sound setting to voices. Dream opens before that menu is mounted, which can bypass a saved Sound-off state. |

## Ambience beds

Connected play assigns the audio host to street (main.js:161–172,275–278) and never updates it from here() (main.js:248,594–609). Road and platform are the only city-ambience.js keys. The street host can prevent those beds from playing when the player reaches them. In standalone scenes both are supported. city-ambience.js:49–68 fades in over 350 ms, loops the decoded buffer and stops immediately. main.js:852–856 stops beds for all modals, including cinema and phone. Use the existing region/floor change to select the profile and use modal-specific ducking.

| ID | Place and audible layers | Timing anchor and candidate | RMS |
| --- | --- | --- | --- |
| B01 D | Dream bedroom · metal fan motor, blades and wood room resonance | Start while black at Start. Pull back when phoneView appears (dream.js:388–391). Mumbai fan middle or fan hum WAV. | −37 |
| B02 D | Dream corridor/mirror · plaster room air and diffuse paper | fromBlack(1500) at dream.js:414. Fade for empty chair at :453, trace under D070. Filtered room-tone WAV. | −42 |
| B03 D | Black picture stage · near-dead air, faint cloth/wood resonance | runRenderLoop(show) at dream.js:616, dip at impact and fade at BLACK at :611. Room tone kept very low. | −46 |
| B04 D | Coaching classrooms · air, fan and faint adult activity | Classroom entry in coaching-access.js. Room tone and fan WAV, a trace of filtered crowd. | −37 |
| B05 D | Coaching stairs/corridors · air in concrete shaft, filtered street | Change on floor/stairs name at coaching-access.js:68. Room tone and filtered road. | −38 |
| B06 D | Coaching street/Upper Lane · tyres, outdoor air and indistinct voices | here() is street and upper lane test at main.js:790–792. Mix road.ogg and low India crowd. | −34 |
| B07 D | Chai Point · adult walla, filtered road, metal and ceramic | Enter near TABLE (date-stage.js:16). Keep through stage.open/close, duck 6–9 dB on C062. India crowd or café murmur plus road. | −32 |
| B08 D | PG/basti day lane and room · voices and traffic outside, fan/cooler and room air inside | Cross home threshold at main.js:297–302. Filtered road/crowd and fan WAV. | −36 lane / −40 room |
| B09 D | PG/basti night lane and room · insect/traffic wash, close room air indoors | Night phase at main.js:187 and home boundary. Quiet-city-night, night insects and fan. | −40 lane / −43 room |
| B10 D | Coaching roofs · parapet wind, far traffic and laundry | Rooftop entry and continue through film start at main.js:504–510. Wind, filtered road, sparse fabric. | −38 |
| B11 D | Ira lane/courtyard · light traffic and air against plaster | At house region entry, fade behind the window at house-story.js:155–156. Road by day, night-city by night. | −39 |
| B12 D | Ira living/dining room · ceiling fan, room air, filtered lane | Enter door. Hold across day visit at main.js:526–530. Fan/room-tone WAVs. | −39 |
| B13 D | Rao study at night · ceiling fan, filtered house and low air | Cross window at house-story.js:156. Fan WAV or steady Mumbai fan section. Chair is separate. | −39 |
| B14 D | Junkyard open · air, traffic beyond sheet metal and sparse rattle | here() is junkyard. Continue through offer. Night-city and rubberduck metal. | −37 |
| B15 D | Shamsher room · filtered yard, air inside tin walls and low motor | Room threshold in handoff/deal/map. Current dialog hook is main.js:549–557. Room tone plus machine loop. | −42 |
| B16 D | Unfinished building · wind through slab openings, distant road, night insects | Site entry main.js:610. Soften when sheltered, keep through retry. Wind/night-city. Construction-site loop only if the activity fits. | −40 |
| B17 D | Office/records · air and fluorescent/vent hum | Office region at main.js:610. Soften through cabin openings and keep copier separate. Room tone and machine loop. | −41 |
| B18 D | Exam hall · fan air, paper sounds and muted adult movement | mountExamMorning hall and montage t=6. Fan and room tone plus sparse paper. | −39 |
| B19 E | Station/Kabadi Road · road traffic between buildings | road.ogg at gain .24 (−12.4 dB), standalone key 'road'. Extend trigger to here() and Kabadi boundary. | −34 |
| B20 E | Railway platform · diesel idle and metal resonance | platform.ogg at .30 (−10.5 dB), standalone key 'platform'. Add distinct low adult crowd away from engine. | −37 |
| B21 D | Darpan studio/newsroom · HVAC, indistinct adult walla, desk rustle | Studio entry and TV cut at montage t=14. Room tone and café murmur, filtered under anchor. | −41 |
| B22 D | Auto interior · vehicle body, road hiss and motor | Fade as rideCar is assigned at main.js:383–388 and fade back in arrive(). Three-wheeler set plus filtered highway texture. | −36 |

## Shared Foley, UI and traversal

Use the active place bed above. Cut individual footsteps from longer sources. Keep footsteps under film dialogue and give remote actors a lower positional level.

| ID | Material and layers | Timing and source | Peak |
| --- | --- | --- | --- |
| F01 E | Rubber sole on concrete/asphalt · heel, toe and grit | footsteps.js:104–131 half-stride contact after player.js:153 updates stride from the animation when stepping. Outdoor variations, .11–.32 linear before crouch/jitter. Use the actual floor material when it differs from scene default. | −23 walk / −17 sprint |
| F02 E | Foam sole on rug · heel body and fibre drag | Same contact threshold. interior-1…3.ogg are carpet samples used in every interior. house-story.js:100–102 rug/tile noise differs from playback. Use the rug bounds to muffle only those contacts. | −31 |
| F03 E | Sole on gravel/brick · weight, crunch and stone slip | rubble-1…3.wav at stride contacts in standalone site/junkyard. Joined world audio host is street. Use the actual ground at contact. | −22 |
| F04 D | Rubber sole on granite/ceramic · sharp heel and small sole squeak | F01 contact across tile floors including house/office/coaching. Trim footsteps-tile.ogg or soft-shoes-tile.ogg. Dream is C04. | −23 |
| F05 D | Shoe on timber/stair · heel, plank resonance and grain | F01 on wood. Use sfx100v2_footstep_wood_01…03. Dark stairs at main.js:346 play five generic steps .350/.680/1.010/1.340/1.670 s after dark cut. Route by tread material. | −24 |
| F06 D | Rubber on metal steps/grate · toe, steel ring and tiny rattle | F01 at actual steel contact, layer short concrete step with impactMetal_medium_000.ogg or metal_06.ogg. | −22 |
| F07 D | Shoe in soil/puddle · weight plus grit or water slap | F01 at actual wet or soil contact. Lane pool bounds in place.js:44. Use splash_01.ogg or rubble. | −24 |
| F08 E | Landing · body thump, shoe on the current floor | footsteps.js:106–131 watches landing rise and layers surface .16–.28 and impact .12–.26 before jitter. Check first frame locomotion.js:82 finish() settles and avoid repeats. | −15 standing / −20 crouched |
| F09 E | Cotton swish and hand/boot on ledge · cloth, palm tap and toe scuff | footsteps.js:110–135 fires fabric on reach/crouch and climb phase .25 with .29 s cooldown. Gains .17/.105. Add grip/toe at actual contacts using F04/F08 materials. | −27 fabric / −21 grip |
| F10 D | Guard/NPC shoes on local floor · heel, sole and local reflection | mission.js:233–242 tracks patrol motion and animation speed. Fire once per planted foot. Same approach for moving background/date actors. Reuse F01–F06. | −27 near / −36 far |
| F11 D | Knuckle against timber or sheet door · impulse and panel resonance | doors.js run() after the doorMood check, before await reveal. Use wood_hit and thin metal as needed. | −19 |
| F12 D | Door wood/steel, hinge and latch · breakaway click, hinge, closing stop | resident-door.js:126,132 animates open/close for 360/330 ms. Stop transient at first t=1. For portal-only transitions use main.js:337,347 boundary/black. Rubberduck door_open, door_close and wood_close. | −22 hinge / −16 stop |
| F13 D | Key in lock, bolt, gate/shutter · teeth, turn and sheet vibration | First bolt movement and frame stop when visible. Closest hooks are the day visit and portal transitions (main.js:330–337). Rubberduck key_open and metal. | −22 key / −18 bolt |
| F14 E | Wall switch · plastic contact and spring | switches.js:85–91 calls click.play after apply. Existing 40 ms synthesized click, .12 gain. Rubberduck switch_01/02 are alternates. | −27 |
| F15 D | Auto engine and exhaust · start, idle, throttle, deceleration, tyre motion | main.js:381–388 rideCar and arrive(), plus world-ride.js movement. Five auto-rickshaw previews cover start/idle/rev, pull-away, pass, body rattles and gravel. Shape throttle and stop from route speed. | −26 idle / −20 close pass |
| F16 D | UI and phone glass/plastic tap · short click, accepted confirm, back | Dream already taps at dream.js:396,399,634. Hook accepted change at story.js:287–328 and menu/map/guide/ride/dialogue buttons. Kenney click/select/confirmation. Skip hover/focus. | −32 tap / −26 confirm |
| F17 D | Objective/hold completion · soft plastic/wood tick and low confirm | mission.js:310 progress increases and :327–329 first completed frame. Apply the same to free-roam objective changes in main.js. Fire on commitment only. Kenney click/confirmation. | −27 update / −22 complete |
| F18 D | Caught screen and retry · body blow, dry crack, short tail and quiet confirmation | First catch at mission.js:316–321, stamp at :244–246 (0.42 s later or immediate in reduced motion), reset at :271–277. Use landing.ogg plus wood/stone. On close timestamps use one impact. Date is C15. | −10 caught / −28 retry |
| F19 D | Free-play phone · motor, glass/case and furniture resonance | story.js:298–321 accepted fresh guard call or match/text. Do not replay on opening history. phone-short-vibration.ogg, with muted wood tap if on table. | −24 handheld / −19 tabletop |
| F20 D | PG backpack and seat · cloth strap, buckle and wood creak | home-actions.js:71–90 wear/stow and seat contact/settle poses. Existing fabric, wood_squeak and light metal. | −25 |
| F21 M | Platform train movement/PA · brake and wheel metal plus fictional adult announcement | place.js:334 platform/board. Cue on departure/arrival state if animated. Current steady engine bed only. A Shinkansen brake reference is available for mechanical texture but has a mismatched train and locale. Need a local-style rolling/braking source and fictional PA if staged. | −23 brakes / −27 PA |
| F22 M | Background adult voices · locational Hindi walla or short barks | Fire when an actor begins speaking or visibly reacts. Current cast, talk.js and several mission text barks are silent. Use generic crowd for texture and record intelligible lines separately if desired. | −29 near / −37 far |

## Chapter 1 · Ek Sach Do

### Dream timing

After Start and without skips, the first buzz starts at **0.70 s** under black. The fade begins at **1.80 s** and lasts 1.60 s. The second buzz starts at **4.20 s** just before showing Manu's message (dream.js:380–393). Each buzz schedules two 240 ms bursts at offsets 0 and 330 ms. D010 is requested at **5.80 s**, with 35 ms below threshold at the start of its 2.08 s file. Tap effects fire in the same function as each text mutation (130 ms type / 70 ms delete).

The CSS cursor begins animating when the phone is inserted (dream.css:21–23). The heart interval starts after typing 38 and its final 130 ms hold (dream.js:396–403). The periods both equal 1.05 s, but their start phases are independent. The heart runs during the Mock 3 silence and stops after D070 at dream.js:475. Start the first lub and cursor pulse from the same clock and fade to silence at Mock 3.

Picture time u starts in push() with a 50 ms maximum render step (dream.js:561–565). Walk-in is **0.30–1.90 s**, grip starts **1.75 s**, reaches full **2.20 s** and releases at **7.70 s**. D080 starts at **2.35 s** plus playback overhead and crosses the file threshold 80 ms later. The 1.84 s clip ends nominally by **4.19 s**, with both early scrape attacks beneath it. [Picture motion](../src/dream-push.js) · [Dream events](../src/dream.js)

| Motion | Local time and current sync |
| --- | --- |
| Five heaves | Start at 2.30/3.50/4.75/5.75/7.00 s, stop translation at 3.10/4.35/5.35/6.65/7.70 s. Current 1.50 s grinds overlap their neighbors by .30/.25/.50/.25 s and overlap the release by .80 s. Corner roll drops back over .30 s. Reduced motion uses a smooth slide without roll while the full-length grinds still fire. |
| Second jolt and break | Cords cut at **4.35 s**. After **0.52 s** the frame is still 0.50 m up when smash fires and 38 shards spawn (**≈4.87 s**). The main frame reaches its 0.04 m stop at the first normalized t >= 1/2.4 in the 1.25 s follow-up (**≈5.39 s**). That is the hard thud target, about 0.52 s after the current blast. Crack can stay at the visible fracture. Each shard gets its own first floor clamp at y < .012. No contact cue currently plays there. |
| Release/black | Release at 7.70 s, slide settles at **9.10 s**, and BLACK fires at **9.30 s**. Current slide noise ends at 9.20 s. Fade according to velocity and keep the final settle or black cut clear. Hinge begins after the voice/break promises and a 260 ms fade. |

Times are simulation targets. Separate render updates, skip input and playback startup can move wall-clock onset. Footsteps and shard contacts need replay checking at low FPS and with reduced motion.

| ID | Scene and layers | Timing and source | Peak |
| --- | --- | --- | --- |
| C01 E | Phone on wood · motor, case rattle and tabletop resonance | dream.js:386,390 synth buzz. Use phone-on-wood, remove 90 ms lead and limit second onset to message. | −18 |
| C02 E | Finger on touch glass · tap and slightly drier delete | dream.js:396,399 actual text changes, using short synth noise. | −32 |
| C03 E | Chest pulse · lub/dub and close body resonance | dream.js:402,475 vs CSS cursor. Existing gains .40/.28. Match visual clock and try heartbeat WAV or shorten existing tones. | −23 / −18 at reveal |
| C04 E | Soles on dream granite/picture stage · transient and room reflection | dream.js:430 fires every .66 m, no foot-phase check. Girl at :594 crosses half walk-loop distance. Same 90 ms synth used for both. Try dry tile and floor-appropriate reflection. | −25 Kabir / −22 girl |
| C05 D | Hanging marksheets · paper swish, cord tension and wood tick | Trigger nearest pronounced swing at dream.js:434–445. Rubberduck paper and wood_squeak, fade for Mock 3. | −34 |
| C06 D | Dupatta/cotton, palm on panel · fabric, palm tick and exertion | At walk/grip thresholds dream.js:584,595–602 and actual first palms touch. Use shipped fabric and muted wood. D080 supplies exertion, record more only if staging calls for it. | −27 palm / −30 fabric |
| C07 E | Panel edge on grit · grind, low vibration and gravel tail | Synth at HEAVE_STARTS (dream.js:606). Shape to each heave. Chair-on-patio candidate for grit plus rubberduck wood/stone. | −15 |
| C08 D | Panel corner stops · wood/stone blow, crack and grit | Each motion stop in dream-push.js:17–22. Alter for steady reduced-motion slide. Landing, wood hit and stone chips. | −13 strongest / −20 regular |
| C09 D | Falling 38 · cord snap, paper flutter, wood fracture | Cord disable at dream.js:499, crack at :506–513. Paper/cloth plus wood_cracking or wood_breaking. | −23 release / −15 fracture |
| C10 D | 38 hits granite · low blow, wood crack and scattered paper/wood | Body stop and first shard clamp at dream.js:515–523. Landing, wood falls and sparse stone/paper. Glass only if glazing appears. | −9 body / −23 debris |
| C11 E | Picture slide · dry drag then the last grit tick | LET_GO at dream.js:610, current generic heave scrape. Tail off by slide settle. | −17 |
| C12 E | Hinge send/receive · fingertip tap and case vibration | dream.js:634–640 tap on send and buzz before Ira bubble. Single short pulse candidate. | −32 send / −25 receive |
| C13 D | Date sit/phone set down and tea service · chair weight, phone case, ceramic and liquid | Kabir's seat/phone are already posed at date-stage.js:196–199. Add Foley at physical sit/flip/cup contacts if staged. Dishes, pot, water splash and muted wood. | −24 phone / −22 tea / −20 chair |
| C14 E | Ira chair on pavement · leg drag, floor grit and stop tick | date-stage.js:229–233 uses dream scrape while seating, reused at :269,284 after walking starts. Use patio chair segments and stop tick matched to leg movement. | −17 drag / −23 stop |
| C15 D | Cup stop/Shak/failure · ceramic friction and touch, small UI click and failure stamp | Duck B07 and stop cup at C062, Shak increase at ira-meet.js:198–202 and failed card reveal after C097 at :190–194. Dishes, select and F18 tail. | −27 meter / −18 cup / −11 stamp |
| C16 E | Mummy call/SMS · long case cadence, pickup cutoff and short SMS | date-stage.js:245–258 has one short buzz for calling and no SMS cue. Start when call displays, stop on pick/ignore, play SMS on actual message. Phone-on-wood and short buzz. | −19 call / −24 SMS |
| C17 E | Two phones · stereo-spaced case vibration on one table | date-stage.js:250–254 updates both screens but plays one synth buzz. Start both in same render update, vary texture and check summed level. | −17 combined |
| C18 D | Ira enters/leaves/picks up phone · rubber on paving, cloth and hand on case | date-stage.js:216–226,263–275 walk contacts and visible pickup if staged. Existing outdoor/fabric, muted phone tap. | −25 step / −29 case |

## Chapter 2 · Kal Shaam Chhat Pe

Use B05 on the ascent, B10 under RF010–RF120, B08 at the PG, B11 outside Ira's house and B12 inside.

| ID | Material and layers | Timing and source | Peak |
| --- | --- | --- | --- |
| C19 D | Rooftop route and help-up · concrete grit, palm, cotton, boot stop and seated cloth | Follow first RF conversation to slab. Anchor Kabir's contact to locomotion finish(), Ira's separate palm/boot/sit contacts to the staged lift. Current main.js:504–510 triggers the meeting when the player reaches the slab floor and is no longer busy. No separate sound hook for Haath do. Reuse outdoor, landing, fabric and tile. | −21 grip / −16 landing / −27 sit |
| C20 D | Papers on roof and PG desk · folded sheet, red plastic pen, pen cap and cloth | Paper handling on first RF reveal and RF120, then PG pickup at visible handlift or objective collection. Current roof-film.js:25–49 only stages shots/poses. Use paper variants, pen-writing and quiet switch. | −27 fold / −24 pen |
| C21 D | Ira's front door, dining table papers and pen · timber latch, ceramic/chair, paper/wood and ballpoint | Day Sit with Ira invokes playScene at main.js:526–530. Add F12 at door open, chair contact into dining shot, first circle stroke at IH030, paper tug at IH030–050. Paper, pen-writing, dishes and wood. Shamsher's lock at IH060 uses F13 at key turn, panned across lane. | −19 door / −25 chair / −28 pen/paper |

## Chapter 3 · Bag Ke Badle Naksha

Use B14/B15 around the offer, bag reveal and deal. Use B16 inside the site with F03/F08/F10. Cues that affect detection should follow the gameplay state exactly.

| ID | Material and layers | Timing and source | Peak |
| --- | --- | --- | --- |
| C22 D | Offer · steps in gravel, zip pull against cloth, adult breath/chuckle | First playScene offer draw at main.js:559–560 follows the interaction. Add contacts during following only if animated, bag fidget at JY036/JY037 and breath after JY110. Existing rubble/fabric and the zip preview. JY speech is separate. | −26 steps / −28 fidget |
| C23 D | Site camera/drone and scan · local mechanical vibration and air | Tie motor to actual guard light/drone motion if the source is visible. den.js:74 is the existing exposure threshold. The beam itself can be silent. Use drone-rotor-idle for a visible rotor and a short machine-motor layer for a moving camera. | −34 motor / −25 rise |
| C24 D | Sports bag on cart and on floor · canvas slap, soft weight, steel tray and loose fittings | At main.js:617 bag pickup pose, then first cart placement in den.js:228–232 or missions.js:76–78. Set down on contact frame and release handle for handoff. Existing fabric/landing, rubberduck metal/wood. | −16 load / −20 release |
| C25 D | Cart movement and stop · rubber roll, metal axle, wheel rattle and stop | den.js:126–153 already measures moving/slow/rattle. Run a local loop only while rolling and scale metal chatter to the same inputs. At physical stop cut roll and add little axle knock. Tow pose in missions.js:44–78. Cart-rubber-wheels preview plus metal. | −26 slow / −17 rough / −21 stop |
| C26 D | Handoff photo · plastic phone press and small shutter | Current main.js:553 handoff dialogue and two-choice scene has no shutter animation callback. Sync to first photo capture as cart crosses doorway, then short case rotation at JY290. Use quiet click or isolated camera-shutter preview. Audition a small phone-like click. | −27 |
| C27 D | Bag stirs and zip opens/closes · nylon, metal teeth, tab stop | At handle release add one fabric movement just before BG010, then zip on completed reveal (den.js:197–208 legacy) or proposed reveal in main.js:554–557. Normal connected play runs generic dialogue and skips the legacy 550 ms hold. Zip closed or timeout gets a tail stop on actual closing. Leave-open gets cloth only. Mildly Useless zipper or OwlStorm bag zip. | −20 zip / −23 tab / −27 movement |
| C28 M | Score cue leading into BG010, then cut | Script at handoff calls “Cut the music” when bag moves. No score or score bus in this checkout. If keeping that cue, supply an original restrained tone/stem and stop on first bag motion, preserving B15 underneath. | −31 RMS before cut |
| C29 D | Deal mic and phone handling · small device on wood, fingertip on glass, sleeve | PlayScene newDeal at main.js:537–544. Device lands after JY250, phone rotates at JY290, mic lifts before/at JY300. Rubberduck wood, light metal, switch and existing fabric. | −24 mic / −30 glass |

## Chapter 4 · Aaj Raat

Use B11 through the climb, B13 for the window/study, B14/B15 for the map. No real security procedures are needed for any cue.

| ID | Material and layers | Timing and source | Peak |
| --- | --- | --- | --- |
| C30 D | Wall/window entry · hand on plaster, sole on masonry, cloth and shoulder on tile | Align to first stable grip, roll contact and landing of nightHouseStory wall/study objectives (house-story.js:128–132). locomotion.js:263–278 supplies tuck/set-down progression. Combine F04/F08/F09 and stone. | −22 grip / −18 roll |
| C31 E | Interior chair · feet on tile/wood, distant drag and room response | nightHouseStory at house-story.js:156 emits chair every eligible update in the window zone, because stealth.js:125–128 clears cue before each advance and mission.js:309 dispatches it. 0.60 s oscillator with no debounce. Fire once per successful entry. Isolate and occlude chair-on-patio or use wood squeak. | −31 |
| C32 E | Legacy house snore · adult inhale/exhale and room reflection | house-story.js:111 on snoring rising edge in legacy play. scene-sound.js uses 1.2 s triangle. For legacy fidelity record a soft human breath or use neutral room bed until an approved source. | −33 |
| C33 D | Mic placement · plastic/metal wobble on wood, paper tear, paper wedged and final contact | house-mic.js:86–91 already drives wobble until planted. Fire at light successive taps then final settle when progress increments and the tear at first corner separation. MH010 plays from main.js:618. Paper-tear WAV, light metal and wood hit. | −22 wobble / −19 tear / −24 settle |
| C34 D | Climb/descent slip · sole or sleeve on plaster and stone, quick switch, grit | At actual slip event or first caught edge in house-story.js:143–149, separately from the scan. Add light-on click only when the light actually appears. Current catch has no slip-specific sound. Rubberduck stones, chair texture, fabric, switch. | −15 slip / −26 light |
| C35 D | Window escape · frame scuff, cloth and two soles settle in lane | house-story.js:131–132 window and leave thresholds, land at locomotion.finish and commit only when leave objective changes. Fabric and tile/rubble plus landing. | −23 window / −17 lane |
| C36 D | Chai/map handoff · cup sliding on table, fold and paper crease | main.js:550 mapTalk dialogue. Cup stops after MP010–030, paper opens on MP040 and folds just after MP080. Phone on table can share C29. Dishes and rubberduck paper variants. | −23 cup / −25 paper |

## Chapter 5 · Wahi Sawaal

Use B17 in the office and B09, B18, B06, B21, B11 in montage order. F10/F18 accompany actual guard movements and catch/retry. Distinct legacy cues below are reached only with the legacy office rules (missions.js:19,32–35).

| ID | Material and layers | Timing and source | Peak |
| --- | --- | --- | --- |
| C37 D | Envelope/paper in cabin and return · paper sleeve, desk edge and knock | Play on main.js:617 paper/return pickup gesture, end of insert when original stops, then quiet fabric as Kabir hides. Rubberduck paper/wood and shipped fabric. | −24 pick / −23 return |
| C38 E | Photocopier · button, motor, rollers, tray and paper stop | office-story.js:75–77 uses a 1.45 s oscillator on first legacy copy state. Normal officeWorldStory lacks this cue. In world play add drive at copy hold start, release paper on accepted photocopier progress in main.js:617, tie sequence to actual duration. Use copy-machine.ogg preview (CC BY 4.0), with 230 ms lead to trim. | −17 start / −21 motor / −23 sheet |
| C39 D | Rao approach and register · shoe on tile, sleeve, pen on paper and door stop | office-story.js:124–133 changes from footsteps to register at waiting >1.8, then signed >4 s. Add shoes when waiting begins, pen at first mark/overlay, steps away and latch at signed transition. Main route is text/UI until staged. Tile, pen-writing and door. | −24 step / −27 pen / −23 exit |
| C40 E | Legacy office rat/pen stand · claws/squeak, stand hit and loose pens | office-story.js:37–55 on reach and accepted Q stages. Last action plays synthesized drawer in place of falling stand. Use rat-squeak, then metal and paper for falling stand. | −30 squeak / −17 stand |
| C41 E | Legacy drawer/chair/light distractions · metal slide, castor rumble and plastic switch | office-story.js:84–89 first accepted distraction. Chair and drawer have oscillator cues. The blink is silent. Add F14 for blink, rubberduck door/metal or chair-on-patio as source layers. | −17 slam / −24 roll / −27 switch |
| C42 D | Study-night cut and copy lands · soles, paper on wood, pen, room/cooler | story-fall.js:5 and first draw t=0. Montage is a still, so use one timed paper landing at the described cut. Paper/wood and pen-writing. Legacy exam-morning.js pages have no effect playback. | −19 copy / −28 pen |
| C43 D | Exam · booklet and pen on paper, subdued wood desks and adult activity | story-fall.js:6, draw t=6. Cue at match cut then start first pen stroke. Legacy hall on Next at exam-morning.js. Pen-writing, paper and room tone. | −26 |
| C44 D | Result and news · glass tap, confirmation pulse, then distinct story alert | story-fall.js:7 starts result at t=10. If news overlay is staged, accent its first appearance before t=14 TV cut. Use Kenney confirm plus short vibration, no victory fanfare specified. | −24 load / −16 alert |
| C45 E | News and arrest · TV speaker band, adult street wash, fictional emergency siren and soles | story-fall.js:8 starts END005 at t=14. Legacy results triggers a 1.8 s synthesized siren at main.js:410. Normal montage uses voice only. Use filter and short room early reflections for TV, trim distant-siren to relevant swell in arrest shot. | −27 bed / −21 siren |
| C46 D | Ira door and call · paper lifted/taped near wood, phone motor and pickup | story-fall.js:9 draws repaired paper at t=20, then t=25 switches to END010 with header Incoming call. Add ring/short buzz before first voiced phoneme when display lights. Stop on the answer state. Paper and phone-short-vibration. | −27 paper / −17 ring |
| C47 M | Final breath and black · short adult inhale, below speech | story-fall.js:51–56 draws final choice at t=30 and only captions “Kabir takes a breath.” Record a matched Kabir inhale and end it before endTitle() cuts to black. Both reply choices remain text and lead to 1.8 s silence. | −27 breath |
| C48 D | Post-credits phone · one short motor buzz in black | story-fall.js:29–35 postCredits() sets text immediately with no sound. Play a single buzz at same entry, reveal text right after attack, both zip outcomes share it. Use short phone preview or one pulse of film buzz. | −19 |
| C49 D | Legacy exam start/end bells · metal strike, wall resonance and room decay | Trigger first accepted transition into “Ghanti” and the final “Bell” beat in exam-morning.js:29–37,106–109. rubberduck bell_01 and bell_02. Reduce bell_01 gain before editing because its decoded peak reads +0.03 dBFS. | −12 opening / −16 pens down |
| C50 D | Legacy results celebration · flowers/fabric against shirt, photo click, low adult applause or walla | At epilogue.js:7–10 garland settles and accepted photo pose, wired from main.js:404–410 onAdvance. Use paper/fabric for garland, a short glass-shaped finger click and crowd at a low level. Caller uses F19 and sirens use C45. | −26 garland / −27 photo / −24 crowd |

Legacy study cards in exam-morning.js:13–25 call for Manu's knock, mattress/paper movement, a half-open wooden door, a phone flip and page turns. Reuse F11, F12, F19, C13 and C42 on the successive accepted actions. The legacy call at epilogue.js:36–44 also calls for a speaker click just before Papa's existing text-only beat. Use F16 there, and use C45/C46 for the legacy studio gate/call transitions. Additional spoken lines in the older routes are outside the final script's 99 voice IDs, with the need for intelligible legacy lines grouped in F22.

## Voiced dialogue

The 99 unique script cue IDs match the 99 captions and 99 shipped files one for one. public/dialogue contains mono Opus assets (24 kHz PCM reported by libsndfile for the measured clips, 48 kHz Opus clock reported by ffprobe). The project also stores the approved source takes and private auditions under audio/. tools/pack_dialogue.py packs local source takes, and playVoice serves local files. Count the 99 game clips once. Phone chats and silent reply options remain text.

| Scene | IDs and count | Voice timing, treatment and starting peak |
| --- | --- | --- |
| Dream phone, marks, mirror and picture | D010–D080, 8 | dream.js:394 D010 after notification hold, then first walkthrough thresholds at z > 2/5.1/8.2/11.3/14.4 queue D020/D030/D040/D050/D060 at :433–436. D070 after 2.6 s mirror hold at :469–470. D080 on grip + .60 s at :607. Use close voice for Kabir, light corridor reflections for memories, dry forward exertion for D080. −9 dialogue, −14 D070, −12 D080. |
| Chai Point | C010–C160 including branch IDs, 35 | ira-meet.js:125–132 requests each displayed line and callee based on the accepted choice. Plate/cup and stall duck on C062, C080–083 start only after answer, C097 before failed card and C100 follows both phones. Dry table conversation around −9, handset-filtered Mummy around −12 and failed line −12. |
| Sunset roof | RF010–RF120, 12 | ira-meet.js uses first rooftop conversation and resumes at slab under roof-film.js:25–49. Play each line on its caption, use outdoor reflections and B10. −9 regular / −12 quiet. |
| Ira day visit | IH010–IH060, 6 | main.js:530 → story-scenes.js:25–29 on each caption. Light dining-room reflection and filtered open doorway. −9 inside / −11 doorway. |
| Offer, handoff and new deal | JY010–JY300, 21 | main.js:537–560 → story-scenes.js:25–29. Outdoor/room tone according to position, drier JY260 and gentle JY290. −9 regular / −12 subdued. |
| Bag reveal | BG010–BG050, 5 | Connected main.js:553–557 → story-scenes.js. BG010 to start after bag moves. Band-limit through canvas and ease filter on partial opening, then small room reflections in B15. Legacy den.js uses text/hold route. −15 muffled / −11 opened. |
| Night study | MH010, 1 | main.js:618 after successful placement. Whisper starts 155 ms into clip. Leave that onset against the final mic settle. Short study reflection. −15. |
| Map | MP010–MP080, 8 | main.js:550 → story-scenes.js:25–29. First low breath with cup slide, foreground lines over B15. −10 Kabir / −9 Shamsher. |
| Final montage and call | END005/010/020, 3 | story-fall.js:5–11,50–68 puts END005 at 14 s, END010 at 25 s and END020 at 28 s. END010 is 3.52 s, with audio above the analysis threshold through approximately 3.225 s. playVoice halts the earlier clip, putting about 225 ms of above-threshold tail at risk in the 3.00 s slot even if playback begins immediately. Advance on actual audio end with the script's fallbacks, then let Papa be distant. TV voice −12, Ira through phone −12, Papa −16 with phone band and room depth. |

Dream waits on clip playing/end events with timeouts and permits skip. Date also uses playback events for some advance timing. Generic authored dialogs replace audio when the next cue is drawn. The ending advances on fixed shot timers, which makes the cut measurable.

## Sourcing and outstanding recording

Searched C:/dev/karm-assets recursively for WAV, OGG, MP3, FLAC, M4A, AAC, AIFF and Opus first and found no standalone audio at scan time. Then used generic sound/material terms online. New files are under C:/dev/karm-assets/sounds/ in pack-specific folders. sources.json records creator, source/asset URLs, licence, edit status, SHA-256 and file measurements for each download. Downloaded files stayed in their external folders and were read only as audio data. The CC0 pack samples are unchanged archive members or original individual files. Freesound entries are openly served browser previews for audition, and their source links in the manifest point to the login-gated originals. Keep the originals intact when editing candidates for the game.

- Door, wood, paper, stone, metal, dishes and rooms · [rubberduck everyday Foley](https://opengameart.org/content/100-cc0-sfx), [second Foley and ambience pack](https://opengameart.org/content/100-cc0-sfx-2), [wood and metal](https://opengameart.org/content/100-cc0-metal-and-wood-sfx), [breaks and falls](https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx), [Kenney impacts](https://kenney.nl/assets/impact-sounds), [Kenney UI](https://kenney.nl/assets/interface-sounds).
- Quick beds, fan, heart, paper tear and zipper · [SpritePilot ambience](https://spritepilot.com/free-game-assets/sound-effects/ambient), [Mildly Useless](https://mildlyuseless.com/res/).
- Recorded close effects · [metaxis phone on wood](https://freesound.org/people/metaxis/sounds/708216/), [FlashTrauma patio chair](https://freesound.org/people/FlashTrauma/sounds/398276/), [OwlStorm bag zipper](https://freesound.org/people/OwlStorm/sounds/212180/), [joedeshon copy machine](https://freesound.org/people/joedeshon/sounds/388404/), [kalhan three-wheeler pack entry](https://freesound.org/people/kalhan/sounds/261051/).
- Local character · [seventhsamurai Mumbai fan](https://freesound.org/people/seventhsamurai/sounds/327449/), [Martin.Sadoux outdoor crowd in Kolhapur](https://freesound.org/people/Martin.Sadoux/sounds/423510/). Listen for intelligible phrases, age of voices, religious or geographic markers, and any incidental music before selecting a neutral crowd section. Treat the crowd as an audition source until that check passes.
- Record the matched final inhale, intelligible background adult barks if used, and fictional PA if staged. Compose an original stem only if the handoff retains its scripted score cut. The rail brake reference can help isolate a mechanical layer while local train sound is sourced. [Train reference](https://freesound.org/people/Heigh-hoo/sounds/17209/)

## Measurements and listening pass

Decoded PCM sample peaks are in dBFS. Lead and tail are estimated from 5 ms blocks with any sample at or above −45 dBFS. For loops the wrap delta is the largest per-channel step from last sample to first. The usual within-file step (99th percentile) and first/last 250 ms RMS help flag suspicious joins. A low wrap step alone cannot establish that texture, reverb or passing objects make a convincing loop.

| Shipped file | Duration s | Peak dBFS | Lead ms | Peak at ms | Loop wrap / usual delta dBFS |
| --- | ---: | ---: | ---: | ---: | --- |
| road.ogg | 30.000 | −19.42 | 0 | 5876.5 | −52.70 / −53.70 |
| platform.ogg | 22.000 | −24.34 | 0 | 9590.3 | −56.26 / −56.59 |
| outdoor-1.ogg | .106 | −0.93 | 0 | 1.1 | — |
| outdoor-2.ogg | .108 | −1.21 | 0 | 0.9 | — |
| outdoor-3.ogg | .114 | −1.00 | 0 | 1.1 | — |
| interior-1.ogg | .145 | −1.09 | 0 | 4.9 | — |
| interior-2.ogg | .145 | −1.12 | 0 | 2.9 | — |
| interior-3.ogg | .145 | −1.15 | 0 | 5.1 | — |
| rubble-1.wav | .235 | −6.20 | 0 | 36.1 | — |
| rubble-2.wav | .230 | −6.20 | 0 | 69.6 | — |
| rubble-3.wav | .240 | −6.20 | 0 | 79.6 | — |
| landing.ogg | .572 | −0.88 | 0 | 6.0 | — |
| fabric-1.wav | .420 | −6.75 | 0 | 272.0 | — |
| fabric-2.wav | .450 | −6.75 | 0 | 188.1 | — |

- Shipped beds are close to their usual per-sample changes at wrap, with first/last 250 ms RMS of −35.51/−34.62 dBFS for road and −38.40/−37.38 dBFS for platform. The seam check found no large boundary jump. Existing attenuation further reduces in-game bed peaks to around −31.8 dBFS road and −34.8 dBFS platform.
- Rubble has immediate low-level onset but peaks 36–80 ms in, so layer one sharp heel when it needs to read as contact. Both cloth clips have immediate onset, with later peaks at 188–272 ms. Find the cloth stroke that matches the actual garment action.
- Voice files range 0.56–7.76 s, with −18.39 to −1.63 dBFS sample peaks and 10–190 ms of threshold-based lead. JY020 and C020 are among the quietest peak-wise and D030 is loudest. C100 has 865 ms of tail below threshold. Trim long unused time only after checking intent, and judge dialogue loudness in scene.
- Downloaded regional fan has 1.045 s below threshold, includes switching and lasts 86.57 s. Choose its steady middle. Phone-on-wood has 90 ms lead, patio chair 150 ms, bag zipper 680 ms, and the copy machine 230 ms. The India crowd preview has a −21.86 dBFS jump at raw wrap while its usual step is −40.74 dBFS. Choose and crossfade a quieter cut.

## What needs ears

1. Watch each dream heave and the marksheet crack and floor stop at normal, reduced-motion and low-FPS settings. Judge the weight, breath overlap, silence and whether the chair echoes the dream naturally.
2. Walk across street, road, platform, staircase, rug, tiles and site rubble in the connected city. Listen for hard seams, repeated voices or tyres and whether stealth cues convey the game state. Compare the captured and cart moments on speakers and headphones.
3. Listen to the Hindi performances, especially the muffled bag, D030/D070 extremes, Mummy on the call, and the TV-to-Ira-to-Papa cut. Try a fresh session with keyboard, mouse and touch and repeat with Sound off. File measurements do not confirm browser startup or speech delivery.

The harness media-probe exited 0 for all 113 shipped audio files and 81 downloaded files. Manifest verification matched all 81 SHA-256 hashes. The direct Node timing check against dream-push.js returned jolt 4.35 s, break 4.87 s, calculated frame stop 5.391 s, slide stop 9.10 s and black 9.30 s. Game tests, builds, live scene playback and ear review were outside this audit.


<details>
<summary>Measurements for all 99 dialogue clips</summary>

| Cue | Duration s | Peak dBFS | Lead ms | Tail ms |
| --- | ---: | ---: | ---: | ---: |
| D010 | 2.08 | -8.05 | 35 | 35 |
| D020 | 1.76 | -10.33 | 35 | 235 |
| D030 | 2.16 | -1.63 | 50 | 155 |
| D040 | 1.28 | -3.64 | 25 | 150 |
| D050 | 0.56 | -10.76 | 30 | 210 |
| D060 | 2.16 | -11.37 | 20 | 215 |
| D070 | 1.76 | -16.05 | 60 | 265 |
| D080 | 1.84 | -13.08 | 80 | 205 |
| C010 | 0.80 | -7.10 | 85 | 265 |
| C020 | 2.08 | -17.47 | 75 | 240 |
| C030 | 4.08 | -2.75 | 20 | 295 |
| C040 | 1.76 | -13.73 | 75 | 330 |
| C050 | 4.56 | -5.86 | 30 | 195 |
| C061 | 3.60 | -11.65 | 80 | 135 |
| C062 | 5.84 | -4.64 | 20 | 185 |
| C063 | 2.40 | -14.63 | 75 | 105 |
| C064 | 2.80 | -8.47 | 70 | 50 |
| C065 | 1.28 | -15.42 | 115 | 320 |
| C066 | 1.76 | -8.85 | 75 | 355 |
| C071 | 2.72 | -11.90 | 60 | 385 |
| C072 | 3.20 | -6.98 | 75 | 645 |
| C073 | 3.44 | -12.46 | 120 | 375 |
| C074 | 4.56 | -5.95 | 70 | 345 |
| C075 | 2.08 | -16.51 | 85 | 205 |
| C076 | 2.40 | -9.81 | 70 | 0 |
| C080 | 3.44 | -8.61 | 25 | 225 |
| C081 | 1.60 | -13.66 | 35 | 120 |
| C082 | 1.36 | -9.13 | 30 | 265 |
| C083 | 2.24 | -14.20 | 70 | 295 |
| C091 | 1.52 | -11.54 | 85 | 385 |
| C092 | 1.92 | -15.20 | 40 | 410 |
| C093 | 3.60 | -8.23 | 75 | 335 |
| C094 | 4.00 | -5.25 | 45 | 565 |
| C095 | 1.28 | -13.24 | 80 | 340 |
| C096 | 2.16 | -6.54 | 60 | 360 |
| C097 | 2.24 | -9.26 | 75 | 370 |
| C100 | 1.76 | -7.38 | 75 | 865 |
| C110 | 1.84 | -9.46 | 40 | 115 |
| C120 | 3.36 | -6.48 | 55 | 400 |
| C130 | 2.72 | -12.06 | 80 | 320 |
| C140 | 4.16 | -7.98 | 60 | 505 |
| C150 | 1.60 | -15.63 | 170 | 370 |
| C160 | 2.08 | -12.07 | 135 | 275 |
| RF010 | 0.96 | -8.26 | 110 | 385 |
| RF020 | 2.72 | -11.94 | 70 | 190 |
| RF030 | 4.00 | -5.94 | 35 | 315 |
| RF040 | 1.68 | -8.23 | 60 | 335 |
| RF050 | 2.88 | -13.81 | 70 | 145 |
| RF060 | 3.28 | -6.17 | 90 | 295 |
| RF070 | 1.20 | -11.55 | 75 | 375 |
| RF080 | 3.36 | -8.92 | 55 | 340 |
| RF090 | 0.96 | -15.61 | 80 | 395 |
| RF100 | 7.76 | -7.68 | 80 | 260 |
| RF110 | 3.20 | -12.14 | 40 | 215 |
| RF120 | 2.48 | -4.26 | 35 | 245 |
| IH010 | 3.04 | -9.37 | 80 | 170 |
| IH020 | 2.32 | -7.03 | 30 | 305 |
| IH030 | 3.04 | -4.04 | 30 | 420 |
| IH040 | 0.80 | -12.60 | 100 | 260 |
| IH050 | 2.88 | -7.65 | 100 | 30 |
| IH060 | 2.72 | -7.68 | 75 | 210 |
| JY010 | 2.48 | -4.85 | 60 | 115 |
| JY020 | 0.88 | -18.39 | 115 | 350 |
| JY030 | 2.80 | -5.55 | 35 | 120 |
| JY035 | 3.04 | -10.56 | 65 | 220 |
| JY036 | 4.72 | -5.00 | 15 | 175 |
| JY037 | 5.36 | -6.03 | 10 | 260 |
| JY040 | 2.80 | -15.86 | 65 | 210 |
| JY070 | 3.36 | -3.94 | 20 | 240 |
| JY100 | 1.28 | -9.29 | 155 | 310 |
| JY110 | 2.00 | -6.01 | 30 | 135 |
| JY115 | 0.72 | -5.89 | 20 | 250 |
| JY210 | 1.60 | -14.45 | 90 | 165 |
| JY220 | 2.08 | -5.55 | 50 | 175 |
| BG010 | 1.04 | -12.52 | 110 | 60 |
| BG020 | 1.20 | -10.31 | 145 | 295 |
| BG030 | 1.68 | -10.87 | 190 | 225 |
| BG040 | 0.80 | -15.23 | 90 | 315 |
| BG050 | 1.92 | -9.02 | 15 | 165 |
| JY230 | 0.88 | -4.29 | 45 | 300 |
| JY240 | 2.48 | -11.00 | 25 | 35 |
| JY250 | 1.04 | -5.82 | 20 | 265 |
| JY260 | 2.56 | -15.62 | 55 | 260 |
| JY270 | 4.80 | -4.75 | 15 | 190 |
| JY280 | 2.08 | -15.52 | 105 | 340 |
| JY290 | 4.00 | -5.57 | 35 | 120 |
| JY300 | 2.40 | -5.23 | 30 | 210 |
| MH010 | 1.20 | -15.21 | 155 | 335 |
| MP010 | 2.80 | -13.97 | 75 | 200 |
| MP020 | 0.72 | -5.14 | 30 | 225 |
| MP030 | 1.44 | -15.48 | 95 | 250 |
| MP040 | 4.88 | -6.09 | 30 | 230 |
| MP050 | 1.60 | -14.90 | 65 | 375 |
| MP060 | 2.48 | -5.19 | 30 | 130 |
| MP070 | 0.96 | -13.49 | 60 | 385 |
| MP080 | 1.04 | -5.39 | 55 | 190 |
| END005 | 4.24 | -11.43 | 90 | 0 |
| END010 | 3.52 | -10.18 | 85 | 295 |
| END020 | 2.00 | -4.69 | 35 | 195 |

</details>
