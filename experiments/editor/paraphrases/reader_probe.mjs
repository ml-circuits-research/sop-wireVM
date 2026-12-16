// Check the real portable reader on newly validated utterances before any throughput decision.
import {readFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
const root=resolve(process.env.SOPLANG_NLU_ROOT,'portableLib/dist')
globalThis.fetch=async url=>{
  if(url.href!==pathToFileURL(resolve(root,'soplang-nlu-assets.zip')).href)throw Error('Unexpected asset')
  return new Response(await readFile(url))
}
const lib=await import(pathToFileURL(resolve(root,'soplang-nlu.mjs')))
const model=await readFile(resolve(root,'rvss.zip'))
const session=await lib.createReader({strategy:lib.rvss,readings:1,modelUrl:model})
const sample=JSON.parse(await readFile(process.argv[2]))
const start=performance.now()
let same=0
for(const [text,reference] of sample){
  const result=await session.propose(text)
  same+=Number(result.candidates[0]?.sop?.replaceAll('\n',' ')===reference)
}
console.log(same,'same of',sample.length,'ms each',(performance.now()-start)/sample.length)
await session.close()
