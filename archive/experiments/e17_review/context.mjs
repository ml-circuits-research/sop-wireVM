// Keep the follow-up reading identical in both conversations and a history-free control.
import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {createSession} from '../../../nlu-demo/docs/session.mjs'
const base=new URL('./context/',import.meta.url)
const rows=(await readFile(new URL('pairs.csv',base),'utf8')).trim().split('\n').slice(1)
globalThis.fetch=async u=>{assert.equal(u.protocol,'file:');return new Response(await readFile(u))}
const bot=await createSession('rvss','browser',undefined,'wireVSS')
const cache=new Map(),inputs=[]
async function add(session,user,turn){
  if(!cache.has(user)){
    bot.reset()
    cache.set(user,(await bot.respond(user)).input)
  }
  inputs.push({session,user,turn,input:cache.get(user)})
}
for(const row of rows){
  const fields=row.split(',')
  assert.equal(fields.length,4)
  const [id,a,b,message]=fields
  for(const [mode,user] of [['welcome',a],['unwelcome',b],['empty',null]]){
    if(user)await add(id+'-'+mode,user,'1')
    await add(id+'-'+mode,message,user?'2':'1')
  }
}
await bot.close()
await writeFile(new URL('rvss-inputs.json',base),JSON.stringify(inputs,null,2)+'\n')
