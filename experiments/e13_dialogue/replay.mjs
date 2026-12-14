import {readFile,writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
const root=resolve(import.meta.dirname,'../../')
const resources=resolve(root,'../nlu-demo/docs/build')
const bytes=async p=>Uint8Array.from(await readFile(p)).buffer
globalThis.fetch=async u=>{if(u.protocol!=='file:')throw Error('local only');return new Response(await readFile(u))}
const nlu=await import(resources+'/nlu/soplang-nlu.mjs')
const [action,path,...args]=process.argv.slice(2)
if(!['read','baseline','single','guard'].includes(action))throw Error('Unknown replay mode')
if(action==='read'){
  const engine=await nlu.createReader({strategy:nlu.rvss,readings:1})
  const rows=[]
  for(const user of (await readFile(path+'.txt','utf8')).trim().split('\n')){
    const input=[]
    for(const s of user.split(/(?<=[.!?])\s+(?=[A-Z0-9"$])/u)){
      input.push((await engine.propose(s)).candidates[0].sop)
    }
    rows.push({user,input})
  }
  await engine.close()
  await writeFile(path+'.json',JSON.stringify(rows,null,2))
} else {
  const cases=JSON.parse(await readFile(path+'.json'))
  const {createChat}=await import(root+'/browser/chat.mjs')
  const bot=await createChat(await bytes(args[0]),await bytes(root+'/browser/kernels.wasm'),nlu.parseCircuit,{guard:action==='guard'})
  const rows=[]
  for(const [i,c] of cases.entries()){
    if(action==='single')bot.reset()
    const t=performance.now()
    try {
      const result=await bot.respond(c.input)
      rows.push({...result,ms:Math.round(performance.now()-t)})
      console.log(i+1,result.status,result.text)
    }catch(e){rows.push({error:e.message});console.error(i+1,e.message)}
  }
  await writeFile(args[1],JSON.stringify(rows,null,2))
}
