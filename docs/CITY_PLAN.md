# City plan

The [approved city map](reference/karm-kaand-city-map.png) sets the layout as of 30 December 2026. The [connected city plan](CONNECTED_CITY_PLAN.md) covers the walking links, entrances and gameplay reviews. The city uses small, detailed places linked by walking routes, doors, autos and chapter cuts.

Status words: idea, assets found, built, in game, approved.

## Places

Chapters follow [STORY_DRAFT.md](STORY_DRAFT.md). The approved layout puts the Junkyard west of the Unfinished Building on Kabadi Road. The later story draft uses the Junkyard for the guard meetings and the Unfinished Building for the goons' den. Rows 6–8 below record the current build's earlier mission setup.

The city guide (M) lists thirteen destinations, counting the day and night versions of Kabir's lane separately. It shows progress through seven chapters and remains closed during active missions. The guide, autos, walking exits and direct links all check chapter progress. Finishing the office opens study night. Studying unlocks the exam hall. Finishing the exam scene opens the station and studio for exploration.

| # | Place | Chapter | Mood | Main models | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Classroom | 01 | hard morning sun | done | in game |
| 2 | Coaching street, chai, masala and pot stalls | 01, 08 | morning sun | shops, street stalls, vehicles and background people | 4096 bake in game, awaiting user review |
| 3 | Kabir's PG room and basti lane | 01, 07 | small, one bulb, crowded lane outside | [Slum Alley](https://www.fab.com/listings/56c35579-348b-41f1-bfe5-a8e738a4e25c) (free, GLB), cooler | 4096 day and night bakes in game, review pending |
| 4 | Coaching rooftop | 02 | golden hour | water tank, clothesline, dish | in game, date and exit to Ira's house tested |
| 5 | Ira's house: living room and father's study (mission 1) | 02 | clean, rich, quiet | apartment exterior, living and dining rooms, study | 4096 bake and mission replay passed, open for user review |
| 6 | Unfinished building (guard's meetings) | 03, 05 | night, torchlight | [Unfinished Building](https://www.fab.com/listings/25f2e7e5-5cca-48a5-99a3-35c38b8240ac) (free, FBX) | in game, both guard conversations connected |
| 7 | Junkyard (way into the goons' den) | 04 | dusk, dust | [Junkyard](https://www.fab.com/listings/a984aac1-d20f-4232-8ce8-212e1695aaf6) (free, FBX) | in game with Mission 2 |
| 8 | Goons' den (mission 2) | 04 | dim work light | back rooms inside the junkyard | accessible on foot in Mission 2 |
| 9 | Exam office and record storehouse (mission 3) | 06 | tube lights, dark cabins | corridor, files, photocopier, [Warehouse](https://www.fab.com/listings/a3149fab-3906-4043-b6ee-3937b752a06c) (free, FBX) | in game with final bake |
| 10 | Exam hall | 07 | flat white morning | classroom shell, desks | built, final bake in the game folder, user review pending |
| 11 | Station Road | 01 onward | market junction | bilingual storefronts, patched asphalt, drains, moving auto | linked to eight locations, review pending |
| 12 | Chandreep Road railway platform | After 07 | departure board, roof and benches | train and platform | in game, review pending |
| 13 | Darpan Samachar | After 07 | live newsroom | broadcast set, cameras, newsroom and corridor | 4096 bake in game, review pending |

The ending still awaits a story decision. The highway dhaba and rich office are outside the current story.

## Shared kits (made once, used everywhere)

| Kit | Contents | Needed by |
| --- | --- | --- |
| Vehicles | auto, scooter, motorcycle, cycle, truck, car | 2, 3, 7 |
| Hindi signs and wall paintings | drawn by `tools/coaching.py`, invented names only | 2, 3, 7 |
| People | one lighter base body, varied clothes, faces and habits | all |
| Main characters | close-up standard in `VISUAL_BIBLE.md` | all |
| Night light and rain | lamps, wet ground, rain, fog | 6, 7, 8, 9 |
| Office furniture | desks, chairs, files, almirahs, tube lights | 5, 9, 10 |
| Sound | street, fan, rain, platform, office hum | all |

## Order

Top to bottom, after the user has approved the story. One place at a time goes through: find assets → build → bake → put in game → measure → user approves.

## Limits for each place

- At most 120,000 triangles and 8 draw pieces for the fixed set, 12 MB shipped.
- The coaching street has a separate allowance in `qa/briefs/15-better-road-and-buildings-on-the-coaching-street.md` of 150,000 visible triangles, 8 parts and 15 MB.
- At 1080p on the RTX 3050 laptop: median draw at most 5 ms, leaving room for characters.
- Baked light only. People and moving things are lit live.
- Search for assets first. Licence rules are in `AGENTS.md`. No real brands, number plates, exams, institutions or police forces.
- `python tools/smoke_street.py`-style check: walk, enter, leave, missing files.
