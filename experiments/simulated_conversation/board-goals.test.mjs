// Test fixtures only. No trace or instruction from this file enters a pilot.
import test from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {boardCheck} from './board-goals.mjs'
import {resources,initialWorld,restored} from './world.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {dump} from '../../browser/editor-state.mjs'

const sample=()=>JSON.parse(execFileSync('python3',['-c',
  "import json; from experiments.simulated_conversation.board_goals import generate; print(json.dumps(list(generate('offline',30))))"]))
const goals=sample()
const ctx=await resources()
test.after(()=>ctx.close())
test('each cycle samples all families without a program or an example sentence',()=>{
  assert.deepEqual(goals,sample())
  assert.equal(new Set(goals.slice(0,15).map(g=>g.family)).size,15)
  assert.equal(new Set(goals.slice(15).map(g=>g.family)).size,15)
  assert.equal(new Set(goals.map(g=>JSON.stringify(g.changes))).size>15,true)
  for(const goal of goals){
    assert.deepEqual(goal.entities,[])
    assert.deepEqual(goal.questions,[])
    assert(!/tool\.|literal\.|@t\d+|syntax\./.test(JSON.stringify(goal)))
  }
})

const literal=x=>'literal.'+x
for(const goal of goals.slice(0,15))test(goal.family,async()=>{
  const {runtime}=ctx
  let current=restored(runtime,initialWorld(runtime))
  const records=[]
  const done=(g=goal,log=records)=>boardCheck(g,current,log)
  assert(!done())
  const id=label=>current.scene.objects.find(o=>o.label===label)?.id
  const line=()=>current.scene.objects.find(o=>o.kind==='edge').id
  async function turn(text,op,args,next){
    const read=await ctx.read(text)
    assert(read.syntax,text)
    const tx=request(runtime,current,sentences(read.syntax),text)
    await tx.step({type:'tool.draw-'+op,args})
    if(next)await tx.step(next(tx.observations))
    const {response,session}=tx.finish()
    records.push({clock:current.index,observations:tx.observations,response})
    current=restored(runtime,dump(runtime.host,session))
  }
  const connect=([a,b])=>turn('Connect them.','arrow',{from:id(a),to:id(b)})
  const property=(target,key,v)=>turn('Set it to '+v+'.','set',{target,property:'p.'+key,value:literal(v)})
  const [kind]=Object.keys(goal.changes),x=goal.changes[kind]
  for(const {label} of goal.nodes){
    if(label===x.copy)continue
    await turn('Add '+label+'.','node',{name:literal(label)})
  }
  assert(!done())
  if(kind==='sameArrowInitiallyFromTo'){
    await connect(x)
    assert(!done())
    const edge=line(),[a,b]=goal.arrows[0]
    if(a===x[1])await turn('Reverse it.','reverse',{edge})
    else if(a!==x[0])await turn('Move the start.','reconnect',{edge,start:id(a)})
    else await turn('Move the end.','redirect',{edge,to:id(b)})
    assert(done())
    await turn('Remove the arrow.','remove',{target:edge})
    await connect(goal.arrows[0])
    assert(!done(),'a replacement edge is a different object')
    return
  }
  if(kind==='finalArrow'){
    await connect(goal.arrows[0])
    for(const [key,value] of Object.entries(x)){
      assert(!done())
      await property(line(),key,value)
    }
  }else if(kind==='finalGroup'||kind==='earlierGroupNowSeparate'){
    const [a,b]=x.members
    await turn('Group them as '+x.label+'.','pair',{first:id(a),second:id(b)},ws=>({
      type:'tool.draw-group',args:{name:literal(x.label),members:ws.find(w=>w.type==='draw.selection').id}
    }))
    if(kind==='earlierGroupNowSeparate'){
      assert(!done())
      await turn('Ungroup.','ungroup',{target:id(x.label)})
    }
  }else if(kind==='chart'){
    const bar=([k,v])=>turn(k+' '+v+'.','bar',{label:literal(k),amount:literal(v)})
    for(const pair of x.initial)await bar(pair)
    assert(!done())
    if(x.final.length)await bar(x.final[0])
    else await turn('Clear the chart.','clear-chart',{revision:'rev'})
  }else if(kind==='undoColourChange'||kind==='redoColourChange'){
    const target=id(x.node)
    await property(target,'colour',x.initial)
    assert(!done())
    await property(target,'colour',x.changedTo)
    assert(!done())
    await turn('Undo.','undo',{revision:'rev'})
    if(kind==='redoColourChange'){
      assert(!done())
      await turn('Redo.','redo',{revision:'rev'})
      assert(!done(goal,records.slice(-1)))
    }
    assert(!done(goal,[]))
  }else if(kind==='duplicate'){
    const target=id(x.original)
    await property(target,'colour',goal.nodes[0].colour)
    await turn('Make a copy.','copy',{target})
    assert(!done(goal,[]))
  }else if(kind==='pixelSize'){
    await turn(x.width+' by '+x.height+'.','dimensions',
      {target:id(x.node),width:literal(x.width),height:literal(x.height)})
  }else if(kind==='exchangePositionsOfLeftAndRight'){
    await turn('Swap them.','swap',{target:id(x[0]),other:id(x[1])})
  }else if(kind==='move'){
    await turn('Put it '+x.to+'.','place',{target:id(x.node),anchor:id(x.anchor),relation:'p.'+x.to})
  }
  assert(done())
  assert(!done({...goal,changes:{unknown:x}}))
  const changed=structuredClone(goal)
  if(changed.nodes.length)changed.nodes[0].label='Different'
  else changed.changes.chart.final[0][1]++
  assert(!done(changed))
  await turn('Add Extra.','node',{name:literal('Extra')})
  assert(!done(),'unrequested objects must fail the goal')
})
