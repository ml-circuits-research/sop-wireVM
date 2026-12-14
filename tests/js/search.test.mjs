import test from 'node:test'
import assert from 'node:assert/strict'
import {searchVSS} from '../../browser/search.mjs'
import {evidence} from '../../browser/associations.mjs'

test('Lexical evidence uses the current message first and ignores duplicate occurrences',()=>{
  const graph=new Map([['passed',[70,new Map([['celebrate',48]])]]])
  const now=evidence(graph,[['passed','passed']],['Celebrate!'])
  assert.deepEqual(now,{overlap:0,related:2})
  assert.equal(evidence(graph,[[],['passed']],['Celebrate!']).related,.6)
  assert.equal(evidence(graph,[['passed']],['passed']).overlap,1)
})

const context=new Float32Array([1,0])
const neutral=new Float32Array([0,1])
function proposal(text,lex) {
  const point=new Float32Array(2050)
  point.set(lex,2048)
  return {rows:[{point}],reply:{text,sentences:[text],output:[''],status:'complete',drift:0}}
}
function branch(path) {
  return path.choose([{choice:['str','foo'],score:3,id:2},{choice:['str','bar'],score:2,id:3}],0,false).id
}
test('Only the winning path supplies the history rows',async()=>{
  const bot=searchVSS({diagnostics:true})
  const winner=await bot.run(context,neutral,null,async path=>
    branch(path)===2?proposal('A',[0,1]):proposal('B',[1,0]))
  assert.equal(winner.reply.search.selected,1)
  assert.equal(winner.rows[0].point[2048],1)
  assert.equal(winner.reply.text,'B')
})
test('An invalid best-scoring path cannot replace a valid continuation',async()=>{
  const bot=searchVSS({validate:s=>({valid:s==='A'})})
  const winner=await bot.run(context,neutral,null,async path=>
    branch(path)===2?proposal('A',[0,1]):proposal('B',[1,0]))
  assert.equal(winner.reply.text,'A')
})
test('Search respects the branch budget and leaves explicit copies alone',async()=>{
  assert.throws(()=>searchVSS({width:20}))
  let called=0
  await searchVSS().run(context,neutral,null,async path=>{
    called++
    branch(path)
    path.choose([{choice:['copy',0],score:3,id:5},{choice:['str','foo'],score:2,id:2}],0,false)
    return proposal('copied',[0,1])
  })
  assert.equal(called,1)
})
