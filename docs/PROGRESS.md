# First scene · integration

The workspace started with one PNG. The original remains unchanged. The [full request](BRIEF.md) is archived. Later instructions limit work to a classroom test and reserve implementation for Claude with GPT coordination.

Environment and engine survey recorded. Nine surface maps acquired and registered. Candidate rigs, props and room tone remain under review. Four story unit tests and ten asset checks passed. Initial build attempted before the room module existed and failed import resolution. See PERFORMANCE.md for integrated results.

The test camera, one phone choice and local answer checkpoint are separate from the planned third-person slice. No protagonist, NPC performances, ambient audio, cross-device saves or subsequent levels are approved as complete. No deployment or purchase.

## Integrated graphics test

The missing room import was resolved. Both presets render on the laptop RTX 3050. All four story tests and 22 asset checks passed in the local environment. The fallback view appeared with WebGL2 disabled. The first scene now includes a versioned phone answer and glass interface. Press T for solid panels. G switches graphics profiles and resets the camera. The room is still an environment study.

The local design gate ended OPEN with 19 findings, zero waivers. Seven concern Babylon shader template tokens before engine preprocessing. Others concern landing-page copy, CTA, visual detection, entrance, hero layout, container margins, fallback and a fixed control over the canvas. The HUD intentionally overlays the scene. Keep gameplay free of promotional sections. Manual checks showed a 34 px gap between the objective and footer at 320 and 390 CSS pixels before the final typography change. The gate has not certified this game. Actual rendering and interaction are tested separately.

The local Codex harness hooks and Claude token-saving modules were present. Input routing and browser image reduction were recorded. Savings estimates are not bills. Avoid concurrent checks on dist. For an isolated Windows build use npm run build -- --outDir node_modules/.margin-release --emptyOutDir then node tools/package.cjs --isolated.

The integrated handset includes a chat, home view and mock score. The pause menu is independent and suspends rendering. Tested navigation, replay and close in Edge, including 320 and 390 CSS pixel widths. The production smoke test checked Escape handling, movement, glass/solid switching, aura, both reply paths and reloads. The Windows archive started successfully on the local RTX 3050. The private web archive uses relative paths. No later scene has been created.

## Realistic classroom pass

Bounced light is path traced in Blender Cycles and shipped as a lightmap (`public/room-light.*`, loaded by `src/light.js`). The sun stays real time. **After changing geometry or tints in `src/room.js`, run `python tools/bake.py`**; a mismatched bake is skipped with a console warning. `python tools/angles.py` photographs seven fixed viewpoints into `qa/angles/`. SSAO was removed because the bake replaces it. Characters and other moving meshes are lit by the sun, the hemispheric light and the HDR environment, not the bake. Walls, floor, benches and door use new CC0 Poly Haven scans; stains and peeling paint are added in the wall shader.

## Props and team workflow · 27 December 2026

- `tools/fetch_sketchfab.py` downloads CC BY and CC0 models to `C:/dev/karm-assets` (or `KARM_ASSETS`). `tools/props.py` shrinks them with Blender into `src/props/*.json` and `public/prop-*.jpg`, then writes the credits. Raw models never enter git.
- The almirah, fan, backpacks, bottles and the apartment block outside the windows are now real models.
- `tools/bake.py` bakes bounced light into `public/room-light.*`. Moving or adding fixed geometry in `src/room.js` makes that bake stale and needs a new one.
- `tools/angles.py` photographs the room into `qa/angles/` for review.
- Known weak spots: green dustbin, very clean posters, flat ground outside, dark almirah corner, teacher's chair.
- Next for the set: the coaching centre exterior. The source model is downloaded but not converted.
- Working with a teammate: [prompt for their AI](TEAMMATE_PROMPT.md).
