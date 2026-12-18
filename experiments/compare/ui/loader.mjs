import {lemmatiseWord} from './build/nlu/morph.mjs'
import {network,unpack} from './browser/editor-network.mjs'
import {verified} from './browser/knowledge-context.mjs'
import {restoreMenu} from './experiments/compare/restore-menu.mjs'
import {loadGemma} from './function-gemma.mjs'
import initSQL from './build/sql/sql.mjs'

export async function loadPolicy(key,parse,stage,expected,api){
  const manifest=await (await fetch(new URL('./manifest.json',import.meta.url),{cache:'no-cache'})).json()
  const files=manifest.files
  const load=async file=>{
    if(!Object.hasOwn(files,file))throw Error('Missing asset '+file)
    const r=await fetch(new URL('build/'+file+'?v='+files[file].slice(0,12),import.meta.url))
    if(!r.ok)throw Error('Could not load '+file+' ('+r.status+')')
    return verified(await r.arrayBuffer(),files[file])
  }
  const external=key==='apiLLM'
  const item=manifest.items.find(r=>external?r.arm==='typed':r.name===key)
  if(!item)throw Error('Unknown model '+key)
  const hash=files[item.mode==='toolLLM'?'gemma/model.json':key+'.zip']
  if(expected&&expected!==hash)throw Error('Updated model available. Reload the page.')
  stage('Loading the tool contracts')
  const [bytes,sql]=await Promise.all([load('runtime.zip'),
    item.arm==='baseline'?null:load('sql/sql.wasm').then(wasmBinary=>initSQL({wasmBinary}))])
  const text=new TextDecoder().decode((await unpack(bytes)).get('menu'))
  const runtime=await restoreMenu(text,item.arm,parse,lemmatiseWord,sql,f=>load('knowledge/'+f))
  const config=runtime.lib?.config??runtime.host
  config.dataset=item.dataset
  stage('Preparing '+(external?'external API':item.mode))
  let model
  if(external){
    if(!runtime.lib||config.ops.length!==67)throw Error('The required 66-operation menu is unavailable.')
    const {loadApiPolicy}=await import('./api-policy.mjs')
    return loadApiPolicy(runtime,api,stage)
  }else if(item.mode==='toolLLM'){
    const info=JSON.parse(new TextDecoder().decode(await load('gemma/model.json')))
    if(info.dataset!==item.dataset||info.arm!==item.arm||info.limits.languageTokens!==config.languageTokens||
       !config.ops.slice(1).every((op,i)=>JSON.stringify(info.arguments[op])===JSON.stringify(config.slots[i+1])))
      throw Error('Incompatible toolLLM release')
    model=await loadGemma({info,stage,load,unpack})
  }else{
    model=await network(await load(key+'.zip'),await load('kernels.wasm'),config)
    if(model.mode!==item.mode)throw Error('Unexpected model')
  }
  return {runtime,model}
}
