import {readFile,writeFile,rename} from 'node:fs/promises'
import {resolve} from 'node:path'
import {createChat} from '../../browser/chat.mjs'
import {parseCircuit} from '../../../soplang-nlu/lib/syntax.mjs'
const root=resolve(process.env.WIREVM_DATA??'../external-data/wirevm')
const dir=root+'/e17/rank/'
const bytes=async p=>Uint8Array.from(await readFile(p)).buffer
const bot=await createChat(await bytes(root+'/models/e16/wave-10/focused/browser.zip'),await bytes('browser/kernels.wasm'),parseCircuit)
for(const i of process.argv.slice(2)){
  const rows=JSON.parse(await readFile(dir+'inputs-'+i+'.json'))
  const out={}
  for(const [id,inputs] of rows){
    bot.reset()
    try{
      const {output,sentences,status}=await bot.respond(inputs)
      out[id]={role:'assistant',circuits:output,texts:sentences,text:sentences.join(' '),status}
    }catch(e){out[id]={error:e.message}}
  }
  const path=dir+'generated-'+i+'.json'
  await writeFile(path+'.tmp',JSON.stringify(out))
  await rename(path+'.tmp',path)
  console.log(i,Object.values(out).filter(t=>!t.error).length)
}
