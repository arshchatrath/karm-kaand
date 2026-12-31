# To do (from the user, 29 December 2026)

Goal: launch as soon as possible. Use as much of the downloaded material as fits.

1. **Every character can be talked to.** Everyone the player can walk up to turns, looks at them and says something that fits who they are, the place and the story so far. Talking starts with **E**. The E prompt appears only when something in reach can really be used right now (person, door, switch, object) and names the action, for example "E  Talk to the shopkeeper"; otherwise nothing is shown. Guards and goons on missions react instead of chatting.
2. **Doors of homes.** Knocking on someone's house: a person opens, asks "Who do you want to meet?", a short exchange, the door closes and the conversation ends. Knocking at the same door again and again makes the aunt more annoyed each time: polite, short, angry, then she shouts through the closed door and stops opening for a while. She calms down with time, and the game remembers her mood. Homes of story characters lead into their scene when the story allows it.
3. **Lights on and off.** Switches work in every room with one: the lamp, its glow on the walls and the sound change; the setting is remembered in the save.
4. **Brains for background people.** From the user's picture of ten repositories, recastnavigation finds walking routes. Yuka (JavaScript) adds moods, sight, memory and decisions. Both must work offline.
5. **Animations.** Use the downloaded movements at full strength; adapting them is fine, weakening them is not. Then use the rest: climb, roll, hard landing, crouch turn, sitting, pick up, talking, sitting down and standing up.
6. **New Kabir (Dido)** once his textures arrive; new Ira (Amber); goons with pistols, guards with rifles.
7. **Every place at least as clear as the classroom.**

## After the demo (30 December 2026)

The [approved city map](reference/karm-kaand-city-map.png) sets the layout as of 30 December 2026. See [the connected city plan](CONNECTED_CITY_PLAN.md) for sections and gameplay review points. Environment work is underway in parallel by area. Character work and interactions follow the environment pass.

- **Junkyard cars.** Add visible, varied rust around wheel arches, seams and chipped paint.
- **Obstacle traversal.** Make Space choose a vault, climb or normal jump based on the obstacle ahead. Check clearance, collisions, footing and landing space. Tune it in the junkyard first.
- **Junkyard guard cutscene.** Have the guard lead Kabir inside before the conversation. Use cinematic framing and a pause as the guard asks, “Kuch loge? Chai, ya…” in a dubious tone.
- **Connected city.** Build on the existing daytime connection between Coaching Street and Vijay Nagar. Fit the links through Upper Lane and Kabadi Road to the Station Road junction, with the Junkyard and Unfinished Building gates on Kabadi Road. Review walking links, doors and chapter access in-game.

### Coaching Street demo feedback (30 December 2026)

- **Coaching centre entrance.** Connect the street entrance under the Margin Coaching sign to a walkable hallway with bookshops along the sides. Make the staircase walkable in both directions from the ground floor, past the first-floor landing, all the way to the rooftop. Add two enterable classrooms off the first-floor landing. Reuse the existing classroom layout with small differences between the rooms.
- **Street access.** Investigate the blocked route by Sharma Medical and New Tailors. Let Kabir walk across open streets and sidewalks up to visible walls or physical obstacles, including the photographed side street. Give the already accessible shopfront area a reason to visit with content that fits Coaching Street.
- **New Kabir's backpack.** Make his everyday backpack a separate prop that attaches to his rig when worn. Correct the tilted fit and check it while standing and moving. Let Kabir set it aside in his room and pick it back up. The backpack should stay where he leaves it until he retrieves it.
- **Vijay Nagar boundary by Kabir's home.** Use the demo screenshot's minimap position beside the Ghar marker to reproduce the railing and camera clipping that expose the empty space behind the lane. Check the walkable boundary and camera collision there. Show the Vijay Nagar location on the minimap while inside the lane.
- **Vijay Nagar stair exit.** Make the pictured concrete staircase beside the blue plastic chair walkable in both directions. Fit its upper landing to Upper Lane and review the connection in-game.
- **Vijay Nagar door knocks.** When Kabir knocks, an adult resident wearing a saree opens the door, steps into view, and delivers the existing lines. Animate her opening and closing the door, and keep the escalating responses to repeated knocks.
- **Shopkeeper's charpai.** Let Kabir sit on the woven cot across from the Vijay Nagar shop counter and talk to the shopkeeper while seated. Align the sit and stand animations with the cot and have both characters face each other during the conversation.
- **Coaching Street stallholders.** Staff both stalls beside Gupta Book Depot: the spice stall under the blue canopy and the neighbouring stall under the tan canopy. Give each shopkeeper dialogue that fits what they sell and let Kabir speak to them from the pavement.
- **Rooftop privacy.** Remove background NPCs from the coaching rooftop. Keep it empty outside the story scene, and keep only Kabir and Ira there during their meeting.
- **Rooftop sunset scene.** Start with a short conversation, then have Ira suggest a better spot to watch the sunset. She leads Kabir to the water tank, and both use the climbing animation to get onto a slightly higher surface by the tank. Align the climbs with the ledge and frame the sunset from the raised spot. Continue their conversation once both are settled there.
- **Unfinished building character visibility.** Kabir disappears from view after reaching the first floor during the “Find the handcart” mission. Verify that his model stays visible in third person during the climb, on the landing, and while walking or crouching on the upper floor.
- **Exam hall minimap.** Mark the active destination with a distinct, high-contrast icon and a short label, such as “Seat 15.” Show the direction when the destination is outside the current minimap view, and update the marker as the objective changes.
- **Kabir's room camera.** As soon as Kabir crosses his room's doorway, move the camera to his eye level and switch to first person. Keep the view clear of his head, the doorframe, walls, and furniture. Restore the player's previous camera mode when he leaves.
- **Chair and bed in Kabir's room.** Let Kabir sit on his chair and lie down to rest on his bed. Add animations for sitting down, seated idle, and standing up, plus lying down, resting idle, and getting up. Check that each animation lines up with the furniture and works with the room's first-person camera.
- **Demo level picker.** Restore level selection during the demo so every place can be visited from the menu.
