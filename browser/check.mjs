import fs from 'node:fs'
import {createChat} from './chat.mjs'
import {parseCircuit} from '../../soplang-nlu/lib/syntax.mjs'
const bytes=file=>Uint8Array.from(fs.readFileSync(file)).buffer
const bot=await createChat(bytes(process.argv[2]),bytes(new URL('./kernels.wasm',import.meta.url)),parseCircuit,{guard:false})
const {replies}=JSON.parse(fs.readFileSync(process.argv[3]))
let exact=0,text=0,wires=0,drift=0
const start=performance.now()
for(const r of replies) {
  if(r.turn==='1')bot.reset()
  const out=await bot.respond(r.input)
  wires+=out.wires;drift+=out.drift
  const same=JSON.stringify(out.output)===JSON.stringify(r.output)
  exact+=Number(same);text+=Number(out.text===r.reply)
  if(!same||out.text!==r.reply)console.error(r.user,out.text,r.reply,JSON.stringify(out.output).slice(0,140))
}
console.log(JSON.stringify({turns:replies.length,exact,text,wires,drift,ms:Math.round(performance.now()-start)}))
if(exact!==replies.length||text!==replies.length)process.exitCode=1
