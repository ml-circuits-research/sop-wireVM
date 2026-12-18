// Offline feasibility fixtures. No test utterance or plan is visible to a simulator.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {join} from 'node:path'
import test from 'node:test'
import {dump} from '../../browser/editor-state.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {outstanding} from './outcome.mjs'
import {resources,initialWorld,restored} from './world.mjs'

const seed='offline-transfer-0'
const generate=(n,...args)=>JSON.parse(execFileSync('python3',[
  '-B',join(import.meta.dirname,'transfer_goals.py'),seed,String(n),...args]))
const goals=generate(8)
test('prefix stays stable and held-out identities span all four families',()=>{
  const more=generate(80)
  const manifest=generate(80,'--manifest')
  assert.deepEqual(more.slice(0,8),goals)
  assert.deepEqual(manifest.overlap,[])
  assert.equal(new Set(manifest.sessions.map(s=>s.goal_sha256)).size,80)
  for(const family of ['transfer-reference','transfer-correction','transfer-return','transfer-composite']){
    assert.equal(manifest.families[family],20)
    assert(new Set(manifest.sessions.filter(s=>s.family===family).map(s=>s.configuration_sha256)).size>1)
  }
  const terms=new Set()
  for(const [key,values] of Object.entries(manifest.held_out)){
    assert(values.length>0,key)
    for(const term of values){
      assert(!terms.has(term.toLowerCase()))
      terms.add(term.toLowerCase())
      assert.match(manifest.sources[key][term],/^k\.(objects|people|words|geo|animals)\./)
    }
  }
  for(const g of more){
    assert(!/tool\.|literal\.|@t\d+|syntax\./.test(JSON.stringify(g)))
    for(const e of g.entities){
      assert(terms.has(e.role.toLowerCase()))
      for(const k of ['name','city'])if(e.initial[k])assert(terms.has(e.initial[k].toLowerCase()))
      for(const [k,v] of Object.entries(e.correction))assert.notEqual(e.initial[k],v)
    }
    for(const n of g.nodes)assert(terms.has(n.label.toLowerCase()))
    if(g.board?.original)assert(terms.has(g.board.original.toLowerCase()))
  }
})

const ctx=await resources()
test.after(()=>ctx.close())
const call=(type,args)=>({type:'tool.'+type,args})
const literal=word=>'literal.'+word
const link=e=>call('frame-link',{parent:'party.user',relation:'relation.role',role:literal(e.role),kind:'kind.'+e.category})
const put=(field,value,act='write')=>call('frame-set',{subject:'d1',field:'field.'+field,value:literal(value),act:'act.'+act})
const tell=(field,subject)=>[subject,call('frame-lookup',{subject:'d1',field:'field.'+field}),
  tx=>call('dialog-report',{finding:tx.observations.findLast(w=>w.type==='dialog.finding').id})]

for(const [index,goal] of goals.entries())test(index+' '+goal.family,async()=>{
  const {runtime}=ctx,records=[]
  let state=restored(runtime,initialWorld(runtime))
  const missing=(log=records)=>outstanding(goal,state,log)
  assert(missing().length)
  async function turn(text,...steps){
    const read=await ctx.read(text)
    assert(read.syntax,text)
    const tx=request(runtime,state,sentences(read.syntax),text)
    for(const next of steps){
      const item=typeof next==='function'?next(tx):next
      wireTarget(runtime.lib.config,tx.enc,item)
      await tx.step(item)
    }
    assert(tx.enc.features.length<=runtime.lib.config.positions)
    const {response,session}=tx.finish()
    records.push({clock:state.index,observations:tx.observations,response})
    state=restored(runtime,dump(runtime.host,session))
  }
  const original=goal.board?.original
  const add=name=>turn('Add a node named '+name+'.',call('draw-node',{name:literal(name)}))
  const id=name=>state.scene.objects.find(o=>o.label===name).id
  if(original)await add(original)
  for(const e of goal.entities){
    const {name,city,colour}=e.initial
    if(name){
      await turn('My '+e.role+' is called '+name+'.',link(e),put('name',name))
      await turn('They live in '+city+'.',call('dialog-resolve',{mention:literal('They')}),put('city',city))
    }else if(city)await turn('My '+e.role+' lives in '+city+'.',link(e),put('city',city))
    else await turn('My '+e.role+' is '+colour+'.',link(e),put('colour',colour))
  }
  for(const e of goal.entities)if(e.correction.colour){
    assert(missing().length)
    const value=e.correction.colour
    await turn('Actually my '+e.role+' is '+value+'.',link(e),put('colour',value,'correct'))
  }
  if(original){
    const name=goal.board.renameTo
    await turn('Rename '+original+' to '+name+'.',call('draw-rename',{target:id(original),name:literal(name)}))
  }
  for(const n of goal.nodes)if(n.label!==goal.board?.renameTo)await add(n.label)
  if(goal.arrows.length){
    const clauses=goal.arrows.map(([a,b])=>'connect '+a+' to '+b)
    await turn('Please '+clauses.join(' and ')+'.',...goal.arrows.map(([a,b])=>call('draw-arrow',{from:id(a),to:id(b)})))
  }
  const paints=goal.nodes.filter(n=>n.colour)
  if(paints.length){
    assert(missing().includes('diagram'))
    const named=paints.map(n=>n.label+' '+n.colour)
    await turn('Make '+named.join(' and ')+'.',...paints.map(n=>call('draw-set',{target:id(n.label),property:'p.colour',value:literal(n.colour)})))
  }
  if(goal.board?.below){
    const {anchor,below}=goal.board
    await turn('Place '+below+' below '+anchor+'.',call('draw-place',{target:id(below),anchor:id(anchor),relation:literal('below')}))
  }
  for(const e of goal.entities)for(const field of e.recall){
    assert(missing().includes('recall'))
    if(field==='city'&&e.initial.name){
      const name=e.initial.name
      await turn('Where does '+name+' live?',...tell(field,call('frame-find',{field:'field.name',value:literal(name)})))
    }else{
      const text=field==='city'?'Where does my '+e.role+' live?':field==='name'?'What is my '+e.role+' called?':'What colour is my '+e.role+'?'
      await turn(text,...tell(field,link(e)))
    }
  }
  assert.deepEqual(missing(),[])
  if(goal.entities.length)assert(missing(records.slice(0,-1)).includes('recall'))
  if(original)assert(outstanding(goal,{...state,back:[]},records).includes('diagram'))
})
