# Distribution plan

## Live website and browser game, 31 December 2026

- https://kaand.live/ is the promo site in `website/`. https://kaand.live/play/ is the game. Both come from one build.
- **To publish: push to `main`.** Vercel project `karm-kaand` runs `npm run site` as set in `vercel.json` and replaces the live site when the build passes. Other branches get a private preview link and leave the live site alone.
- The web game ends after Chapter 2. Later places show as “Coming soon”. The desktop and dev builds have every chapter. To open more, update `afterDemo`, `DEMO_CHAPTERS` (and the same number in `index.html`) and the ending in `src/city-route.js`.
- Check it first with `npm run site`, then `npm run site:preview`.
- **To undo:** `git revert` the commit and push, or promote an older deployment in Vercel.
- The opening scene fetches about 34 MB and the street about 93 MB. The Vercel Hobby plan is free, for non-commercial use, with roughly 100 GB of transfer a month: about 1,000 short plays. Check usage before sharing the link widely.
- Never commit `.env`, `.vercel/`, `audio/`, `qa/` or raw downloads.

## Earlier private builds

The connected game build has 342 files totalling 143,915,803 bytes. The largest file is 5,914,672 bytes. The Windows ZIP is 254,122,963 bytes and the web ZIP is 104,852,398 bytes. The latter needs a static HTTP origin. Browser offline restart and a clean Windows machine test remain pending.

To reproduce the local candidate from the project root, run `npx vite build --base=./ --outDir node_modules/.margin-release`, then `node tools/package.cjs --candidate --isolated`. The packager prints a fresh folder under `qa/`. Compare both ZIPs and the extracted Windows game with the same build before replacing a previous release. Run `tools/smoke_story_route.py` against that build for the chapter transitions. It uses mission completion fixtures, so also run `tools/smoke_house.py` and `tools/smoke_missions.py` for gameplay.

## Game hosting proposal

Reviewed 27 December 2026. Recheck provider limits against the actual export and account before game launch.

**Start with a static browser pilot on Cloudflare Pages and a complete Windows build on itch.io via butler.** Keep the browser version playable without installation using the local GPU. Fetch the runtime, shared dependencies and Chapter 1 first. Load later chapters on demand and offer prefetch on suitable connections. Validate full browser distribution separately once actual traffic and file sizes are known.

## Earlier size estimate, before the connected build

If approved, link the browser game and Windows download from the live website. Publish only staged runtime files.

On the earlier `qa/street-verified` build, a clean local Edge Base-mode classroom run at 640 × 360 requested 70 distinct files totalling 27,144,526 bytes through the ready signal. This estimate uses local file sizes. Recheck Cinema mode and a real HTTPS preview before game launch.

## Provider fit

