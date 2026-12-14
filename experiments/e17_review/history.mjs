// One uninterrupted session to measure retained history, independent of response quality.
import {readFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {createChat} from '../../browser/chat.mjs'
import {parseCircuit} from '../../../soplang-nlu/lib/syntax.mjs'
const root=resolve(process.env.WIREVM_DATA??'../external-data/wirevm')
const bytes=async p=>Uint8Array.from(await readFile(p)).buffer
const bot=await createChat(await bytes(root+'/models/e16/wave-10/focused/browser.zip'),await bytes('browser/kernels.wasm'),parseCircuit)
const inputs=[]
for(const panel of ['e13_dialogue','e14_pairs','e16_transfer']){
  inputs.push(...JSON.parse(await readFile('experiments/'+panel+'/rvss-inputs.json')).filter(x=>x.group==='social'))
}
const retained=[]
let errors=0,truncated=0
for(let i=0;i<300;i++){
  try{
    const r=await bot.respond(inputs[i%inputs.length].input)
    if(r.trimmed)truncated++
    retained.push(r.historyTurns)
  }catch(e){errors++}
}
retained.sort((a,b)=>a-b)
const histogram={}
for(const n of retained)histogram[n]=(histogram[n]??0)+1
console.log(JSON.stringify({userMessages:300,successful:retained.length,errors,truncated,priorExchanges:{
  median:retained[Math.floor(retained.length*.5)],p95:retained[Math.floor(retained.length*.95)],max:retained.at(-1),histogram}},null,2))
