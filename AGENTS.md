# Project Margin (working title)

Third-person satirical story game. Stack: Babylon.js, Vite, Electron, plain JavaScript (ES modules).

Read only what the task needs: `docs/BRIEF.md` (master brief), `GAME_DESIGN.md` (systems, gates), `docs/story/SCRIPT.md` (the only storyline), `VISUAL_BIBLE.md`, `SOURCING.md`, `DEPLOYMENT.md`, `assets.json`.

## Commands

`npm run dev` · `npm test` · `npm run build` · `npm run desktop` (after build) · `npm run site` (what kaand.live serves)

Pushing `main` publishes https://kaand.live. Run the tests and `npm run site` first; use a branch for unfinished work.

## Orchestration

- **GPT orchestrates:** plans, splits tasks, owns architecture, integrates, reviews, decides.
- **Claude works:** takes one bounded task with named files and acceptance criteria.
- One writer per file at a time. Workers touch only their listed files and report anything else.
- Workers do not spawn subagents. No two models build the same thing.
- Report: files changed, checks run with output, what was skipped. Never claim unrun work.

## Rules

- Spend nothing; buy or enable no paid service without the user's approval. No publishing or deploying without it either.
- Fictional institutions, exams and security. The user decides which people models are used. Adult characters only. Crime stays abstract: no real-world procedures.
- Assets: verify licence, then record source, author, licence, edits and SHA-256 in `docs/assets.json`. No ripped game content.
- Offline play: no runtime network or AI dependency.
- Saves are versioned JSON; bad or blocked storage must not crash.
- Search before making any 3D element, material or animation. First the files the user already saved in `C:/dev/karm-assets` (list and pictures: `docs/LOCAL_LIBRARY.md`), then the web: Poly Haven, ambientCG (materials), Sketchfab, Fab, Mixamo (animation). Build it yourself only if nothing fits, and say what was searched. Accept only licences that allow a commercial game; skip NonCommercial, NoDerivatives, Editorial, Unreal-only and "no AI" items. The user decides what goes in the public repository.
- Reuse before writing; no new dependency without a reason stated in the report.
- Current gate is in `GAME_DESIGN.md`. On 28 December 2026 the user signed off on building the places, missions and background people in `docs/CITY_PLAN.md` and the story draft, using Sol workers. On 1 January 2027 the user made `docs/story/SCRIPT.md` (with the Chai Point rewrite) the only storyline; earlier story files were removed. Anything outside `CITY_PLAN.md` and `SCRIPT.md` still needs explicit user sign-off, and the user reviews each place before it counts as finished.
