import {readFile,writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {execFileSync} from 'node:child_process'
import {createChat} from '../../browser/chat.mjs'
const here=process.env.WIREVM_PANEL?resolve(process.env.WIREVM_PANEL):import.meta.dirname, resources=resolve(import.meta.dirname,'../../../nlu-demo/docs/build')
const bytes=async path=>Uint8Array.from(await readFile(path)).buffer
globalThis.fetch=async url=>{
  if(new URL(url).protocol!=='file:')throw Error('Unexpected network dependency')
  return new Response(await readFile(url))
}
const {parseCircuit,createReader,rvss,brainvss,validateSyntax}=await import(resources+'/nlu/soplang-nlu.mjs')
const [reader,archive,dest]=process.argv.slice(2)
const test=JSON.parse(execFileSync('python3',['-c','import csv,json,sys; print(json.dumps(list(csv.DictReader(open(sys.argv[1])))))',here+'/cases.csv']))
const name=here+'/'+reader+'-inputs.json'
if(!archive) {
  const engine=await createReader({strategy:{rvss,brainvss}[reader],readings:1})
  const panel=[]
  for(const row of test) {
    const input=[]
    for(const s of row.user.trim().split(/(?<=[.!?])\s+(?=[A-Z0-9"$])/u)){
      const r=await engine.propose(s)
      if(!r.candidates.length)throw Error(s+': '+r.error)
      input.push(r.candidates[0].sop)
    }
    panel.push({...row,input})
  }
  await engine.close()
  await writeFile(name,JSON.stringify(panel,null,2)+'\n')
}else{
  const inputs=JSON.parse(await readFile(name))
  if(inputs.length!==test.length||test.some((r,i)=>Object.keys(r).some(k=>r[k]!==inputs[i][k])))throw Error('Stale inputs')
  const bot=await createChat(await bytes(archive),await bytes(import.meta.dirname+'/../../browser/kernels.wasm'),parseCircuit,{guard:process.env.WIREVM_GUARD==='1'})
  const rows=[]
  for(const {input,turn} of inputs){
    if(turn==='1')bot.reset()
    try{
      const r=await bot.respond(input)
      rows.push({...r,valid:r.output.every((s,i)=>validateSyntax(r.sentences[i],s).valid)})
    }catch(e){rows.push({text:'',error:e.message})}
  }
  await writeFile(dest,JSON.stringify(rows,null,2)+'\n')
}
