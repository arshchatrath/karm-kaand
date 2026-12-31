// Node-only dialogue production. The offline game uses exported audio.
import { loadEnvFile } from 'node:process'

if (!process.env.ELEVENLABS_API_KEY) {
  loadEnvFile(new URL('../.env', import.meta.url))
}
if (!process.env.ELEVENLABS_API_KEY) {
  throw new Error('Set ELEVENLABS_API_KEY in the environment or project .env')
}

const { ElevenLabsClient } = await import('@elevenlabs/elevenlabs-js')
export const elevenlabs = new ElevenLabsClient()
