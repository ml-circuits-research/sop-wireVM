// Offline only. The decision is conditioned on the model's own operation.
// Never import the scorer, the expected output, or the session transcript.
import {request} from '../compare/inference.mjs'
import {perception,get} from '../../browser/editor-wires.mjs'

// Additive scores and independent argument heads allow exact k-best tuples.
// Stable ties follow physical pointer order, as in referenceNetwork.
export function tuples(type,slots,scores,handles,limit,eligible=()=>true){
  let partial=[{score:0,args:{}}]
  for(const [i,slot] of slots.entries()){
    const candidates=handles.filter(h=>h!=null&&Object.hasOwn(scores[i],h)&&eligible(slot,h))
      .sort((a,b)=>scores[i][b]-scores[i][a]).slice(0,limit)
    partial=partial.flatMap(p=>candidates.map(h=>({score:p.score+scores[i][h],args:{...p.args,[slot]:h}})))
      .sort((a,b)=>b.score-a.score).slice(0,limit)
  }
  return partial.map(({args})=>({type,args}))
}

// A rejected step closes the transaction. Rebuild from the same committed
// parent and the accepted prefix only. All tools are local to this executor.
export async function attempt(open,tx,prefix,choices){
  let last
  for(const [i,call] of choices.entries()){
    if(i){
      tx=open()
      for(const prior of prefix)await tx.step(prior)
    }
    try{
      await tx.step(call)
      return {tx,call,rank:i+1}
    }catch(e){last=e}
  }
  throw last??new Error('No eligible tuple')
}

export async function constrained(runtime,state,syntax,text,policy,proof,limit){
  const open=()=>request(runtime,state,syntax,text)
  const cfg=runtime.lib.config
  const values=new Set(perception(runtime.host,syntax,state.index)
    .filter(w=>w.type==='vm.value'&&get(w,'text').trim()).map(w=>w.id))
  const calls=[],changes=[]
  try{
    let tx=open()
    const choose=policy.model.begin()
    for(;;){
      const predicted=choose(tx.enc)
      if(!predicted)break
      if(calls.length>=cfg.limit)throw Error('Operation limit exceeded')
      const {type}=predicted
      const key=proof[type]
      const slots=cfg.slots[cfg.ops.indexOf(type)]
      const choices=tuples(type,slots,policy.trace.scores,tx.enc.handles,limit,
        (slot,h)=>slot!==key||values.has(h))
      const filtered=!!key&&!values.has(predicted.args[key])
      const result=await attempt(open,tx,calls,choices)
      if(filtered||result.rank>1)changes.push({type,filtered,rank:result.rank})
      tx=result.tx
      calls.push(result.call)
    }
    return {...tx.finish(),calls,changes,observations:tx.observations}
  }catch(e){return {session:state,error:e.message,calls,changes,response:'',observations:[]}}
}
