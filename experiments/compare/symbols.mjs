// An input projection for the wire experiment only. The executor always uses
// its original menu, identifiers, state, permissions and evidence.
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {represent,get} from '../../browser/editor-wires.mjs'
import {constantFeatures} from '../../browser/editor-encoder.mjs'

export const held=new Set(['field.hobby','kind.group','fresh.group'])
const types=new Map([['dialog.category','kind'],['dialog.predicate','field']])
function order(n,key){
  const a=Array.from({length:n},(_,i)=>i)
  const bytes=createHash('sha256').update(key).digest()
  assert(n<=bytes.length)
  for(let i=n-1;i>0;i--){
    const j=bytes[i]%(i+1)
    ;[a[j],a[i]]=[a[i],a[j]]
  }
  return a
}
export function projection(c,session,train){
  const pointsToHidden=w=>w.slots.some(([,kind,v])=>kind==='ref'&&held.has(v))
  const source=train?c.public.filter(w=>!held.has(w.id)&&!pointsToHidden(w)):c.public
  const names=new Map(),handle=new Map(),back=new Map()
  const exposed=source.slice()
  for(const [type,prefix] of types){
    const slots=source.flatMap((w,i)=>w.type===type&&!get(w,'fresh')?[i]:[])
    // Swap the apparent labels and addresses as one card. At evaluation we
    // rename only, keeping every position fixed to isolate the lexical effect.
    const perm=order(slots.length,JSON.stringify([session,prefix]))
    for(const [i,j] of perm.entries()){
      const real=source[slots[i]],alias=source[slots[j]]
      names.set(prefix+'.'+get(real,'name'),get(alias,'name'))
      handle.set(real.id,alias.id)
      back.set(alias.id,real.id)
      if(!train)exposed[slots[i]]=alias
      if(prefix==='kind'){
        const fresh=n=>source.findIndex(w=>w.type===type&&get(w,'fresh')==='true'&&get(w,'name')===get(n,'name'))
        const a=fresh(real),b=fresh(alias)
        assert(a>=0&&b>=0)
        handle.set(source[a].id,source[b].id)
        back.set(source[b].id,source[a].id)
        if(!train)exposed[a]=source[b]
      }
    }
  }
  function rewrite(w){
    let changed=false
    const slots=w.slots.map(([key,kind,val])=>{
      let next=val
      if(kind==='ref')next=handle.get(val)??val
      else if(w.type.startsWith('dialog.')){
        const prefix=key==='category'?'kind':key==='field'?'field':null
        if(prefix)next=names.get(prefix+'.'+val)??val
      }
      if(next!==val)changed=true
      return [key,kind,next]
    })
    return changed?{...w,slots}:w
  }
  const config={...c,public:exposed.map(rewrite)}
  const constants=constantFeatures(config)
  function encode(tx){
    const markers=train?tx.markers.filter(w=>!pointsToHidden(w)):tx.markers
    const enc=represent(config,tx.state.map(rewrite),[...tx.inputs,...markers].map(rewrite))
    // IDs never enter the tensors. Reverse the alias only for target indexing
    // and for converting the selected address back into an executable call.
    const handles=enc.handles.map(k=>back.get(k)??k)
    const start=enc.handles.length
    return {...enc,handles,add(events){
      const from=enc.handles.length
      enc.add(events.map(rewrite))
      handles.push(...enc.handles.slice(from))
      assert(handles.length===enc.handles.length&&from>=start)
    }}
  }
  return {config,constants,encode,handle}
}
