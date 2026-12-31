import {MeshoptEncoder} from "meshoptimizer"
import fs from 'node:fs'
import assert from 'node:assert/strict'
// Offline only. Undo the vertex remap so morphs, weights and UVs remain byte-identical.
await MeshoptEncoder.ready
const folder = 'qa/base-cast/playable/'
const report = {}
function misses(indices,n){
  const cache=[]
  let count=0
  for(const i of indices){
    const p=cache.indexOf(i)
    if(p<0)count++
    else cache.splice(p,1)
    cache.unshift(i)
    if(cache.length>n)cache.pop()
  }
  return count
}
function tris(a) {
  const result=[]
  for(let i=0;i<a.length;i+=3) result.push(a[i]+','+a[i+1]+','+a[i+2])
  return result.sort()
}
for (const actor of ['kabir','ira','ira-father']){
  const base=folder+actor
  report[actor]={}
  const buf=fs.readFileSync(base+'.bin')
  const data=JSON.parse(fs.readFileSync(base+'.babylon'))
  for(const mesh of data.meshes){
    if(!['face','eyes','solid','curls'].includes(mesh.name))continue
    const [offset,count]=mesh.indices
    const input=new Uint32Array(buf.buffer,buf.byteOffset+offset,count)
    const temp=input.slice()
    const [remap,used]=MeshoptEncoder.reorderMesh(temp,true,false)
    const reverse=new Uint32Array(used)
    remap.forEach((next,i)=>{if(next!==0xffffffff)reverse[next]=i})
    const output=temp.map(i=>reverse[i])
    assert.deepEqual(tris(input),tris(output))
    const score=[16,32].map(n=>[misses(input,n),misses(output,n)])
    const better=score.every(([a,b])=>b<a)
    report[actor][mesh.name]={triangles:count/3,LRU16:score[0],LRU32:score[1],applied:better}
    if(better)input.set(output)
  }
  fs.writeFileSync(base+'.bin',buf)
}
fs.writeFileSync('qa/base-cast/cache.json',JSON.stringify(report,null,2))

