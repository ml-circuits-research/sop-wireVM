import assert from 'node:assert/strict'
import {after,before,test} from 'node:test'
import {add,initial,start} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {all,get} from '../../browser/editor-wires.mjs'
import {open} from '../schema_tools/frames.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {resources} from '../simulated_conversation/world.mjs'
import {loadLinks} from './load.mjs'
import {linkSelection} from './provider.mjs'

let ctx,runtime,ext,reading,pair,undo,redo
const program=parseProgram('@t1 tool.draw-all revision=$rev @t2 tool.draw-link-selection from=$obj1 members=$d1')
const links=s=>s.scene.objects.filter(o=>o.kind==='edge')
const ends=s=>links(s).map(o=>[o.start,o.end])
const board=n=>start(initial(Array.from({length:n},(_,i)=>[i?'Port '+(i+1):'Harbor','blue'])))
const save=s=>dump(runtime.host,s)
const roundtrip=s=>restore(runtime.host,save(s))
const expand={expand:true}
async function read(text){
  const {syntax,readerError}=await ctx.read(text)
  assert.equal(readerError,'')
  assert(ctx.validate(text,syntax))
  return sentences(syntax)
}
before(async()=>{
  ctx=await resources()
  runtime=ctx.runtime
  ext=loadLinks(runtime)
  reading=await read('Link Harbor to every other node.')
  pair=await read('From Harbor, draw arrows to Port 2 and Port 3.')
  undo=await read('Undo the edit.')
  redo=await read('Redo it.')
})
after(async()=>ctx?.close())
function native(s,rows,calls){
  const tx=open(runtime.host,runtime.lib,runtime.parse,s,rows)
  for(const c of calls)tx.step(c)
  return tx.finish()
}

test('appended contract, causally available arguments, all arrows, no hidden state change',()=>{
  const s=board(3),before=save(s),base=runtime.lib.config
  assert.equal(base.ops.length,67)
  assert.deepEqual(ext.config.ops.slice(0,-1),base.ops)
  assert.deepEqual(ext.config.domain.slice(0,-1),base.domain)
  assert.deepEqual(ext.config.slots.at(-1),['from','members'])
  const r=linkSelection(runtime,ext,s,reading,program)
  assert.deepEqual(ends(r.session),[['obj1','obj2'],['obj1','obj3']])
  assert.deepEqual(r.targets.map(t=>t[1]),[base.ops.indexOf('tool.draw-all'),67,0])
  assert.equal(r.targets[1][3],base.public.length+r.targets[0][0]+2)
  assert.deepEqual(r.observations.filter(w=>w.type.startsWith('tool.')).map(w=>w.type),program.map(c=>c.type))
  assert.equal(get(r.observations.at(-1),'by'),'t2')
  assert.deepEqual(all(r.observations.at(-1),'object'),links(r.session).map(o=>o.id))
  assert.equal(get(r.observations.at(-1),'text'),r.response)
  assert(r.execution.calls.some(w=>w.type==='tool.draw-check'))
  assert.equal(r.execution.calls.at(-1).type,'tool.halt')
  const expected=native(s,reading,parseProgram('@t1 tool.draw-all revision=$rev @t2 tool.draw-arrow from=$obj1 to=$obj2 @t3 tool.draw-arrow from=$obj1 to=$obj3'))
  assert.equal(save(r.session),save(expected.session))
  assert.equal(r.svg,expected.svg)
  assert.equal(save(s),before)
})

test('partial selection, extend a selection, change source, preserve unrelated nodes',()=>{
  const s=board(5)
  const p=parseProgram('@t1 tool.draw-pair first=$obj2 second=$obj3 @t2 tool.draw-link-selection from=$obj1 members=$d1')
  assert.deepEqual(ends(linkSelection(runtime,ext,s,pair,p).session),[['obj1','obj2'],['obj1','obj3']])
  const q=parseProgram('@t1 tool.draw-pair first=$obj2 second=$obj3 @t2 tool.draw-include selection=$d1 member=$obj1 @t3 tool.draw-link-selection from=$obj1 members=$d2')
  assert.deepEqual(ends(linkSelection(runtime,ext,s,pair,q).session),[['obj1','obj2'],['obj1','obj3']])
  const swap=start(initial([['Port 2','blue'],['Harbor','teal'],['Port 3','blue']]))
  const other=parseProgram('@t1 tool.draw-all revision=$rev @t2 tool.draw-link-selection from=$obj2 members=$d1')
  assert.deepEqual(ends(linkSelection(runtime,ext,swap,reading,other).session),[['obj2','obj1'],['obj2','obj3']])
})

