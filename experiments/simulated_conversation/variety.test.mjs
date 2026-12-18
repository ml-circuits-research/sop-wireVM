import assert from 'node:assert/strict'
import test from 'node:test'
import {scenarios} from './world.mjs'
import {boardResult} from './outcome.mjs'
import {privatePrompt} from './run.mjs'

test('varied goals are reproducible, private and train only',()=>{
  const goals=scenarios('check',40,'varied')
  assert.deepEqual(goals,scenarios('check',40,'varied'))
  assert.equal(new Set(goals.map(x=>x.family)).size,20)
  for(const g of goals){
    for(const e of g.entities){
      assert.notEqual(e.category,'group')
      assert(!Object.hasOwn(e.initial,'hobby'))
      assert(!Object.values(e.initial).includes(undefined))
    }
    const message=JSON.parse(privatePrompt(g,[{user:'a',text:'b'}],12,'varied').text)
    assert.deepEqual(message.conversation,[{you:'a',assistant:'b'}])
    assert(message.outcome.questions.every(q=>Object.keys(q).sort().join(',')==='field,term'))
  }
})
test('board goals require exact identity, previous revisions and spatial direction',()=>{
  const node=(label,id,x,y)=>({kind:'node',label,id,x,y})
  const state={scene:{objects:[node('End',1,0,0),node('B',2,0,20)]},focus:2,back:[]}
  const rename={original:'Old',renameTo:'End'}
  assert(!boardResult(rename,state))
  assert(!boardResult({temporary:'Gone'},state))
  state.back.push([{objects:[node('Old',3),node('Gone',4)]}])
  assert(!boardResult(rename,state))
  assert(boardResult({temporary:'Gone'},state))
  state.back.push([{objects:[node('Old',1)]}])
  assert(boardResult(rename,state))
  assert(boardResult({below:'B',anchor:'End',finalSelection:'B'},state))
  assert(!boardResult({below:'End',anchor:'B'},state))
  assert(!boardResult({finalSelection:'End'},state))
})

test('matched goals survive the simulator repair and board outcomes stay private',()=>{
  assert.deepEqual(scenarios('pilot',5,'recheck'),scenarios('pilot',5))
  const goals=scenarios('board-baseline',15,'board')
  assert.equal(new Set(goals.map(g=>g.family)).size,15)
  for(const g of goals){
    assert(g.changes)
    assert.deepEqual(JSON.parse(privatePrompt(g,[],12,'board',{objects:[]}).text).boardInstructions,g.changes)
  }
})
