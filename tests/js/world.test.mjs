import test from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {compileState,SOPWorldInstance} from '../../browser/sop-world-instance.mjs'
import {wire,ref,str,atom} from '../../browser/editor-wires.mjs'

const schema=[
  '@part core.type of=x.part closed=true',
  '@part.name core.slot of=x.part key=name kind=string required=true',
  '@part.count core.slot of=x.part key=count kind=integer min=0',
  '@link core.type of=x.link closed=true',
  '@link.members core.slot of=x.link key=member kind=ref to=x.part many=true required=true',
  '@link.kind core.slot of=x.link key=kind enum=related'
].join('\n')
const profile=compileState([schema],{inventory:['x.part'],connections:['x.link']})
const a=wire('a','x.part',str('name','Șurub "A"\nB'),atom('count',0))
const b=wire('b','x.part',str('name','A'))
const edge=wire('pair','x.link',ref('member','b'),atom('kind','related'),ref('member','a'))
const world=new SOPWorldInstance(profile,[edge,a,b])

test('portable profile follows its SOP declarations',()=>{
  execFileSync(process.execPath,['tools/state-profile.mjs','--check'])
})
test('round trip keeps order, interleaved slots, inverse links and UTF-8 values',()=>{
  for(const loaded of [SOPWorldInstance.fromSOP(profile,world.toSOP()),SOPWorldInstance.fromBuffer(profile,world.toBuffer())]){
    assert.deepEqual([...loaded],[edge,a,b])
    assert.deepEqual(loaded.related('pair','member'),[b,a])
    assert.deepEqual(loaded.related('b','member',{reverse:true}),[edge])
    assert.deepEqual(loaded.connected(['a'],{hops:2}),[edge,a,b])
    assert.deepEqual(loaded.select('x.part',{name:'A'}),[b])
    assert.throws(()=>{loaded.get('a').slots[0][2]='changed'})
  }
  assert.throws(()=>SOPWorldInstance.fromBuffer(profile,Uint8Array.of(255)))
})
test('atomic scopes reject foreign edits and dangling or ill-typed links',()=>{
  const unchanged=world.toSOP()
  for(const row of [wire('c','x.part'),wire('c','x.part',str('name','one'),str('name','two')),
    wire('c','x.part',str('name','one'),atom('count',-1)),wire('c','x.part',str('other','one')),
    wire('bad:id','x.part',str('name','one')),edge]){
    assert.throws(()=>world.patch('inventory',{put:[row]}))
  }
  assert.throws(()=>world.patch('inventory',{remove:['a']}))
  assert.throws(()=>world.patch('connections',{put:[wire('pair','x.link',ref('member','pair'))]}))
  assert.throws(()=>world.replace('inventory',[a]))
  assert.throws(()=>SOPWorldInstance.fromSOP(profile,'?a x.part name="a"'))
  const next=world.patch('connections',{remove:['pair']}).patch('inventory',{remove:['a']})
  assert.deepEqual([...next],[b])
  assert.equal(world.toSOP(),unchanged)
})
