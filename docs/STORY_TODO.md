# Story to-do

Made on 31 December 2026 from [SCRIPT.md](story/SCRIPT.md), the source of truth. Statuses come from reading the code, not from playing.

- **Missing:** no code found.
- **Captions only:** voice and text play, but the characters and camera do not act out the scene.
- **Test:** code exists; play it and compare it with the script.

Already done: all 99 spoken lines match the script word for word, and each has an audio file.

## 1. Ek Sach Do (Friday): built, waiting for the user's review

- [x] **Dream.** Title, fan, Manu's message, walk past six marksheets, empty chair, mirror, the girl shoves the whole picture off the screen, 38 breaks. (`src/dream.js`)
- [x] **Hinge chat.** The player taps to send. Ends outside the PG with the Chai Point objective.
- [x] **Chai Point date.** Eleven camera setups, three reply rounds, Shak meter, Mummy's call or text, both phones, Kabir's smile. (`src/date-stage.js`, `src/ira-meet.js`)
- [x] **Failed date.** Ira leaves, KAAND HO GAYA, retry at the table.
- [ ] **Small gap.** Kabir does not turn his cup on the date.

## 2. Kal Shaam Chhat Pe (Saturday and Sunday)

- [x] **Rooftop talk and climb.** Both talks are filmed with the sunset always in the shot. (`src/roof-film.js`)
- [x] **Ira leads the way.** She walks across the roof and waits at the foot of the slab.
- [x] **"Haath do".** Kabir reaches down, Ira steps up, and the sunset follows. She has no climbing animation, so she rises with a walking step.
- [x] **Leaving for Ira's house.** The sunset cuts to his room, where he picks up his mock and red pen.
- [x] **Daytime visit.** Filmed: Ira at the door, both at the dining table, Rao passes, the red circle, "Paper chhod jao". (`src/story-sets.js`, played by `src/story-film.js`, like every filmed scene below)
- [x] **Shamsher seen from her door.** He walks in through the junkyard gate. The junkyard is streets away on the map, so it is a cut, and he does not touch a lock.

## 3. Bag Ke Badle Naksha (Sunday evening)

- [x] **Shamsher's offer.** Filmed. The camera shows the bag on Kabir's back; his hand does not hold it shut (no animation for it).
- [ ] **Unfinished building: test.** Climb, camera lights, goons' visible sight patches, cart and bag.
- [ ] **Bug to reproduce:** Kabir disappears on the upper floor.
- [x] **Handoff and Nakul.** Filmed: the cart, the photo, the bag moves, hold to open the zip, the poster flash, the five-second choice. Nakul uses the old Manu model until he gets his own.
- [x] **New deal.** Filmed: the mic on the table, and the real picture of the handoff on Shamsher's phone.

## 4. Aaj Raat (Sunday night)

- [ ] **Climb and study window: Sol, tonight at 9:37 PM.** Wall, side court, light sweep, "Roll inside", and the same way out.
- [ ] **Planting the mic.** Rao's note, the torn corner and "Sorry, sir."
- [x] **The map.** Filmed: two cups of chai, the map unfolds with two rooms marked, and the phone lies face down.

## 5. Wahi Sawaal (Monday night to Wednesday)

- [ ] **Exam office: test.** Four steps, guards' sight patches, checkpoint, exit to the street.
- [ ] **Rao signs the register.** Currently text. Show his white sleeve, the pen, and "M. Rao · 1:10 a.m."
- [x] **The fall.** Filmed: study night, the same question in the exam, AIR 1, TV news and the arrest, "Tumhe aata tha", and the call from Ghar. The old stills remain only as a fallback.
- [x] **Ending.** Final choice, cut to black, TO BE CONTINUED, after-credits message. Played with the zip closed; Nakul's message still needs a play.

## Across the game

