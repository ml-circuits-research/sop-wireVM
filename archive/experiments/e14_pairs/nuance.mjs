// Independent English prompts. Test a change of polarity and an optional determiner.
import {readFile,writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {createChat} from '../../browser/chat.mjs'
const root=resolve(import.meta.dirname,'../..')
const path=resolve(root,'../nlu-demo/docs/build')
const [reader,model=path+'/wire/social.zip',file=import.meta.dirname+'/nuance-'+reader+'.json']=process.argv.slice(2)
const bytes=async p=>Uint8Array.from(await readFile(p)).buffer
globalThis.fetch=async u=>{if(u.protocol!=='file:')throw Error('local only');return new Response(await readFile(u))}
const nlu=await import(path+'/nlu/soplang-nlu.mjs')
const engine=await nlu.createReader({strategy:nlu[reader],readings:1})
const bot=await createChat(await bytes(model),await bytes(root+'/browser/kernels.wasm'),nlu.parseCircuit,{guard:true})
const rows=[]
for(const start of ['I have','I got','I heard','I received','We have','We got','We heard','We received','I just got','I just heard','I just received','I want to share']){
  for(const some of [false,true])for(const adjective of ['good','bad']){
    bot.reset()
    const user=start+(some?' some ':' ')+adjective+' news!'
    const sop=(await engine.propose(user)).candidates[0].sop
    const {text,status,drift,output}=await bot.respond([sop])
    rows.push({start,some,adjective,user,sop,text,status,drift,output})
    console.log(user,text)
  }
}
await engine.close()
await writeFile(file,JSON.stringify(rows,null,2)+'\n')
