# City plan

The city is a set of small, detailed places joined by doors, autos and chapter cuts. It is not an open world: that would spread the detail too thin and run badly in a browser. Places come from the chapters in `STORY.md`.

Status words: idea, assets found, built, in game, approved.

## Places

Chapters follow `STORY_DRAFT.md`, which the user is still changing.

| # | Place | Chapter | Mood | Main models | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Classroom | 01 | hard morning sun | done | in game |
| 2 | Coaching street, chai, masala and pot stalls | 01, 08 | morning sun | shops, street stalls, vehicles and background people | in game, polish underway |
| 3 | Kabir's PG room and basti lane | 01, 07 | small, one bulb; crowded lane outside | [Slum Alley](https://www.fab.com/listings/56c35579-348b-41f1-bfe5-a8e738a4e25c) (free, GLB), cooler | in game with test bake, polish underway |
| 4 | Coaching rooftop | 02 | golden hour | water tank, clothesline, dish | registered and baked, smoke check pending |
| 5 | Ira's house: living room and father's study (mission 1) | 02 | clean, rich, quiet | apartment exterior, living and dining rooms, study | built, public bake pending |
| 6 | Unfinished building (guard's meetings) | 03, 05 | night, torchlight | [Unfinished Building](https://www.fab.com/listings/25f2e7e5-5cca-48a5-99a3-35c38b8240ac) (free, FBX) | downloaded |
| 7 | Junkyard (way into the goons' den) | 04 | dusk, dust | [Junkyard](https://www.fab.com/listings/a984aac1-d20f-4232-8ce8-212e1695aaf6) (free, FBX) | downloaded |
| 8 | Derelict building, goons' den (mission 2) | 04 | green peeling walls | corridor model, repainted. [Derelict Corridor](https://www.fab.com/listings/d825ff9c-77da-45a4-9619-c989e6dfdda6) is Unreal-only: picture reference | downloaded |
| 9 | Exam office and record storehouse (mission 3) | 06 | tube lights, dark cabins | corridor, files, photocopier, [Warehouse](https://www.fab.com/listings/a3149fab-3906-4043-b6ee-3937b752a06c) (free, FBX) | in game with final bake |
| 10 | Exam hall | 07 | flat white morning | classroom shell, desks | built, public bake pending |

Waiting for the ending (chapter 08): news studio, railway platform. No longer needed by the story: highway dhaba, rich office. Their models are kept.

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
- At 1080p on the RTX 3050 laptop: median draw at most 5 ms, leaving room for characters.
- Baked light only. People and moving things are lit live.
- Search for assets first. Licence rules are in `AGENTS.md`. No real brands, number plates, exams, institutions or police forces.
- `python tools/smoke_street.py`-style check: walk, enter, leave, missing files.
