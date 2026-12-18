import test from 'node:test'
import assert from 'node:assert/strict'
import {tuples,attempt} from './alternatives.mjs'

test('rank joint tuples by summed scores, apply proof before truncation, keep pointer tie order',()=>{
  const h=['z','a','b',null],s=[{a:2,z:2,b:0},{b:1,a:4}]
  const list=tuples('t',['x','y'],s,h,4)
  assert.deepEqual(list.map(x=>Object.values(x.args)),[['z','a'],['a','a'],['b','a'],['z','b']])
  assert.deepEqual(tuples('t',['x','y'],s,h,1,(slot,id)=>slot!=='x'||id==='b'),[list[2]])
  assert.deepEqual(tuples('stop',[],[],h,1),[{type:'stop',args:{}}])
})
test('a rejected candidate cannot update the replay parent or the accepted prefix',async()=>{
  const open=()=>({trace:[],step(call){this.trace.push(call);if(call==='bad')throw Error(call)}})
  const bad=open()
  bad.step('initial')
  const prefix=['initial']
  const next=await attempt(open,bad,prefix,['bad','good'])
  assert.equal(next.rank,2)
  assert.deepEqual(bad.trace,['initial','bad'])
  assert.deepEqual(next.tx.trace,['initial','good'])
  assert.deepEqual(prefix,['initial'])
  await assert.rejects(attempt(open,open(),[],['bad']),/bad/)
  await assert.rejects(attempt(open,open(),[],[]),/No eligible/)
})
