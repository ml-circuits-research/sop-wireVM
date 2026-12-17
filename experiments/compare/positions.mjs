import {represent} from '../../browser/editor-wires.mjs'
import {held} from './symbols.mjs'
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import init from 'sql.js'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
import {network} from '../../browser/editor-network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {restoreMenu} from './restore-menu.mjs'
import {parse} from '../../sopworld/src/parser.mjs'
import {ordinary,paired} from './scoring.mjs'

const [home,name,options]=process.argv.slice(2)
const trial=JSON.parse(options??'null')
const base=home+'/preview/'
const {items,files}=JSON.parse(readFileSync(base+'manifest.json'))
const item=trial??items.find(m=>m.name===name)
assert(item)
const {lemmatiseWord}=await import(resolve(process.env.SOPLANG_NLU_ROOT,'strategies/z3/src/lattice/morph.mjs'))
async function read(path){
  const bytes=new Uint8Array(readFileSync(base+'build/'+path))
  return verified(bytes.buffer,files[path])
}
const runtime=await restoreMenu(readFileSync(home+'/packed.json','utf8'),item.arm,
  text=>parse(text,{ordered:true}),lemmatiseWord,await init(),f=>read('knowledge/'+f))
const config=runtime.lib?.config??runtime.host
config.dataset=item.dataset
// Paired diagnostic only. Present exactly the training menu in both runs.
// Reserving the five unavailable addresses at its end shifts only dynamic
// addresses. Identifiers, input words, markers and all legal keys stay equal.
const hidden=w=>held.has(w.id)||w.slots.some(([,kind,v])=>kind==='ref'&&held.has(v))
const available=config.public.filter(w=>!hidden(w))
const reserved=config.public.filter(hidden)
assert(available.length===170&&reserved.length===5)
assert(config.domain.every(op=>op.every(slot=>!slot[0])))
const zip=await verified(new Uint8Array(readFileSync(trial.path)).buffer,trial.sha256)
const wasm=await read('kernels.wasm')
async function test(padding){
  const c={...config,public:[...available,...padding]}
  const model=await network(zip,wasm,c)
  const symbols={encode(tx){
    const enc=represent(c,tx.state,[...tx.inputs,...tx.markers.filter(w=>!hidden(w))])
    enc.types.fill(0,available.length,c.public.length)
    return enc
  }}
  return g=>ordinary({...runtime,symbols},model,g)
}
const compact=await test([]),shifted=await test(reserved)
for await(const line of createInterface({input:process.stdin})){
  const rows=[]
  for(const g of JSON.parse(line))rows.push([await compact(g),await shifted(g)])
  console.log(JSON.stringify(rows))
}
await runtime.lib?.close()
