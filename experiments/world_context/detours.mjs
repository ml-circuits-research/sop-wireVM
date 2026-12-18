// Interleave existing edits with a held name, correction or question. No world splicing.
import assert from 'node:assert/strict'
import {readFileSync,createReadStream} from 'node:fs'
import {join} from 'node:path'
import {createInterface} from 'node:readline'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {readState,openState} from '../../browser/editor-state.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {hash} from './pair.mjs'
import {emit} from './detour_pack.mjs'

const root=process.env.WORKDIR
const dir=join(root,'detours')
const [shard,count]=process.argv.slice(2,4).map(Number)
const smoke=process.argv.includes('--smoke')
const pairs=process.argv.includes('--pairs')
const plans=JSON.parse(readFileSync(join(dir,'boards.json')))
const inputs=new Map(),needed=new Set()
for(const line of readFileSync(join(dir,'sources.jsonl'),'utf8').trimEnd().split('\n')){
  const row=JSON.parse(line),k=row.board
  if(k%count!==shard)continue
  if(!inputs.has(k))inputs.set(k,[])
  inputs.get(k).push(row)
}
const indices=[...inputs.keys()].sort((a,b)=>a-b)
if(smoke)indices.splice(1)
for(const k of indices)for(const r of plans[k])needed.add(Number(r.donor))
const edits=new Map()
let n=0
for await(const line of createInterface({input:createReadStream(join(root,'boards-v1/edits.jsonl'))})){
  if(needed.has(n))edits.set(n,JSON.parse(line))
  n++
}
assert.equal(edits.size,needed.size)
const {runtime,gold,begin}=await initRuntime()
const {lib,host}=runtime
const publicKey=s=>hash(context(host,s).map(serialize).join('\n'))
const sameBoard=(a,b)=>{
  for(const k of ['scene','pending','focus','initial','last','associations'])assert.deepEqual(a[k],b[k],k)
  for(const k of ['back','forward'])assert.equal(a[k].length,b[k].length)
}
async function run(s,row,calls){
  assert.equal(row.split,'train')
  const tx=request(runtime,s,sentences(row.syntax),row.text)
  const targets=[]
  for(const a of calls){
    targets.push(wireTarget(lib.config,tx.enc,a))
    await tx.step(a)
  }
  targets.push(wireTarget(lib.config,tx.enc,null))
  const {session,response}=tx.finish()
  assert.equal(session.index,s.index+2)
  const positions=tx.enc.features.length
  assert.ok(positions<=lib.config.positions)
  return {session,response,enc:tx.enc,targets,metrics:[s.index/2,context(host,s).length,positions,
        publicKey(s),publicKey(session),hash(response)]}
}
async function edit(s,p){
  const row=edits.get(Number(p.donor))
  assert.equal(row.source,p.source)
  assert.equal(row.session,p.session)
  const out=await run(s,row,parseProgram(p.call))
  assert.deepEqual(out.session.world,s.world??readState(host,openState(host,s)).world)
  return out
}
async function build(k){
  const plan=plans[k],states=[start(initial([]))],answers=[]
  for(const p of plan){
    const out=await edit(states.at(-1),p)
    assert.equal(out.metrics[3],p.public_before_sha256)
    assert.equal(out.metrics[4],p.public_after_sha256)
    if(pairs&&out.metrics[1]>100){
      const r=edits.get(Number(p.donor)),plain=begin(r)
      const old=await run(plain,r,parseProgram(r.calls))
      emit(lib.config,['edit',k,Number(p.ordinal)],r,plain,states.at(-1),old,out)
    }
    states.push(out.session)
    answers.push(out.response)
  }
  const seen=new Set()
  for(const {group,key,gap,point,family} of inputs.get(k)){
    if(smoke&&seen.has(family))continue
    seen.add(family)
    const steps=[],cut=plan.length-gap
    let plain=begin(group[0]),s=states[cut]
    const clock=new Map()
    for(const [j,r] of group.entries()){
      if(j===point)for(let i=cut;i<plan.length;i++){
        const result=await edit(s,plan[i])
        assert.equal(result.response,answers[i])
        sameBoard(result.session,states[i+1])
        steps.push(['edit',i,...result.metrics])
        s=result.session
      }
      clock.set(plain.index,s.index)
      const original=await gold(plain,r)
      const out=await run(s,r,original.translated)
      assert.equal(out.response,original.response)
      sameBoard(out.session,s)
      if(pairs&&j===point){
        const before=await run(plain,r,original.translated)
        assert.equal(before.response,out.response)
        emit(lib.config,['resume',key],r,plain,s,before,out)
      }
      const memory=structuredClone(original.session.world)
      for(const claim of memory.journal)claim.turn=clock.get(claim.turn)
      for(const m of memory.mentions)m[2]=clock.get(m[2])
      assert.deepEqual(out.session.world,memory)
      steps.push(['dialog',j,...out.metrics])
      plain=original.session
      s=out.session
    }
    sameBoard(s,states.at(-1))
    assert.equal(s.index/2,plan.length+group.length)
    if(!pairs)console.log(JSON.stringify({key,steps}))
  }
}
try{for(const i of indices)await build(i)}finally{await lib.close()}
