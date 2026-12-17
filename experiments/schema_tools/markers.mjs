// Pair baseline field mentions and type observations on the same immutable request.
// Aggregate once per (turn, field) for false positives and per original address for coverage.
import {get,all} from '../../browser/editor-wires.mjs'
import {targets} from './targets.mjs'
export function markerAudit(c,lib){
  const audit=targets(c,lib)
  const inspect=audit.inspect
  const {counters,examples}=audit.report
  const add=(k,n=1)=>{counters[k]=(counters[k]??0)+n}
  audit.inspect=event=>{
    inspect(event)
    const {row,candidate,calls}=event
    if(row.example==='context')return
    const previous=new Set(),observed=new Set()
    for(const w of candidate.markers){
      if(w.type==='frames.match')previous.add(get(w,'field'))
      if(w.type==='frames.value-kind')for(const key of all(w,'field'))observed.add(key)
    }
    const addresses=calls.filter(w=>w.type==='tool.dialog-field').map(w=>w.args.field)
    const gold=new Set(addresses),added=[...observed].filter(k=>!previous.has(k))
    const group=gold.size?'explicit':row.calls.includes('tool.draw-')?'drawing':
      row.calls.includes('tool.dialog-reply')?'social':'implicit'
    const prefix=row.split+'|'+group+'|'
    add(prefix+'turns')
    if(added.length)add(prefix+'with_new')
    for(const name of addresses){
      const before=previous.has(name),gain=!before&&observed.has(name)
      for(const k of ['all',name]){
        add(prefix+k+'|total')
        if(before)add(prefix+k+'|old')
        if(gain)add(prefix+k+'|recovered')
      }
    }
    if(gold.size){
      const oldExtra=[...previous].filter(k=>!gold.has(k)).length
      const newExtra=added.filter(k=>!gold.has(k)).length
      add(prefix+'old_wrong',oldExtra)
      if(newExtra)add(prefix+'with_wrong')
      if(!oldExtra&&[...gold].every(k=>previous.has(k)))add(prefix+'old_exact')
      if(!oldExtra&&!newExtra&&[...gold].every(k=>previous.has(k)||observed.has(k)))add(prefix+'new_exact')
    }
    for(const id of added){
      const label=gold.has(id)?'hit':gold.size?'wrong':'unrequested'
      add(prefix+label)
      add(prefix+id+'|'+label)
      if(row.split==='test')examples[group+'|'+id+'|'+label]??={
        source:row.source,session:row.session,turn:row.turn,text:row.text,gold:[...gold],before:[...previous],added}
    }
  }
  return audit
}
