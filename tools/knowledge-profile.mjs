import {readFileSync} from 'node:fs'
import {parse,str} from '../sopworld/src/parser.mjs'
import {factProfile,validateFacts} from '../browser/knowledge-context.mjs'
const policy=JSON.parse(readFileSync('worlds/knowledge/adaptations.json','utf8'))

export function adapt(schemas){
  const declared=schemas.map(s=>s.replace(/^@([\w.-]+) core.module .*$/m,(line,id)=>{
    const extra=policy.exports.filter(t=>t.startsWith(id+'.')).map(t=>' exports='+t.slice(id.length+1))
    return line+extra.join('')
  }))
  const rows=declared.flatMap(s=>parse(s))
  const names=new Set(rows.filter(w=>w.type==='core.module').flatMap(w=>(w.attrs.exports||[]).map(v=>w.attrs.name[0]+'.'+v)))
  const types=rows.filter(w=>w.type==='core.type').map(w=>w.attrs.of[0])
  const profile=factProfile(declared,types.filter(t=>names.has(t)))
  for(const t of policy.exports)if(!profile.fields[t])throw Error('Missing reviewed export '+t)
  for(const {type,key,target,by} of policy.joinStrings){
    const decl=profile.fields[type][key],slot=profile.fields[target][by]
    if(decl.type[0]!==target||decl.by[0]!==by||!slot.kind.includes('string')||!slot.id)
      throw Error('Missing string-valued join target')
    decl.kind=[...new Set([...decl.kind,'string'])]
  }
  const evidence=structuredClone(profile)
  for(const t of policy.assertions){
    const f=evidence.fields[t]
    if(!Object.values(f).some(d=>d.id))throw Error('No identity on '+t)
    for(const d of Object.values(f))if(!d.id&&!d.present&&d!==f['core.source'])delete d.required
  }
  return {profile,evidence,privateTypes:types.filter(t=>!names.has(t))}
}

// The host must keep incomplete, named observations out of the object store.
export function splitAssertions(profile,evidence,rows){
  const objects=[],assertions=[]
  for(const w of rows){
    const f=profile.fields[w.type]
    const present=new Set(w.slots.map(([k])=>k))
    if(!Object.entries(f).some(([k,d])=>d.required&&!present.has(k))){
      objects.push(w)
      continue
    }
    if(!policy.assertions.includes(w.type)||w.slots.some(([,kind])=>kind==='ref')||
       !Object.entries(f).filter(([,d])=>d.id).every(([k])=>present.has(k))||
       !w.slots.some(([k])=>!f[k].id&&!k.startsWith('core.')&&k!=='derived'))
      throw Error('Incomplete assertion '+w.id)
    assertions.push(w)
  }
  validateFacts(profile,objects)
  validateFacts(evidence,assertions)
  return {objects,assertions}
}

// A widened literal is admissible only when a declared target actually owns it.
export function joins(){
  const checks=policy.joinStrings.map(link=>({...link,available:new Set(),used:new Set()}))
  return {
    observe(rows){
      for(const row of rows)for(const link of checks){
        if(row.type===link.target){
          for(const [k,,value] of row.slots)if(k===link.by)link.available.add(value)
        }
        if(row.type===link.type){
          for(const [k,kind,value] of row.slots)if(k===link.key&&kind==='str')link.used.add(value)
        }
      }
    },
    verify(){
      for(const {target,available,used} of checks)for(const value of used)
        if(!available.has(value))throw Error('Unresolved '+target+' literal '+value)
    }
  }
}

// Only an explicitly declared ownership chain can span multiple references.
// Other paths follow one link. Missing targets and cycles invalidate the build.
export function lookupValues(w,spec,local){
  const parts=spec.split('.'),key=parts.pop()
  if(!key||parts.length>1)throw Error('Invalid lookup path '+spec)
  let row=w
  if(parts.length){
    const repeat=parts[0].endsWith('+'),edge=parts[0].replace(/\+$/,'')
    const seen=new Set()
    for(;;){
      if(seen.has(row.id))throw Error('Repeated lookup owner '+row.id)
      seen.add(row.id)
      const references=row.slots.filter(([k,t])=>k===edge&&t==='ref')
      if(repeat&&seen.size>1&&!references.length)break
      if(references.length!==1)throw Error('Expected one owner '+row.id+' '+edge)
      const id=references[0][2]
      row=local.get(id)
      if(!row)throw Error('Missing lookup owner '+id)
      if(!repeat)break
    }
  }
  return row.slots.filter(([k,t])=>k===key&&t!=='ref').map(([, ,v])=>v)
}
