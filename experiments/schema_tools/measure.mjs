// Measurements are observers. They cannot change the executor or restrict its menu.
import {get} from '../../browser/editor-wires.mjs'
import {menu,modelInputs} from './frames.mjs'

export function metrics(c,lib){
  const old=c.ops.filter(Boolean),next=menu(c,lib)
  const sizes={baseline:old.length,alternative:next.length}
  const counters={},peaks={},examples={},language=[]
  function add(key,n=1){counters[key]=(counters[key]??0)+n}
  function peak(key,n){peaks[key]=Math.max(peaks[key]??0,n)}
  function inspect({row,original,candidate,calls,outputs,translated,seen,current,text}){
    if(row.example==='context')return
    const group=row.calls.includes('tool.draw-')?'drawing':row.calls.includes('tool.dialog-reply')?'social':'structured'
    const split=row.split+'|',scope=split+group+'|'
    add(scope+'turns')
    // The text board and input tensors are recomputed without old or alternative program arguments.
    const {enc,board}=modelInputs(lib,current,row.text,candidate)
    language.push([row.split,board,text])
    const marked=new Set(candidate.markers.map(w=>get(w,'field')))
    const direct=new Set(candidate.markers.filter(w=>get(w,'basis')==='declared').map(w=>get(w,'field')))
    add(scope+'all_marks',marked.size)
    if(direct.size)add(scope+'any_direct')
    if(marked.size)add(scope+'any_mark')
    if(marked.size>1)add(scope+'ambiguous_marks')
    const gold=new Set()
    for(const [i,call] of calls.entries()){
      if(call.type==='tool.dialog-field'){
        const id=call.args.field
        const op=calls[i+1].type
        const task=op==='tool.dialog-read'||op==='tool.dialog-test'?'query':
          op==='tool.dialog-ask'?'ask':'mutation'
        const hit=marked.has(id),unique=hit&&marked.size===1
        gold.add(id)
        for(const label of ['all',task,'field.'+id.slice(6)]){
          const k=split+'fields|'+label+'|'
          add(k+'total')
          if(hit)add(k+'hit')
          if(unique)add(k+'unique')
          if(direct.has(id))add(k+'direct')
          if(direct.has(id)&&direct.size===1)add(k+'direct_only')
          add(k+'marked',marked.size)
        }
        if(!hit&&row.split!=='train'){
          const k=split+task+'|'+id
          examples[k]??={source:row.source,session:row.session,turn:row.turn,text:row.text,marks:[...marked]}
        }
      }
      if(call.type==='tool.dialog-pending'||call.type==='tool.dialog-pick'){
        const address=outputs[i].find(w=>w.type==='dialog.address')
        if(!address||!lib.predicates.has(get(address,'field')))throw Error('Missing inherited field')
        add(scope+'inherited')
      }
    }
    if(gold.size){
      add(scope+'explicit')
      if([...gold].every(id=>marked.has(id)))add(scope+'all_hit')
      if([...gold].every(id=>marked.has(id))&&marked.size===gold.size)add(scope+'exact_set')
    }
    for(const [variant,blocks,results,tx,constants] of [
      ['baseline',calls,outputs,original,c.public],['alternative',translated,seen,candidate,lib.config.public]
    ]){
      const id=scope+variant+'|'
      const origin=new Map(),count=new Map()
      function append(wires,kind){
        for(const w of wires){
          if(origin.has(w.id))throw Error('Repeated prefix address '+w.id)
          origin.set(w.id,kind)
          for(const base of lib.profile.bases[w.type]??[w.type])count.set(base,(count.get(base)??0)+1)
        }
      }
      append(constants,'catalog')
      append(tx.state,'state')
      append(tx.inputs,'current')
      append(tx.markers??[],'signal')
      add(id+'calls',blocks.length)
      if(blocks.some(call=>Object.keys(call.args).length>3))add(id+'wide')
      for(const [i,{type,args}] of blocks.entries()){
        const wide=variant==='alternative'
        if(Object.keys(args).length>3)add(id+'wide_calls')
        for(const [key,reference] of Object.entries(args)){
          const target=lib.profile.fields[type][key].to[0]
          const source=origin.get(reference)
          if(!source||!count.get(target))throw Error('Unpointable argument '+reference)
          const width=count.get(target)
          add(id+'arguments')
          add(id+'origin.'+source)
          add(id+'choices',width)
          const slot=split+variant+'|'+type+'.'+key+'|'
          add(slot+'arguments')
          add(slot+'choices',width)
          if(width===1)add(slot+'forced')
          peak(slot+'peak',width)
        }
        if(wide){
          // Use the actual emitted public call, including all argument pointers.
          const published=tx.published.find(w=>w.id==='t'+(i+1))
          enc.add([published,...results[i]])
        }
        append(results[i],'intermediate')
      }
    }
    const positions=enc.handles.length-lib.config.public.length
    if(positions!==enc.features.length)throw Error('Misaligned positions')
    peak(scope+'positions',positions)
    if(positions>c.positions)add(scope+'overflow')
  }
  return {inspect,report:{counters,peaks,examples,language,sizes}}
}
