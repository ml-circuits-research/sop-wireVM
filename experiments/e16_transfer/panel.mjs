import {readFile,writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {createChat} from '../../browser/chat.mjs'
import {loadRelevance} from '../../browser/relevance.mjs'
import {readAssociations} from '../../browser/associations.mjs'
import {searchVSS} from '../../browser/search.mjs'
const root=resolve(import.meta.dirname,'../..')
const [archive,reader,panel,mode,dest]=process.argv.slice(2)
globalThis.fetch=async u=>{if(u.protocol!=="file:")throw Error("local only");return new Response(await readFile(u))}
const nlu=await import(resolve(root,'../nlu-demo/docs/build/nlu/soplang-nlu.mjs'))
const bytes=async path=>Uint8Array.from(await readFile(path)).buffer
const file=resolve(panel,reader+'-inputs.json')
if(!['search','greedy','single','lexical','rerank','shadow'].includes(mode))throw Error(mode)
const graph=mode==='lexical'?await readAssociations(await bytes(resolve(process.env.WIREVM_DATA??'../external-data/wirevm','e16/associations.json.gz'))):null
const relevance=['rerank','shadow'].includes(mode)?await loadRelevance(await bytes(resolve(process.env.WIREVM_DATA??'../external-data/wirevm','e16/relevance/score.bin.gz'))):null
const search=mode==='greedy'?null:searchVSS({width:mode==='single'?1:4,diagnostics:true,validate:nlu.validateSyntax,graph,lexical:graph?1:0,relevance,weight:mode==='shadow'?0:4})
const bot=await createChat(await bytes(archive),await bytes(root+'/browser/kernels.wasm'),nlu.parseCircuit,{guard:true,search})
const rows=[]
for(const {input,turn} of JSON.parse(await readFile(file))) {
  if(turn==='1')bot.reset()
  const t=performance.now()
  try{
    const r=await bot.respond(input)
    rows.push({...r,ms:Math.round(performance.now()-t),valid:r.output.every((s,i)=>nlu.validateSyntax(r.sentences[i],s).valid)})
  }catch(error){rows.push({error:error.message,text:''})}
}
console.log(dest,rows.length,rows.filter(r=>r.error).length,'errors',rows.filter(r=>r.search?.selected>0).length,'changes')
await writeFile(dest,JSON.stringify(rows,null,2)+'\n')
