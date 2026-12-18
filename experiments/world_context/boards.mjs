// Grow a board one command at a time. Only then execute its assigned dialogue.
import {createReadStream,readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {checkState,hash} from './pair.mjs'

const dir=join(process.env.WORKDIR,'boards-v1')
const {runtime,begin,gold}=await initRuntime(),{host,lib}=runtime
const plans=JSON.parse(readFileSync(join(dir,'plans.json')))
const shard=Number(process.argv[2]),workers=Number(process.argv[3])
const selected=plans.map((p,k)=>k).filter(k=>k%workers===shard)
const needed=new Set(selected.flatMap(k=>plans[k].map(e=>e.idx)))
const edits=new Map(),groups=new Map(selected.map(k=>[k,[]]))
let i=0
for await(const raw of createInterface({input:createReadStream(join(dir,'edits.jsonl'))})){
  if(needed.has(i))edits.set(i,JSON.parse(raw))
  i++
}
assert.equal(edits.size,needed.size)
for(const raw of readFileSync(join(dir,'requests.jsonl'),'utf8').trimEnd().split('\n')){
  const group=JSON.parse(raw),r=group[0]
  const k=parseInt(hash(JSON.stringify(['boards-v1',r.source,r.session])).slice(0,12),16)%plans.length
  if(groups.has(k))groups.get(k).push({digest:hash(raw),group})
}
const publicHash=s=>hash(context(host,s).map(serialize).join('\n'))
async function execute(s,r,actions){
  assert.equal(r.split,'train')
  const tx=request(runtime,s,sentences(r.syntax),r.text)
  for(const call of actions){
    wireTarget(lib.config,tx.enc,call)
    await tx.step(call)
  }
  wireTarget(lib.config,tx.enc,null)
  const len=tx.enc.features.length
  assert.ok(len<=lib.config.positions)
  const out=tx.finish()
  assert.equal(out.session.index,s.index+2)
  return {out,metrics:[s.index/2,context(host,s).length,len,actions.length+1]}
}
async function build(k){
  let s=start(initial([]))
  const steps=[],episodes=[]
  for(const {idx,labels,call} of plans[k]){
    const r=edits.get(idx),args={...call.args}
    if(!labels.name)for(const [role,name] of Object.entries(labels)){
      const matches=s.scene.objects.filter(o=>o.kind==='node'&&o.label===name)
      assert.equal(matches.length,1)
      args[role]=matches[0].id
    }
    const action={type:call.type,args}
    let result
    try{result=await execute(s,r,[action])}
    catch(e){
      if(labels.target&&(e.message.startsWith(labels.target+' already has that ')||e.message.endsWith(' would overlap.')))continue
      throw e
    }
    const {out,metrics}=result
    if(labels.name)assert.equal(out.session.scene.objects.at(-1).label,labels.name)
    else if(labels.from){
      const o=out.session.scene.objects.at(-1)
      assert.equal(o.kind,'edge')
      assert.equal(o.start,args.from)
      assert.equal(o.end,args.to)
    }else{
      const target=z=>z.scene.objects.find(o=>o.id===args.target)
      assert.notDeepEqual(target(s),target(out.session))
    }
    assert.equal(out.session.scene.revision,s.scene.revision+1)
    steps.push([idx,r.source,r.session,action,metrics,publicHash(s),publicHash(out.session)])
    s=out.session
  }
  const wires=context(host,s).length
  assert.ok(wires>100&&s.index===2*steps.length&&s.world.journal.length===0)
  for(const {digest,group} of groups.get(k)){
    let state=s,plain=begin(group[0])
    const records=[]
    for(const r of group){
      const origin=await gold(plain,r)
      assert.ok(origin.actions.every(a=>a.type.startsWith('tool.dialog-')))
      const {out,metrics}=await execute(state,r,origin.translated)
      assert.equal(out.response,origin.response)
      for(const key of ['scene','pending','focus','back','forward','initial','last','associations']){
        assert.deepEqual(out.session[key],s[key])
      }
      checkState({...origin.session,scene:s.scene,pending:s.pending,focus:s.focus,back:s.back,
        forward:s.forward,initial:s.initial,last:s.last,associations:s.associations},out.session,s)
      records.push([r.turn,metrics,publicHash(state),publicHash(out.session)])
      state=out.session
      plain=origin.session
    }
    episodes.push([group[0].source,group[0].session,digest,records])
  }
  console.log(JSON.stringify({k,wires,steps,episodes}))
}
try{for(const k of selected.slice(Number(process.argv[4]??0)))await build(k)}
finally{await lib.close()}
