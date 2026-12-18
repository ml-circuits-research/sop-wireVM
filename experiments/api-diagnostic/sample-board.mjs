// Synthetic diagnostic only. Freeze public requests and prescribed setup before
// contacting the API. Neither the setup text nor the witness reaches the model.
import assert from 'node:assert/strict'
import {existsSync,realpathSync} from 'node:fs'
import {join} from 'node:path'
import {resources,hash,restored,signature} from '../simulated_conversation/world.mjs'
import {read,save,sumUsage} from '../simulated_conversation/run.mjs'
import {apiRequest,pworkerClient} from '../api/engine.mjs'
import {currentProtocol,singleWireClient,wirePolicy} from '../api/single.mjs'
import {exchange} from './store.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {fixtureClient} from '../dialogue-capabilities/executor.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {dump} from '../../browser/editor-state.mjs'

const seed=[['Client','blue'],['API','teal'],['Cache','orange']]
const node='draw-shape shape=$p.node',star='draw-shape shape=$literal.star'
const vega=['Put a star called Vega on the diagram.',[star,'draw-rename target=$obj4 name=$literal.Vega']]
const undo=['Undo the last edit.',['draw-undo revision=$rev'],[vega]]
const select=['Select the API node.',['draw-select target=$obj2']]
const me=['My screen name is Comet.',['frame-set subject=$party.user field=$field.name act=$act.write value=$literal.Comet']]
const you=['Your name is Orbit.',['frame-set subject=$party.assistant field=$field.name act=$act.write value=$literal.Orbit'],[me]]
const recall=party=>['frame-lookup subject=$party.'+party+' field=$field.name','dialog-report finding=$d2']
const probes=[
  ['Please add two new nodes.',[node,node]],
  ['Place two stars on this diagram.',['draw-shape shape=$literal.stars']],
  ['Place a star on the diagram.',[star]],
  ['Add a pair of star shapes.',[star,star]],
  vega,['Draw an arrow from Vega to Cache.',['draw-arrow from=$obj4 to=$obj3'],[vega]],
  ['Arrange everything in a hub layout.',['draw-all revision=$rev','draw-layout members=$d1 axis=$p.hub']],
  undo,['Redo the edit.',['draw-redo revision=$rev'],[vega,undo]],
  ['Rename it to Quartz.',['draw-rename target=$obj2 name=$literal.Quartz'],[select]],
  me,you,['Remind me of my name.',recall('user'),[me,you]],
  ['What name did I give you?',recall('assistant'),[me,you]]
]
const dir=realpathSync(process.argv[2]),mode=process.argv[3]??'check'
assert(['check','paid','replay'].includes(mode)&&currentProtocol==='sop-result')
assert(!dir.startsWith(realpathSync('.')+'/'))
const upstream='openai-terra',model='gpt-6.1-terra',purpose='review:wirevm-simulation'
const cache=exchange(join(dir,'cache'),upstream,model)
const ctx=await resources(),{runtime}=ctx
const job=mode==='paid'?read(join(dir,'job.json')).id:'job-offline'
const paid=singleWireClient(pworkerClient({provider:'openai',model,upstream,job,purpose,
  exchange:(body,send)=>cache(body,async()=>{
    assert(mode==='paid','Missing exact cache entry')
    // Persist a conservative reservation before each send, including a retry
    // after a network failure. The registered provider has retries disabled.
    const path=join(dir,'budget.json'),ledger=existsSync(path)?read(path):{usd:0}
    assert(ledger.usd+0.2<=1,'Diagnostic cost ceiling')
    save(path,{usd:ledger.usd+0.2})
    const reply=await send()
    assert(reply.usage.cost>=0&&reply.usage.cost<=0.2)
    save(path,{usd:ledger.usd+reply.usage.cost})
    return reply
  })}))

async function execute(before,[text,wires],teacher=false){
  const {syntax}=await ctx.read(text)
  assert(syntax)
  const prompts=[],client=teacher?paid:fixtureClient(wires)
  const result=await apiRequest(runtime,restored(runtime,before),sentences(syntax),text,{
    protocol:currentProtocol,capture:true,client:{async wire(prompt){
      prompts.push(signature(prompt))
      return client.wire(prompt)
    }}})
  const {error='',response,session,trace,usage}=result
  return {text,syntax,prompts,error,response,after:dump(runtime.host,session),trace,usage}
}
try{
  const manifest={probes,seed,model,upstream,protocol:currentProtocol,
    policy:hash(wirePolicy(runtime)),stamps:ctx.stamps}
  const file=join(dir,'holdout.json')
  if(existsSync(file))assert.deepEqual(read(file),manifest)
  else{assert(mode==='check');save(file,manifest)}
  const usages=[]
  let exact=0
  for(const [i,probe] of probes.entries()){
    let before=dump(runtime.host,start(initial(seed)))
    for(const setup of probe[2]??[]){
      const row=await execute(before,setup)
      assert.equal(row.error,'',setup[0]+' '+row.error)
      before=row.after
    }
    const witness=await execute(before,probe)
    if(mode==='check'){
      console.log(i+1,probe[0],witness.error||witness.response,witness.trace[0].error??'')
      continue
    }
    const actual=await execute(before,probe,true)
    assert.equal(actual.prompts[0],witness.prompts[0])
    usages.push(actual.usage)
    const trial={before,witness,actual},path=join(dir,String(i+1)+'.json')
    if(existsSync(path)||mode==='replay')assert.deepEqual(read(path),structuredClone(trial))
    else save(path,trial)
    const solved=!actual.error&&!witness.error&&actual.after===witness.after&&actual.response===witness.response
    if(solved)exact++
    console.log(i+1,solved,actual.response||actual.error,
      actual.trace.map(x=>x.call?.type??(x.error?'invalid':'STOP')).join(' '))
  }
  console.log('Manifest',hash(manifest))
  if(mode!=='check')console.log('Exact',exact,'of',probes.length,'Usage including repeats',sumUsage(usages))
}finally{await ctx.close()}
