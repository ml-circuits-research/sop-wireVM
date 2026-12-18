// Offline confirmation of committed actions and final receipts. No network client.
import {root,read,initRuntime} from './runtime.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {scoreV2} from '../effect-audit/score.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import assert from 'node:assert/strict'
import {writeFileSync,existsSync} from 'node:fs'

const dir=root+'/api/compact/'
const {runtime,begin,gold}=await initRuntime()
const subset=process.env.SHORT?read(dir+'short.json'):null
const selected=read(dir+'groups.json').filter(g=>!subset||subset.ids.includes(g.uid))
for(const arm of process.argv.slice(2)){
  assert(/^((toolVSS|wireVSS)-state|(luna|haiku|sonnet|opus|terra|sol)-(state|history|wire|forms|receipt))$/.test(arm))
  const checks={}
  assert(!(process.env.PARTIAL&&subset))
  for(const {uid,turns} of selected){
    if(process.env.PARTIAL&&!existsSync(dir+arm+'/'+uid+'.json'))continue
    const {rows}=read(dir+arm+'/'+uid+'.json')
    let state=begin(turns[0]),expected=state
    checks[uid]=[]
    for(const [i,r] of turns.entries()){
      const row=rows[i]
      assert.equal(row.text,r.text)
      const ref=await gold(expected,r)
      assert.deepEqual(row.target,structuredClone(ref.translated))
      let answer={session:state,error:row.error,calls:row.calls,observations:[],response:''}
      if(!row.error){
        const tx=request(runtime,state,sentences(r.syntax),r.text)
        for(const call of row.calls)await tx.step(call)
        answer={...tx.finish(),calls:row.calls,observations:tx.observations}
        if(row.trace.length){
          const steps=row.trace.filter(t=>t.call&&!t.error)
          assert.deepEqual(steps.map(t=>t.call),row.calls)
          assert.deepEqual(steps.flatMap(t=>t.result),answer.observations.map(serialize))
          assert.equal(row.repaired,row.trace.some(t=>!!t.error))
        }
      }
      assert.equal(answer.response,row.response)
      const s=scoreV2(expected,ref,answer)
      assert.deepEqual(s.original,{strict:row.ok,content:row.content})
      checks[uid].push({strict:s.strict,content:s.content,producer:s.producer,expected:s.expected})
      state=answer.session
      expected=ref.session
    }
  }
  writeFileSync(dir+arm+(subset?'-short':process.env.PARTIAL?'-partial':'')+'-proof.json',JSON.stringify(checks))
  console.log(arm,Object.values(checks).flat().filter(r=>r.strict).length)
}
await runtime.lib.close?.()
