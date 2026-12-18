// Apply the same browser function to each unique wire from the signed replay.
// Edges are sparse metadata, not extra observation tokens.
import {readFileSync,writeFileSync} from 'node:fs'
import {space} from './space.mjs'
const [out,params]=process.argv.slice(2)
const map=space(JSON.parse(params))
const data=f=>{
  const b=readFileSync(out+'/'+f)
  return new Uint32Array(b.buffer,b.byteOffset,b.byteLength/4)
}
const src=data('triples'),sizes=data('sizes')
const separate=src.slice(),linked=src.slice()
const edge=[],starts=new Uint32Array(sizes.length+1)
const positions=new Int32Array(sizes.length)
let i=0
for(let w=0;w<sizes.length;w++){
  const start=i,f=[]
  for(let j=0;j<sizes[w];j++,i+=3)f.push([src[i],src[i+1],src[i+2]])
  const t=map(f)
  positions[w]=t.self??-1
  for(let j=0;j<f.length;j++){
    if(t.separate[j]!==f[j])separate.set(t.separate[j],start+3*j)
    if(t.linked[j]!==f[j])linked.set(t.linked[j],start+3*j)
  }
  for(const [target,role] of t.edges)edge.push(target,role)
  starts[w+1]=edge.length/2
}
if(i!==src.length)throw Error('Partial bank')
for(const [k,v] of Object.entries({separate,linked,starts,positions,edge:Uint32Array.from(edge)}))
  writeFileSync(out+'/'+k,v)
