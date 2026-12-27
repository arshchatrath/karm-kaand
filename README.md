# Project Margin

Private test of one coaching classroom. The working title is provisional. No further scene production until the user approves this room.

## Play locally

Use Node 22 and npm. On Windows PowerShell run `npm.cmd ci` on a fresh checkout, then `npm.cmd run dev` and open the printed loopback URL. For the production bundle run `npm.cmd run build` and `npm.cmd exec -- vite preview --host 127.0.0.1`. Serve dist over HTTP. Double-clicking HTML bypasses the module loader's required origin.

On Windows run `npm.cmd run desktop` after build. For a portable copy run `node tools/package.cjs`, extract the resulting ZIP in release and launch Project-Margin.exe with its sibling files intact. The packaging folder is generated output. Keep personal files elsewhere.

**WASD** moves the scouting camera. **Drag** to look. **P** opens Manu's message. Pick either answer and reopen after reload to test persistence. Replay resets the local answer. Only this choice persists, separately per browser origin and Windows app. Blocked storage limits progress to the session. F11 toggles Windows fullscreen.

## Working together

Work on a branch and open a pull request into `main`. One owner per file at a time. Give your AI [this prompt](docs/TEAMMATE_PROMPT.md); it covers the quality bar, file ownership and asset rules. Raw models stay outside git in `C:/dev/karm-assets`. Keep this repository private.

## Verify

- `npm.cmd test` checks both replies and checkpoint edge cases.
- `python -m pytest -q` checks the texture registry.
- After building, `python tools/smoke.py` runs installed Edge on loopback with external requests blocked. Requires Python 3.11+, Playwright, Pillow and pytest for QA. See qa for screenshots and measurements.
- `npm.cmd run desktop -- --smoke-test` checks the Windows shell. Repeat with the packaged executable.

[Progress](docs/PROGRESS.md) · [Next checks](docs/TASKS.md) · [Measurements](docs/PERFORMANCE.md) · [Engine decision](docs/DECISIONS.md) · [Architecture](docs/ARCHITECTURE.md) · [Source brief](docs/BRIEF.md)

## Graphics test

Cinema is the default. Press G to switch between Base and Cinema. Each switch reloads the room. Close the phone first. Arrow keys also turn the camera. Run python tools/compare.py after building to check both presets. The portable executable requests the discrete GPU. Use it for the most consistent comparison. If the hosting terminal sets ELECTRON_RUN_AS_NODE, launch through Explorer or clear that variable in just the launch shell.

Press T for solid panels or glass. This preference is local. The game defaults to glass even if the OS reduces transparency. High contrast still forces solid panels. The phone hides the objective while open. The local archives are private tests. Extract the Windows archive fully before launching. The web archive must be served over HTTP.

Escape pauses the room. The glass menu has Resume, Graphics, Transparency, Controls and Open phone. While the handset is open Escape belongs to the handset. The messaging interface runs entirely locally. No accounts, payments or real messages are involved.
