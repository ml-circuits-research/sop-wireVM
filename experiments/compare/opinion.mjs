import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import init from 'sql.js'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
import {network} from '../../browser/editor-network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {restoreMenu} from './restore-menu.mjs'
import {parse} from '../../sopworld/src/parser.mjs'
import {reference,success} from './scoring.mjs'

import {parseProgram} from '../../browser/editor-vm.mjs'
import {restore} from '../../browser/editor-state.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from './inference.mjs'

const [home,rules]=process.argv.slice(2)
const gate=JSON.parse(rules)
const base=home+'/preview/'
const {items,files}=JSON.parse(readFileSync(base+'manifest.json'))
const item=items.find(m=>m.name==='typed-wireVSS')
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
const wasm=await read('kernels.wasm')
const main=await network(await read('typed-wireVSS.zip'),wasm,config)
const second=await network(await read('typed-toolVSS.zip'),wasm,config)
function pair(a,b){
  let dispute
  for(let i=0;i<Math.min(a.length,b.length);i++){
    assert.equal(a[i][0],b[i][0])
    if(a[i][1]===b[i][1])continue
    const left=a[i][2],right=b[i][2]
    assert(Number.isFinite(left)&&Number.isFinite(right))
    dispute=[a[i][0],left,right]
    break
  }
  return dispute
}
function consult(dispute){
  if(!dispute||!gate)return false
  const [kind,w,t]=dispute,rule=gate[kind]
  if(!rule)return false
  const margin=rule.relative?(w+t===0?1:w/(w+t)):w
  return margin<=rule.max
}
async function run(group){
  const extra=!!group[0].module
  const control=extra?runtime:{host:runtime.host,parse:runtime.parse}
  let gold=extra?start(initial([])):restore(control.host,group[0].initial_world)
  let state=gold,baseline=gold
  const rows=[]
  for(const row of group){
    const syntax=sentences(row.syntax)
    const predict=(s,m,trace)=>request(runtime,s,syntax,row.text).predict({begin:()=>m.begin((...args)=>trace.push(args))})
    const a=[],b=[]
    const one=await predict(state,main,a)
    const two=await predict(state,second,b)
    // Both forecasts use the same state. Only the margin at their first
    // disagreement is visible to the selector. No gold or outcomes enter it.
    const dispute=pair(a,b)
    const use=consult(dispute)
    const picked=use?two:one
    const primary=state===baseline?one:await request(runtime,baseline,syntax,row.text).predict(main)
    const expected=await reference(control,gold,syntax,row.text,parseProgram(row.calls))
    if(extra)assert.equal(expected.response,row.expected)
    const win=actual=>success(gold,expected,actual)
    if(row.example!=='context')rows.push({extra,dispute,use,wire:win(one),tool:win(two),base:win(primary),chosen:win(picked)})
    gold=expected.session
    baseline=primary.session
    state=picked.session
  }
  return rows
}
for await(const line of createInterface({input:process.stdin})){
  const result=[]
  for(const g of JSON.parse(line))result.push(await run(g))
  console.log(JSON.stringify(result))
}
await runtime.lib?.close()
