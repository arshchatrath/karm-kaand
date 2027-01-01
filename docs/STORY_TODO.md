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
- [ ] **Small gaps.** Kabir does not turn his cup on the date, and his lips do not move.

## 2. Kal Shaam Chhat Pe (Saturday and Sunday)

- [x] **Rooftop talk and climb.** Both talks are filmed with the sunset always in the shot; the second starts by itself once Kabir is on the slab. (`src/roof-film.js`)
- [ ] **Ira leads the way.** She currently jumps straight to the slab. She should walk there.
- [ ] **"Haath do": missing.** Kabir reaches down and helps Ira up. (They already sit side by side facing the sunset.)
- [ ] **Leaving for Ira's house.** Kabir picks up his mock and red pen in his room.
- [ ] **Daytime visit: captions only.** Ira opens the door, papers on the dining table, Rao passes the study, Ira keeps the paper.
- [ ] **Shamsher seen across the lane.** He unlocks his room while Ira points him out.

## 3. Bag Ke Badle Naksha (Sunday evening)

- [ ] **Shamsher's offer: captions only.** He leads Kabir into the yard, then "Kuch loge? Chai, ya…". Show Kabir holding his broken bag shut.
- [ ] **Unfinished building: test.** Climb, camera lights, goons' visible sight patches, cart and bag.
- [ ] **Bug to reproduce:** Kabir disappears on the upper floor.
- [ ] **Handoff and Nakul: test and stage.** Push the bag inside, hold to open the zip, see Nakul's face, five-second choice.
- [ ] **New deal: captions only.** Mic on the table, and the photo on Shamsher's phone.

## 4. Aaj Raat (Sunday night)

- [ ] **Climb and study window: Sol, tonight at 9:37 PM.** Wall, side court, light sweep, "Roll inside", and the same way out.
- [ ] **Planting the mic.** Rao's note, the torn corner and "Sorry, sir."
- [ ] **The map: captions only.** Two cups of chai, the folded map, and the phone face down.

## 5. Wahi Sawaal (Monday night to Wednesday)

- [ ] **Exam office: test.** Four steps, guards' sight patches, checkpoint, exit to the street.
- [ ] **Rao signs the register.** Currently text. Show his white sleeve, the pen, and "M. Rao · 1:10 a.m."
- [ ] **The fall: stage it.** It currently shows still place pictures with captions. It needs study night, the matching question, AIR 1, TV news and arrest, "Tumhe aata tha", and the call from Ghar.
- [ ] **Ending: test.** Final choice, cut to black, TO BE CONTINUED, and both after-credits messages.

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
