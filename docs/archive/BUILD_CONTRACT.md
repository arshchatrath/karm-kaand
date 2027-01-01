# Build contract for parallel workers

One orchestrator, several workers in one checkout. Read `AGENTS.md`, `CITY_PLAN.md` and `story/SCRIPT.md` first. Do the work yourself, start no subagents, do not commit, push, buy, log in or upload. Touch only the files your task lists; report anything else. Never undo another worker's changes.

**Authorisation:** the user has signed off on building beyond the classroom; see the dated sign-off at the end of `GAME_DESIGN.md`. That is the "explicit user sign-off" `AGENTS.md` asks for, so do not stop at the classroom gate.

## Shared tools (owned by the toolkit worker)

`tools/place_kit.py`, imported inside Blender: the reusable functions moved out of `tools/coaching_blender.py`, unchanged in behaviour: `tris, mesh, box, islands, surface, sign_material, load, put, wires, wheel, vehicle, shade`. Also:

- `load(name)` finds a model in `C:/dev/karm-assets/bazaar/<name>`, then `quixel/<name>`, then `polyhaven/<name>`.
- `model(name, height=None, limit=None)` loads `C:/dev/karm-assets/<name>/<name>.glb` as one mesh, base at z 0, centred, scaled to a height in metres; returns `(mesh, size)` for `put`.
- `finish(prefix, walk, obstacles, spawn, exits_note, sky)` stores the place data on the scene and saves `C:/dev/karm-assets/places/<prefix>.blend`.
- `part(object, name)` chooses which baked texture an object goes into. Parts called `ground` or `signs` hold flat quads only.

`tools/place.py`, run normally:

- `python tools/place.py build <prefix>` runs `tools/places/<prefix>.py` in Blender
- `python tools/place.py look <prefix>` renders the script's `VIEWS` to `qa/places/<prefix>-<view>.jpg`, 960 x 540, about 24 samples
- `python tools/place.py ship <prefix> <size> <samples>` bakes and writes `public/<prefix>.json`, `.bin`, `-*.webp` and `docs/assets.json`

Every command that starts Blender waits its turn on one lock, so only one Blender runs at a time (the laptop has 15 GB of memory and a 6 GB graphics card). Never start Blender any other way.

## Rules for a place

- One script, `tools/places/<prefix>.py`. Blender units are metres; Blender (x, y, z) is the game's (x, z, y). The player's eye is at 1.6. Walkable floor is flat at z 0 for now.
- `walk` is [x0, x1, y0, y1]; each obstacle is a centre and a size (x, y, w, d). Leave paths at least 1 m wide, and make sure the exits can be reached.
- Realistic, worn, contemporary India. Never cartoon or toy-like. No flat single-colour surfaces: use scanned materials (`surface(...)`) and dirt. Real Devanagari signs come from `tools/coaching.py`'s browser method, with invented names only.
- Light with a reason: every light has a visible source. Night scenes stay readable.
- At most 120,000 visible triangles, 8 parts, 12 MB.
- Quixel pieces: picture guides are `qa/scout/junkyard_mid.jpg`, `unfinished_building_high.jpg`, `warehouse_mid.jpg`, `qa/bazaar-guide.jpg`. The matching `qa/scout/<pack>.txt` maps each number to its id, size and triangles.
- Judge by pictures. Render, look, list the most fake-looking thing, fix it, repeat, at least 4 rounds.
- Workers do test bakes only (`ship <prefix> 1024 8`). The orchestrator orders the full bake.
- `src/place.js` belongs to the orchestrator during this round: report the registry entry you need.
- Credit every CC BY model: report name, author, link and changes from its `source.json`.

## Report

Files changed, picture paths, checks with real output, triangle count and size, what still looks weak, and what was skipped.
