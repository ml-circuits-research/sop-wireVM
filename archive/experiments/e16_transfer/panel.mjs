import {readFile,writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {createChat} from '../../browser/chat.mjs'
import {loadCompatibility,combine} from '../../browser/compatibility.mjs'
import {loadRelevance} from '../../browser/relevance.mjs'
import {readAssociations} from '../../browser/associations.mjs'
import {searchVSS} from './heuristic.mjs'
import {searchVSS as trainedSearch} from '../../browser/search.mjs'
import {loadSelector} from '../../browser/selector.mjs'
const root=resolve(import.meta.dirname,'../..')
const [archive,reader,panel,mode,dest,selectorPath]=process.argv.slice(2)
globalThis.fetch=async u=>{if(u.protocol!=="file:")throw Error("local only");return new Response(await readFile(u))}
const nlu=await import(resolve(root,'../nlu-demo/docs/build/nlu/soplang-nlu.mjs'))
const bytes=async path=>Uint8Array.from(await readFile(path)).buffer
const file=resolve(panel,reader+'-inputs.json')
const adjacent=/^adjacent-(32|64|96|128|145)$/.exec(mode)
if(!adjacent&&!['search','greedy','single','lexical','rerank','shadow','learned','selector'].includes(mode))throw Error(mode)
const graph=mode==='lexical'?await readAssociations(await bytes(resolve(process.env.WIREVM_DATA??'../external-data/wirevm','e16/associations.json.gz'))):null
let relevance=adjacent||['rerank','shadow','learned'].includes(mode)?await loadRelevance(await bytes(resolve(process.env.WIREVM_DATA??'../external-data/wirevm','e16/relevance/score.bin.gz'))):null
if(adjacent){
  const dir=resolve(process.env.WIREVM_DATA??'../external-data/wirevm','e16/adjacent')
  relevance=combine(relevance,await loadCompatibility(await bytes(dir+'/score-'+adjacent[1]+'.bin.gz')))
}
const search=mode==='greedy'?null:mode==='selector'?trainedSearch({
  width:4,diagnostics:true,validate:nlu.validateSyntax,
  selector:await loadSelector(await bytes(selectorPath??resolve(process.env.WIREVM_DATA??'../external-data/wirevm','e17/rank/selector.bin.gz')))
}):searchVSS({width:mode==='single'?1:4,diagnostics:true,validate:nlu.validateSyntax,graph,lexical:graph?1:0,relevance,learnedOnly:mode==='learned',weight:mode==='shadow'?0:4})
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
