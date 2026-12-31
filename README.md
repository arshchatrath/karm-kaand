# Karm Kaand (Project Margin)

An offline, third-person satirical story game about a coaching-town backbencher. Built with Babylon.js, Vite and Electron. Play it at https://kaand.live. It needs a computer with a keyboard.

## Run it

Node 22. In PowerShell:

```powershell
npm.cmd ci          # first time only
npm.cmd run dev     # play while developing, open the printed address
npm.cmd run build   # make dist/
npm.cmd run desktop # Windows app, after a build
```

Add `?levels=1` to the address, then **Esc → Play any level** opens any of the 15 levels. `node tools/package.cjs` makes the shareable copies in `release/`.

**Controls:** WASD move · drag or arrows look · Space jump and climb · hold C crouch · E interact · P phone · M city guide · G graphics · Esc menu.

## Publish

Push to `main`. Vercel then rebuilds https://kaand.live by itself: `website/` becomes the front page and the game goes to `/play/`. Any other branch gets its own preview link. To see the whole site on this computer first:

```powershell
npm.cmd run site          # makes site-dist/
npm.cmd run site:preview  # open the printed address
```

## Where things are

| Folder | What is in it |
| --- | --- |
| `src/` | The game code. `main.js` starts it; one file per system or scene. |
| `public/` | Everything the game loads: places, people, sounds. Built by `tools/`, never edited by hand. |
| `tools/` | Scripts that build places, people and vehicles from raw models. `tools/places/` has one file per place. `smoke*.py` play the built game. |
| `tests/` | Automatic checks. |
| `website/` | The promo site. |
| `docs/` | Plans, story and lists (below). Old versions are in `docs/archive/`. |
| `audio/` | Local voice takes. Not in git; the chosen ones are in `public/dialogue/`. |
| `qa/` | Local pictures, logs and reports. Not in git. Old loose files are in `qa/archive/`. |
| `C:/dev/karm-assets` | Raw downloads, outside the repo. |

## Which document to read

| Question | File |
| --- | --- |
| What do we have, and is it in the game? | [INVENTORY](docs/INVENTORY.md) |
| Where is a downloaded model, texture or move? | [LOCAL_LIBRARY](docs/LOCAL_LIBRARY.md), searchable [asset-index.csv](docs/asset-index.csv) |
| What is left to do? | [STORY_TODO](docs/STORY_TODO.md) by chapter, [TODO](docs/TODO.md) for the rest |
| What is the story? | [SCRIPT](docs/story/SCRIPT.md), the final script. Chapter 1 camera plan: [CHAPTER-1-SHOTS](docs/story/CHAPTER-1-SHOTS.md) |
| How do the places connect? | [CITY_PLAN](docs/CITY_PLAN.md), [map](docs/city-map.html) |
| Rules of the game and quality gates | [GAME_DESIGN](docs/GAME_DESIGN.md), [VISUAL_BIBLE](docs/VISUAL_BIBLE.md) |
| Licences and sources of shipped files | [assets.json](docs/assets.json), [SOURCING](docs/SOURCING.md) |
| Saves, sign-in and publishing | [PLAYER_SAVES](docs/PLAYER_SAVES.md), [DEPLOYMENT](docs/DEPLOYMENT.md) |
| What happened so far | [PROGRESS](docs/PROGRESS.md), [PERFORMANCE](docs/PERFORMANCE.md) |
| Working on it with an AI | [AGENTS](AGENTS.md), [TEAMMATE_PROMPT](docs/TEAMMATE_PROMPT.md), [FRIEND_CHARACTERS](docs/FRIEND_CHARACTERS.md) |

## Check it

```powershell
npm.cmd test
python -m pytest -q tests
python tools/smoke.py    # plays the built game in Edge
```

Work on a branch, one owner per file. Some files here came from Mixamo, Fab and a model maker for this game only. `docs/assets.json` marks them `"redistribution": false`: do not take them out for other projects.
