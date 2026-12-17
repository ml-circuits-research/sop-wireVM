// Translation may inspect verified labels. Execution and matching do not receive
// old calls, outcomes, gold states or the remainder of the new program.
import {begin,parseProgram} from '../../browser/editor-vm.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {get,serialize,ref,wire} from '../../browser/editor-wires.mjs'
import {open} from './frames.mjs'
import {decode,sentences} from './load.mjs'

function only(xs,why){
  if(xs.length!==1)throw Error(why)
  return xs[0]
}
export function translator(lib){
  const primary=only([...lib.predicates].filter(([,f])=>f.identity),'Need a unique declared identity')[0]
  const edge=only(lib.rows.filter(w=>w.type==='frames.relation'),'Need a unique parent relation').id
  const act=new Map(lib.rows.filter(w=>w.type==='frames.act').map(w=>[get(w,'name'),w.id]))
  function convert(calls,results){
    const items=[]
    const add=(name,args)=>items.push({type:'tool.frame-'+name,args})
    for(let i=0;i<calls.length;i++){
      const item=calls[i],{type,args}=item,next=calls[i+1]
      if(type==='tool.dialog-field'){
        const target=only(results[i].filter(w=>w.type==='dialog.address'),'No address produced')
        if(next?.args.address===target.id&&next.type!=='tool.dialog-ask'){
          const a=next.args,op=next.type.slice('tool.dialog-'.length)
          if(op==='read')add('lookup',args)
          else if(op==='test')add('confirm',{...args,value:a.value})
          else if(act.has(op))add('set',{...args,act:act.get(op),value:a.value})
          else throw Error('Unregistered address operation '+op)
          i++
        }else add('address',args)
      }else if(type==='tool.dialog-relate')add('link',{...args,relation:edge})
      else if(type==='tool.dialog-find')add('find',{field:primary,value:args.mention})
      else if(type==='tool.dialog-read')add('get',args)
      else if(act.has(type.slice('tool.dialog-'.length))&&type.startsWith('tool.dialog-'))
        add('update',{...args,act:act.get(type.slice('tool.dialog-'.length))})
      else items.push(item)
    }
    return items
  }
  return convert
}
export function program(items){
  return items.map(({type,args},i)=>serialize(wire('t'+(i+1),type,
    ...Object.entries(args).map(([k,v])=>ref(k,v))))).join(' ')
}
export function pair(c,lib,convert,group,inspect=()=>{}){
  let old=restore(c,group[0].initial_world),current=restore(c,group[0].initial_world)
  const kept=[]
  for(const row of group){
    const syntax=sentences(row.syntax),calls=parseProgram(row.calls)
    const original=begin(c,decode,old,syntax)
    const candidate=open(c,lib,decode,current,syntax)
    const outputs=calls.map(call=>original.step(call))
    const reference=original.finish()
    // Fail the entire session on the first discrepancy. Never feed a corrected
    // reference state to a failed translation and score the next turn on it.
    try{
      const translated=convert(calls,outputs)
      const text=program(translated),reloaded=parseProgram(text)
      const seen=reloaded.map(call=>candidate.step(call))
      const actual=candidate.finish()
      if(dump(c,reference.session)!==dump(c,actual.session))throw Error('Unequal SOP snapshots')
      if(reference.response!==actual.response||reference.svg!==actual.svg)throw Error('Unequal responses')
      inspect({row,original,candidate,calls,outputs,translated:reloaded,seen,current,text})
      old=reference.session
      current=actual.session
      kept.push(text)
    }catch(e){
      return {failed:{session:row.session,turn:row.turn,source:row.source,calls:row.calls,why:e.message}}
    }
  }
  return {kept}
}
