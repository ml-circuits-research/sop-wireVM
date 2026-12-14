// Held-out exercise pairs use their saved spacy-direct readings. Supply no reference answer during generation.
import {readFile,writeFile} from 'node:fs/promises'
import {execFileSync} from 'node:child_process'
import {createChat} from '../../browser/chat.mjs'
import {signature} from '../../browser/repetition.mjs'
import {parseCircuit} from '../../../soplang-nlu/lib/syntax.mjs'
const [model,out]=process.argv.slice(2)
const cases=JSON.parse(execFileSync('python3',['-c',`import json
from wirevm.corpus import load
print(json.dumps([[uid,ts] for uid,s,ts in load('paired-recall') if s=='test']))`],{maxBuffer:2**23}))
const bytes=async name=>Uint8Array.from(await readFile(name)).buffer
const bot=await createChat(await bytes(model),await bytes(new URL('../../browser/kernels.wasm',import.meta.url)),parseCircuit,{copyGuard:process.argv.includes("--copy-guard")})
const results=[]
for(const [id,ts] of cases) {
  bot.reset()
  const expected=ts.at(-1).text
  let answer='',errors=0,trimmed=false
  for(let j=0;j<ts.length;j+=2){
    try {
      const r=await bot.respond(ts[j].circuits)
      trimmed||=r.trimmed>0
      answer=r.text
    }catch(e){answer='';errors++}
  }
  results.push({id,expected,answer,errors,trimmed,correct:!errors&&signature(answer)===signature(expected)})
}
const both=results.filter((r,i)=>i%2===0&&r.correct&&results[i+1].correct).length
const report={items:results.length,correct:results.filter(r=>r.correct).length,both,errors:results.filter(r=>r.errors).length,trimmed:results.filter(r=>r.trimmed).length}
console.log(out,report)
await writeFile(out,JSON.stringify({report,results},null,2)+'\n')
