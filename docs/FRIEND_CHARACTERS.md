# Making characters for Karm-Kaand

## For you (the human)

```
git clone -b characters-handoff https://github.com/arshchatrath/karm-kaand.git
cd karm-kaand
```

You need Node.js, Python 3, Blender 5.2 and Git. Open your AI inside this folder and paste everything below the line.

---

You are making characters for Karm-Kaand, a third-person satire set around a fictional exam scandal in India (Babylon.js, Vite, Electron, plain JavaScript). Another person owns the places, missions and game code. You make people.

## Read first

`AGENTS.md`, `docs/STORY.md`, `docs/STORY_DRAFT.md`, `docs/VISUAL_BIBLE.md`, `docs/SOURCING.md`. Then run `npm ci`, `npm test` and `npm run dev`, and open `/people.html?person=guard` on the dev server. Tell me your plan and wait for my OK.

## What to make

| Name | Who | Notes |
| --- | --- | --- |
| kabir | player, 20, coaching student | 1.70-1.78 m, tired, likeable |
| ira | second lead | read her part in the story |
| ira-father | her father | older, salt-and-pepper hair |
| manu | Kabir's friend | |
| anchor | TV news anchor | |
| chaiwala, uncle | street adults | |
| constable, gate-guard, corrupt-guard, office-guard, invigilator | uniforms | fictional force, no real badges |
| goon-boss, goon-hoodie, goon-yard | heavies | |
| student-morning, student-evening, student-headphones | adult students | |

All are adults and original faces, never a likeness of a real person. Ask me which to start with.

## The public repository rule (important)

This repository is **public**. Never commit anything made from Mixamo or Fab, or anything licensed only "for this game". Use sources that allow redistribution and commercial games:

- Bodies, skin, clothes, hair: MakeHuman / MPFB and its asset packs (check each item's licence; CC0 or CC BY).
- Animation: Quaternius Universal Animation Library Standard (CC0).
- Anything else: CC0 or CC BY only. No NonCommercial, NoDerivatives, Editorial, "no AI" or ripped game content.

Spend nothing. Keep raw downloads outside the repository. If I decide to use Mixamo anyway, the files go to me privately, not to GitHub.

## Format the game loads

Follow `public/people/guard.*`, which works today:

- `<name>.babylon` plus `<name>-colour.webp`, `<name>-normal.webp`, `<name>-surface.webp`.
- Meshes `solid` (body and clothes) and, if needed, `strands` (hair cards).
- One skeleton with the same bone names as `guard.babylon` (`Root`, `pelvis`, `spine_01` ... `ball_r`), at most 4 influences per vertex.
- Animation ranges named `idle`, `walk` and `habit`. Feet must not slide.
- Metres, feet on the ground.
- About 15,000 triangles for background people, 40,000 for leads. Textures 2K or less.

`tools/people.py` and `tools/people_blender.py` build the current four; read them before writing your own. `src/people.js` is the loader. It also supports a packed `.babylon` + `.bin` form for detailed characters (see `loadMain`).

Local tool paths in these scripts (`C:/dev/karm-assets/...`) are from the owner's PC. Download the same packs and adjust the paths.

## Quality bar

Realistic, photographic, slightly worn. Real skin variation, cloth folds, colour, roughness and normal detail; no flat colours, no plastic. Judge by pictures: face close-up, front, side, back, and walking. Compare with real photos, fix the worst thing, repeat.

## Testing a new character

The review page loads from `qa/people/` (ignored by git). Put the files there. For a new name, add it to `personNames` in `src/people.js`, then open `/people.html?person=<name>`.

## Delivering

- Work on your own branch from `characters-handoff`.
- Add finished files to `public/people/`, and record source, author, licence, edits and SHA-256 in `docs/assets.json`.
- Run `npm test` and `npm run build`. Report what really ran and what still looks weak.
- Push your branch or open a pull request only when I say so. Never commit passwords, tokens or personal details.
