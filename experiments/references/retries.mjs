// Separate development replays. A legal first choice is common to all arms.
// Aborted transactions never contribute their (possibly partial) state.
import assert from 'node:assert/strict'
import {isDeepStrictEqual as same} from 'node:util'
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import {initRuntime,home,read} from '../api-diagnostic/runtime.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {request} from '../compare/inference.mjs'
import {success} from '../compare/scoring.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {referenceNetwork} from './network.mjs'
import {constrained} from './alternatives.mjs'

const spec=JSON.parse(process.argv[2])
const {runtime,begin,gold,files}=await initRuntime()
const {currentLiteral}=read('worlds/frames/arguments.json')
const cfg=runtime.lib.config
assert.equal(cfg.dataset,spec.dataset)
const load=(file,digest)=>verified(new Uint8Array(readFileSync(file)).buffer,digest)
const policy={}
policy.model=await referenceNetwork(await load(spec.path,spec.sha256),
  await load(home+'/preview/build/kernels.wasm',files['kernels.wasm']),cfg,{trace:r=>{policy.trace=r}})

async function run(group){
  let state=begin(group[0]),expected=state
  const branches=[{limit:1,state},{limit:8,state}]
  const records=[]
  for(const row of group){
    const syntax=sentences(row.syntax)
    const baseline=await request(runtime,state,syntax,row.text).predict(policy.model)
    const outputs=[]
    // Isolate a single retry, always starting at the original policy's
    // own pre-turn state. This arm cannot affect the next request.
    if(spec.isolate&&baseline.error&&row.example!=='context'){
      outputs.push(await constrained(runtime,state,syntax,row.text,policy,currentLiteral,8))
    }
    for(const b of spec.isolate?[]:branches){
      // All proof requirements are mandatory at execution. A committed
      // baseline contains no rejected tuple and already used eligible values.
      const result=b.state===state&&!baseline.error?baseline:
        await constrained(runtime,b.state,syntax,row.text,policy,currentLiteral,b.limit)
      b.state=result.session
      outputs.push(result)
    }
    const target=await gold(expected,row)
    if(spec.isolate&&outputs.length){
      const [actual]=outputs
      const scene=s=>[s.scene.objects,s.scene.bars]
      records.push({id:[row.source,row.session,row.turn],calls:baseline.calls,error:baseline.error,
        ok:success(expected,target,actual),rejected:!!actual.error,
        edit:!same(scene(actual.session),scene(state)),
        selection:actual.session.focus!==state.focus,
        boardMatches:same(scene(actual.session),scene(target.session)),
        selectionMatches:actual.session.focus===target.session.focus,
        changed:actual.changes})
    }else if(!spec.isolate&&row.example!=='context'){
      records.push({calls:baseline.calls,ok:success(expected,target,baseline),
        error:baseline.error??null,arms:outputs.map(r=>({ok:success(expected,target,r),
          rejected:!!r.error,changed:r.changes??[]}))})
    }
    expected=target.session
    state=baseline.session
  }
  return records
}
for await(const line of createInterface({input:process.stdin})){
  const output=[]
  for(const group of JSON.parse(line))output.push(...await run(group))
  console.log(JSON.stringify(output))
}
