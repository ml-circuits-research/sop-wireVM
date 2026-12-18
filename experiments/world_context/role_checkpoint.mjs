// Score one frozen, development-selected archive. Reference actions stay in
// the ordinary and paired evaluators, away from the policy.
import assert from 'node:assert/strict'
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import {verified} from '../../browser/knowledge-context.mjs'
import {unpack} from '../../browser/editor-network.mjs'
import {initRuntime,home} from '../api-diagnostic/runtime.mjs'
import {ordinary,paired} from '../compare/scoring.mjs'
import {referencePolicy} from '../role-observations/reference-policy.mjs'
import {editionOptions} from '../role-observations/replay.mjs'

const spec=JSON.parse(process.argv[2])
assert.equal(spec.arm,'roles')
assert(['test','dev'].includes(spec.split))
const {runtime,files}=await initRuntime()
try{
  const policy=await referencePolicy(runtime,editionOptions(spec.arm))
  assert.equal(policy.version.dataset,spec.dataset)
  const bytes=async (p,h)=>verified(new Uint8Array(readFileSync(p)).buffer,h)
  const raw=await bytes(spec.path,spec.sha256)
  const header=(await unpack(raw)).get('manifest.json')
  assert.equal(header.variant,'twice')
  assert.equal(header.mode,spec.mode)
  assert.deepEqual(header.roles,spec.roles)
  const model=await policy.load(raw,await bytes(home+'/preview/build/kernels.wasm',files['kernels.wasm']))
  for await(const line of createInterface({input:process.stdin})){
    const {panel,groups}=JSON.parse(line),output=[]
    for(const group of groups){
      if(panel){
        assert.equal(spec.split,'test')
        output.push(await paired(policy.runtime,model,group))
      }else{
        assert(group.length>0&&group.every(r=>r.split===spec.split))
        output.push(await ordinary(policy.runtime,model,group,'test'))
      }
    }
    console.log(JSON.stringify(output))
  }
}finally{await runtime.lib.close()}
