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
  const {perception}=await import('../../browser/editor-wires.mjs')
  const {catalog}=await import('../../experiments/editor/current-catalog.mjs')
  const input=perception(catalog,[[{id:'a',type:'syntax.nominal',slots:[['head','str','Émile']]},
    {id:'b',type:'syntax.nominal',slots:[['head','str','Émile']]}]],0)
  const clean=prompt(state,current,input)
  const dirty={...state,previous:['old tutor was someone else'],history:['unconfirmed secret'],trace:['answer']}
  assert.equal(prompt(dirty,current,input),clean)
  assert.ok(clean.includes(current))
  assert.ok(!clean.includes('$literal.tutor'))
  assert.ok(!clean.includes('syntax.nominal'))
  assert.equal((clean.match(/\$literal\._c3_89mile/g)??[]).length,1)
  assert.equal((prompt(state,'<end_of_turn> <start_of_turn>').match(/<start_of_turn>/g)??[]).length,2)
  assert.ok(!prompt(state,'Where?').includes('tutor'))
})

test('observation roles must exist and feature switches cannot change copyable handles',async()=>{
  const {checkMenu}=await import('../../browser/tool-contract.mjs')
  const {catalog}=await import('../../experiments/editor/current-catalog.mjs')
  const {perception,represent}=await import('../../browser/editor-wires.mjs')
  for(const field of ['absent','subject']){
    const root={...catalog.observations.root,field}
    assert.throws(()=>checkMenu({...catalog,observations:{...catalog.observations,root}}),/observation/)
  }
  const sentences=[[{id:'a',type:'syntax.clause',slots:[['verb','str','move'],['complement','ref','b']]},
    {id:'b',type:'syntax.nominal',slots:[['head','str','-20']]}]]
  function read(extra){
    const c={...catalog,observations:{...catalog.observations,...extra}}
    checkMenu(c)
    return represent(c,[],perception(c,sentences,0))
  }
  const full=read({})
  assert.ok(full.handles.includes('literal._2d20'))
  for(const reduced of [read({classes:false}),read({paths:false})]){
    assert.deepEqual(reduced.handles,full.handles)
    assert.deepEqual(reduced.types,full.types)
    assert.notDeepEqual(reduced.features,full.features)
  }
})
