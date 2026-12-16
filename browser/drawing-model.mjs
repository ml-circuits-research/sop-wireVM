// One choice from the speech and editing tools available in the scene.
import {blake2b,shake256,sha256} from './drawing-hashes.mjs'
const enc=new TextEncoder(), dec=new TextDecoder()
const person=new Uint8Array(16)
person.set(enc.encode('choice731'))
const yes=value=>value?'True':'False'
const cmp=(a,b)=>a<b?-1:a>b?1:0
function bounded(fn,n) {
  const cache=new Map()
  return k=>{
    if(!cache.has(k)){
      if(cache.size>=n)cache.clear()
      cache.set(k,fn(k))
    }
    return cache.get(k)
  }
}
const order=bounded(s=>Array.from(sha256(enc.encode(s)),x=>x.toString(16).padStart(2,'0')).join(''),4096)
export function moveKey(op,args) {
  const repr=v=>Array.isArray(v)?"('"+v.join("', '")+"')":v
  return op+'('+Object.entries(args).map(([k,v])=>k+'='+repr(v)).join(',')+')'
}
export const orderMoves=(a,b)=>cmp(order(a.key),order(b.key))

async function unpack(buffer) {
  const view=new DataView(buffer),files=new Map()
  let p=0
  while(view.getUint32(p,true)===0x04034b50){
    if(view.getUint16(p+8,true)!==8)throw Error('Unsupported drawing ZIP')
    const nameLength=view.getUint16(p+26,true)
    const name=dec.decode(new Uint8Array(buffer,p+30,nameLength))
    const start=p+30+nameLength+view.getUint16(p+28,true)
    const end=start+view.getUint32(p+18,true)
    const stream=new Blob([buffer.slice(start,end)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))
    const data=await new Response(stream).arrayBuffer()
    if(data.byteLength!==view.getUint32(p+22,true))throw Error('Truncated '+name)
    files.set(name,data)
    p=end
  }
  return files
}
function array(data,type){
  if(dec.decode(new Uint8Array(data,1,5))!=='NUMPY'||new Uint8Array(data)[6]!==1)throw Error('Bad checkpoint')
  return new type(data,10+new DataView(data).getUint16(8,true))
}
function quoted(s) {
  const q=s.includes("'")&&!s.includes('"')?'"':"'"
  return q+s.replaceAll('\\','\\\\').replaceAll(q,'\\'+q).replaceAll('\n','\\n').replaceAll('\t','\\t')+q
}
const bipolar=bounded(key=>{
  const bytes=shake256(enc.encode(key),{dkLen:128})
  return Int8Array.from({length:1024},(_,j)=>bytes[j>>3]&(128>>(j%8))?1:-1)
},2048)
function code(kind,s){return bipolar('('+quoted(kind)+', '+quoted(s)+')')}

// Preserve repeated slots and relation paths. Never inspect word position or case to classify labels.
export function analyse(wires) {
  const arcs=new Map(),verbs=[],values=[],paths=new Map()
  for(const w of wires){
    const out=w.slots.filter(([,v])=>v.startsWith('$')).map(([k,v])=>[k,v.slice(1)])
    arcs.set(w.id,out)
    paths.set(w.id,new Map())
    for(const [k,v] of w.slots)if(v.startsWith('"')){
      const val=JSON.parse(v)
      values.push({id:w.id,slot:w.type+'/'+k,raw:val})
      if(k==='verb')verbs.push([w.id,val.toLowerCase()])
    }
  }
  for(const w of wires){
    const refs=arcs.get(w.id)
    const marker=w.slots.find(([k])=>k==='marker')?.[1]
    const key=w.type+'/'+(marker?JSON.parse(marker).toLowerCase():'')
    for(const [k,a] of refs)if(k==='from'){
      for(const [l,b] of refs)if(l==='to'&&arcs.has(a)&&arcs.has(b))arcs.get(a).push([key,b])
    }
  }
  let steps=0
  for(const [root,verb] of verbs){
    const todo=[[root,'',new Set()]]
    while(todo.length){
      if(++steps>50000)throw Error('The circuit is too complex. Try one short edit.')
      const [id,path,seen]=todo.pop()
      if(seen.has(id))continue
      paths.get(id).set(verb+'\0'+path,[verb,path])
      const next=new Set(seen).add(id)
      for(const [role,ref] of arcs.get(id))todo.push([ref,path+'/'+role,next])
    }
  }
  return values.map(v=>({...v,paths:[...paths.get(v.id).values()]}))
}
function action(c) {
  if(c.op==='ask')return 'ask.'+c.args.problem
  if(c.op!=='set')return c.op
  return 'set.'+c.args.property+(c.args.property==='size'?'.'+c.args.value:'')
}

