import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {parse} from '../../sopworld/src/parser.mjs'
import {factProfile,fact,validateFacts} from '../../browser/knowledge-context.mjs'

test('the library adapter keeps both parents, source and boolean domains',()=>{
  const profile=factProfile(['k.shapes','k.kinds','k.named','k.food','k.values'].map(n=>
    readFileSync('schemas/worlds/'+n+'/schema.sop','utf8')),['k.food.food','k.shapes.shape'])
  assert.ok(profile.fields['k.food.food'].named&&profile.fields['k.food.food'].colour)
  const text=readFileSync('worlds/k.shapes/shards/shapes.sop','utf8')
  const rows=parse(text,{ordered:true}).filter(w=>w.type==='k.shapes.shape').map(fact)
  const context=validateFacts(profile,rows)
  assert.equal(context.select('k.shapes.shape',{name:'hexagon',sides:'6'}).length,1)
  const wrong=structuredClone(rows[0])
  wrong.slots.find(([k])=>k==='round')[2]='sometimes'
  assert.throws(()=>validateFacts(profile,[wrong]))
  assert.throws(()=>validateFacts(profile,[{...wrong,slots:rows[0].slots.filter(([k])=>k!=='core.source')}]))
})

test('an invalid component never discards an unrelated record or leaves dangling references',async()=>{
  const {components}=await import('../../browser/knowledge-context.mjs')
  const profile=factProfile(['k.shapes','k.kinds'].map(n=>
    readFileSync('schemas/worlds/'+n+'/schema.sop','utf8')),['k.shapes.shape'])
  const group=parse(readFileSync('worlds/k.shapes/shards/psys2.sop','utf8'),{ordered:true})
  const {rows,blocked}=components(profile,group)
  assert.equal(rows.length,2)
  assert.equal(blocked.length,8)
  const ref=parse('@a k.shapes.shape name=test kind=flat round=true thing=$b core.source="test"\n@b k.shapes.shape name=broken core.source="test"',{ordered:true})
  assert.equal(components(profile,ref).rows.length,0)
})
