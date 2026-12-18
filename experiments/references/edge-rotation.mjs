// Development diagnostic only. The model sees one ordinary board and the
// original reading. The reference is remapped and executed outside prediction.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {home,initRuntime} from '../api-diagnostic/runtime.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {start} from '../../browser/editor-scene.mjs'
import {perception,get} from '../../browser/editor-wires.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {reference,effect,success} from '../compare/scoring.mjs'
import {referenceNetwork} from './network.mjs'

const spec=JSON.parse(process.argv[2])
const {runtime,files,begin}=await initRuntime()
const {host,lib}=runtime
assert.equal(lib.config.dataset,spec.dataset)
const load=(file,digest)=>verified(new Uint8Array(readFileSync(file)).buffer,digest)
const model=await referenceNetwork(await load(spec.path,spec.sha256),
  await load(home+'/preview/build/kernels.wasm',files['kernels.wasm']),lib.config)

// Keep edge IDs, order and style. Move the pair of endpoints to the next ID.
// Assert the only difference between those three unlabelled edges is identity
// and destination. The current corpus uses exactly one operation per request.
function rotate(state,edges,n){
  if(n===0)return state
  const scene={...state.scene,objects:state.scene.objects.map(o=>{
    const j=edges.indexOf(o)
    if(j===-1)return o
    const {start,end}=edges[(j-n+edges.length)%edges.length]
    return {...o,start,end}
  })}
  return restore(host,dump(host,start(scene)))
}
for await(const line of createInterface({input:process.stdin})){
  const row=JSON.parse(line),state=begin(row),syntax=sentences(row.syntax)
  const edges=state.scene.objects.filter(o=>o.kind==='edge'),ids=edges.map(o=>o.id)
  assert.equal(edges.length,3)
  assert.equal(new Set(edges.map(o=>o.end)).size,3)
  const omit=({id,end,...props})=>props
  for(const e of edges)assert.deepEqual(omit(e),omit(edges[0]))
  assert.equal(edges[0].label,'')
  assert.equal(dump(host,state),dump(host,start(state.scene)))
  const actions=parseProgram(row.calls)
  assert.equal(actions.length,1)
  const [{type,args}]=actions
  const slots=Object.keys(args).filter(k=>ids.includes(args[k]))
  assert.equal(slots.length,1)
  const [slot]=slots,index=ids.indexOf(args[slot])
  // Literal availability is independent of the model and never filters an input.
  const values=new Set(perception(host,syntax,state.index).filter(w=>w.type==='vm.value').map(w=>get(w,'text')))
  const named=edges.map(e=>values.has(state.scene.objects.find(o=>o.id===e.end).label))
  const trials=[]
  for(let n=0;n<edges.length;n++){
    const before=rotate(state,edges,n)
    const target=(index+n)%edges.length
    const want={type,args:{...args,[slot]:ids[target]}}
    const actual=await request(runtime,before,syntax,row.text).predict(model)
    const gold=await reference(runtime,before,syntax,row.text,[want])
    assert.notDeepEqual(effect(before),effect(gold.session))
    const first=actual.calls[0]
    const pick=first?.type===type?ids.indexOf(first.args[slot]):-1
    trials.push({target,pick,ok:success(before,gold,actual)})
  }
  console.log(JSON.stringify({type,named:named[index],unique:named[index]&&named.filter(Boolean).length===1,trials}))
}
