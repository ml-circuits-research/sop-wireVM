// Only the reference world crosses a turn boundary in this diagnostic. The
// production runner carries the prediction's world in the autonomous arm.
import assert from 'node:assert/strict'
import {createInterface} from 'node:readline'
import {resolve} from 'node:path'
import {readFileSync} from 'node:fs'
import {initRuntime,home} from '../../api-diagnostic/runtime.mjs'
import {referenceNetwork} from '../../references/network.mjs'
import {verified} from '../../../browser/knowledge-context.mjs'
import {parseProgram} from '../../../browser/editor-vm.mjs'
import {initial,start} from '../../../browser/editor-scene.mjs'
import {dump,restore} from '../../../browser/editor-state.mjs'
import {hash} from '../../simulated_conversation/world.mjs'
import {sentences} from '../../schema_tools/load.mjs'
import {request} from '../../compare/inference.mjs'
import {reference,success} from '../../compare/scoring.mjs'

export async function restored(runtime,group,model){
  const {host}=runtime
  let before=dump(host,start(initial([])))
  const outcomes=[]
  for(const row of group){
    const state=restore(host,before)
    const syntax=sentences(row.syntax)
    const tx=request(runtime,state,syntax,row.text)
    // Exactly the pre-decision key from simulated_conversation/curate.mjs.
    const key=hash([tx.enc.features,tx.enc.types])
    const actual=model?await tx.predict(model):null
    assert.equal(dump(host,state),before)
    const expected=await reference(runtime,state,syntax,row.text,parseProgram(row.calls))
    assert.equal(expected.response,row.expected)
    before=dump(host,expected.session)
    outcomes.push(actual?{key,ok:success(state,expected,actual),error:actual.error??null,
      response:actual.response,calls:actual.calls}:{key})
  }
  return outcomes
}

async function run(){
  const {runtime,files}=await initRuntime()
  const config=runtime.lib.config
  assert.equal(config.ops.length,67)
  assert(runtime.lib.observeTypes)
  const trial=JSON.parse(process.argv[2])
  let model
  if(trial){
    assert.equal(config.dataset,trial.dataset)
    const bytes=(path,digest)=>verified(new Uint8Array(readFileSync(path)).buffer,digest)
    model=await referenceNetwork(await bytes(trial.path,trial.sha256),
      await bytes(home+'/preview/build/kernels.wasm',files['kernels.wasm']),config)
  }
  try{
    for await(const line of createInterface({input:process.stdin})){
      const {groups}=JSON.parse(line)
      const output=[]
      for(const group of groups)output.push(await restored(runtime,group,model))
      console.log(JSON.stringify(output))
    }
  }finally{await runtime.lib.close?.()}
}
if(process.argv[1]&&resolve(process.argv[1])===import.meta.filename)await run()
