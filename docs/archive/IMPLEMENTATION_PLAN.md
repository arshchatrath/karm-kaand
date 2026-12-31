# Post-demo implementation plan

Build in this order: **environment → character development → interactions**. Work from [the TODO](TODO.md), [the city plan](CITY_PLAN.md), and [the story draft](STORY_DRAFT.md). Keep the all-levels demo playable between batches. Review places one at a time with the user before counting them as finished.

Use the [approved city map](reference/karm-kaand-city-map.png) from 30 December 2026 for street alignment and place locations. The [connected city plan](CONNECTED_CITY_PLAN.md) tracks measured geometry, phased connections and story access.

## 1. Environment

| Place | Work and review checks |
| --- | --- |
| **Coaching Street** | Reproduce the blocked route by Sharma Medical and New Tailors. Correct walkable surfaces and collision so roads and open sidewalks are usable and solid buildings stop the player. Identify where to add activity in the accessible shopfront area. Check that the two stalls beside Gupta Book Depot have room for vendors and that customers can approach from the pavement. |
| **Coaching centre and rooftop** | Review the layout for the pictured street entrance, a hallway with bookshops, two first-floor classrooms, and a continuous staircase from ground level to the rooftop. Reuse the classroom layout with a few changes between rooms. Verify the whole route in both directions, including doorframes, stair turns, and landings. Prepare the slightly raised spot by the water tank, then check the climb height, footing, and sunset sightline. Review the new interior scope before building. |
| **Vijay Nagar and Kabir’s room** | Fix the lane boundary at the **Ghar** railing, where the camera can see empty space behind the buildings. Check the visible walls, walkable boundary, room doorway, and furniture clearance. Make the stairs by the blue chair walkable in both directions. Set up the room chair, bed, a place to put the backpack, and the charpai across from the lane shop for later animation alignment. |
| **Junkyard and unfinished building** | Add varied rust to the existing cars around wheel arches, seams, and damaged paint. Review under dusk lighting. Check obstacle geometry and landing space for later traversal work. Confirm the guard’s indoor route and check floor and stair geometry at the upstairs landing where Kabir disappears during **Find the handcart**. |
| **Exam hall** | Walk from the verandah and entrance to Seat 15. Check aisle access, visibility, and the destination’s exact position for the minimap. |
| **Connected city** | Fit the planned Blue Chair Stairs connection to Upper Lane, then connect Upper Lane to Kabadi Road and the Station Road junction in the approved layout. Measure the ground links and door landings in the scenes. Walk each link in both directions and check loading, returns, chapter access and the cut to study night. |

Review the environment with the user using ordinary walking and camera controls. Check routes, collisions, lighting, and readability against the classroom. Hand off exact doorway positions, stair and climb landings, seats, and character positions for phases 2 and 3.

## 2. Character development

- **Kabir and Ira.** Check the shipped Dido and Amber models and any textures still needed. Separate Kabir’s everyday backpack from his body model, attach it to his rig when worn, and correct its tilted fit while standing and moving. Prepare it to work as a free-standing prop in phase 3.
- **Unfinished-building visibility.** Reproduce Kabir’s disappearance using the checked upstairs geometry. Trace floor assignment, rig visibility, and shoulder camera during the climb and on the landing. Verify that third-person Kabir stays visible while standing, walking, or crouching upstairs, including after checkpoint reload.
- **Supporting cast.** Fit the adult resident’s saree, place the two Coaching Street stallholders and the lane shopkeeper, and check the existing guard and goon visuals. Remove background NPCs from the coaching rooftop so the meeting has only Kabir and Ira.
- **Animation and camera.** Reuse suitable downloaded clips and check playback on the in-game rigs. Align chair sitting, seated idle, standing, lying down, bed rest, getting up, and charpai sitting to the furniture. Prepare the tank climbs for both characters, plus the remaining crouch turns, pickups, rolls, hard landings, and conversation gestures. Check Kabir’s eye-level pose and camera clearance inside his room before wiring the doorway transition.

Review the cast and animation in the actual locations and lighting. Check foot and hand contact, eyelines, clothing and backpack fit, visibility, and camera clearance before binding animations to gameplay.

## 3. Interactions and story

| Task | Acceptance check |
| --- | --- |
| **Walking and obstacle actions** | Space chooses an ordinary jump on clear ground, a vault for low obstacles, or a climb when a reachable ledge has a safe landing. Tune the actions in the junkyard first. Check blocked landings, low headroom, narrow footing, and collision through the animation. Preserve existing authored jumps and climbs. |
| **Kabir’s room** | Crossing the doorway switches to clear, eye-level first person. Leaving restores the previous camera. Kabir can sit in the chair, lie down on the bed, and get back up. He can take off the backpack, leave it in the room, and collect it where he left it. Test return visits, reloads, and checkpoint restores for correct placement and no duplication. |
| **Vijay Nagar residents** | A knock makes the resident in a saree open the door, step into view, deliver the existing exchange, and close it. Repeated knocks escalate and cool down as before, with mood remembered. Story homes keep their scene gates. Kabir can sit on the charpai and talk with the shopkeeper while seated. |
| **Coaching Street shops and background people** | The two stallholders talk from the pavement, and the accessible shopfront area has activity that suits the street. Expand context-appropriate **E** conversations and show the prompt only when the action is in reach and available. Mission guards and goons keep their mission reactions. Review existing offline NPC behaviour before integrating Recast or Yuka. |
| **Rooftop sunset** | Start with small talk. Ira suggests a better sunset spot, leads Kabir to the tank, and they both climb onto the raised surface. Continue the conversation once they settle with the sunset in view. Test scene flags, dialogue progression, and the exit downstairs. |
| **Junkyard guard scene** | The guard leads Kabir inside before speaking. Frame the conversation and let “Kuch loge? Chai, ya…” hang in a pause. Check the relevant mission branches, checkpoints, and return to player control. |
| **Minimap and room switches** | Show **Vijay Nagar** in the lane and **Coaching Street** outside. In the exam hall, label the active destination, such as **Seat 15**, and show an edge direction when it goes off-map. Update it as the objective changes. Check that room switches affect the lamp, glow, and sound and persist in the save. |

Review each place from its normal entry point. Verify story gates separately from the demo shortcuts. Smoke-test the restored level picker with an older backup, the Chapter 7 demo’s daytime walking link into Vijay Nagar, and the **विजय नगर / VIJAY NAGAR** entrance sign.

## Delivery across all phases

- Reuse the project’s existing systems and assets. When an asset is missing, check the local library first, then the sources listed in the project instructions. Verify commercial-use terms and record source, author, licence, edits, and SHA-256 in `docs/assets.json` for shipped assets.
- Keep play offline and saves versioned. Check older saves and unavailable or corrupt storage. Give a reason for any new dependency.
- Keep one writer per file, with bounded assignments and integration owned by the lead. For each place review, share a direct demo link and the route to inspect. Report files changed, focused checks, `npm test`, `npm run build`, playthrough results, and any skipped checks.