test('existing and reverse edges, parallel labels and style survive, no-op leaves history intact',()=>{
  let {scene}=board(3)
  for(const [start,end,label] of [['obj1','obj2','First'],['obj1','obj2','Second'],['obj3','obj1','Back']])
    [scene]=add(scene,'edge',label,{start,end,colour:'teal',tail:40,tip:180})
  const s=roundtrip(start(scene))
  const r=linkSelection(runtime,ext,s,reading,program)
  assert.deepEqual(links(r.session).slice(0,3),links(s))
  assert.deepEqual(ends(r.session).slice(3),[['obj1','obj3']])
  assert.deepEqual(all(r.observations.at(-1),'object'),['obj4','obj5','obj7'])
  const again=linkSelection(runtime,ext,roundtrip(r.session),reading,program)
  assert.equal(again.changed,false)
  assert.equal(get(again.observations.at(-1),'status'),'unchanged')
  assert.deepEqual(again.session.scene,r.session.scene)
  assert.equal(again.session.back.length,1)
  assert.equal(again.session.index,r.session.index+2)
  assert.equal(again.observations.filter(w=>w.type==='draw.revision').length,0)
})

test('changed node views after tree layout, save/open, a single Undo and Redo',()=>{
  const {scene}=board(5)
  scene.layout.axis='tree'
  const s=start(scene)
  const r=linkSelection(runtime,ext,s,reading,program)
  assert(r.observations.some(w=>w.type==='draw.view'&&get(w,'object')==='obj2'))
  assert.equal(r.session.back.length,1)
  assert.equal(save(r.session),save(roundtrip(r.session)))
  const previous=native(roundtrip(r.session),undo,parseProgram('@t1 tool.draw-undo revision=$rev')).session
  assert.deepEqual(previous.scene.objects,s.scene.objects)
  const next=native(roundtrip(previous),redo,parseProgram('@t1 tool.draw-redo revision=$rev')).session
  assert.deepEqual(next.scene.objects,r.session.scene.objects)
})

test('native limit enforced after eleven successful arrows, optional internal bound, one commit',()=>{
  const s=board(13),before=save(s)
  assert.equal(linkSelection(runtime,ext,board(12),reading,program).execution.requested.length,12)
  assert.throws(()=>linkSelection(runtime,ext,s,reading,program),/Closed transaction/)
  assert.equal(save(s),before)
  const r=linkSelection(runtime,ext,s,reading,program,expand)
  assert.equal(r.calls.length,2)
  assert.equal(r.execution.requested.length,13)
  assert.equal(r.session.back.length,1)
  assert.equal(links(r.session).length,12)
  assert.equal(runtime.host.limit,12)
  assert.equal(ext.config.limit,12)
  assert.equal(save(s),before)
  // The current model could skip draw-all and request each arrow individually.
  const arrows=Array.from({length:12},(_,i)=>({type:'tool.draw-arrow',args:{from:'obj1',to:'obj'+(i+2)}}))
  assert.equal(save(native(s,reading,arrows).session),save(r.session))
  assert.throws(()=>native(board(14),reading,[...arrows,{type:'tool.draw-arrow',args:{from:'obj1',to:'obj14'}}]),/Closed transaction/)
})

test('reject invalid or stale arguments, unsupported prefixes and excessive public plans',()=>{
  const s=board(3),before=save(s)
  for(const args of [{from:'obj1',members:'obj2'},{from:'d1',members:'d1'},
    {from:'obj1',members:'d2'},{from:'obj4',members:'d1'},{from:'obj1'}])
    assert.throws(()=>linkSelection(runtime,ext,s,reading,[program[0],{type:ext.type,args}]),/Unreachable pointer|outside the selected contract/)
  assert.throws(()=>linkSelection(runtime,ext,s,reading,[{type:'tool.draw-delete',args:{target:'obj1'}},program[1]]),/Only selection/)
  assert.throws(()=>linkSelection(runtime,ext,s,reading,[...program,program[0]]),/terminal/)
  assert.throws(()=>linkSelection(runtime,ext,s,reading,[...Array(12).fill(program[0]),program[1]],expand),/public call/)
  assert.throws(()=>linkSelection(runtime,ext,board(1),reading,program),/Not enough nodes/)
  assert.equal(save(s),before)
})

test('bad receipt contract after native execution aborts public transaction',()=>{
  const s=board(4),before=save(s)
  const wrong={...ext,effects:{[ext.type]:{...ext.effects[ext.type],many:['draw.edge']}}}
  assert.throws(()=>linkSelection(runtime,wrong,s,reading,program),/Unexpected result draw.view/)
  assert.equal(save(s),before)
})

test('expanded execution retains the full final STOP and the configured limit on positions',()=>{
  for(const n of [14,55,57,58]){
    const s=board(n),before=save(s)
    if(n===58){
      assert.throws(()=>linkSelection(runtime,ext,s,reading,program,expand),/Public position limit/)
    }else{
      const r=linkSelection(runtime,ext,s,reading,program,expand)
      assert.equal(r.execution.requested.length,n)
      assert.equal(links(r.session).length,n-1)
      assert.equal(r.targets.at(-1)[0]+1,r.positions)
      assert(r.positions<=ext.config.positions)
      console.log({nodes:n,positions:r.positions,decisions:r.targets.length,internal:r.execution.requested.length})
    }
    assert.equal(save(s),before)
  }
})
