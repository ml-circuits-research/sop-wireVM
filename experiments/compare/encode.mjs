// Materialise one menu from public recipes. Targets are inspected only after
// replay. Each decision is recorded before appending the result of that call.
import {createInterface} from 'node:readline'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {modelInputs,open} from '../schema_tools/frames.mjs'
import {pair,translator,program} from '../schema_tools/translate.mjs'
import {represent} from '../../browser/editor-wires.mjs'
import {constantFeatures} from '../../browser/editor-encoder.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'

const arm=process.argv[2],base=arm==='baseline'
assert(['baseline','plain','typed'].includes(arm))
const {host,lib}=combined(catalog,{library:await library()})
if(arm==='plain')delete lib.observeTypes
const convert=translator(lib),config=base?catalog:lib.config
assert.equal(config.ops.length,base?61:67)
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex')
const stamps=[hash(lib.profile),hash([lib.config.ops,lib.config.slots,lib.config.types,lib.config.public])]
function symbol(kind,features){
  const data=Buffer.allocUnsafe(1+12*features.length)
  assert(kind>=0&&kind<256)
  data[0]=kind
  let i=1
  for(const triple of features)for(const term of triple){data.writeUInt32LE(term,i);i+=4}
  return data.toString('base64')
}
function describe(){
  const types=represent(config,[],[]).types
  const constants=constantFeatures(config).map((f,i)=>symbol(types[i],f))
  const {ops,slots,classes,domain,public:values,positions,limit,languageTokens,programTokens}=config
  return {stamps,constants,catalog:{ops,slots,classes,domain,public:values,positions,limit,languageTokens,programTokens}}
}
async function batch(groups){
  const bank=new Map(),wires=[],gold=[],lens=[],parts=[],language=[]
  const digest=createHash('sha256')
  function save(row,enc,calls,blocks,board){
    if(row.example==='context')return
    assert(calls.length<=config.limit)
    for(const [i,call] of calls.entries()){
      gold.push([lens.length,...wireTarget(config,enc,call)])
      enc.add(blocks[i])
    }
    gold.push([lens.length,...wireTarget(config,enc,null)])
    const n=enc.features.length
    assert(n<=config.positions)
    const kinds=enc.types.slice(config.public.length)
    assert.equal(kinds.length,n)
    for(let i=0;i<n;i++){
      const key=symbol(kinds[i],enc.features[i])
      if(!bank.has(key))bank.set(key,bank.size)
      wires.push(bank.get(key))
    }
    const code=program(calls)
    digest.update(JSON.stringify([row.source,row.split,row.session,row.turn,code])+'\n')
    if(!base)language.push([board,code])
    lens.push(n)
    parts.push([row.module??'common',row.split])
  }
  function inspect({row,original,candidate,calls,outputs,translated,seen,current}){
    if(base)return save(row,represent(catalog,original.state,original.inputs),calls,outputs)
    const {enc,board}=modelInputs(lib,current,row.text,candidate)
    const blocks=seen.map((group,i)=>[candidate.published.find(w=>w.id==='t'+(i+1)),...group])
    save(row,enc,translated,blocks,board)
  }
  for(const group of groups){
    if(!group[0].module){
      const result=pair(host,lib,convert,group,inspect)
      if(result.failed)throw Error(JSON.stringify(result.failed))
    }else{
      assert(!base)
      let state=start(initial([]))
      for(const row of group){
        assert.equal(state.index,2*Number(row.turn))
        const tx=open(host,lib,decode,state,sentences(row.syntax))
        const {enc,board}=modelInputs(lib,state,row.text,tx)
        const blocks=[],calls=parseProgram(row.calls)
        for(const call of calls){
          const at=tx.published.length
          await tx.step(call)
          blocks.push(tx.published.slice(at))
        }
        const actual=tx.finish()
        assert.equal(actual.response,row.expected)
        state=restore(host,dump(host,actual.session))
        save(row,enc,calls,blocks,board)
      }
    }
  }
  return {bank:[...bank.keys()],wires,gold,lens,parts,language,digest:digest.digest('hex')}
}
for await(const line of createInterface({input:process.stdin})){
  const groups=JSON.parse(line)
  console.log(JSON.stringify(groups?await batch(groups):describe()))
}
await lib.close?.()
