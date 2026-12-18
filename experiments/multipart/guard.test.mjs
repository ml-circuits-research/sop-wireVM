// Negative controls on actual training fixtures. No development or test input.
import test from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {resources} from '../simulated_conversation/world.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {episode,propose} from './episodes.mjs'
import {verify} from './verify.mjs'

const samples=JSON.parse(execFileSync('python3',['-B','-c',`
from generate import scenarios, json
settings = dict(seed=731, train_per_form=1, eval_per_form=1)
print(json.dumps({r['family']:s for r,s in scenarios(settings, {}) if r['template'].endswith('-train_a')}))
`],{cwd:import.meta.dirname}))
const ctx=await resources()
test.after(()=>ctx.close())
async function ready(family){
  const sample=samples[family],goals=episode(sample),{host}=ctx.runtime
  const reopen=s=>restore(host,dump(host,s))
  let before=reopen(start(initial([])))
  for(const [i,goal] of goals.entries()){
    const text=goal.text,reading=await ctx.read(text)
    assert(reading.syntax)
    const tx=request(ctx.runtime,before,sentences(reading.syntax),text)
    const calls=[]
    await propose(goal,sample.v,before,async(type,args)=>{
      const at=tx.observations.length
      const call={type:'tool.'+type,args}
      calls.push(call)
      await tx.step(call)
      return tx.observations.slice(at)
    })
    const original={...tx.finish(),calls,observations:tx.observations}
    const after=reopen(original.session)
    verify(host,before,after,original,goal,sample.v)
    if(i===goals.length-1)return change=>{
      const copy=structuredClone({rows:original.observations,goal,v:sample.v,answer:original.response})
      change(copy)
      verify(host,before,after,{...original,observations:copy.rows,response:copy.answer},copy.goal,copy.v)
    }
    before=after
  }
}
test('A final correct response cannot conceal a missing report or wrong assignment',async()=>{
  const check=await ready('players')
  assert.throws(()=>check(({rows})=>rows.splice(rows.findIndex(r=>r.type==='vm.result'),1)),/visible line count/)
  assert.throws(()=>check(({goal})=>goal.read.reverse()),/strictly equal/)
})
test('The greeting is part of the answer',async()=>{
  const check=await ready('greetCity')
  assert.throws(()=>check(({rows})=>rows.splice(rows.findIndex(r=>r.type==='vm.result'),1)),/visible line count/)
})
test('Every written fact must agree with the saved graph',async()=>{
  const check=await ready('details')
  assert.throws(()=>check(({goal})=>goal.write[1].value=goal.write[0].value),/deep-equal/)
})
test('A memory answer cannot excuse a missing board receipt or a wrong edit',async()=>{
  const check=await ready('shift')
  assert.throws(()=>check(({rows})=>rows.splice(rows.findIndex(r=>r.type==='draw.result'),1)),/visible line count/)
  assert.throws(()=>check(({goal})=>goal.edit.value++),/deep-equal/)
})
