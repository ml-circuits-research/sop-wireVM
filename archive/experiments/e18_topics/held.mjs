// Replay the browser configuration, including the E17b copy guard, with one fixed rVSS reading.
import {readFile,writeFile} from 'node:fs/promises'
import {createChat} from '../../browser/chat.mjs'
import {searchVSS} from '../../browser/search.mjs'
import {loadSelector} from '../../browser/selector.mjs'
const output=new URL('./held/',import.meta.url)
const load=async path=>Uint8Array.from(await readFile(path)).buffer
globalThis.fetch=async u=>{if(u.protocol!=='file:')throw Error('local only');return new Response(await readFile(u))}
const nlu=await import('../../../nlu-demo/docs/build/nlu/soplang-nlu.mjs')
const [id]=process.argv.slice(2)
if(id==='read'){
  const rows=JSON.parse(await readFile(new URL('cases.json',output)))
  const reader=await nlu.createReader({strategy:nlu.rvss,readings:1,modelUrl:await load('../nlu-demo/docs/build/nlu/rvss.zip')})
  for(const r of rows){
    r.input=[]
    for(const sentence of r.user.trim().split(/(?<=[.!?])\s+(?=[A-Z0-9"$])/u)){
      const res=await reader.propose(sentence)
      if(!res.candidates.length)throw Error(res.error||'missing reading')
      r.input.push(res.candidates[0].sop)
    }
  }
  await reader.close()
  await writeFile(new URL('readings.json',output),JSON.stringify(rows,null,2)+'\n')
}else{
  const zip={'old':'chat-e17-10.zip','brief':'chat-e18-22.zip'}[id.split('-')[0]]
  const search=id.endsWith('-search')?searchVSS({width:4,validate:nlu.validateSyntax,
    selector:await loadSelector(await load('models/search-e17.bin.gz'))}):null
  const bot=await createChat(await load('models/'+zip),await load('browser/kernels.wasm'),nlu.parseCircuit,{guard:true,search,copyGuard:true})
  const rows=[]
  for(const r of JSON.parse(await readFile(new URL('readings.json',output)))){
    if(r.turn==='1')bot.reset()
    try{
      const {text,output,sentences,status}=await bot.respond(r.input)
      rows.push({text,output,sentences,status,valid:output.length>0&&output.every((s,i)=>nlu.validateSyntax(sentences[i],s).valid)})
    }catch(e){rows.push({text:'',error:e.message})}
  }
  await writeFile(new URL(id+'.json',output),JSON.stringify(rows,null,2)+'\n')
}
