// Measure the actual 66-tool encoding at every simulated choice. Replay
// published actions, including successful calls later rolled back.
import {createInterface} from 'node:readline'
import assert from 'node:assert/strict'
import {dump,restore} from '../../browser/editor-state.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
const {runtime}=await initRuntime(),{host,lib}=runtime
let previous,canonical
try{
  for await(const line of createInterface({input:process.stdin})){
    const {before,after,text,syntax,response,positions,attempts,error}=JSON.parse(line)
    const s=before===canonical?previous:restore(host,before)
    if(s!==previous)assert.equal(dump(host,s),before)
    const sizes=[],tx=request(runtime,s,sentences(syntax),text)
    const accepted=attempts.map(a=>a.action).filter(Boolean)
    const calls=accepted.length?parseProgram(accepted.join(' ')):[]
    let i=0
    for(const a of attempts){
      sizes.push(tx.enc.features.length)
      if(!a.action)continue
      assert.ok(!a.error)
      const start=tx.observations.length
      await tx.step(calls[i++])
      assert.equal(tx.observations.slice(start).map(serialize).join('\n'),[a.action,a.result].filter(Boolean).join('\n'))
    }
    assert.equal(i,calls.length)
    assert.equal(tx.enc.features.length,Number(positions))
    if(!error){
      const result=tx.finish()
      assert.equal(result.response,response)
      assert.equal(dump(host,result.session),after)
      previous=result.session
    }else{
      assert.equal(before,after)
      previous=s
    }
    canonical=after
    console.log(JSON.stringify({sizes,prior:s.index/2,state:context(host,s).length,limit:lib.config.positions}))
  }
}finally{await lib.close()}
