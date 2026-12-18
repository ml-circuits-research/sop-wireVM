// Offline replay only. Raw attempts are checked in the pilot policy boundary.
// Training gets a second transaction built exclusively from committed calls.
import assert from 'node:assert/strict'
import {createInterface} from 'node:readline'
import {apiRequest,repeatedRefusal} from '../api/engine.mjs'
import {wirePolicy} from '../api/single.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {program} from '../schema_tools/translate.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {resources,initialWorld,restored,hash,lines,digest,signature} from './world.mjs'
import {outstanding} from './outcome.mjs'

// The private goal is used only in the final audit, never to select a label.
function objective(rows){
  let changes
  const board={},nodes=new Map(),entities=new Map(),arrows=[],questions=[]
  for(const {item,kind,field,value,update,recall,record,source} of rows){
    if(kind==='transitions'){assert(!changes);changes=JSON.parse(value);continue}
    if(kind==='brief')continue
    if(kind==='objective'){board[field]=value;continue}
    if(kind==='node'){
      if(!nodes.has(item))nodes.set(item,{})
      nodes.get(item)[field]=value
    }else if(kind==='arrow')arrows.push([item,value])
    else if(kind==='library')questions.push({term:item,field,value,record,citation:source})
    else{
      if(!entities.has(item))entities.set(item,{role:item==='user'?null:item,category:kind,initial:{},correction:{},recall:[]})
      const e=entities.get(item)
      assert.equal(e.category,kind)
      e.initial[field]=value
      if(update)e.correction[field]=update
      if(recall==='true')e.recall.push(field)
    }
  }
  assert(rows.length>0)
  return {changes,board,nodes:[...nodes.values()],entities:[...entities.values()],arrows,questions}
}

async function auditAttempts(runtime,state,reading,row,attempts,protocol,stopOnRepeatedRefusal){
  const before=dump(runtime.host,state)
  let pos=0
  const client={async wire(prompt){
    const attempt=attempts[pos++]
    assert.equal(attempt.prompt,signature(prompt),'Changed public policy input')
    return {raw:attempt.raw,usage:{}}
  }}
  const run=await apiRequest(runtime,state,reading,row.text,{client,protocol,capture:true,stopOnRepeatedRefusal})
  assert.equal(pos,attempts.length)
  assert.equal(run.trace.length,attempts.length)
  assert.equal(run.trace[0].before,row.public_context)
  assert.equal(run.error??'',row.error)
  assert.equal(run.response,row.response)
  assert.equal(String(run.repaired),row.repaired)
  assert.equal(run.error?'':program(run.calls),row.program)
  assert.equal(dump(runtime.host,state),before,'Transaction mutated parent')
  const after=dump(runtime.host,run.session)
  assert.equal(after,row.after,'Saved world mismatch')
  if(run.error)assert.equal(after,before)
  const prefix=[],seen=new Set()
  let loop=false,accepted=0
  for(const [j,step] of run.trace.entries()){
    const a=attempts[j]
    if(repeatedRefusal(seen,accepted,step))loop=true
    if(!step.error&&step.call)accepted++
    const terminal=j===pos-1
    const stop=step.raw.trim()==='STOP'
    const transaction=terminal?(run.error?'rollback':'commit'):'open'
    const status=step.error?'rejected':run.error?'rolled-back':stop?'commit':'accepted'
    assert.equal(a.stop,String(stop))
    assert.equal(a.status,status)
    assert.equal(a.transaction,transaction)
    assert.equal(a.error,step.error??'')
    assert.equal(a.after_rejection,String(!!run.trace[j-1]?.error))
    assert.equal(a.prefix,prefix.join('\n'))
    assert.equal(a.action,step.result[0]??'')
    assert.equal(a.result,step.result.slice(1).join('\n'))
    assert.equal(a.public_before,step.before)
    assert.equal(a.public_after,step.after)
    assert.equal(a.world_before,before)
    assert.equal(a.world_after,transaction==='commit'?after:before)
    if(step.error||stop)assert.equal(step.after,step.before)
    prefix.push(...step.result)
  }
  return {published:prefix.join('\n'),loop}
}

async function cleanProgram(runtime,state,reading,row,published){
  const tx=request(runtime,state,reading,row.text)
  const menu=runtime.lib.config
  const decisions=[]
  // Hash only features and pointer domains visible BEFORE the target decision.
  // In particular, a prior rejected proposal is absent from this transaction.
  function choose(call){
    const key=hash([tx.enc.features,tx.enc.types])
    const label=wireTarget(menu,tx.enc,call)
    decisions.push([key,label])
  }
  const calls=parseProgram(row.program)
  for(const call of calls){
    choose(call)
    await tx.step(call)
  }
  choose(null)
  const actual=tx.finish()
  const after=dump(runtime.host,actual.session)
  assert.equal(after,row.after,'Clean program changes the committed world')
  assert.equal(actual.response,row.response)
  assert.equal(lines(tx.observations),published,'Clean program changes an observation')
  assert.equal(tx.enc.features.length,Number(row.positions))
  const reason=tx.enc.features.length>menu.positions?'positions-overflow':
    !actual.response.trim()?'empty-response':''
  return {after,decisions,reason,record:{clock:state.index,observations:tx.observations,response:actual.response}}
}

export async function verify(ctx,{edition,turns,objectives,missing=[]}){
  const {runtime}=ctx
  assert.deepEqual(edition.stamps,ctx.stamps,'Pilot requires a different reader, catalogue or menu')
  assert.equal(edition.promptDigest.assistant,digest(wirePolicy(runtime,edition.protocol)))
  const records=[],checked=[]
  let before=initialWorld(runtime)
  for(const {row,attempts} of turns){
    const state=restored(runtime,before)
    assert.equal(before,row.before,'Turn does not follow its executed predecessor')
    const {syntax,readerError}=await ctx.read(row.text)
    assert.equal(syntax,row.syntax,'Fresh soplang-nlu reading differs')
    if(!syntax){
      assert(readerError&&row.error&&row.reader_error&&!attempts.length&&!row.program&&!row.public_context&&!row.response)
      assert.equal(before,row.after)
      checked.push({skip:'reader-error'})
      continue
    }
    assert(!row.reader_error)
    const reading=sentences(syntax)
    const {published,loop}=await auditAttempts(runtime,state,reading,row,attempts,edition.protocol,edition.stopOnRepeatedRefusal)
    if(row.error){
      assert(!row.program&&!row.response)
      checked.push({skip:'rollback'})
      continue
    }
    const result=await cleanProgram(runtime,state,reading,row,published)
    assert.equal(dump(runtime.host,state),before)
    assert.equal(restored(runtime,result.after).index,state.index+2)
    records.push(result.record)
    checked.push({turn:state.index/2,decisions:result.decisions,reason:loop?'repeated-refusal':result.reason})
    before=result.after
  }
  assert.deepEqual(outstanding(objective(objectives),restored(runtime,before),records),missing,
    'Replay no longer matches the declared objective outcome')
  return checked
}

if(process.argv[1]===import.meta.filename){
  const ctx=await resources()
  try{
    for await(const line of createInterface({input:process.stdin})){
      const batch=JSON.parse(line)
      console.log(JSON.stringify(await verify(ctx,batch)))
    }
  }finally{await ctx.close()}
}
