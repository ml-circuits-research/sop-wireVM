// Check the original menu and every retained turn with more than one dialogue report.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {resolve} from 'node:path'
import {initRuntime,hash} from '../api-diagnostic/runtime.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {restore,dump} from '../../browser/editor-state.mjs'
import {get,serialize} from '../../browser/editor-wires.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'

export const {runtime}=await initRuntime()
const {host,lib}=runtime
export const data=JSON.parse(execFileSync('python',['-B',resolve(import.meta.dirname,'cases.py')]))
const records=data.filter(r=>r.program&&parseProgram(r.program).filter(c=>c.type==='tool.dialog-report').length>1)
function consumers(type){
  const cfg=lib.config
  const pos=Math.max(0,cfg.classes.indexOf(type))
  const byMask=cfg.ops.flatMap((op,i)=>cfg.slots[i].flatMap((name,k)=>cfg.domain[i][k][pos]?[op+'.'+name]:[]))
  const byContract=cfg.ops.flatMap((op,i)=>cfg.slots[i].flatMap(name=>
    lib.profile.bases[type].includes(cfg.types[i][name])?[op+'.'+name]:[]))
  assert.deepEqual(byMask,byContract)
  return byMask
}
export const opening=(row,api=request,r=runtime)=>api(r,restore(host,row.before),sentences(row.syntax),row.text)
export async function invoke(trial,call,config=lib.config){
  wireTarget(config,trial.enc,call)
  const start=trial.observations.length
  await trial.step(call)
  return trial.observations.slice(start)
}
export async function lookups(trial,row,config=lib.config){
  const actions=[],findings=[]
  // These three recorded plans have two explicit field lookups. Keep their
  // subject resolution and lookups. No matching on request words or answers.
  for(const c of parseProgram(row.program)){
    if(c.type==='tool.dialog-report'||c.type==='tool.dialog-owner')continue
    actions.push(c)
    const rows=await invoke(trial,c,config)
    findings.push(...rows.filter(w=>w.type==='dialog.finding'))
  }
  assert.equal(findings.length,2)
  assert(findings.every(w=>get(w,'status')==='known'))
  return {findings,actions}
}
function commit(trial,row){
  const r=trial.finish()
  assert.equal(dump(host,r.session),row.after)
  return r.response
}
export async function baseline(row){
  const actual=opening(row)
  for(const c of parseProgram(row.program))await invoke(actual,c)
  const prior=commit(actual,row)
  assert.equal(prior,row.response)
  const produced=actual.observations.filter(w=>w.type==='vm.result')
  assert.equal(get(produced.at(-1),'text'),row.response)
  const variants=[]
  // Both single reports and all permutations of two reports, including repeats.
  for(const order of [[0],[1],[0,0],[0,1],[1,0],[1,1]]){
    const trial=opening(row)
    const {findings}=await lookups(trial,row)
    for(const i of order)await invoke(trial,{type:'tool.dialog-report',args:{finding:findings[i].id}})
    const response=commit(trial,row)
    assert.equal(response,get(findings[order.at(-1)],'content')+'.')
    assert(!findings.every(w=>response.includes(get(w,'content'))))
    variants.push({order,response})
  }
  const unfinished=opening(row)
  const {findings}=await lookups(unfinished,row)
  assert.throws(()=>unfinished.finish(),/Unfinished program/)
  return {session:row.session,turn:Number(row.turn),text:row.text,recorded:prior,
    emitted:produced.map(serialize),findings:findings.map(serialize),variants,
    before:hash(row.before),after:hash(row.after)}
}
export const selected=records
if(process.argv[1]===import.meta.filename){
  const finding=consumers('dialog.finding'),answer=consumers('vm.result')
  assert.deepEqual(finding,['tool.dialog-report.finding'])
  assert.deepEqual(answer,[])
  assert.equal(lib.config.ops.length,67)
  const cases=[]
  for(const row of records)cases.push(await baseline(row))
  console.log(JSON.stringify({operations:lib.config.ops.length-1,finding,answer,turns:data.length,cases},null,2))
  await lib.close()
}
