// The reference and verification functions stay outside the provider prompt.
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {isDeepStrictEqual} from 'node:util'
import {initRuntime,hash} from '../api-diagnostic/runtime.mjs'
import {exchange} from '../api-diagnostic/store.mjs'
import {apiRequest,pworkerClient} from '../api/engine.mjs'
import {singleWireClient,wirePolicy} from '../api/single.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {get} from '../../browser/editor-wires.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {cases as questions,verifyTurn} from '../questions/cases.mjs'
import {cases as drawing,seed,reference,check} from './drawing.mjs'
import {expanded} from './load.mjs'
import {expandedRequest} from './request.mjs'

const [mode,dir,job]=process.argv.slice(2)
assert.ok(['plans','paid','cached'].includes(mode))
const read=file=>JSON.parse(readFileSync(join(dir,file)))
const readings=new Map()
for(const key of ['questions','drawing'])for(const r of read(key+'.json').rows){
  assert.ok(r.syntax&&!r.readerError)
  readings.set(r.text,sentences(r.syntax))
}
const {runtime}=await initRuntime()
const menus=[runtime,expanded(runtime)]
function saved(before,rt,result){
  if(result.error)return before
  const snapshot=dump(rt.host,result.session)
  const restored=restore(rt.host,snapshot)
  assert.equal(dump(rt.host,restored),snapshot)
  return restored
}

async function runPlan(rt,item,wide){
  const calls=reference(item,wide),turn=item.turns[0]
  const before=seed(item)
  const tx=(wide?expandedRequest:request)(rt,before,readings.get(turn.text),turn.text)
  const row={intent:item.kind,n:item.n,menu:rt.lib.config.ops.length-1,calls:calls.length}
  try{
    for(const a of parseProgram(calls.join(' ')))await tx.step(a)
    const result=tx.finish()
    const after=saved(before,rt,result)
    assert.ok(check(item,before,result),'Wrong drawing')
    assert.equal(after.back.length,1)
    return {...row,ok:true,positions:tx.enc.features.length,revisions:after.scene.revision-before.scene.revision}
  }catch(e){
    if(!/Operation limit|Position budget|Too many calls/.test(e.message))console.error(item.name,row.menu,e.message)
    return {...row,ok:false,reason:e.message}
  }
}

function visible(rt,result,e){
  const {open,resolved,cancelled,stale,author,...goals}=e
  const s=result.session
  // A pending offer in either representation is acceptable, including
  // an old native call selected by the expanded policy. Do not award
  // a success for just echoing a request to disambiguate.
  const pending=(rt.extensions?s.current.select('questions.issue'):[]).filter(w=>get(w,'status')==='open')
  const legacy=Number(Boolean(s.pending))+Number(!!s.world?.waiting?.length)+Number(!!s.world?.clarification?.length)
  if(open!==undefined&&pending.length+legacy!==open)return false
  if(author&&!pending.some(w=>get(w,'author')===author))return false
  if(stale&&!(rt.extensions?s.current.select('questions.issue'):[]).some(w=>get(w,'status')==='stale'))return false
  return verifyTurn({...result,session:rt.extensions?s:{...s,current:null},events:result.observations},goals)
}
const model='gpt-6.1-terra',upstream='openai-terra'
const files=join(dir,'recordings')
const offline=mode==='cached'
const store=exchange(files,upstream,model)
const client=mode==='plans'?null:singleWireClient(pworkerClient({provider:'openai',model,upstream,
  purpose:'review:wirevm-simulation',job,exchange:(body,send)=>store(body,offline?()=>{throw Error('Missing recording')}:send)}))

async function run(rt,item){
  let state=item.kind?seed(item):start(initial(item.seed))
  const steps=[]
  for(const t of item.turns){
    const before=state
    const result=await apiRequest({...rt,approvedDelete:true},before,readings.get(t.text),t.text,
      {client,stopOnRepeatedRefusal:true})
    let ok=false,issue=result.error
    const deletes=result.consent||result.calls.some(c=>['tool.draw-delete','tool.draw-remove','tool.draw-reset','tool.draw-clear'].includes(c.type))
    if(!issue&&deletes&&!t.approvedDelete)issue='No deletion consent'
    if(!issue){
      state=saved(before,rt,result)
      ok=item.kind?check(item,before,result):visible(rt,result,t.expected)
      if(!item.kind){
        // Only the requested board edit may change the diagram on this turn.
        const after=state.scene.objects,e=t.expected
        const old=before.scene.objects.map(o=>e.colour?.[0]===o.id?{...o,colour:e.colour[1]}:
          e.label?.[0]===o.id?{...o,label:e.label[1]}:o).filter(o=>o.id!==e.absent)
        if(after.length!==old.length+Number(Boolean(e.edge))||
            old.some(o=>!isDeepStrictEqual(o,after.find(a=>a.id===o.id))))ok=false
      }
    }
    steps.push({text:t.text,ok,issue,response:issue?'':result.response,
      actions:result.calls,refused:result.trace.filter(t=>t.error).map(t=>t.error),usage:result.usage})
  }
  return {name:item.name,area:item.kind?'drawing':'questions',menu:rt.lib.config.ops.length-1,
    ok:steps.every(s=>s.ok),last:steps.at(-1).ok,steps}
}

try{
  if(mode==='plans'){
    const plans=[]
    for(const item of drawing)for(const [i,rt] of menus.entries())plans.push(await runPlan(rt,item,i===1))
    writeFileSync(join(dir,'plans.json'),JSON.stringify(plans,null,2)+'\n')
    for(const rt of menus)console.log(rt.lib.config.ops.length-1,plans.filter(r=>r.ok&&r.menu===rt.lib.config.ops.length-1).length)
  }else{
    const queue=[...questions,...drawing].flatMap(item=>menus.map(rt=>[rt,item]))
    const results=[]
    async function worker(){
      while(queue.length){
        const [rt,item]=queue.shift()
        const row=await run(rt,item)
        console.log(row.name,row.menu,row.ok)
        results.push(row)
      }
    }
    await Promise.all(Array.from({length:4},worker))
    results.sort((a,b)=>a.name.localeCompare(b.name)||a.menu-b.menu)
    const report={model,policy:menus.map(rt=>hash(wirePolicy(rt))),results}
    writeFileSync(join(dir,mode+'.json'),JSON.stringify(report,null,2)+'\n')
  }
}finally{await runtime.lib.close()}
