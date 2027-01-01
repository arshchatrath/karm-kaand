# Project Margin: game design

Working title. Single-player, third-person, chapter-based satirical crime drama. Ships as a browser build and a Windows build from one codebase (Babylon.js + Vite + Electron).

## Pillars

1. A serious thriller's look, a funny friend-group's voice.
2. Small choices come back chapters later.
3. Dense, small spaces over large empty ones.

## Loop

Explore → talk or use phone → choose → see the immediate reaction (reply, aura) → consequence later → checkpoint.

## Systems (build when a chapter needs one)

| System | Slice | Later |
|---|---|---|
| Third-person move, camera, collision | yes | |
| Interaction prompt, branching dialogue (data-driven) | yes | |
| Phone messages | yes | gallery, calls, money |
| Objectives, checkpoint save (versioned JSON) | yes | chapter select, export/import |
| Aura toast (cosmetic; gates nothing) | yes | achievements, failure screens |
| Trust and narrative flags | yes | suspicion, money, reputation, evidence |
| Stealth (fictional guards, visibility, suspicion, hiding, caught screen) | no | Ch 02, 04, 06 |

State is deterministic and serialisable. Branches reconverge at chapter ends; flags carry the differences. Crime is abstract game mechanics, never a real-world procedure. Getting caught in a mission shows a full-screen fail moment and restarts from the last checkpoint (user's decision, 28 December 2026).

## Milestones and gates

A milestone passes only when every row passes. Record results in `docs/PERFORMANCE.md` with date, machine and build. Status words: implemented, tested, visually reviewed, production-ready; never merge them.

### M0: first technical study (in progress, not the slice)

A free-camera classroom (WASD, drag to look, no character) with one phone message: Kabir's mock score is **38/180**; tell Manu the truth or lie.

| Gate | Pass |
|---|---|
| Build and tests | `npm run build` and `npm test` exit 0 |
| Movement | no walking through walls or benches on one full lap |
| Choice | both branches show their own reply and aura toast |
| Persistence | choice survives reload; blocked storage does not crash |
| Desktop | `npm run desktop -- --smoke-test` exits 0 |

### M1: vertical slice, "Result Day"

One coaching classroom, 8–12 minutes: enter, take the objective, walk the room, talk to Manu, Ira and one more adult NPC (invigilator-teacher), get the mock result, confide in Manu or lie by message, see the reaction, hit one payoff of that choice before the slice ends, reach a checkpoint.

| # | Gate | Pass |
|---|---|---|
| 1 | Content | rigged third-person Kabir, 3 animated NPCs, 1 choice, 1 payoff, objective, aura toast, ambient audio, 1 checkpoint |
| 2 | Frame time | 1080p High on the reference machine: median ≤ 16.7 ms, p95 ≤ 22 ms over a 3-minute route |
| 3 | Low preset | median ≤ 33 ms on integrated graphics |
| 4 | Load | measure initial transfer (150 MB planning estimate); playable ≤ 30 s on a 50 Mbps profile |
| 5 | Stability | 20-minute session, no console errors, JS heap growth < 10% after first lap |
| 6 | Saves | 10/10 reloads restore choice and checkpoint; corrupt save starts fresh |
| 7 | Windows | clean machine, network off: completes end to end |
| 8 | Browser | completes in current Chrome, Edge and Firefox |
| 9 | Access | keyboard only; subtitles; remappable or listed keys; reduced-motion honoured |
| 10 | Licences | every shipped asset in `docs/assets.json` with licence and SHA-256 |
| 11 | Visual | `docs/VISUAL_BIBLE.md` acceptance passes |
| 12 | Playtest | 4 of 5 adult players finish unaided and can say what their choice changed |

**Sign-off, 28 December 2026:** the user authorised work beyond the classroom: "let us plan the whole scope which we might need in the city and then make it one by one", then, when asked whether to start the next place, "run agents too ... we need it faster". This covers building the places, missions and background people in `CITY_PLAN.md` and the story draft, which `story/SCRIPT.md` has replaced as the only storyline (1 January 2027). It does not cover publishing, spending money, or calling any place finished: the user still reviews each one. The M1 gates above still apply to the classroom slice.
