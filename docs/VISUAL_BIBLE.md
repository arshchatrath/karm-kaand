# Visual bible

Reference: `qa/reference.jpg`. It sets **mood only**. Do not reuse its title, the real exam name on its answer sheet, or its artwork in the game.

## Direction

Grounded, photographic-leaning 3D India: lived-in, warm, a little worn. The thriller lives in the light and the UI; the comedy lives in the writing. No low-poly, toy or flat-shaded look.

## From the reference

- Case-file collage: aged paper, red thread, clipped photos, ink stamps, torn labels. Use for menus, chapter cards, endings.
- Near-black ground, off-white type, one red accent. Night corridors lit by a single source.
- Devanagari and Latin side by side.

## Palette

| Role | Hex |
|---|---|
| ink (UI ground) | `#12100E` |
| paper | `#D9CBB0` |
| kaand red (danger, choice, stamps) | `#B3261E` |
| afternoon sun | `#FFCA85` |
| cool bounce / tube light | `#E8F4FF` |
| institute green-grey (walls, boards) | `#5E6B5A` |

## Classroom (slice)

Morning batch: hard low sun through barred windows, soft cool bounce, ceiling fans turning. Plaster walls with scuffs and damp, concrete floor, wooden bench-desks with scratches, chalkboard with real working, result list, rank-holder posters (fictional faces and names), bags, bottles, chappals and shoes, wires, a wall clock.

Scale in metres: room about 10 × 12, ceiling 3.7, bench seat 0.45, desk 0.75, standing eye 1.6.

Night chapters: same materials, one practical light per space, deep but readable shadows.

## Characters

Adult proportions, contemporary Indian students: varied skin tones, builds and hair; everyday clothes. No frozen or identical NPCs: each has an idle and one habit.

**Close-up target** (set by the user, 28 December 2026; picture in `qa/casting/character-target.png`, not in git, source unknown: a quality reference only, never copy the face). Kabir and other main characters must hold up with the face filling the frame:

- pores and fine lines that catch the light; uneven colour, redder at nose, ears and lips
- soft light bleeding through skin at shadow edges and ears
- wet eyes with depth, a clear highlight and a shadow under the lid
- separate hair strands with flyaways; brows and stubble made of hairs, not painted on
- one strong side light with real shadow, never flat front light

Background students use a lighter version.

## UI

Phone and dialogue are plain and legible; collage texture stays behind text, never under it. Text contrast ≥ 4.5:1, body ≥ 16 px at 1080p.

## Acceptance

Capture four fixed viewpoints (door, back bench, window, close-up of an NPC) at 1080p and keep them in `qa/`. Pass when **all** hold:

- [ ] no visible untextured or placeholder mesh (placeholders are logged if present)
- [ ] no floating or intersecting props; contact shadows under furniture and feet
- [ ] texel density consistent: nothing within 2 m visibly blurry
- [ ] sun direction and shadows agree; no clipped whites or crushed blacks beyond 1% of the frame
- [ ] texture repetition not obvious from any fixed viewpoint
- [ ] characters animate with no foot sliding or T-pose
- [ ] no real brand, institution, exam or person visible
- [ ] human review scores ≥ 4/5 on light, materials, clutter and characters, each
