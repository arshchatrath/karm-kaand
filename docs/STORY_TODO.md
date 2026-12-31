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
- [ ] **Small gaps.** Stall noise does not dip on Kabir's confession, he does not turn his cup, and his lips do not move.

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
- [ ] Change the chapter menu from the old 7 chapters to the script's 5.
- [ ] Match every objective, hint and map marker to the script.
- [ ] The aunt faces the camera when she opens the door.
- [ ] Final Kabir, Ira, Rao, Shamsher, Nakul, Bajrangi's goons, and Papa's voice scene.
- [ ] Check the exam office, exam hall and news studio after the street backdrop change.
- [ ] Play the whole story from start to finish on a new save.

## Before release

- [ ] The user approves every place and scene.
- [ ] Check the speed of each place, starting with the exam office.
- [ ] Confirm the rights to the voice clips, and file the written permission for Ira's model.
- [ ] Turn off the open chapter menu in the desktop build (`src/levels.js`).

## After release (not in the script)

Charpai sitting, extra passer-by behaviour, the railway platform, and more junkyard rust.