- [x] **Auto ride.** Kabir rides inside on the back seat and gets out beside the auto.
- [x] **New Kabir: backpack.** It goes through his body and shows on his chest. Fit it to his back and give it straps.
- [ ] **New Kabir: looks.** Eyelids sit low (sleepy), lips look glossy, hair looks like wire up close, standing pose is stiff.
- [ ] **New Kabir: finish the change.** Run the tests, check climb, cover, auto ride and missions, then commit.
- [ ] **Sign in to save (website).** Only signed-in players keep progress; guests start from the first scene on every new visit, but can still move between places while playing. Save to the account automatically. Keep old device saves and hand them over on first sign-in. Desktop stays offline and saves as now.
- [x] **Dream phone looks fake.** Use a real phone model: `C:/dev/karm-assets/people/phone/phone.glb` (CC0, only 182 triangles); if it looks too plain up close, get a better free-licensed one online. Slim bezel, front camera, side buttons, glass shine, status bar, contact photo, message time and an on-screen keyboard while typing. Move it off the subtitle, which it hides. Add a buzz and key taps (follow the six sound rules). Check the other phone screens too.
- [x] **Mummy's SMS on a phone.** At the Chai Point date it shows only as a subtitle. Show Kabir's phone with its home screen open and the message dropping in as a notification, large enough to read, with a buzz. Use the same phone design as the dream.
- [x] **Introduce the Shak meter.** Before the first reply, tell the player what it is and to keep it from getting high. Make the bar fill in colour, red when high.
- [x] **Label choices A, B, C.** Every set of options, in every scene, so players can see they are choices.
- [x] **Passer-by called "chai seller".** The man walking on Coaching Street (`src/cast.js`, no `role`) falls back to `street:shopkeeper` in `src/talk.js`. Give walkers their own name and lines; check walkers in other places too.
- [x] **Roof door gives no prompt.** Standing on the marker at the roof landing, "E  Step onto the roof" does not show (`src/coaching-access.js`, `src/interact.js`). Reproduce it; also make the door look like a door rather than a flat orange panel.
- [x] Change the chapter menu from the old 7 chapters to the script's 5.
- [x] Match every objective, hint and map marker to the script.
- [x] **Door knock aunt.** The view shows only a dark shape. Replace the resident with the saree women the user picked: [yellow](https://sketchfab.com/3d-models/sareewoman-c28105203127478b8e26ad0474083367) and [brown](https://sketchfab.com/3d-models/sareewoman-6d66837e03944a749ed9316c4e60a9cc) (both CC Attribution; lower the arms, cut the triangle count, credit the author), facing Kabir with her face in frame. The third pick (Nodeaxis) is tagged NoAI, which AGENTS.md says to skip.
- [x] **Door knock screen.** The Leave button sits on top of the Menu button, and the controls hint shows through the dialogue box.
- [ ] Final Kabir, Ira, Rao, Shamsher, Nakul, Bajrangi's goons, and Papa's voice scene.
- [ ] Check the exam office, exam hall and news studio after the street backdrop change.
- [ ] Play the whole story from start to finish on a new save.

## Before release

- [ ] The user approves every place and scene.
- [ ] Check the speed of each place, starting with the exam office.
- [ ] Confirm the rights to the voice clips, and file the written permission for Ira's model.
- [ ] Turn off the open chapter menu in the desktop build (`src/levels.js`).
- [ ] Decide whether the web game still stops after chapter 2.

## After release (not in the script)

Charpai sitting, extra passer-by behaviour, the railway platform, and more junkyard rust.

## Film look (1 Jan 2027, on branch `chapters-2-to-5`, not published)

- Filmed scenes have key and rim light, a grade, bloom, grain, sharpening and a finer picture: `src/film-look.js`, `src/cinema.js`. Values per scene are `lamps`, `look` and `air` in `src/story-sets.js`.
- People throw real, soft shadows on the baked places: `src/people-shadow.js`.
- The city's puddles mirror again within 20 m; smoke, embers and steam are new kinds of `motes` in `place.js`.
- Scanned surface tiles (Poly Haven, CC0) now ship in `src/detail/`, so the website gets them too: `src/scan-tiles.js`.
- No screen-space occlusion: the baked light already holds it, and it cost most of a frame on a laptop.