| Option | Relevant limits and decision |
| --- | --- |
| Cloudflare Pages Free | [20,000 files per site, 25 MiB each](https://developers.cloudflare.com/pages/platform/limits/). No aggregate byte allowance stated there. [Static requests are unmetered](https://developers.cloudflare.com/pages/functions/pricing/) when they bypass Functions. This gives no guaranteed transfer capacity. Check the runtime itself fits. |
| Cloudflare CDN | [512 MB cacheable object limit on Free](https://developers.cloudflare.com/cache/concepts/default-cache-behavior/). This cache requires an origin. [CDN terms](https://www.cloudflare.com/service-specific-terms-application-services/) restrict large files, video and disproportionate media traffic. Avoid proxying a bulk download mirror through the free CDN. Confirm eligibility before scaling media delivery. |
| itch.io | [HTML5 ZIP](https://itch.io/docs/creators/html5) allows 1,000 extracted files, 500 MB combined, 200 MB each. Suitable for a self-contained demo using relative paths. [butler](https://itch.io/docs/butler/pushing.html) supports Windows builds up to 30 GB unpacked and incremental updates. The [creator FAQ](https://itch.io/docs/creators/faq) advises at most ten uploads per page. Check account limits and anticipated large download volumes with support. No guaranteed monthly transfer or download count is specified there. |
| GitHub | [Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) caps a site at 1 GB with a soft 100 GB/month transfer limit. Use only for a small landing page. [Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) allows 1,000 assets per release, each strictly below 2 GiB, with no stated aggregate release size or bandwidth cap. Possible Windows fallback using numbered archive parts and checksums in a suitable public project, subject to [acceptable use](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies). |
| Supabase Free | [50 MB per file](https://supabase.com/docs/guides/storage/uploads/file-limits), [1 GB storage, 5 GB egress and 5 GB cached egress](https://supabase.com/pricing) in separate pools. Consider only for optional save sync. |
| Cloudflare R2 Standard | Potential chapter origin if billing is later approved. [Included monthly](https://developers.cloudflare.com/r2/pricing/) are 10 GB-month, 1 million Class A operations and 10 million Class B operations, with free direct egress. Excess usage can incur charges. [Multipart objects reach about 4.995 TiB](https://developers.cloudflare.com/r2/platform/limits/). Use a [custom domain](https://developers.cloudflare.com/r2/buckets/public-buckets/) for production because r2.dev is rate limited. |

## Monthly transfer scenarios

Illustrative compressed bytes delivered to players, in decimal units. Assume a 150 MB first session, 30% of browser players fetching another 1.5 GB on average, and 10% extra browser traffic for retries or eviction. That gives (0.15 + 0.30 × 1.5) × 1.10 = **0.66 GB per browser player**. Windows assumes one 4 GB download. Columns are alternative cohorts. For a mixed launch multiply each per-player estimate by its own audience.

| Players | First session only | Browser including progression | Windows only |
| ---: | ---: | ---: | ---: |
| 1,000 | 150 GB | 660 GB | 4 TB |
| 10,000 | 1.5 TB | 6.6 TB | 40 TB |
| 100,000 | 15 TB | 66 TB | 400 TB |

Even the smallest first-session cohort exceeds the GitHub Pages soft limit. At 100,000 players, 120 uncached R2 reads each would consume 12 million operations, above the included allowance. Edge cache hits reduce origin reads while players still receive the bytes. Measure cold and warm transfers, completion rates, patches and peak concurrency during a limited pilot. If hosts cannot confirm capacity at zero cost, stagger invites, seek sponsored hosting or keep a public browser demo and distribute the full Windows edition while full web hosting remains unresolved.

## Release checks

1. Serve over HTTPS. Check [WebAssembly streaming](https://developer.mozilla.org/en-US/docs/WebAssembly/Reference/JavaScript_interface/instantiateStreaming_static) receives `application/wasm` even with gzip or Brotli. Verify matching `Content-Encoding` and decoded hashes. itch.io handles gzip and named `.br` files. Check actual responses on each host, including missing asset errors.
2. Prefer same-origin assets. For external packs configure CORS for the game origin, GET and HEAD, and expose any required range or ETag headers. For shared-memory threads configure [isolation](https://developer.mozilla.org/en-US/docs/Web/API/Window/crossOriginIsolated) via [Pages headers](https://developers.cloudflare.com/pages/configuration/headers/) with `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp`. Test dependencies and `crossOriginIsolated` inside any iframe. Keep a single-thread fallback.
3. Revalidate HTML and the version manifest. Cache immutable hash-named assets. [Pages returns 200 for range requests](https://developers.cloudflare.com/pages/configuration/serving-pages/), so resume by tracking verified chunks and retrying missing ones. Elsewhere test for 206 and correct `Content-Range` before relying on byte offsets.
4. Offer selected or all chapters offline only after checking [storage availability and eviction](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria). Use a service worker and Cache Storage, estimate quota, request persistence, display bytes remaining and allow deletion. Verify shared dependencies before marking ready. Test offline restart, quota errors and redownload after eviction. Keep saves separate in IndexedDB with versioned export/import, especially before switching domains.
5. Bundle all chapters, dependencies, licences and credits for Windows. Test on a clean offline machine. Round-trip checkpoints in both directions and verify branching state across versions before release.
