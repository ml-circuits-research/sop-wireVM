import fs from 'node:fs'
import {createChat,DecodeError} from './chat.mjs'
import {parseCircuit} from '../../soplang-nlu/lib/syntax.mjs'
const bytes=file=>Uint8Array.from(fs.readFileSync(file)).buffer
const bot=await createChat(bytes(process.argv[2]),bytes(new URL('./kernels.wasm',import.meta.url)),parseCircuit,{guard:false})
const replies=[]
for(const r of JSON.parse(fs.readFileSync(0,'utf8'))) {
  if(r.reset)bot.reset()
  try {
    const {text,output}=await bot.respond(r.input)
    replies.push({text,output})
  }catch(e){
    if(!(e instanceof DecodeError))throw e
    replies.push({text:'',output:[]})
  }
}
console.log(JSON.stringify({replies,memory:bot.memory}))
