// Scoring uses the frozen ordinary() evaluator. No reader, target, or state
// reconstruction is performed outside the common JavaScript transaction.
import assert from 'node:assert/strict'
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import {verified} from '../../browser/knowledge-context.mjs'
import {unpack} from '../../browser/editor-network.mjs'
import {initRuntime,home} from '../api-diagnostic/runtime.mjs'
import {ordinary} from '../compare/scoring.mjs'
import {referencePolicy} from './reference-policy.mjs'
import {editionOptions} from './replay.mjs'

const spec=JSON.parse(process.argv[2])
assert(['train','dev'].includes(spec.split))
assert(spec.arm==='roles'||(spec.split==='train'&&spec.arm==='control'))
const {runtime,files}=await initRuntime()
try{
  const policy=await referencePolicy(runtime,editionOptions(spec.arm))
  assert.equal(policy.version.dataset,spec.dataset)
  const bytes=(p,h)=>verified(new Uint8Array(readFileSync(p)).buffer,h)
  const raw=await bytes(spec.path,spec.sha256)
  const header=(await unpack(raw)).get('manifest.json')
  assert.equal(header.variant,'twice')
  assert.equal(header.mode,spec.mode)
  assert.deepEqual(header.roles,spec.roles)
  const model=await policy.load(raw,await bytes(home+'/preview/build/kernels.wasm',files['kernels.wasm']))
  for await(const line of createInterface({input:process.stdin})){
    const groups=JSON.parse(line),results=[]
    for(const group of groups){
      assert(group.length>0&&group.every(r=>r.split===spec.split))
      // 'test' here requests [strict, social, content] from ordinary().
      // It selects output columns only. No test data is read.
      results.push(await ordinary(policy.runtime,model,group,'test'))
    }
    console.log(JSON.stringify(results))
  }
}finally{await runtime.lib.close?.()}
