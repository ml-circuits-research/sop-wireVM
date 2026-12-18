// A feasibility check on recorded calls. No inference, generation or relabelling.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {runtime,opening,invoke,lookups,selected,data} from './baseline.mjs'
import {withPair} from './load.mjs'
import {program} from '../schema_tools/translate.mjs'
import {get,serialize} from '../../browser/editor-wires.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {dump,restore,activeMemory} from '../../browser/editor-state.mjs'
import {hash} from '../api-diagnostic/runtime.mjs'

const folder=resolve(process.env.R,'paired-report')
const {request}=await import(resolve(folder,'experiments/compare/inference.mjs'))
const trial=withPair(runtime)
const {host,lib}=trial
const cfg=lib.config
const type=cfg.ops.at(-1)
assert.equal(cfg.ops.length,67+1)
assert.equal(runtime.lib.config.ops.length,67)
const pair=(a,b)=>({type,args:{first:a,second:b}})
async function prepare(row){
  const tx=opening(row,request,trial)
  const {actions,findings}=await lookups(tx,row,cfg)
  return {tx,actions,findings}
}
async function recheck(row){
  const {actions,findings}=await prepare(row)
  const code=program([...actions,pair(...findings.map(w=>w.id))])
  const calls=parseProgram(code)
  const tx=opening(row,request,trial)
  let produced
  for(const call of calls)produced=await invoke(tx,call,cfg)
  assert(tx.enc.features.length<=cfg.positions)
  const result=tx.finish()
  assert.equal(row.after,dump(host,result.session))
  assert.equal(produced.length,2)
  const [by,receipt]=produced
  assert.equal(receipt.type,'dialog.paired-report')
  assert.equal(get(receipt,'by'),by.id)
  assert.equal(result.response,get(receipt,'text'))
  const before=restore(host,row.before)
  const prior=activeMemory(before)
  const proof=[]
  for(const [i,key] of ['first','second'].entries()){
    const fact=prior.find(w=>w.id===get(receipt,key))
    const found=tx.observations.find(w=>w.id===get(by,key))
    assert.equal(found.type,'dialog.finding')
    assert.equal(get(found,'status'),'known')
    assert.equal(found.id,findings[i].id)
    assert.equal(fact.type,'dialog.claim')
    assert.equal(get(fact,'polarity'),'positive')
    assert.equal(get(fact,'turn'),get(found,'turn'))
    assert.equal(get(fact,'field'),get(found,'field'))
    assert.equal(get(fact,'value'),get(found,'content'))
    assert.equal(get(before.current.get(get(fact,'subject')),'key'),get(found,'subject'))
    assert(result.response.includes(get(fact,'value')))
    assert(tx.enc.handles.includes(fact.id))
    proof.push(serialize(fact))
  }
  const continued=[]
  let saved=dump(host,result.session)
  for(const follow of data.filter(r=>r.session===row.session&&Number(r.turn)>Number(row.turn))){
    assert.equal(saved,follow.before)
    if(!follow.program){
      assert.equal(saved,follow.after)
      continued.push({turn:Number(follow.turn),originalRollback:true})
      continue
    }
    const later=opening({...follow,before:saved},request,trial)
    for(const call of parseProgram(follow.program))await invoke(later,call,cfg)
    const next=later.finish()
    assert.equal(next.response,follow.response)
    saved=dump(host,next.session)
    assert.equal(saved,follow.after)
    continued.push({turn:Number(follow.turn),response:next.response})
  }
  const rev=await prepare(row)
  await invoke(rev.tx,pair(...rev.findings.map(w=>w.id).reverse()),cfg)
  const reversed=rev.tx.finish()
  assert.equal(dump(host,reversed.session),row.after)
  assert.notEqual(result.response,reversed.response)
  assert(findings.every(w=>reversed.response.includes(get(w,'content'))))
  return {session:row.session,turn:Number(row.turn),code,receipt:serialize(receipt),proof,
    before:hash(row.before),after:hash(row.after),response:result.response,reversed:reversed.response,
    continued,positions:tx.enc.features.length}
}
const cases=[]
for(const row of selected)cases.push(await recheck(row))
console.log(JSON.stringify({operations:cfg.ops.length-1,source:hash(readFileSync('experiments/schema_tools/frames.mjs')),
  patch:hash(readFileSync(resolve(folder,'dispatch.patch'))),cases},null,2))
await lib.close()
