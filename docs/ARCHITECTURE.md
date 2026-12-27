# Test scene architecture

One Vite entry for Edge and the packaged Windows shell. The camera in src/main.js is a standing-height scouting tool. WASD maps to normalized horizontal motion in metres with capped delta time, separate axis checks against room limits and expanded static footprints. Drag controls the view. This is an art and interaction probe. Third-person follow, capsule sweeps, skeletal motion and camera occlusion remain acceptance work within this room.

src/room.js owns set dressing, materials, shadow casters, footprints and fan transforms. src/story.js owns the decision and checkpoint. The phone takes input priority. Browser and desktop have separate local origins. Never infer that a shared schema means synchronization.

## Future interfaces subject to scene approval

Keep deterministic state separate from render objects. Save a version, revision, chapter, checkpoint, objective, branch flags, relationships, evidence, inventory, currency, aura and seed. Validate before applying. Keep a last-known-good copy on migration. For divergent revisions offer both copies and an explicit choice. Make cloud export optional.

Promote the provenance registry to a build manifest with content-addressed shared packs and scene dependency lists. Load only the shared closure and active scene, verify hashes before committing, retry failed chunks, preserve the old release until the new closure is complete. Reference-count shared resources and dispose scene-only containers. Opt into prefetch on unmetered links. Check browser quota and handle eviction by re-fetching assets independently of saves. Package the same files locally for Windows. None of this requires a network account for the test.

## Graphics comparison

Cinema is the default. G reloads at the start mark with the other quality parameter. The phone answer stays on the same origin. A full reload keeps render targets, lights and temporal state independent and releases the previous graphics context. Base keeps the procedural room, scan-based PBR materials, normal and roughness maps, basic contact shading and filtered shadows.

Cinema adds an HDR environment and image-based lighting, seeded wear and plant geometry, a floor mirror with a roughness mask, and thickness-dependent subsurface translucency on leaves. The leaf approximation transmits diffuse light. No skin diffusion profile is simulated. Ambient occlusion uses a geometry buffer. Soft 5×5 PCF shadows, tone mapping, colour curves and camera motion blur run in the grading module. Reduced motion disables blur. Window scattering is integrated along the view ray, bounded by scene depth. Dust positions are evaluated on the GPU from fixed seeds and time. The room is authored for one sun direction.

Electron requests the high-performance GPU on launch. Check the renderer in the packaged smoke output. Driver selection remains OS-dependent. Browser QA requests the same GPU in its own subprocess. No system-wide preference is changed.