export async function loadPolicy(buffer,parse){
  const files=await unpack(buffer)
  const keys=array(files.get('keys.npy'),BigUint64Array)
  const vals=array(files.get('values.npy'),Float32Array)
  const vector=array(files.get('vsa.npy'),Float32Array)
  if(keys.length!==vals.length||vector.length!==1024)throw Error('Unexpected drawing model dimensions')
  const weights=new Map()
  keys.forEach((k,i)=>weights.set(k,vals[i]))
  const token=bounded(s=>{
    const bytes=blake2b(enc.encode(s),{dkLen:8,personalization:person})
    return new DataView(bytes.buffer,bytes.byteOffset,8).getBigUint64(0,true)
  },65536)
  const weight=s=>weights.get(token(s))??0
  const speech=new Map(),columns=new Map(),rows=new Map()
  const scales=new Float32Array(files.get('scales.f32'))
  const matrix=new Int8Array(files.get('context.i8'))
  if(files.has('speech.json')){
    const json=name=>JSON.parse(dec.decode(files.get(name)))
    json('classes.json').forEach((k,i)=>columns.set(k,i))
    new BigUint64Array(files.get('cues.u64')).forEach((k,i)=>rows.set(k,i*columns.size))
    if(scales.length!==columns.size||matrix.length!==rows.size*columns.size)
      throw Error('Unexpected joint policy dimensions')
    const contract=parse(dec.decode(files.get('schemas/tools/chat.sop')))
    const allowed=new Set()
    for(const w of contract)if(w.type==='core.slot'){
      const slot=Object.fromEntries(w.slots)
      if(slot.to==='dialog.move'&&slot.key==='source')allowed.add(slot.of)
    }
    for(const [action,entry] of Object.entries(json('speech.json'))){
      if(!allowed.has(entry.tool)||!columns.has(action)||!entry.forms.length)throw Error('Invalid speech tool '+entry.tool)
      speech.set(action,entry)
    }
  }
  const catalog=Object.create(null)
  for(const line of dec.decode(files.get('worlds/drawing/catalog.csv')).trim().split(/\r?\n/).slice(1)){
    const [type,name,value]=line.split(',')
    ;(catalog[type]??=Object.create(null))[name]=value
  }
  const rules=new Map()
  const contract=dec.decode(files.get('schemas/tools/drawing.sop'))
  for(const w of parse(contract.split('\n').filter(s=>s.startsWith('@')).join('\n'))){
    if(w.type!=='tool.param')continue
    const row=Object.fromEntries(w.slots)
    const op=JSON.parse(row.twire).slice('tool.draw-'.length)
    if(!rules.has(op))rules.set(op,[])
    rules.get(op)[Number(row.position)-1]=JSON.parse(row.key)
  }
  function choose(frame,moves){
    const {objects,found,question,messages}=frame
    const labels=new Map(objects.map(o=>[o.id,o.label.toLowerCase()]))
    const kinds=new Map(objects.map(o=>[o.id,o.kind]))
    const known=new Set(labels.values()), observed=new Set(found??[])
    const lookup=found==null?'pending':String(found.length)
    const cues=new Set(['lookup='+lookup,'question='+question,'information='+lookup+'/'+question])
    const evidence=new Map(),queries=new Set(),bundle=new Float32Array(1024)
    function bind(key,v){
      const role=code('slot',key),term=code('value',v)
      for(let i=0;i<1024;i++)bundle[i]+=role[i]*term[i]
    }
    messages.forEach((terms,t)=>{
      for(const {raw,slot,paths} of terms){
        const value=raw.toLowerCase()
        let literal=value
        if(known.has(value))literal='$object'
        else if(value in catalog.colour){literal='$colour';queries.add(value)}
        const base=t+'/'+slot
        bind(base,literal)
        cues.add(base+'='+literal).add('word='+literal)
        if(!evidence.has(value))evidence.set(value,new Set())
        const e=evidence.get(value)
        e.add(base).add(base+'='+literal)
        for(const [verb,path] of paths){
          const rel=base+'@'+path
          cues.add(rel+'='+literal).add(rel+'~'+verb).add(verb+'='+literal)
          bind(rel,verb)
          e.add(rel).add(rel+'~'+verb)
        }
      }
    })
    const norm=Math.max(1,Math.fround(Math.sqrt(bundle.reduce((s,x)=>s+x*x,0))))
    for(let i=0;i<1024;i++)bundle[i]/=norm
    const shared=new Map()
    const active=[]
    if(columns.size)for(const cue of cues){
      const row=rows.get(token(cue))
      if(row!==undefined)active.push(row)
    }
    let best=-Infinity,chosen
    for(const c of moves){
      const a=action(c)
      if(!shared.has(a)){
        const key=code('action',a)
        let dense=0
        for(let i=0;i<1024;i++)dense+=bundle[i]*key[i]*vector[i]
        let s=Math.fround(dense)
        if(columns.size){
          const col=columns.get(a)
          if(col===undefined)throw Error('Unknown action '+a)
          for(const row of active)s+=scales[col]*matrix[row+col]
        }else for(const x of cues)s+=weight(a+'/'+x)
        shared.set(a,s)
      }
      const attrs=new Set()
      for(const [role,x] of Object.entries(c.args))for(const ref of [x].flat()){
        const v=labels.get(ref)??ref.toLowerCase()
        if(labels.has(ref)){
          attrs.add(role+'#'+kinds.get(ref)).add(role+'#observed='+yes(observed.has(ref)))
          if(observed.has(ref))for(const query of queries)for(const loc of evidence.get(query))
            attrs.add(role+'#lookup/'+loc)
        }
        for(const loc of evidence.get(v)??[])attrs.add(role+'@'+loc)
        attrs.add(role+'#source='+yes(evidence.has(v))+'/'+question+'/'+yes(observed.has(ref)))
      }
      let score=shared.get(a)
      for(const x of attrs)score+=weight(a+'#'+x)
      if(score>best){best=score;chosen=c}
    }
    return chosen
  }
  return {choose,catalog,rules,speech}
}
