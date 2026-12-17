// The SQLite snapshot remains a separate graph. Only declared fields enter the turn.
import {wire,get,all,str,ref,atom} from './editor-wires.mjs'
import {validateWire} from './sop-world-instance.mjs'
import {normalizeTerm} from './knowledge-context.mjs'

function need(ok,message){if(!ok)throw Error(message)}
export function attachLibrary(lib,provider,access,extension){
  const {fields,bases}=extension
  lib.profile={fields:{...lib.profile.fields,...fields},bases:{...lib.profile.bases,...bases}}
  const records=[...provider.sources,...access]
  for(const w of records){
    need(!lib.mem.has(w.id),'Duplicate library declaration')
    lib.mem.set(w.id,w)
  }
  for(const w of records)validateWire(lib.profile,w,lib.mem)
  lib.extra.push(...Object.keys(fields).filter(t=>t.startsWith('tool.')))
  lib.config={...lib.config,public:[...lib.config.public,...records],
    classes:[...new Set([...lib.config.classes,...Object.keys(fields)])]}
  const descriptors=access.filter(w=>w.type==='knowledge.field')
  const terms=new Map()
  for(const w of descriptors)for(const form of lib.lemmatiseWord(get(w,'key'))){
    if(!terms.has(form))terms.set(form,new Set())
    terms.get(form).add(w.id)
  }
  function observe(inputs){
    const match=[]
    for(const v of inputs)if(v.type==='vm.value'){
      const found=new Set()
      for(const term of lib.lemmatiseWord(normalizeTerm(get(v,'text'))))
        for(const id of terms.get(term)??[])if(!found.has(id)){
          found.add(id)
          match.push(wire('hint.'+match.length,'knowledge.match',ref('field',id),ref('evidence',v.id),str('form',term)))
        }
    }
    return match
  }
  async function find(call,inputs){
    const snapshot=await provider.run(call,inputs)
    const {context,assertions,term,matched,more,citations}=snapshot
    const raw=[...context,...assertions]
    const batch=wire('batch.'+call.id,'knowledge.batch',ref('by',call.id),ref('source',get(call,'source')),
      str('term',term),str('matched',matched),str('basis',snapshot.basis),
      ...(snapshot.alias?[str('alias',snapshot.alias)]:[]),atom('more',more),atom('total',raw.length))
    const results=[batch]
    for(const row of raw)for(const field of descriptors){
      if(row.type!==get(field,'kind'))continue
      const subjects=all(row,get(field,'subject')),values=all(row,get(field,'key'))
      if(!values.length)continue
      need(subjects.length===1&&citations[row.id]?.length,'Missing identity or citation')
      results.push(wire('fact.'+call.id+'.'+results.length,'knowledge.fact',ref('batch',batch.id),
        str('record',row.id),...all(row,'core.source').map(k=>str('source',k)),
        atom('partial',assertions.select(row.type).includes(row)),str('subject',subjects[0]),
        ref('field',field.id),...values.map(v=>str('value',v))))
    }
    return {snapshot,results}
  }
  function answer(call,mem){
    const batch=mem.get(get(call,'batch')),f=mem.get(get(call,'field'))
    const direction=get(mem.get(get(call,'direction')),'name')
    need(all(f,'act').includes(direction),'Direction not available for field')
    const term=get(batch,'matched')
    const proofs=[],lines=new Set()
    for(const w of mem.values()){
      if(w.type!=='knowledge.fact'||get(w,'batch')!==batch.id||get(w,'field')!==f.id)continue
      const values=all(w,'value'),subject=get(w,'subject'),inverse=direction==='in'
      if(!(inverse?values:[subject]).some(v=>normalizeTerm(v)===term))continue
      proofs.push(ref('proof',w.id))
      lines.add((inverse?subject:values.join(', '))+' ['+all(w,'source').join(', ')+']')
    }
    need(lines.size,'No evidence for that field and direction')
    return wire('answer.'+call.id,'knowledge.answer',ref('by',call.id),str('text',[...lines].join(' / ')),...proofs)
  }
  lib.library={observe,find,answer}
}
