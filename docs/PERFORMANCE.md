# Classroom study · 27 December 2026

Initial Vite build, Babylon 9.40.0. Headless Edge 159 on this laptop selected ANGLE D3D11 on the integrated Radeon. Loopback, fresh browser context, external requests blocked. Device pixel ratio 1. Test at 1280 × 720. Browser reports are estimates.

| Observation | Initial result |
| --- | ---: |
| Navigation to scene-ready UI | 6.31 s |
| Median of 120 animation frame intervals | 13.5 ms |
| 95th percentile | 17.2 ms |
| Reported JS heap after sampling | 24,279,081 bytes |
| Initial web folder, 64 files uncompressed | 5,510,943 bytes |
| Initial Windows ZIP, runtime included | 153,118,938 bytes |

The short sample measures callback spacing at the starting view. It does not measure GPU execution time or the full 1080p route. The room has no character draw calls. Compare future captures at identical resolution and settings. Measure VRAM, CPU, GPU utilization, shader warm-up and long-run heap before setting budgets. The first Vite build warned about a 1.42 MB minified entry, about 360 KB gzip. Separate optional chapter code only when there is real content to split.

Edge changed 36–38% of pixels on each movement test vs 0.1% idle. Both messages and replies survived separate reloads. The packaged Windows app opened a WebGL2 context and reported storage access. This host sets ELECTRON_RUN_AS_NODE in the shell, so the launch check cleared that environment variable in the test process. No global settings changed.

## Visual review

The opening view shows twenty bench-desks, bilingual signs, barred window shadows, fans, bottles and papers. The chalkboard softens with distance. Lighting lacks depth under the desks, the floor is conspicuously mottled and the room needs more varied wear. The phone capture shows the correct 38/180 score, Manu's reply and the positive aura notification. Full-lap collision, 1080p discrete GPU, stable 20-minute play, clean-machine portability and character fidelity are unverified.

## RTX comparison

Edge WebGL2 reported NVIDIA GeForce RTX 3050 6GB Laptop GPU through ANGLE D3D11. Same scene start, 1280 × 720, 30 warm-up frames and 120 sampled frame intervals for each mode. First successful full effects comparison in qa/comparison.json.

| Preset | Median | p95 | Reported JS heap | Start |
| --- | ---: | ---: | ---: | ---: |
| Base | 14.0 ms | 19.1 ms | 19.6 MB | 6.50 s |
| Cinema | 13.1 ms | 19.8 ms | 46.4 MB | 4.96 s |

Both directions of G passed. The two runs shared a process and driver caches. Concurrent builds, RAM pressure and timing noise prevent ranking by startup time or claiming a speedup. Repeat on an idle machine over the longer route. A shader chunk connection error in an earlier test led to raising the local QA server backlog to 128. Use a separate build output under node_modules/.margin-test while any workers are rebuilding dist, then run python tools/compare.py node_modules/.margin-test.

Visual comparison showed cleaner sunlight on the floor after fitting the shadow frustum to the room. The first volumetric pass obscured the desks. The revised version reduces density and increases ray sampling. Small glints are still visible along plank edges. Exterior detail is soft. Figures above predate final material tuning.

## Follow-up checks on the RTX 3050

At 1920 × 1080, 120 sampled frames after 30 warm frames produced Base median 13.4 ms and p95 17.4 ms, Cinema median 12.8 ms and p95 17.1 ms. Both used hardware D3D11 and switched correctly via G. This was an idle camera sample before the handset redesign. It does not satisfy the three-minute performance gate.

A separate Edge keyboard trial with the camera aligned straight ahead started at (-0.38, -4.60), walked to z 3.35, crossed to x 2.66, returned down the aisle to z -4.60 and ended at (-0.37, -4.60). Advancing from x -1.60 then stopped at the rear bench within the expected clearance. The menu opened, expanded controls, toggled transparency, launched the phone and switched profiles in the development build.
