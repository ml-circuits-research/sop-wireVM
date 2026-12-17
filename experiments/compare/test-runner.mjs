import {projection} from './symbols.mjs'
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import init from 'sql.js'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
import {network} from '../../browser/editor-network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {restoreMenu} from './restore-menu.mjs'
import {parse} from '../../sopworld/src/parser.mjs'
import {ordinary,paired} from './scoring.mjs'

const [home,name,options]=process.argv.slice(2)
const trial=JSON.parse(options??'null')
const base=home+'/preview/'
const {items,files}=JSON.parse(readFileSync(base+'manifest.json'))
const item=trial??items.find(m=>m.name===name)
assert(item)
const {lemmatiseWord}=await import(resolve(process.env.SOPLANG_NLU_ROOT,'strategies/z3/src/lattice/morph.mjs'))
async function read(path){
  const bytes=new Uint8Array(readFileSync(base+'build/'+path))
  return verified(bytes.buffer,files[path])
}
const runtime=await restoreMenu(readFileSync(home+'/packed.json','utf8'),item.arm,
  text=>parse(text,{ordered:true}),lemmatiseWord,await init(),f=>read('knowledge/'+f))
const config=runtime.lib?.config??runtime.host
config.dataset=item.dataset
if(trial?.rename)runtime.symbols=projection(config,'unseen-display-names-0',false)
let fault
const model=name==='toolLLM'?{async generate(prompt){
  try{
    const body={prompt,n_predict:config.programTokens,temperature:0,seed:731,stop:['<end_of_turn>'],cache_prompt:true}
    const res=await fetch('http://127.0.0.1:'+process.env.INFERENCE_PORT+'/completion',
      {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
    const r=await res.json()
    if(!res.ok||r.truncated||typeof r.content!=='string')throw Error('Inference error '+JSON.stringify(r.error??res.status))
    if(r.tokens_evaluated+config.programTokens>config.languageTokens)throw Error('Oversized input')
    if(r.stop_type==='limit'||r.stopped_limit)return ''
    return r.content.trim()
  }catch(err){fault=err;throw err}
}}:await network(trial?
  await verified(new Uint8Array(readFileSync(trial.path)).buffer,trial.sha256):await read(name+'.zip'),await read('kernels.wasm'),runtime.symbols?.config??config)
for await(const line of createInterface({input:process.stdin})){
  const {panel,groups}=JSON.parse(line)
  const results=[]
  for(const g of groups)results.push(panel?await paired(runtime,model,g):await ordinary(runtime,model,g,trial&&!trial.test?true:'test'))
  if(fault)throw fault
  console.log(JSON.stringify(results))
}
await runtime.lib?.close()
