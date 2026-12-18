import assert from 'node:assert/strict'
import {join} from 'node:path'
import {readFileSync} from 'node:fs'
import {initRuntime,home} from '../api-diagnostic/runtime.mjs'
import {referencePolicy} from '../role-observations/reference-policy.mjs'
import {editionOptions} from '../role-observations/replay.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {ordinary} from '../compare/scoring.mjs'
import {verified} from '../../browser/knowledge-context.mjs'

export async function roleCases(stage,receipt,panels){
  const {runtime,files,begin}=await initRuntime()
  const options=editionOptions('roles')
  const policy=await referencePolicy(runtime,options)
  const bytes=async (p,h)=>verified(new Uint8Array(readFileSync(p)).buffer,h)
  const model=await policy.load(await bytes(join(stage,'docs/model-comparison/build',receipt.name+'.zip'),receipt.sha256),
    await bytes(home+'/preview/build/kernels.wasm',files['kernels.wasm']))
  try{
    const cases=[]
    let seen=0
    for(const {kind,group,ok} of panels){
      const expected=[]
      assert.deepEqual(await ordinary(policy.runtime,model,group),ok)
      // Also keep the final replies and any refused transactions from the same
      // published executor. The stored training report only contains verdicts.
      const inputs=group.map(({text,syntax})=>({text,syntax}))
      const world=group[0].module?null:group[0].initial_world
      let state=begin(group[0])
      for(const {text,syntax} of inputs){
        const tx=policy.open(state,sentences(syntax),text)
        if(tx.enc.types.includes(policy.runtime.lib.config.classes.indexOf('frames.role-match')))seen++
        const result=await tx.predict(model)
        expected.push({calls:result.calls,response:result.response,error:result.error??null})
        state=result.session
      }
      cases.push({kind,inputs,world,expected})
    }
    assert.ok(seen>0)
    return cases
  }finally{await runtime.lib.close()}
}
