// Builds what kaand.live serves: website/ at the root and the game in play/. Vercel runs this on every push.
import { cp, rm } from 'node:fs/promises'
import { build } from 'vite'

process.env.VITE_DEMO = '1' // chapters 1 and 2 only: see webDemo in src/city-route.js
await rm('site-dist', { recursive: true, force: true })
await build({ base: './', build: { outDir: 'site-dist/play' } })
await cp('website', 'site-dist', { recursive: true })
