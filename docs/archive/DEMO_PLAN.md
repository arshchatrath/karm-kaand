# Demo plan, 31 December 2026 (demo 9 AM IST)

Waiting for the user's go-ahead. Nothing below is built yet.

0. Fallback: copy the current build and the junkyard files in `public/` aside.
1. Objective markers. `src/main.js` hides the goal from the minimap and beacon while a mission runs.
   Expose the current step's `at` from `src/mission.js`; feed `minimap()` and `goalLight` with it. No bake.
2. Coaching building. User: same walls as Kabir's room, do not remake it whole.
   Lay the wall finish from `public/basti-room.webp` (cream limewash over teal oil paint; materials
   ROOM_HIGH/ROOM_LOW in `tools/places/basti.py`) on classrooms, corridor and stairs, as `framePart`
   patches. Inside: `src/coaching-stairs.js` LEVELS -> [.6, 4.2, 8.025], rooftop door on the second floor.
   Outside stays as it is. No re-bake.
3. Junkyard clarity: scans are cut to 60-620 triangles and share the "yard" atlas (~27 px/m).
   In `tools/places/junkyard.py`, give the big scrap its own atlas part and raise BIG limits to ~2000.
   Stay within 8 parts, 120,000 triangles, 12.6 MB. Re-bake, compare pictures.
4. Walk all levels, fix, build. Freeze 7 AM. A place that is not good by 6 AM ships as before.

## One map (after the demo)

Outdoor loads left: Coaching Street <-> Station Road, Upper Lane <-> Kabadi Road, Kabadi Road <-> junkyard,
Kabadi Road <-> unfinished building, junkyard <-> unfinished building. Already walk-through: Coaching Street
<-> Vijay Nagar (day), Station Road <-> platform. Doors into rooms keep their transition.

- Keep each place's bake; give it an origin and quarter turn in one city frame
  (`docs/CONNECTED_CITY_PLAN.md`, placements marked P need remeasuring).
- Generalise `src/joins.js` from one host plus one guest to a list: load a neighbour in the background
  as Kabir nears it, drop places two away. Loading everything at once would not fit a 6 GB GPU.
- Per join: open the wall, merge floor and collision, match light, minimap, keep missions and saves
  in place-local coordinates.
- Order: Station Road, Kabadi Road, junkyard, unfinished building. Play-test each before the next.
- Night stays separate: Coaching Street has no night bake.

After that: new script beats from `docs/story/final game.md`; voices (99 Gnani WAVs ready, not wired:
`audio/gnani/full-dialogue/dialogue-manifest.json`; confirm release rights before sharing outside);
items in `docs/TODO.md`.
