# First scene decision record · 27 December 2026

**Scope lock.** The classroom is a test only. Wait for the user's explicit satisfaction before starting another scene. Project Margin is temporary. The existing title art is private reference. GPT coordinates and reviews. Assign implementation to Claude workers with separate file ownership.

## Engine shortlist

Decision criteria in order are local browser rendering and offline Windows from one project, visual quality at sustained frame time, authoring cost, and distribution overhead. These are engineering judgments. Only the selected engine has a local test. Demo links are reference examples, with no claimed benchmark.

| Candidate | Renderer and distribution | Authoring and risk |
| --- | --- | --- |
| [Babylon.js](https://github.com/BabylonJS/Babylon.js/) · Apache 2.0 | [WebGPU and WebGL](https://doc.babylonjs.com/setup/support/webGPU), import only needed modules, external glTF scene packs. Chromium desktop or [native runtime](https://www.babylonjs.com/native/) requiring platform integration. | [Feature demos](https://www.babylonjs.com/featureDemos/) cover PBR, retargeting, navigation and physics. Good fit for code review and automated testing. Need to build dialogue direction, streaming policy and animation orchestration. Check individual physics and codec licences. |
| [PlayCanvas](https://developer.playcanvas.com/user-manual/engine/) · [MIT engine](https://github.com/playcanvas/engine) | WebGL2 and WebGPU with small modular JS and GLB loading. Same Windows wrapper options. | [Examples](https://playcanvas.github.io/) include animation, lighting and physics. Standalone code avoids hosted project uploads. Navigation and cinematic tools still need integration. Strong fallback if the Babylon baseline proves heavy. |
| Unity 6 URP | Native Windows and web WASM. [Unity 6.6 supports WebGPU](https://discussions.unity.com/t/webgpu-out-of-experimental-in-unity-6-6/1734694/1). Verify feature parity with WebGL2 on target devices. | Best alternate for humanoid retargeting, Timeline, Cinemachine, NavMesh, PhysX and Addressables. Larger editor and binary pipeline. [Personal eligibility](https://unity.com/pages/license-compliance) depends on finances. Confirm before installing. |
| [Godot 4](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html) · MIT | Windows native. Web export uses WASM and Compatibility WebGL2. Advanced Forward+ effects would diverge. | AnimationTree, physics, navigation, PCK packs and CLI exports are attractive. Prefer GDScript for web. Check [official demos](https://godotengine.org/asset-library/asset?category=10) against web lighting requirements. |
| Unreal | Strong native renderer, Sequencer, Control Rig, AI and streaming. [Pixel Streaming](https://dev.epicgames.com/documentation/en-us/unreal-engine/pixel-streaming-in-unreal-engine) needs a running host per interactive session or shared experience. | No viable supported local browser path identified. GPU servers fail the budget. [Game royalty terms](https://www.unrealengine.com/license) also apply above thresholds. |

**Use Babylon.js for this test.** WebGL2 first for a repeatable baseline. Test WebGPU separately on identical content before adopting it. [Electron](https://www.electronjs.org/docs/latest/tutorial/process-model) bundles Chromium and keeps offline rendering consistent at a download and memory cost. [Tauri](https://v2.tauri.app/distribute/windows-installer/) relies on WebView2 and adds Rust tooling. Re-evaluate if distribution size matters. Reopen Unity if character fidelity or shot authoring fails the classroom gate. No second game codebase.

## Host snapshot

Windows 11 Home Single Language 10.0.26300, Ryzen 7 7735HS (16 logical), Radeon integrated and RTX 3050 Laptop 6144 MiB, 15.19 GiB usable RAM with 0.96 GiB free at inspection, C drive 67.63 GiB free. Node 22.14, npm 10.9.2, Python 3.13.3, Blender 5.3.0, Edge 159, Playwright, Git, CMake, .NET and FFmpeg present. Unity Editor, Godot and Unreal Editor absent from PATH and checked standard locations. No initial Git metadata. Workspace originally held one PNG.

T3 listed Codex, Claude and Antigravity child providers. Claude Opus and Sonnet selected for workers. Blender, BlendSwap, Sculta, Chrome DevTools, Sound and image tools were listed. Availability does not establish authenticated access or asset rights. Relevant local skills include Blender rigging, materials, lighting, export, asset QA, Python patterns and Playwright. Do not upload private content.

## Follow-up in the first classroom

User requested a realistic handset with a familiar messaging layout and no logo. Keep the glass settings menu distinct from the device. Use Indian display lettering on the game layer, and readable smaller type in the chat. The user also requested the local GPU. Both Edge QA and packaged Windows verified NVIDIA D3D11. Prefer this adapter without forcing a system configuration. Keep controls and player choices usable in the cheaper Base profile.
