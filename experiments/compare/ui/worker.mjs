import * as nlu from './build/nlu/soplang-nlu.mjs'
import {lemmatiseWord} from './build/nlu/morph.mjs'
import {network,unpack} from './browser/editor-network.mjs'
import {verified} from './browser/knowledge-context.mjs'
import {initial,start} from './browser/editor-scene.mjs'
import {render} from './browser/editor-svg.mjs'
import {reading,serialize} from './browser/editor-wires.mjs'
import {restoreMenu} from './experiments/compare/restore-menu.mjs'
import {request,evidence} from './experiments/compare/inference.mjs'
import {loadGemma} from './function-gemma.mjs'
import initSQL from './build/sql/sql.mjs'

const stage=message=>postMessage({stage:message})
let runtime,model,engine,state,files
const board=()=>render(runtime.host,state.scene)
const load=async file=>{
  if(!Object.hasOwn(files,file))throw Error('Missing asset '+file)
  const r=await fetch(new URL('build/'+file+'?v='+files[file].slice(0,12),import.meta.url))
  if(!r.ok)throw Error('Could not load '+file+' ('+r.status+')')
  return verified(await r.arrayBuffer(),files[file])
}
async function reset(){
  state=start(initial([['Client','blue'],['API','teal'],['Cache','orange']]))
  postMessage({ready:true,svg:board()})
}
async function boot(key){
  const manifest=await (await fetch('./manifest.json',{cache:'no-cache'})).json()
  files=manifest.files
  const item=manifest.items.find(r=>r.name===key)
  stage('Loading rVSS and the tool contracts')
  const [bytes,reader,sql]=await Promise.all([load('runtime.zip'),load('nlu/rvss.zip'),
    item.arm==='baseline'?null:load('sql/sql.wasm').then(wasmBinary=>initSQL({wasmBinary}))])
  const text=new TextDecoder().decode((await unpack(bytes)).get('menu'))
  engine=await nlu.createReader({strategy:nlu.rvss,readings:1,modelUrl:reader})
  runtime=await restoreMenu(text,item.arm,nlu.parseCircuit,lemmatiseWord,sql,f=>load('knowledge/'+f))
  const config=runtime.lib?.config??runtime.host
  config.dataset=item.dataset
  stage('Preparing '+item.mode)
  if(item.mode==='toolLLM'){
    const info=JSON.parse(new TextDecoder().decode(await load('gemma/model.json')))
    if(info.dataset!==item.dataset||info.arm!==item.arm||info.limits.languageTokens!==config.languageTokens||
       !config.ops.slice(1).every((op,i)=>JSON.stringify(info.arguments[op])===JSON.stringify(config.slots[i+1])))
      throw Error('Incompatible toolLLM release')
    model=await loadGemma({info,stage,load,unpack})
  }else{
    model=await network(await load(key+'.zip'),await load('kernels.wasm'),config)
    if(model.mode!==item.mode)throw Error('Unexpected model')
  }
  await reset()
}
async function run(text){
  const now=performance.now()
  const syntax=await engine.propose(text)
  if(!syntax.candidates?.length)throw Error(syntax.error||'No valid syntax reading.')
  const inputs=[reading(nlu.parseCircuit,syntax.candidates[0].sop)]
  const tx=request(runtime,state,inputs,text)
  const result=await tx.predict(model)
  state=result.session
  const calls=result.calls.map(({type,args},i)=>'@t'+(i+1)+' '+type+' '+Object.entries(args).map(([k,v])=>k+'=$'+v).join(' '))
  postMessage({done:true,answer:result.error||result.response,failed:!!result.error,
    calls:result.error&&result.raw?result.raw:calls.join('\n'),evidence:evidence(result),
    events:result.observations.map(serialize).join('\n'),elapsed:Math.round(performance.now()-now),svg:board()})
}
onmessage=async({data})=>{
  try{
    if(data.start)await boot(data.start)
    else if(data.reset)await reset()
    else await run(data.text)
  }catch(e){postMessage({error:e.message})}
}
postMessage({booted:true})
