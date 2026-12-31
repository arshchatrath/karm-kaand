# Connected city plan

**Layout approved 30 December 2026.** The exact [illustrated city map](reference/karm-kaand-city-map.png) governs the city layout. The first environment sections are in progress. See [TODO.md](TODO.md) and [IMPLEMENTATION_PLAN.md](archive/IMPLEMENTATION_PLAN.md) for delivery and review. Ground links and individual places still need gameplay review.

![Approved north-up Karm-Kaand city map](reference/karm-kaand-city-map.png)

Reference file `docs/reference/karm-kaand-city-map.png` was generated with OpenAI ImageGen (`image_gen`). See the [original generation prompt](reference/karm-kaand-city-map-prompt.txt). PNG SHA-256 `9580841FBD89FD8B230FEFBBF180DD1C66868180A54B264DF7F01293D3A67F2D`.

The [legacy story schematic](city-map.html) remains a story reference. Use the approved image for street alignment and relative placement.

Coordinates are game metres (x, z) with y up. "Street frame" means Coaching Street's own coordinates. Measurements come from `public/*.json` and `public/*.bin` as they stood at about 18:10 on 30 December. Other workers are still editing the street files, so re-measure before building.

## Implementation snapshot

### Places

| Place | Walkable floor (own x, z) | Triangles or data | Fits a physical city? |
| --- | --- | --- | --- |
| Coaching Street | -22..22, -32.35..-10.75 | 191,939 triangles, 10 parts | Yes. It is the anchor. |
| Vijay Nagar (`basti`) | -11.7..4.4, -1.4..8.9 | 109,710 triangles | Yes, already joined |
| Station Road | ±41.83, ±30.83 | 117,292 triangles | Yes |
| Platform | -5.65..3.62, -22.2..23.6 | 2.7 MB geometry | Yes, already joined |
| Junkyard | ±14.8, ±11.8 | 117,913 triangles | Yes |
| Unfinished building (goons' den) | ±9.28, -7.58..7.12; floors at 0, 3.62 and 6.42 | 117,823 triangles | Yes |
| Classroom | ±4.62, ±5.62; shell 10.3 × 12.3, 3.7 high | drawn in code | Yes, reused twice |
| Rooftop | ±8.8, ±6.3 | 3.4 MB geometry | Yes, with one height conflict (decision 3) |
| Exam office | ±14.75, -11.75..9.75 | 5.5 MB geometry | No. Larger than its road front, so keep a loading door. |
| Exam hall, Ira's house, news studio | about 14 × 22, 14 × 7, 16 × 25 | 2.8 to 4.2 MB geometry | Loading doors |

### Connections

| From | To | Today |
| --- | --- | --- |
| Coaching Street | Vijay Nagar | **Real join** through one shutter at x -28.4..-25.9, z -7.95. It ends after the office mission (`until: 'office'`), with a demo exception. |
| Station Road | Platform | **Real join** through the station front at x 41.78..46.54 |
| Coaching Street (-1.4, -10.9) | Classroom | Loading door |
| Coaching Street (-2.7, -10.9) | Rooftop | Loading door |
| Coaching Street (21.1, -18.6) | Station Road (-40.5, 0) | Loading edge |
| Station Road | House (-27, 7.05), office (20, 7.05), hall (-20, -7.05), studio (27, -7.05) | Loading doors |
| Station Road (0, 29.5) and (0, -29.5) | Unfinished building; junkyard | Loading edges |
| Junkyard (14.3, 1.9) | Unfinished building (5.96, -7.36) | Loading door with a stair cut |

Two problems to fix along the way:

1. The junkyard and the unfinished building are neighbours, but Station Road reaches them from **opposite** ends.
2. The house, office and hall are entered from Station Road, but leaving them puts Kabir on Coaching Street.

### What the engine can and cannot do

- `joins.js` puts two baked places in one world. It handles one host and one guest, not a whole city.
- `terrain.js` gives each place a ground height, but has **no ramps**. `levels3d.js` has flat floors joined by climb and drop moves, not walkable stairs.
- The bake **deletes surfaces nobody could see** from the walkable area (`visibility_eyes` in `tools/coaching_export.py`). It already accepts extra viewing floors through `floors` metadata.

## Approved city layout

- **West and north.** Upper Lane runs north from the west end of Coaching Street and turns east into Kabadi Road. The Junkyard and then the Unfinished Building sit immediately north of Kabadi Road, west to east, with their gates facing the road.
- **Centre and Vijay Nagar.** Margin Coaching Centre fronts Coaching Street in the centre. Vijay Nagar and Kabir's Room sit to its west. The Blue Chair Stairs are the planned foot connection from Vijay Nagar to Upper Lane. The map implies the connection visually, and the landing and path still need to be fitted and walked in-game.
- **East junction.** Coaching Street bends north along the west side of the Exam Hall, then turns east into Station Road. Station Road crosses the north–south link to the east end of Kabadi Road. Ira's House is northwest of the crossing, the Exam Office northeast, the Exam Hall southwest and the News Studio southeast. The short south arm between the hall and studio ends at a barricade.
- **Far east.** Station Road leads to the Rail Station, with the Platform and tracks along the eastern edge.

The map fixes orientation and relative placement. Survey dimensions, grades, and entrances in the scene files. Treat the map's solid teal and dashed orange lines as its Existing and Planned legend. Use the implementation snapshot for current connections and the story table for access.

### Target connections for gameplay review

```mermaid
graph TD
  subgraph CC[Coaching centre]
    HALL[Ground hallway and bookshops]
    F1[First-floor landing]
    A[Classroom A: existing room]
    B[Classroom B: variant]
    ROOF[Rooftop]
    HALL ---|stair| F1
    F1 --- A
    F1 --- B
    F1 ---|same stair, floors 2 to 4 locked| ROOF
  end
  ST[Coaching Street]
  VN[Vijay Nagar lane and Kabir's room]
  UP[Upper Lane]
  KR[Kabadi Road]
  JY[Junkyard: guard meetings]
  DEN[Unfinished building: goons' den]
  SR[Station Road]
  X[Station Road junction]
  RS[Rail Station]
  PL[Railway platform]
  ST ---|entrance under the Margin sign| HALL
  ST ---|shipped shutter opening| VN
  VN ---|planned Blue Chair Stairs| UP
  ST ---|west end, steps| UP
  UP ---|north arm| KR
  KR ---|main gate| JY
  KR ---|front door| DEN
  JY ---|side gap| DEN
  KR ---|east end to north arm| X
  ST ---|bend north beside Exam Hall| SR
  SR --- X
  X ---|east along Station Road| RS
  X ---|short south arm| BA[Barricade]
  RS ---|station front| PL
  SR -.door.- OF[Exam office]
  SR -.door.- EH[Exam hall]
  SR -.door.- IH[Ira's house]
  SR -.door.- NS[News studio]
```

Solid lines show intended walking routes. Dotted lines show doors with a short loading cut. Review each connection in gameplay, including the side gap between the yard and den. The public routes form two loops:

- **Small loop:** Coaching Street → Vijay Nagar → blue-chair stair → Upper Lane → west end of Coaching Street.
- **Large loop:** Upper Lane → Kabadi Road past the Junkyard and Unfinished Building gates → Station Road junction → Coaching Street.

### Measurements and candidate placements in the street frame

**P** marks candidate dimensions and transforms. Remeasure against the approved layout and validate walkable clearances before using them.

| Piece | Placement | Basis |
| --- | --- | --- |
| Vijay Nagar | quarter turn, origin (-27.15, .15, 6.18) | Shipped |
| Coaching centre shell | x -12..12, z -8..10 | Measured |
| Rooftop | origin (0, 19.5, 3.4), no turn | **P.** Puts its stair head at x 5.2..9, z 5.8..9.9, inside the building's rear wall. |
| Upper Lane | x -45.6..-42.2, z -8..34 | **P.** No body-height triangles in the shipped street or lane files, except at the landing itself. |
| Kabadi Road | z 30..38, running east from x -45 | **P.** The same probe is empty for x -50..60. |
| Junkyard | origin (-12, 50), no turn; gate at (-12, 38.75) | **P** |
| Unfinished building | origin (15, 45.5), no turn; front door at (21, 38.1) | **P.** Leaves 2.9 m between the two walkable areas, facing the existing side gap. |
| Station Road | origin about (102, -21), no turn | **P.** Fit the bend from Coaching Street and the north arm to Kabadi Road. Check the four corners and the station approach. |

"Empty" means empty in the shipped files, which omit hidden surfaces. Check the source `.blend` before relying on it.

Replace the current south-arm junkyard transfer with the barricaded end shown on the map. The north arm leads to Kabadi Road, where both places have entrances. Check returns and chapter gates as each connection is hooked up.

### Recognisable views to keep

| Your demo picture | What must stay |
| --- | --- |
| Margin sign over Gupta Book Depot, Copy ₹1 and Chai Nashta | Sign, shop order, green pillars. Only the Copy ₹1 shutter opens. |
| Sharma Medical and New Tailors | Fronts and pavement |
| Spice and pot stalls | Both awnings and the Gupta corner |
| Wide junction with flats and the red and green signs | Skyline and kerb. Confirm which end of the street it shows. |
| Blue chair, concrete stair, pink wall, tin shack | All four, plus the pink door at the top |
| Charpai lane with the green door | Unchanged |
| Night roof of the unfinished building | Unchanged |

## Boundaries, entrances and transitions

1. **Keep loaded areas small.** Load one host and at most one joined guest. Coaching Street plus Vijay Nagar is already about 302,000 triangles. Reuse street textures for the ground hallway and check its cost before extending the route upstairs.
2. **Hide each change at a blind point:** a stair turn, a door or a lane corner. Keep position, facing and movement direction. Use the existing short dark cut if loading shows.
3. **Return where you left.** Leaving a building puts Kabir outside the door he used. Autos keep their own arrival points.
4. **Solid edges only.** Stop the player with a wall, gate, parked vehicle, drain or railing. Every edge needs something drawn behind it and a camera wall.
5. **Large interiors stay behind doors.** The office, hall, house and studio never need to fit their road fronts.
6. **One rule decides access.** Walking, autos, the city guide and direct links all use `chapterAccess`. A new route must not open a locked place.

### Day, night and story

The order follows [STORY_DRAFT.md](STORY_DRAFT.md), including the later swap: the guard meets Kabir in the junkyard, and the unfinished building is the den.

| Story state | Streets | Gates |
| --- | --- | --- |
| Start | Day. Coaching Street, Vijay Nagar, hallway, classrooms and Station Road are open. | Rooftop door locked until Ira invites him. Kabadi Road visible, both yard gates closed. |
| Ira's invitations | Day; rooftop at golden hour | Rooftop, then Ira's house |
| Guard called | Dusk at the junkyard | Junkyard gate opens |
| Job accepted | Night at the den | Den opens from Kabadi Road and the junkyard gap |
| Bag delivered | Night | Exam office opens |
| Office finished | Vijay Nagar at night, for studying | Lane shutter and upper stair gate closed. Coaching Street has **no night bake**, so do not join the two. |
| Studied | Morning. The daytime join returns. | Exam hall opens |
| Exam over | Day | Platform and studio open; free walking |

The time of day changes only at a story cut, never while walking through a seam. The "daytime join returns" row needs a change to `until: 'office'`. The demo level picker may bypass gates, but must not write story progress.

## Sections in build order

Build independent areas in parallel with one owner per area. Follow **environment → characters → interactions**. The lead integrates shared movement, entrances and returns, then checks each route in both directions. The user reviews each place before it counts as finished.

| # | Section | Environment | Then characters | Then interactions |
| --- | --- | --- | --- | --- |
| 0 | Settle current work | Land the two environment fixes and the rust pass, then re-measure | – | – |
| **1** | **Blue-chair stair** | Walkable stair and closed upper landing | Kabir's feet on stairs; residents avoid the stair | Existing prompts still work |
| 2 | Coaching ground hallway | Open the Copy ₹1 bay; hallway, bookshops, stair foot | Bookseller, two students | Browse and talk; replaces the classroom door |
| 3 | First floor | Landing, corridor, classrooms A and B | Students; Manu stays in A | Classroom story starts in A |
| 4 | Stair to the roof | Repeated flights, locked floors, matching roof door | Only Kabir and Ira in the scene | Roof lock, sunset scene, water-tank climb |
| 5 | Upper Lane, south arm | Terrace, steps down to the street's west end; closes the small loop | A few walkers | Minimap names, one shop |
| 6 | Kabadi Road | Lane north, road, both yard gates | Scrap workers, guard | Guard leads Kabir in; story gates |
| 7 | Station Road link | North arm, east end of Coaching Street, corrected returns | Existing traffic and people | Autos and guide updated |
| 8 | Whole-city pass | Night dressing, sound, performance | Routines | Full story playthrough |

### Coaching centre layout (sections 2 to 4), all P

**Ground hallway**

- Entrance: second bay, x -5.65..-.35, the closed Copy ₹1 shutter. The clear approach between the shipped obstacles is about x -3.2..-.6.
- The shipped shop steps already rise to a floor at y .60 by z -9.5. Continue at that height.
- Hallway from z -7.7 to 4.6, with .9 m deep bookshops on both sides and about 2.9 m clear between them. At the back it turns east to the stair.

**First floor**, at about y 4.2. Confirm in `coaching.blend`: the measured facade ledges repeat every 3.5 to 3.6 m.

- Classroom A: centre (-6.75, -1.55), no turn. Its existing door faces the corridor at z 3.1.
- Classroom B: centre (6.75, -1.55), turned 180°. Its door faces the corridor at z -6.2, and the writing is not mirrored. Vary the wall colour, board, notices and a few desks.
- That leaves a corridor about 3 m wide and a 5.3 m rear band for the landing and stair.
- The existing ceiling is 3.7 m, taller than one storey here. Lower it to about 3.3 m in these two rooms.

**Stair**, at x 5.2..9, z 5.8..9.9, directly under the rooftop's existing stair head.

- Two half-flights per storey, about 1.75 m wide.
- From y .6 to 19.5 is about 111 steps of 17 cm. At the current 2.6 m/s walk, allow roughly 20 seconds.
- The street model's stair-head box (x 5..10, z 1..6) must move to match.
- Storeys sit above one another, so this stair needs floor-to-floor ramps in `levels3d.js`. Section 1 needs only a simple height profile.

## Section 1: the blue-chair stair

**Why first:** it is small, it is one of the connections you asked for, its models already exist, and it proves walkable stairs before the coaching centre needs them.

**Scope:** walk from the blue chair to the pink door and back. The landing's two open sides get parapets until Section 5.

### Evidence

| Point | Lane frame (x, y in `basti.py`) | Street frame (x, z) | Surface y |
| --- | --- | --- | --- |
| Blue chair | (3.72, 7.95) | (-35.1, 9.9) | .15 |
| Stair foot | (2.1, 9.0) | (-36.15, 8.28) | .15 |
| Top of flight 1 | y 11.0 to 12.0 | x -38.15 to -39.15 | 1.67 |
| Top of flight 2 | y about 13.9 to 15.0 | x -41.05 to -42.15 | about 3.30 |
| Upper slab | x 1..4.4, y 15..18.5 | x -45.65..-42.15, z 7.18..10.58 | 3.41 |
| Pink door front | (2.65, 17.2) | (-44.35, 8.83) | 3.41 |

The first flight was measured from the shipped mesh. The second flight and the slab come from the build script.

**Main finding:** most of the second flight's treads and the whole top slab are **missing from the shipped mesh**. Nobody could see them from the lane, so the bake removed them. New collision alone would leave Kabir walking on nothing. Both the day and night lanes need a new bake.

### Changes

1. `tools/places/basti.py`: add viewing floors for the middle and upper landings so the bake keeps those surfaces. Add the two parapets. Check the backs of nearby houses from the landing.
2. `src/terrain.js`: add one height profile for the joined stair, using the table above. Nothing overlaps vertically, so no new floor system is needed.
3. `src/joins.js`: extend the walk area to `[-44.1, 22, -32.35, 10.58]` and add these blocks, on top of whatever the railing fix leaves there:
   - `[-40.4, -12.5, 8.7, 39.7]`
   - `[-39.1, 9.855, 6.1, 1.45]`
4. `src/chase-camera.js`: its 4.4 m collision ceiling is too low for someone standing at 3.41 m. Raise it for this join.
5. The night lane is not joined to the street. Give it the same stair in its own coordinates, with a closed gate at the foot.

**Tested on paper only:** I ran those walk numbers through the game's own `canWalk` with the shipped obstacles. The top landing is reachable from the street. The new area stays inside x -44..-36.1, z 7.6..10.5. Without the two blocks, the player leaks into the empty land behind the street.

### Done when

- Kabir walks and sprints from the chair to the pink door and back ten times without sinking, floating, sticking or falling.
- Feet stay within 3 cm of the treads at the foot, middle and top.
- A full camera turn at the foot, middle and top shows no gap, missing wall or sky under a building.
- The route is at least .8 m wide for the player's centre. The numbers above give .81 m at the planters, so do not add props there.
- Shopkeeper, Ghar door, Kabir's room and the street opening still work.
- The lane stays within 120,000 triangles and 12 MB. It is at 109,710 now, so there is room for about 10,000 more.
- One new test covers the height profile and the walk edges. `npm test` and `npm run build` pass.
- The user approves screenshots taken from the same angle as the blue-chair picture.

## Reuse before building

I searched the local library (`asset-index.csv`, 1,206 entries, and the folders). Nothing was downloaded, and I did not search the web. Search it before building anything marked "gap".

| Need | Use first | Licence on record |
| --- | --- | --- |
| Stairs and rails | `slum/`: Stair Concrete Flight 8 Steps Landing, both yellow handrails, Arch Stair Cheek | Fab Standard |
| Upper Lane houses, doors, awnings | `slum/` wall, door, roof and shack pieces; `basti.py`'s `house()` | Fab Standard |
| Classrooms | `src/room.js` | Project code; its scans are in `assets.json` |
| Hallway and landing | `polyhaven/`: terrazzo_tiles, worn_plaster_wall, painted_plaster_wall, mounted_fluorescent_lights | CC0 |
| Bookshops | `polyhaven/`: wooden_bookshelf_worn, book_encyclopedia_set_01, rollershutter_door; the shelves already on the street | CC0 for the three models |
| Corridor details | `corridor/` (jimbogies), already credited by the office | CC BY, credit required |
| Coaching shell | `coaching-building/` (mirzaev3d) | CC BY, credit required |
| Road surfaces | `polyhaven/`: asphalt_01, asphalt_02, road_damaged_2, concrete_pavement; Station Road's kerbs and drains | CC0 for the four scans |
| Poles and wires | `polyhaven/modular_electricity_poles` | CC0 |
| Yard walls and scrap | Existing junkyard and unfinished-building scenes | As recorded in `assets.json` |

**Gaps**

- No Indian school noticeboard or bookshop counter in the library. Notices can use the existing sign tool with invented names.
- No ready-made dogleg stair. Build it from the existing concrete flight.

**Licence checks before use**

- `slum/`, `quixel/` and the `fab/` ZIPs have no `source.json` beside them. Slum Alley and Bazaar are recorded in `assets.json`; confirm the entry for each new piece.
- The Historic Pakistan Street facade is not recorded in `assets.json`. Do not ship it until it is.
- Raw Fab files must never enter a public repository.
- `Desktop/resources` holds hand-drawn doodles and VHS textures. I found no licence file, and neither suits the environment. Not used.

## Checks for every section

1. Walk every new edge and door in both directions, with a full camera turn at each corner.
2. No route opens a place that `chapterAccess` keeps locked. Reload and older saves still land on solid ground.
3. New places: at most 120,000 triangles, 8 parts and 12 MB. The street already exceeds its 150,000 allowance, so add nothing to it without removing something.
4. At 1080p on the RTX 3050 laptop: median draw at most 5 ms for the place, as in [CITY_PLAN.md](CITY_PLAN.md).
5. Works offline, with no console errors. `npm test` and `npm run build` pass.
6. New assets have author, licence, edits and SHA-256 in `docs/assets.json`, with CC BY credits shown.
7. The user has reviewed the pictures.

## Open decisions

| # | Decision | Suggested default |
| --- | --- | --- |
| 1 | Is the Copy ₹1 bay the right coaching entrance? | Yes. It is the centre of your picture, and both current door prompts are there. |
| 3 | The street shows a roof 19.5 m up, but the rooftop scene draws the ground 12 m below. Which wins? | Keep the five-storey building and lower the rooftop's backdrop in Section 4 |
| 4 | Climb all five storeys, or skip the middle with a cut? | Climb it all, as you asked. Floors 2 to 4 are locked. |
| 6 | Can Kabir roam Coaching Street during study night? | Not yet. It needs a separate night bake. |

Section 1 reviews the stair and its landing. Section 5 reviews the connection from that landing to Upper Lane, and Sections 6–7 review how Kabadi Road meets the two gates and the Station Road junction.
