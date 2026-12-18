import assert from 'node:assert/strict'
import {after,test} from 'node:test'
import {resolve} from 'node:path'
import {runtime,opening,invoke,lookups,selected,data} from './baseline.mjs'
import {withPair} from './load.mjs'
import {reportPair} from './provider.mjs'
import {restore,dump,activeMemory} from '../../browser/editor-state.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {get,wire,ref} from '../../browser/editor-wires.mjs'
import {sentences} from '../schema_tools/load.mjs'

const {request}=await import(resolve(process.env.R,'paired-report/experiments/compare/inference.mjs'))
const trial=withPair(runtime)
const {host,lib}=trial
const example=selected[0]
const pair=(first,second)=>({type:'tool.dialog-report-pair',args:{first,second}})
const lookup=(subject,field)=>({type:'tool.frame-lookup',args:{subject,field}})
after(async()=>lib.close())
async function fixture(){
  const session=restore(host,example.before)
  const tx=request(trial,session,sentences(example.syntax),example.text)
  const {findings,actions}=await lookups(tx,example,lib.config)
  return {session,tx,findings,actions}
}
async function reject({tx,session},action,error){
  await assert.rejects(()=>tx.step(action),error)
  assert.throws(()=>tx.finish(),/Transaction has ended/)
  assert.equal(dump(host,session),example.before)
}

test('original menu still rejects a paired action even with the dispatch patch present',async()=>{
  const tx=opening(example,request,runtime)
  const {findings}=await lookups(tx,example)
  await assert.rejects(()=>tx.step(pair(...findings.map(w=>w.id))),/outside the selected contract/)
  assert.equal(runtime.lib.config.ops.length,67)
})

test('same field twice, dangling pointer or wrong type aborts before a response',async()=>{
  for(const mode of ['same','dangling','type']){
    const f=await fixture()
    const first=f.findings[0].id
    const second=mode==='same'?first:mode==='type'?'party.user':'absent'
    await reject(f,pair(first,second),mode==='same'?/different fields/:/Bad reference/)
  }
})

test('unknown finding cannot be presented as confirmed',async()=>{
  const f=await fixture()
  const missing=lib.config.public.find(w=>w.type==='dialog.predicate'&&
    !activeMemory(f.session).some(v=>v.type==='dialog.claim'&&get(v,'field')===get(w,'name')))
  const out=await invoke(f.tx,lookup(f.actions.at(-1).args.subject,missing.id),lib.config)
  const absent=out.find(w=>w.type==='dialog.finding')
  assert.equal(get(absent,'status'),'unknown')
  await reject(f,pair(f.findings[0].id,absent.id),/known lookup/)
})

test('a previous visible report cannot be silently replaced by this operation',async()=>{
  const f=await fixture()
  await f.tx.step({type:'tool.dialog-report',args:{finding:f.findings[0].id}})
  await reject(f,pair(...f.findings.map(w=>w.id)),/read-only/)
})

test('paired report closes the transaction to further tools',async()=>{
  const f=await fixture()
  await f.tx.step(pair(...f.findings.map(w=>w.id)))
  await reject(f,f.actions.at(-1),/Closed transaction/)
})

test('forged finding about an old city is refused even when the retired claim still exists',async()=>{
  const {tx,session,findings}=await fixture()
  const target=findings[1]
  const retired=session.current.select('dialog.claim').find(w=>
    get(w,'field')===get(target,'field')&&get(w,'turn')!==get(target,'turn')&&
    get(session.current.get(get(w,'subject')),'key')===get(target,'subject'))
  assert(retired&&!activeMemory(session).some(w=>w.id===retired.id))
  const stale=structuredClone(target)
  stale.slots.find(([k])=>k==='content')[2]=get(retired,'value')
  stale.slots.find(([k])=>k==='turn')[2]=get(retired,'turn')
  const published=tx.observations.map(w=>w===target?stale:w)
  const mem=new Map([...lib.mem,...[...session.current,...published].map(w=>[w.id,w])])
  const call=wire('final','tool.dialog-report-pair',ref('first',findings[0].id),ref('second',target.id))
  assert.throws(()=>reportPair(session.current,mem,call,published),/active claim/)
})

test('different people cannot be mixed into a single subject',async()=>{
  // Take a real first-person statement from the other session and replay
  // its verified program on the first state to give both parties facts.
  const row=data.find(r=>r.session===selected[1].session&&Number(r.turn)===0)
  const set=opening({...row,before:example.before},request,trial)
  for(const c of parseProgram(row.program))await set.step(c)
  const state=set.finish().session
  const before=dump(host,state)
  const tx=request(trial,state,sentences(example.syntax),example.text)
  const role=data.find(r=>r.session===example.session&&Number(r.turn)===0)
  const bind=parseProgram(role.program)[0]
  await tx.step(bind)
  const linked=tx.observations.find(w=>w.type==='dialog.subject')
  const fields=parseProgram(example.program).filter(c=>c.type==='tool.frame-lookup').map(c=>c.args.field)
  await tx.step(lookup(linked.id,fields[0]))
  await tx.step(lookup('party.user',fields[1]))
  const findings=tx.observations.filter(w=>w.type==='dialog.finding')
  assert(findings.every(w=>get(w,'status')==='known'))
  assert.notEqual(get(findings[0],'subject'),get(findings[1],'subject'))
  await assert.rejects(()=>tx.step(pair(...findings.map(w=>w.id))),/same subject/)
  assert.throws(()=>tx.finish(),/Transaction has ended/)
  assert.equal(dump(host,state),before)
})
