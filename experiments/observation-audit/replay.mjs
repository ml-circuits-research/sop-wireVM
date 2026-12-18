// Execute both labels on each conflicting input. Never compare two different
// users' worlds directly. The donor supplies policy choices by physical index.
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {isDeepStrictEqual as same} from 'node:util'
import assert from 'node:assert/strict'
import {root,initRuntime} from '../api-diagnostic/runtime.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {effect} from '../compare/scoring.mjs'
import {scoreV2} from '../effect-audit/score.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'

const records=JSON.parse(readFileSync(root+'/observations/clashes.json'))
const {runtime,begin,gold}=await initRuntime()
const cfg=runtime.lib.config
function digest(enc){
  const h=createHash('sha256')
  for(const [j,features] of enc.features.entries()){
    const b=Buffer.alloc(5+12*features.length)
    b[0]=enc.types[j+cfg.public.length]
    b.writeUInt32LE(features.length,1)
    for(const [i,x] of features.flat().entries())b.writeUInt32LE(x,5+i*4)
    h.update(b)
  }
  return h.digest('hex')
}
async function execute(state,row,targets,program){
  const tx=request(runtime,state,sentences(row.syntax),row.text)
  const initial=digest(tx.enc)
  let i=0
  const result=await tx.predict({begin:()=>enc=>{
    const t=targets[i++]
    const op=t[1]
    // Gold serialization can order distinct argument keys differently from
    // the menu. Keep the original order when checking every encoded byte.
    const item=!op?null:program?.[i-1]??{type:cfg.ops[op],args:Object.fromEntries(cfg.slots[op].map((key,j)=>[key,enc.handles[t[j+2]]]))}
    assert.deepEqual(wireTarget(cfg,enc,item),t)
    return item
  }})
  assert.ifError(result.error)
  assert.equal(i,targets.length)
  return {result,initial,encoded:digest(tx.enc)}
}
async function inspect(sample){
  const summary={decision:sample.decision,rows:sample.rows.length,labels:{},different_target_swaps:0,
    same_state:0,same_saved_world:0,same_response:0,equivalent_strict:0,equivalent_content:0}
  let observation
  for(const {group,sequence,targets} of sample.records){
    let state=begin(group[0])
    for(const row of group.slice(0,-1)){
      const expected=await gold(state,row)
      state=restore(runtime.host,dump(runtime.host,expected.session))
    }
    const row=group.at(-1)
    const expected=await gold(state,row)
    const {result,initial,encoded}=await execute(state,row,targets,expected.translated)
    // Confirm every stored wire and all targets before checking alternatives.
    assert.equal(encoded,sequence)
    if(sample.decision===0){observation??=initial;assert.equal(initial,observation)}
    assert.deepEqual(JSON.parse(JSON.stringify(result.calls)),JSON.parse(JSON.stringify(expected.translated)))
    assert.equal(dump(runtime.host,result.session),dump(runtime.host,expected.session))
    assert.equal(result.response,expected.response)
    assert(scoreV2(state,expected,result).strict)
    const item=result.calls[sample.decision]
    const label=item?.args.choice??item?.type??'STOP'
    summary.labels[label]=(summary.labels[label]??0)+1
    for(const other of sample.records){
      if(same(targets[sample.decision],other.targets[sample.decision]))continue
      assert.deepEqual(targets.slice(0,sample.decision),other.targets.slice(0,sample.decision))
      const {result:out}=await execute(state,row,other.targets)
      const v=scoreV2(state,expected,out)
      summary.different_target_swaps++
      summary.same_state+=+same(effect(result.session),effect(out.session))
      summary.same_saved_world+=+(dump(runtime.host,result.session)===dump(runtime.host,out.session))
      summary.same_response+=+(result.response===out.response)
      summary.equivalent_strict+=+v.strict
      summary.equivalent_content+=+v.content
    }
  }
  return summary
}
try{
  const report=[]
  for(const sample of records)report.push(await inspect(sample))
  const json=JSON.stringify(report,null,2)
  console.log(json)
  writeFileSync(root+'/observations/effects.json',json+'\n')
}finally{await runtime.lib.close()}
