// These are mutations of the private expected effects. The actual readings,
// submitted programs and restored sessions remain identical.
import assert from 'node:assert/strict'
import {test,before,after} from 'node:test'
import {execFileSync} from 'node:child_process'
import {resources} from '../../../simulated_conversation/world.mjs'
import {expanded} from '../../../expanded/load.mjs'
import {expandedRequest} from '../../../expanded/request.mjs'
import {sentences} from '../../../schema_tools/load.mjs'
import {parseProgram} from '../../../../browser/editor-vm.mjs'
import {dump,restore} from '../../../../browser/editor-state.mjs'
import {plan} from '../plans.mjs'
import {verify} from '../effects.mjs'

const seed=JSON.parse(execFileSync('python3',['-B','-c',`
import json
from experiments.questions.training.generate import offers
print(json.dumps({meta['family']: sample for meta, sample in offers(731, 1, 1)
                  if meta['template'].startswith('trainA-') and sample['pause'] == 0}))
`],{encoding:'utf8'}))
let ctx,runtime
before(async()=>{
  ctx=await resources()
  runtime=expanded(ctx.runtime)
})
after(async()=>ctx?.close())

async function execute(name){
  const s=seed[name],v=s.values
  const {initial,programs}=plan(s)
  const thaw=x=>restore(runtime.host,dump(runtime.host,x))
  let current=thaw(initial)
  const history={}
  for(const [i,key] of s.steps.entries()){
    const prior=current,text=s.texts[i],{syntax}=await ctx.read(text)
    const tx=expandedRequest(runtime,prior,sentences(syntax),text)
    for(const action of parseProgram(programs[i]))await tx.step(action)
    const actual=tx.finish()
    current=thaw(actual.session)
    const opened=current
    history[key]=(changes={},result=actual,step=key)=>
      verify(runtime,prior,opened,result,step,{...v,...changes})
    history[key]()
  }
  return {history,v}
}

test('a type-correct arrow cannot point at the wrong candidate',async()=>{
  const {history,v}=await execute('send')
  assert.throws(()=>history.pickTo({b:v.c}),assert.AssertionError)
})
test('a known field has to be answered for the chosen person',async()=>{
  const {history}=await execute('clarifySecond')
  assert.throws(()=>history.second({},undefined,'first'),assert.AssertionError)
})
test('a second question and its second delivered answer both matter',async()=>{
  const {history,v}=await execute('twoAtOnce')
  assert.equal(history.askBoth().open,2)
  assert.equal(history.readBoth().delivered,2)
  assert.throws(()=>history.readBoth({name:v.p}),assert.AssertionError)
  assert.throws(()=>history.resumeCity({city:v.q}),assert.AssertionError)
})
test('touching an unrelated node is not a harmless replacement for an edit',async()=>{
  const {history,v}=await execute('ordered')
  assert.throws(()=>history.pair({a:v.d}),assert.AssertionError)
})
