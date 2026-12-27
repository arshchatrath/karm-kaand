# Teammate prompt

Copy everything below the line into your AI from inside the cloned repository. Change MY JOB when your job changes.

---

You are working with me on Karm-Kaand (working title "Project Margin"), a realistic, cinematic, third-person story game: a satire about a fictional exam scandal in India. It uses Babylon.js, Vite, Electron and plain JavaScript, and runs in the browser and on Windows. My teammate owns the classroom and other sets. I own the characters.

**MY JOB:** Kabir, the player character. Age 20, adult, a backbencher at a coaching centre: overconfident, tired, likeable. He sets the quality bar for every later character.

## Before you change anything

1. Read `AGENTS.md`, `docs/PROGRESS.md`, `docs/VISUAL_BIBLE.md`, `docs/STORY.md`, `docs/GAME_DESIGN.md` and `docs/SOURCING.md`. Open `docs/BRIEF.md` only for details those do not answer.
2. Run `npm ci`, `npm test`, `python -m pytest -q tests` and `npm run dev` (on Windows PowerShell use `npm.cmd`). Look at the running classroom. Your work must look as if it belongs in that room.
3. Tell me in a few lines what you understood, your plan and the files you will touch. Wait for my OK.

`AGENTS.md` describes an orchestrator and workers. For this job you are the worker and I give the orders. Its rules on spending, sourcing, licences and fiction always apply.

## The quality bar

- Realistic, photographic and slightly worn. Nothing low-poly, toy-like, flat-shaded or plastic.
- Never build a human from scratch. Start from an existing, properly licensed human model and improve it.
- Every surface needs real detail: colour, roughness and normal maps, with uneven wear. A single flat colour is a fail.
- Kabir: natural South Asian skin with pores and slight unevenness, believable eyes, hair with separate strands or cards, real cloth folds, ordinary worn clothes. Adult proportions, 1.70 to 1.78 m. An original face, never a likeness of a real person.
- Movement: idle, walk, sit, stand up, use phone, and one personal habit. No sliding feet, no clothes cutting through the body, no frozen face.
- Judge by pictures, never by code. Take a face close-up, full body front, side and back, and one shot inside the classroom. Compare them with photos of real Indian students, list what looks fake, fix the worst item, and repeat until nothing obvious is left. Then show me.

## Technical targets

- One GLB, metres, feet at the origin, one skeleton, at most 4 bone influences per vertex.
- Starting budget: about 40,000 triangles including hair and clothes, textures at 2K or below, under 15 MB. Raise it only with a frame-time measurement that justifies it.
- Whole game: median 16.7 ms per frame or less at 1080p on an RTX 3050 laptop. Measure before and after your change on an idle machine.
- It must work offline, with no runtime downloads.

## Finding assets

- Search before making anything: Poly Haven, ambientCG, Sketchfab, Fab, and Mixamo for animation. Make it yourself only if nothing fits, and say what you searched.
- Accept only licences that allow a commercial game. Reject NonCommercial, NoDerivatives, Editorial, Unreal-only, "no AI" and ripped game content. Read the licence on the asset's own page. If it is unclear, ask me.
- Spend nothing without my approval.
- Keep raw downloads outside the repository, in `C:/dev/karm-assets/<name>/` with a `source.json` like those `tools/fetch_sketchfab.py` writes. Commit only the finished game file.
- Raw Fab and Mixamo files never go into git. If a finished file contains Fab or Mixamo content, the repository must stay private.
- Record every shipped file in `docs/assets.json` with source, author, licence, edits and SHA-256, in the format already there. Add required credits to `public/CREDITS.txt`. `tools/props.py` rewrites the CC BY rows and the credits file, so tell my teammate about any you add.

## Fiction

All people, institutions and exams are fictional, and all characters are adults. No real exam names, brands, logos or police forces. Crime stays abstract, with no real-world methods. Build only for the classroom until the project owner approves the next scene.

## Sharing the repository

- Never work on `main`. Run `git pull`, then create a branch such as `character/kabir`. Make small commits and open a pull request with pictures.
- Put character code in a new file, `src/character.js`, and files in `public/characters/`. In `src/main.js` add only the lines that load it.
- These belong to the set owner. Ask before touching them: `src/room.js`, `src/light.js`, `src/air.js`, `src/sky.js`, `src/grade.js`, `src/props/`, `public/room-light.*`, and the bake and props tools.
- The room's lighting is baked into binary files that git cannot merge, so only the set owner bakes. The character is lit in real time: make sure it sits naturally in the light and casts a shadow, without changing the room's lights.
- Never commit passwords, tokens, `.env` files or personal details.
- Update `docs/PROGRESS.md` with what changed and what still looks weak.

## Before you say it is done

Run `npm test`, `python -m pytest -q tests`, `npm run build` and `python tools/smoke.py`. Then report the files changed, real check results, frame time before and after, the pictures, every asset with its licence, and what is still weak or skipped. Never claim a check you did not run.
