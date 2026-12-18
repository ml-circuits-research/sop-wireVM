// Preserve the published paired scorer. Observe decisions, then replay them without
// a second model pass to inspect the actual words and proof on the two recall turns.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {initRuntime,root,hash} from '../api-diagnostic/runtime.mjs'
import {paired} from '../compare/scoring.mjs'
import {request} from '../compare/inference.mjs'
import {restore} from '../../browser/editor-state.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {get} from '../../browser/editor-wires.mjs'

const labels=['select','user name','assistant name','colour','undo','redo','arrow','delete','recall user','undo','redo','recall assistant']
const norm=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()
const modelName=process.argv[2]
assert(['wireVSS','toolVSS'].includes(modelName))
const {runtime,released,files}=await initRuntime()
const model=await released(modelName)
const raw=readFileSync(resolve(root,'../compare/paired.jsonl'),'utf8')
const panel=raw.trimEnd().split('\n').map(line=>JSON.parse(line))
assert.equal(panel.length,240)
const result={model:modelName,sha256:files['typed-'+modelName+'.zip'],panelSha256:hash(raw),sessions:panel.length,complete:0,
  steps:labels.map((label,i)=>({turn:i+1,label,passed:0,firstFailure:0,through:0,rejected:0})),recall:{}}
for(const role of ['user','assistant'])result.recall[role]={exact:0,exactButPanelFailed:0,exactWithProof:0,otherProven:0,otherContainsName:0,otherContainsNameExamples:[],wrong:0,empty:0}
try{
  for(const d of panel){
    const plans=[]
    const traced={begin(){
      const choose=model.begin(),plan=[]
      plans.push(plan)
      return enc=>{const next=choose(enc);if(next)plan.push(next);return next}
    }}
    const passed=await paired(runtime,traced,d)
    assert.equal(plans.length,12)
    const first=passed.indexOf(false)
    if(first<0)result.complete++
    else result.steps[first].firstFailure++
    let state=restore(runtime.host,d.initial_world)
    for(const [i,plan] of plans.entries()){
      const row=result.steps[i]
      if(passed[i])row.passed++
      if(first<0||first>i)row.through++
      let j=0
      const answer=await request(runtime,state,sentences(d.syntax[i]),d.texts[i]).predict({begin:()=>()=>plan[j++]})
      if(answer.error){row.rejected++;assert(!passed[i])}
      state=answer.session
      if(i!==8&&i!==11)continue
      const role=i===8?'user':'assistant',expected=norm(d[role]),t=result.recall[role]
      const response=norm(answer.response)
      const visible=answer.observations.findLast(w=>w.type==='vm.result'||w.type==='draw.result'||w.type==='knowledge.answer')
      const emit=visible&&answer.observations.find(w=>w.id===get(visible,'by'))
      const finding=emit?.type==='tool.dialog-report'&&answer.observations.find(w=>w.id===get(emit,'finding'))
      const proof=finding&&get(visible,'text')===answer.response&&get(finding,'field')==='name'&&get(finding,'subject')===role&&
        get(finding,'status')==='known'&&norm(get(finding,'content'))===expected
      if(passed[i])assert.equal(response,expected)
      if(response===expected){t.exact++;if(!passed[i])t.exactButPanelFailed++;if(proof)t.exactWithProof++}
      else if(proof)t.otherProven++
      else if(!response)t.empty++
      else if(response.split(' ').includes(expected)){
        t.otherContainsName++
        if(t.otherContainsNameExamples.length<5)t.otherContainsNameExamples.push([d.key,d[role],answer.response])
      }else t.wrong++
    }
  }
  assert.equal(result.steps.reduce((n,row)=>n+row.firstFailure,result.complete),panel.length)
  console.log(JSON.stringify(result,null,2))
}finally{await runtime.lib.close()}
