// Score identical sessions against frozen Sol IDs with the additional
// observation wires. Match the starting worlds *before* adding observations.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {initRuntime,home} from '../api-diagnostic/runtime.mjs'
import {referencePolicy} from '../role-observations/reference-policy.mjs'
import {editionOptions} from '../role-observations/replay.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {hash} from '../simulated_conversation/world.mjs'
import {request} from '../compare/inference.mjs'
import {reference,success} from '../compare/scoring.mjs'

const {runtime,files}=await initRuntime()
const spec=JSON.parse(process.argv[2])
try{
  const p=await referencePolicy(runtime,editionOptions('roles'))
  assert.equal(p.version.dataset,spec.dataset)
  const bytes=async (f,h)=>verified(new Uint8Array(readFileSync(f)).buffer,h)
  const model=await p.load(await bytes(spec.path,spec.sha256),
    await bytes(home+'/preview/build/kernels.wasm',files['kernels.wasm']))
  for await(const line of createInterface({input:process.stdin})){
    let state=start(initial([])),gold=state
    const out=[]
    for(const [i,row] of JSON.parse(line).entries()){
      const syntax=sentences(row.syntax)
      const tx=request(runtime,gold,syntax,row.text)
      const key=hash([tx.enc.features,tx.enc.types])
      const own=await p.open(state,syntax,row.text).predict(model)
      const restored=await p.open(gold,syntax,row.text).predict(model)
      if(!i)assert.deepEqual([own.calls,own.response,own.error],[restored.calls,restored.response,restored.error])
      const answer=await reference(runtime,gold,syntax,row.text,parseProgram(row.calls))
      assert.equal(answer.response,row.expected)
      out.push({key,own:success(gold,answer,own),restored:success(gold,answer,restored)})
      gold=answer.session
      state=own.session
    }
    console.log(JSON.stringify(out))
  }
}finally{await runtime.lib.close()}
