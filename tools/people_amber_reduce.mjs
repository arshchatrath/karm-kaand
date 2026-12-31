import fs from 'node:fs'
import { MeshoptSimplifier } from 'meshoptimizer'

const [input, output, target] = process.argv.slice(2)
await MeshoptSimplifier.ready
const data = fs.readFileSync(input)
const buffer = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength)
const [vertices, indices] = new Uint32Array(buffer, 0, 2)
const positions = new Float32Array(buffer, 8, vertices * 3)
const attributes = new Float32Array(buffer, 8 + vertices * 12, vertices * 5)
const triangles = new Uint32Array(buffer, 8 + vertices * 32, indices)
const [result] = MeshoptSimplifier.simplifyWithAttributes(
  triangles, positions, 3, attributes, 5, [.17, .17, .17, .5, .5],
  null, Number(target) * 3, .08, ['Permissive', 'Prune'],
)
fs.writeFileSync(output, Buffer.from(result.buffer, result.byteOffset, result.byteLength))
