import {activeMemory} from './browser/editor-state.mjs'
import {committedReplies} from './committed-replies.mjs'
import {confirmModelReset} from './reset-consent.mjs'
import {loadPolicy} from './loader.mjs'
import * as nlu from './build/nlu/soplang-nlu.mjs'
import {verified} from './browser/knowledge-context.mjs'
import {initial,start} from './browser/editor-scene.mjs'
import {render} from './browser/editor-svg.mjs'
import {get,reading,serialize} from './browser/editor-wires.mjs'
import {request,evidence} from './experiments/compare/inference.mjs'

const stage=message=>postMessage({stage:message})
let runtime,model,engine,state
const board=()=>render(runtime.host,state.scene)
async function reset(){
  model.reset?.()
  state=start(initial([['Client','blue'],['API','teal'],['Cache','orange']]))
  postMessage({ready:true,svg:board()})
}
async function boot(key,api){
  const files=(await (await fetch('./manifest.json',{cache:'no-cache'})).json()).files
  const path='nlu/rvss.zip'
  const bytes=await (await fetch('./build/'+path+'?v='+files[path].slice(0,12))).arrayBuffer()
  engine=await nlu.createReader({strategy:nlu.rvss,readings:1,modelUrl:await verified(bytes,files[path])})
  const loaded=await loadPolicy(key,nlu.parseCircuit,stage,undefined,api)
  runtime=loaded.runtime
  model=loaded.model
  await reset()
}
async function run(text){
  const now=performance.now()
  const syntax=await engine.propose(text)
  if(!syntax.candidates?.length)throw Error(syntax.error||'No valid syntax reading.')
  const inputs=[reading(nlu.parseCircuit,syntax.candidates[0].sop)]
  const before=state
  const proposal=model.mode==='apiLLM'?await model.run(runtime,state,inputs,text)
    :await request(runtime,state,inputs,text).predict(model)
  const result=await confirmModelReset(before,proposal)
  if(before!==state)return
  const presented=committedReplies(result,{get,activeMemory,evidence,catalog:runtime.host.public})
  state=result.session
  const calls=result.calls.map(({type,args},i)=>'@t'+(i+1)+' '+type+' '+Object.entries(args).map(([k,v])=>k+'=$'+v).join(' '))
  postMessage({done:true,answer:result.error||presented.text,failed:!!result.error,
    calls:result.error&&result.raw?result.raw:calls.join('\n'),
    evidence:result.cancelled?['Cancelled before applying any changes.']:result.error?evidence(result):presented.sources,
    apiLines:result.apiLines,events:result.error?'':result.observations.map(serialize).join('\n'),elapsed:Math.round(performance.now()-now),svg:board()})
}
onmessage=async({data})=>{
  try{
    if(data.start)await boot(data.start,data.api)
    else if(data.reset)await reset()
    else await run(data.text)
  }catch(e){postMessage({error:e.message})}
}
postMessage({booted:true})
