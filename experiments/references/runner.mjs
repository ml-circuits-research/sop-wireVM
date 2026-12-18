import {referenceNetwork} from './network.mjs'
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import init from 'sql.js'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
import {isDeepStrictEqual as same} from 'node:util'
import {network} from '../../browser/editor-network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {restoreMenu} from '../compare/restore-menu.mjs'
import {parse} from '../../sopworld/src/parser.mjs'
import {reference,success,content,effect,paired} from '../compare/scoring.mjs'
import {request} from '../compare/inference.mjs'
import {translator} from '../schema_tools/translate.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {restore,openState,readState} from '../../browser/editor-state.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {renamed} from './symbols.mjs'
import {offset} from './positions.mjs'

const [home,options]=process.argv.slice(2)
const trial=JSON.parse(options)
const base=home+'/preview/'
const {files}=JSON.parse(readFileSync(base+'manifest.json'))
const {lemmatiseWord}=await import(resolve(process.env.SOPLANG_NLU_ROOT,'strategies/z3/src/lattice/morph.mjs'))
async function read(path){
  return verified(new Uint8Array(readFileSync(base+'build/'+path)).buffer,files[path])
}
const runtime=await restoreMenu(readFileSync(home+'/packed.json','utf8'),'typed',
  text=>parse(text,{ordered:true}),lemmatiseWord,await init(),f=>read('knowledge/'+f))
const config=runtime.lib.config
config.dataset=trial.dataset
const convert=translator(runtime.lib)
if(trial.control==='rename')runtime.projection=renamed(config)
else if(trial.control)runtime.projection=offset(config,trial.control)
const c=runtime.projection?.config??config
const model=await (trial.variant?referenceNetwork:network)(await verified(new Uint8Array(readFileSync(trial.path)).buffer,trial.sha256),await read('kernels.wasm'),c,{alpha:trial.alpha??0})
function first(want,got){
  for(let i=0;i<Math.max(want.length,got.length);i++){
    const w=want[i],g=got[i]
    if(!w||!g)return [i,'stop',w?.type??'stop']
    if(w.type!==g.type)return [i,'tool',w.type]
    for(const k of c.slots[c.ops.indexOf(w.type)])if(w.args[k]!==g.args[k])return [i,'argument',w.type+'.'+k]
  }
  return null
}
// After a rejected first turn, start() is still the exact committed parent.
// Materialize its implicit empty world only for the pre-turn diagnostic.
// The model, the strict scorer and subsequent requests keep the original object.
function entryEffect(session){
  if(session.world)return effect(session)
  const current=openState(runtime.host,session)
  return effect({...session,...readState(runtime.host,current),current})
}
async function inspect(group){
  const ext=!!group[0].module
  const control=ext?{...runtime,projection:null}:{host:runtime.host,parse:runtime.parse}
  let state=ext?start(initial([])):restore(control.host,group[0].initial_world),gold=state
  const rows=[]
  for(const row of group){
    const syntax=sentences(row.syntax)
    const input=request(runtime,state,syntax,row.text)
    const t=performance.now()
    const actual=await input.predict(model)
    const elapsed=performance.now()-t
    const calls=parseProgram(row.calls)
    const tx=request(control,gold,syntax,row.text)
    const blocks=[]
    for(const call of calls){
      const at=tx.observations.length
      await tx.step(call)
      blocks.push(tx.observations.slice(at))
    }
    const expected={...tx.finish(),actions:calls,observations:tx.observations}
    if(ext)assert.equal(expected.response,row.expected)
    const want=ext?calls:convert(calls,blocks)
    const ok=success(gold,expected,actual)
    const refs=new Set(input.markers.flatMap(w=>w.slots.filter(([,k])=>k==='ref').map(([, ,v])=>v)))
    const asked=!actual.error&&actual.observations.some(w=>['vm.result','frames.receipt'].includes(w.type)&&w.slots.some(([k,,v])=>k==='status'&&v==='question'))
    rows.push({ok,content:content(gold,expected,actual),elapsed,first:first(want,actual.calls),
      altered:gold!==state&&!same(entryEffect(gold),entryEffect(state)),stateEqual:!!actual.session.world&&same(effect(expected.session),effect(actual.session)),
      refs:[...refs],asked,error:actual.error??null,response:actual.response,gold_response:expected.response,
      calls:actual.calls,gold_calls:want})
    state=actual.session
    gold=expected.session
  }
  return rows
}
for await(const line of createInterface({input:process.stdin})){
  const {panel,groups}=JSON.parse(line)
  const output=[]
  for(const g of groups)output.push(panel?await paired(runtime,model,g):await inspect(g))
  console.log(JSON.stringify(output))
}
await runtime.lib.close?.()
