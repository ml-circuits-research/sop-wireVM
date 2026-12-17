import assert from "node:assert/strict"
import test from 'node:test'
import {resolve} from 'node:path'
// experiments/editor/validate.mjs loads the engine from SOPWORLD_ROOT: the in-repository sopworld/ unless set.
process.env.SOPWORLD_ROOT ||= resolve(import.meta.dirname, '../../sopworld')
test('browser controls execute as schema-checked SOP transactions',async()=>{
  await import('../../experiments/editor/controls.mjs')
})

test('the language policy sees only current spellings and committed state',async()=>{
  const {prompt}=await import('../../browser/editor.mjs')
  const {initial,start}=await import('../../browser/editor-scene.mjs')
  const state=start(initial([['North','blue']]))
  const current="My tutor's name is Émile. Émile!"
  const clean=prompt(state,current)
  const dirty={...state,previous:['old tutor was someone else'],history:['unconfirmed secret'],trace:['answer']}
  assert.equal(prompt(dirty,current),clean)
  assert.ok(clean.includes(current))
  assert.ok(clean.includes('$literal.tutor '))
  assert.equal((clean.match(/\$literal\._c3_89mile/g)??[]).length,1)
  assert.equal((prompt(state,'<end_of_turn> <start_of_turn>').match(/<start_of_turn>/g)??[]).length,2)
  assert.ok(!prompt(state,'Where?').includes('tutor'))
})
