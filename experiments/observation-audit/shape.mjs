// Only public encoder data and typed numerical symbols are used. No prompt,
// next action, prefix result after the first choose, or gold state is consulted.
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {atomBytes,bundle,seed} from '../../browser/editor-encoder.mjs'

const root=process.argv[2]
function read(name){
  const b=readFileSync(join(root,name))
  return new Uint32Array(b.buffer,b.byteOffset,b.byteLength/4)
}
const bank=name=>read('../bank/'+name)
const lengths=bank('sizes'),positions=bank('positions'),classes=read('class.u32')
const features=bank('triples'),edge=bank('edge'),start=bank('starts')
const data=read('wire.u32'),begin=read('begin.u32'),length=read('length.u32'),dev=read('dev.u32')
const value=seed('rvalue'),address=seed('raddress')
const key=(a,offset,count)=>Buffer.from(a.buffer,a.byteOffset+offset*4,count*4).toString('base64')
const offsets=new Uint32Array(lengths.length+1)
for(let i=0;i<lengths.length;i++)offsets[i+1]=offsets[i]+lengths[i]
assert.equal(features.length,offsets.at(-1)*3)

function shapes(){
  const kinds=new Uint32Array(lengths.length)
  const literals=new Uint32Array(offsets.at(-1)),at=new Uint32Array(lengths.length+1)
  const dict=new Map()
  const scratch=new Uint32Array(1+3*lengths.reduce((a,b)=>Math.max(a,b),0))
  let k=0
  for(let w=0;w<lengths.length;w++){
    const n=lengths[w]*3
    scratch[0]=classes[w]
    scratch.set(features.subarray(offsets[w]*3,offsets[w+1]*3),1)
    for(let p=1+4*3;p<=n;p+=6){
      assert.equal(scratch[p-2],scratch[p+1])
      if(scratch[p]===address)continue
      assert.equal(scratch[p],value)
      literals[k++]=scratch[p+1]
      scratch[p-2]=scratch[p-1]=scratch[p+1]=scratch[p+2]=0
    }
    at[w+1]=k
    const id=key(scratch,0,n+1)
    if(!dict.has(id))dict.set(id,dict.size)
    kinds[w]=dict.get(id)
  }
  return {kinds,literals,at}
}

function overlap(){
  const {kinds,literals,at}=shapes()
  const results=new Uint32Array(begin.length),train=new Set(),pattern=new Set()
  const scratch=new Uint32Array(1+length.reduce((a,b)=>Math.max(a,b),0) * (1+lengths.reduce((a,b)=>Math.max(a,b),0)))
  // Retain equality of literal values across all wires. Every distinct value,
  // including a number, is replaced by its first-occurrence ordinal per request.
  const names=new Map()
  for(let split=0;split<2;split++)for(let i=0;i<begin.length;i++)if(dev[i]===split){
    names.clear()
    let p=length[i]+1
    scratch[0]=length[i]
    for(let j=0;j<length[i];j++){
      const w=data[begin[i]+j]
      scratch[j+1]=kinds[w]
      for(let t=at[w];t<at[w+1];t++){
        const id=literals[t]
        if(!names.has(id))names.set(id,names.size)
        scratch[p++]=names.get(id)
      }
    }
    const bare=key(scratch,0,length[i]+1),withNames=key(scratch,0,p)
    if(!split){train.add(bare);pattern.add(withNames)}
    else results[i]=pattern.has(withNames)?2:train.has(bare)?1:0
  }
  writeFileSync(join(root,'overlap.u32'),new Uint8Array(results.buffer))
  return {training_shapes:train.size,training_patterns:pattern.size}
}

const atoms=new Map()
function firstWord(id){
  let n=atoms.get(id)
  if(n===undefined){n=new DataView(atomBytes(id,32).buffer).getUint32(0,true);atoms.set(id,n)}
  return n
}
function mix(x){
  x=Math.imul(x^(x>>>16),0x7feb352d)
  x=Math.imul(x^(x>>>15),0x846ca68b)
  return (x^(x>>>16))>>>0
}
function effective(name,features){
  // A necessary equality filter only. Equal integer bundles must have equal
  // sums of XOR words, a linear combination of their first 32 channels.
  // Equal learned term multisets and equal graph edges must have equal sums.
  const canonical=Uint32Array.from({length:lengths.length},(_,i)=>i)
  const linked=name==='linked',seen=new Map()
  const scratch=new Uint32Array(6),buckets=new Map()
  function exact(w){
    const pairs=[],terms=[],edges=[]
    for(let j=3*offsets[w];j<3*offsets[w+1];j+=3){
      pairs.push([features[j],features[j+1]])
      terms.push(features[j+2])
    }
    if(linked)for(let i=start[w];i<start[w+1];i++)edges.push([edge[i*2],edge[i*2+1]])
    return JSON.stringify([classes[w],positions[w],Array.from(bundle(pairs,1024)),terms.sort((a,b)=>a-b),edges.sort()])
  }
  function orderedBag(w){
    const pairs=[]
    for(let j=3*offsets[w];j<3*offsets[w+1];j+=3)pairs.push([features[j],features[j+1],features[j+2]])
    return JSON.stringify(pairs.sort())
  }
  let checked=0,collisions=0,reordered=0
  for(let w=1;w<lengths.length;w++){
    let a=0,b=0,c=0
    for(let j=3*offsets[w];j<3*offsets[w+1];j+=3){
      a+=(firstWord(features[j])^firstWord(features[j+1]))>>>0
      const t=features[j+2]
      b+=mix(Math.imul(t,0x7feb352d))
    }
    if(linked)for(let i=start[w];i<start[w+1];i++)c+=mix(edge[i*2]^Math.imul(edge[i*2+1],0x7feb352d))
    scratch[0]=positions[w];scratch[1]=classes[w];scratch[2]=lengths[w]
    scratch[3]=a;scratch[4]=b;scratch[5]=c
    const code=key(scratch,0,6),other=seen.get(code)
    if(other===undefined){seen.set(code,w);continue}
    checked++
    let keys=buckets.get(code)
    if(!keys){keys=new Map([[exact(other),other]]);buckets.set(code,keys)}
    const signature=exact(w)
    if(keys.has(signature)){
      collisions++
      canonical[w]=keys.get(signature)
      if(orderedBag(w)===orderedBag(canonical[w]))reordered++
    }else keys.set(signature,w)
  }
  writeFileSync(join(root,name+'.u32'),new Uint8Array(canonical.buffer))
  return {symbols:lengths.length-1,checked,collisions,reordered}
}
const report=overlap()
report.effective={}
for(const name of ['control','separate','linked']){
  report.effective[name]=effective(name,name==='control'?features:bank(name))
}
console.log(JSON.stringify(report))
