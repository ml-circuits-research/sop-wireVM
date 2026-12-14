import test from 'node:test'
import assert from 'node:assert/strict'
import {searchVSS} from '../../experiments/e16_transfer/heuristic.mjs'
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

import {prompt,summarize} from '../../browser/relevance.mjs'
function point(index) {
  const v=new Float32Array(2432)
  v[index]=1
  return v
}
test('VSA summaries retain prior speaker roles, current message and complete sentence markers',()=>{
  const controls=new Map(['role:user','role:assistant','end:sentence','end:turn'].map((s,i)=>[s,point(i)]))
  const u=controls.get('role:user'),a=controls.get('role:assistant'),s=controls.get('end:sentence'),e=controls.get('end:turn')
  const rows=[u,point(2050),s,e,a,point(2051),s,e,u,point(2049),s,e,a,point(2052),s,e,u,point(2048),s,e,a].map(point=>({point}))
  const x=prompt(rows,controls)
  assert.equal(x.length,3200)
  assert.deepEqual(x.slice(0,2432),summarize(rows.slice(-4,-2)))
  assert.equal(x[2048],1)
  assert.equal(x[2],.5)
  assert.ok(Math.abs(x[2432+1]-.4)<1e-6)
  assert.ok(Math.abs(x[2432+2]-.12)<1e-6)
  assert.ok(Math.abs(x[2816+3]-.12)<1e-6)
  assert.ok(Math.abs(x[2816+4]-.4)<1e-6)
  assert.throws(()=>prompt(rows.slice(0,-5),controls))
})
test('A separate relevance score can change ranking without changing the available paths',async()=>{
  const generate=async path=>branch(path)===2?proposal('A',[1,0]):proposal('B',[1,0])
  const winner=await searchVSS({diagnostics:true}).run(context,neutral,null,generate,[],rows=>rows[0].point[2048])
  assert.equal(winner.reply.text,'A')
  const preferred=await searchVSS({diagnostics:true}).run(context,neutral,null,async path=>{
    const result=await generate(path)
    result.rows[0].id=result.reply.text
    return result
  },[],rows=>Number(rows[0].id==='B'))
  assert.equal(preferred.reply.text,'B')
  assert.deepEqual(preferred.reply.search.options.map(o=>o.text),winner.reply.search.options.map(o=>o.text))
})

import {activeChannels,combine} from '../../browser/compatibility.mjs'

test('Compatibility reads lexical channels, skipping markers, and caps each turn independently',()=>{
  const rows=[point(8),point(2048),point(11),point(2050),...Array.from({length:13},(_,i)=>point(2060+i))]
  const values=activeChannels(rows.map(point=>({point})))
  assert.equal(values.length,12)
  assert.equal(values[0].length,384)
  assert.equal(values[0][0],1)
  assert.equal(values[1][2],1)
  assert.equal(values[11][21],1)
  assert.equal(activeChannels([{point:point(8)}]).length,0)
})
test('Additional compatibility leaves the retained-history score in place',()=>{
  const session={},controls={},rows=[]
  const scorer=x=>({bind(h,c){
    assert.equal(h,session)
    assert.equal(c,controls)
    return r=>{assert.equal(r,rows);return x}
  }})
  assert.equal(combine(scorer(.25),scorer(-.5)).bind(session,controls)(rows),-.25)
})

import {searchVSS as trainedSearch} from '../../browser/search.mjs'
test('The single selector supplies the entire logit and receives a signed first margin',async()=>{
  assert.throws(()=>trainedSearch({}),/trained selector/)
  const used=[]
  const selector={bind(){return (rows,gap,repeated,complete)=>{
    used.push([gap,repeated,complete])
    return gap<0?2:1
  }}}
  const run=trainedSearch({diagnostics:true,selector})
  const result=await run.run(context,null,null,async path=>branch(path)===2?proposal('A',[1,0]):proposal('B',[0,1]),[],selector.bind())
  assert.equal(used.length,2)
  assert.ok(used[0][0]>0&&used[1][0]<0)
  assert.equal(result.reply.search.selected,1)
  assert.deepEqual(result.reply.search.options.map(o=>o.score),[1,2])
})
