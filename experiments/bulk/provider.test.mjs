import assert from 'node:assert/strict'
import {after,before,test} from 'node:test'
import {add,dimensions,initial,start} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {all,get} from '../../browser/editor-wires.mjs'
import {resources} from '../simulated_conversation/world.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {expanded} from '../expanded/load.mjs'
import {expandedRequest} from '../expanded/request.mjs'
import {confirmModelReset} from '../compare/ui/reset-consent.mjs'
import {open} from '../schema_tools/frames.mjs'
import {bulkRequest} from './provider.mjs'

let ctx,rt,host,only
const reads=new Map()
async function read(text){
  if(!reads.has(text)){
    const r=await ctx.read(text)
    assert.equal(r.readerError,'')
    assert(ctx.validate(text,r.syntax))
    reads.set(text,sentences(r.syntax))
  }
  return reads.get(text)
}
before(async()=>{
  ctx=await resources()
  rt=expanded(ctx.runtime)
  host=rt.host
  only=expanded(ctx.runtime,['bulk'])
})
after(async()=>ctx?.close())
const scene=()=>initial([['Alder','blue'],['Birch','red'],['Oak','blue'],['Rye','teal']])
const setup=()=>start(scene())
const large=n=>start(initial(Array.from({length:n},(_,i)=>[i?'Bay '+i:'Alder','blue'])))
const seed=()=>{
  let s=scene()
  for(const [start,end,label] of [['obj1','obj2','Marked'],['obj1','obj2','Also'],['obj3','obj1','Back']])
    [s]=add(s,'edge',label,{start,end,tail:70,tip:200,colour:'teal'})
  ;[s]=add(s,'group','Grove',{members:['obj1','obj3']})
  return start(s)
}
const save=s=>dump(host,s)
const roundtrip=s=>restore(host,save(s))
const edges=s=>s.scene.objects.filter(o=>o.kind==='edge').map(o=>[o.start,o.end])
const find=(r,type)=>r.observations.findLast(w=>w.type===type)
const chosen=r=>all(find(r,'draw.selection'),'member')
const callAll='draw-all revision=$rev'
const blue='draw-filter members=$d1 property=$p.colour value=$literal.blue'
const connect='draw-arrows anchor=$obj1 members=$d1 direction=$draw.direction.out'
const program=commands=>parseProgram(commands.map((c,i)=>'@t'+(i+1)+' tool.'+c).join('\n'))
async function replay(s,text,commands,runtime=rt){
  const before=dump(runtime.host,s)
  try{
    const req=expandedRequest(runtime,s,await read(text),text)
    for(const c of program(commands))await req.step(c)
    const r=req.finish()
    assert.equal(r.session.index,s.index+2)
    assert.equal(r.events.filter(w=>w.type.startsWith('tool.')).length,commands.length)
    assert(!r.calls.some(c=>c.type==='tool.draw-export'))
    assert.equal(dump(runtime.host,restore(runtime.host,dump(runtime.host,r.session))),dump(runtime.host,r.session))
    return {...r,positions:req.enc.features.length}
  }finally{assert.equal(dump(runtime.host,s),before)}
}
test('isolated menus and one published revision beyond twelve arrows',async()=>{
  assert.equal(ctx.runtime.lib.config.ops.length,67)
  assert.equal(only.lib.config.ops.length,87)
  assert.equal(rt.lib.config.ops.length,96)
  const text='Connect Alder to all other nodes.'
  const s=large(15)
  const r=await replay(s,text,[callAll,connect])
  assert.equal(r.session.scene.revision,1)
  assert.equal(r.session.back.length,1)
  assert.equal(edges(r.session).length,14)
  assert.equal(r.events.filter(w=>w.type==='draw.revision').length,1)
  assert.equal(all(find(r,'draw.changes'),'created').length,14)
  assert.deepEqual(all(find(r,'draw.changes'),'omitted'),['obj1'])
  assert(r.svg.includes('data-from="obj1"'))
  const undone=await replay(roundtrip(r.session),'Undo that change.',['draw-undo revision=$rev'])
  assert.deepEqual(undone.session.scene.objects,s.scene.objects)
  const redone=await replay(undone.session,'Redo it.',['draw-redo revision=$rev'])
  assert.deepEqual(edges(redone.session),edges(r.session))
  console.log({nodes:15,positions:r.positions})
  await assert.rejects(replay(large(65),text,[callAll,connect]),/Position budget/)
})

test('direction, parallel edges and idempotent repeat, including incoming and mutual',async()=>{
  const s=seed(),before=s.scene.objects
  const out=await replay(s,'Connect Alder to the others.',[callAll,connect])
  assert.deepEqual(out.session.scene.objects.slice(0,8),before)
  assert.deepEqual(edges(out.session).slice(3),[['obj1','obj3'],['obj1','obj4']])
  assert.deepEqual(all(find(out,'draw.changes'),'omitted'),['obj1','obj5','obj6'])
  assert(out.response.includes('Alder → Oak'))
  const repeat=await replay(out.session,'Connect Alder to the others.',[callAll,connect])
  assert.equal(repeat.changed,false)
  assert.equal(get(find(repeat,'draw.result'),'status'),'unchanged')
  assert.deepEqual(repeat.session.scene,out.session.scene)
  assert.equal(repeat.session.back.length,1)
  const incoming=await replay(s,'Point all nodes at Alder.',[callAll,connect.replace('.out','.in')])
  assert.deepEqual(edges(incoming.session).slice(3),[['obj2','obj1'],['obj4','obj1']])
  const both=await replay(setup(),'Use both directions with Alder.',[callAll,connect.replace('.out','.both')])
  assert.equal(edges(both.session).length,6)
  assert.equal(edges(both.session).filter(([x,y])=>x===y).length,0)
})

test('select by kind, incidence, neighbours, group, difference, property and subset',async()=>{
  const s=seed()
  const select=async(text,commands,ids)=>{
    const r=await replay(s,text,commands)
    assert.deepEqual(chosen(r),ids)
    assert.equal(r.changed,false)
    assert.deepEqual(r.session.scene,s.scene)
    assert.equal(r.session.back.length,0)
    assert.equal(r.session.current.one('questions.selection').id,'last.selection')
    return r
  }
  await select('Select all arrows.',['draw-kind kind=$draw.kind.edge'],['obj5','obj6','obj7'])
  await select('Select arrows that end at Alder.',['draw-near anchor=$obj1 direction=$draw.direction.in kind=$draw.kind.edge'],['obj7'])
  await select('Select the neighbours of Alder.',['draw-near anchor=$obj1 direction=$draw.direction.both kind=$draw.kind.node'],['obj2','obj3'])
  await select('Choose the members of Grove, except Oak.',['draw-members group=$obj8','draw-except members=$bulk.1.selection target=$obj3'],['obj1'])
  const filtered=await select('Select all blue nodes.',[callAll,blue],['obj1','obj3'])
  const painted=await replay(roundtrip(filtered.session),'Make the selection red.',
    ['session-selection selection=$last.selection','draw-many-set members=$q2.1.selection property=$p.colour value=$literal.red'])
  assert.deepEqual(painted.session.scene.objects.slice(0,4).map(o=>o.colour),['red','red','red','teal'])
  assert.equal(painted.session.scene.revision,s.scene.revision+1)
})

test('explicit list can create, chain, reorder, reopen ordered selection or reuse existing names',async()=>{
  const text='Create nodes Alder, Ash, Birch, Rowan, and Pine, then connect them in order.'
  const actions=['draw-list first=$literal.Alder last=$literal.Pine','draw-nodes list=$bulk.1.list','draw-chain members=$bulk.2.selection']
  const r=await replay(start(initial([])),text,actions)
  assert.deepEqual(r.session.scene.objects.slice(0,5).map(o=>o.label),['Alder','Ash','Birch','Rowan','Pine'])
  assert.deepEqual(edges(r.session),[['obj1','obj2'],['obj2','obj3'],['obj3','obj4'],['obj4','obj5']])
  assert.equal(r.session.scene.revision,2)
  assert.equal(r.session.back.length,1)
  assert.equal((await replay(roundtrip(r.session),'Undo that.',['draw-undo revision=$rev'])).session.scene.objects.length,0)
  const duplicate=await replay(r.session,text,actions)
  assert.equal(duplicate.changed,false)
  assert.equal(duplicate.session.scene.objects.length,9)
  const pick=await replay(setup(),'Select Oak, Alder and Birch.',[
    'draw-list first=$literal.Oak last=$literal.Birch','draw-named list=$bulk.1.list'])
  const ordered=await replay(roundtrip(pick.session),'Join the selected nodes in order.',[
    'session-selection selection=$last.selection','draw-chain members=$q2.1.selection'])
  assert.deepEqual(edges(ordered.session),[['obj3','obj1'],['obj1','obj2']])
  await assert.rejects(replay(setup(),'Connect the nodes in a chain.',[callAll,'draw-chain members=$d1']),/explicitly ordered/)
  await assert.rejects(replay(setup(),'Select Alder and Birch.',[
    'draw-list first=$literal.Birch last=$literal.Alder']),/ordered range/)
  await assert.rejects(replay(setup(),'Create nodes Alder and Birch.',[
    'draw-list first=$p.left last=$literal.Birch']),/unique current/)
})

test('paired bar data are explicit and cannot overwrite a different value',async()=>{
  const text='Plot North 7, South 4 and East 2 as bars.'
  const acts=['draw-list first=$literal.North last=$literal.2','draw-bars list=$bulk.1.list']
  const r=await replay(setup(),text,acts)
  assert.deepEqual(r.session.scene.bars,[['North',7],['South',4],['East',2]])
  assert.equal(r.session.scene.revision,1)
  assert.equal(r.events.filter(w=>w.type==='draw.bar').length,3)
  const repeat=await replay(r.session,text,acts)
  assert.equal(repeat.changed,false)
  assert.equal(all(find(repeat,'draw.changes'),'skipped').length,3)
  await assert.rejects(replay(r.session,text.replace('7','6'),acts),/conflicts/)
})

test('delete requests confirmation on the exact disappearance set, including cascading changes',async()=>{
  const s=seed(),original=save(s)
  const r=await replay(s,'Delete every blue node.',[callAll,blue,'draw-many-delete members=$bulk.2.selection'])
  assert.equal(r.consent.type,'bulk-delete')
  assert.deepEqual(r.consent.targets,s.scene.objects.filter(o=>!['obj2','obj4'].includes(o.id)).map(({id,label})=>({id,label})))
  assert.deepEqual(r.session.scene.objects.map(o=>o.id),['obj2','obj4'])
  assert.equal(r.session.scene.revision,s.scene.revision+1)
  assert.equal(save(s),original)
  let prompt
  const cancelled=await confirmModelReset(s,r,async(n,action,names)=>{prompt={n,action,names};return false})
  assert.equal(prompt.n,r.consent.targets.length)
  assert.equal(prompt.action,'tool.draw-many-delete')
  for(const target of r.consent.targets)assert(prompt.names.some(name=>name.endsWith('['+target.id+']')))
  assert.equal(cancelled.cancelled,true)
  assert.equal(save(cancelled.session),original)
  const accepted=await confirmModelReset(s,r,async()=>true)
  assert.equal(accepted.session,r.session)
  const recovered=await replay(roundtrip(r.session),'Undo that.',['draw-undo revision=$rev'])
  assert.deepEqual(recovered.session.scene.objects,s.scene.objects)
})

test('selection and edit addresses come from the current execution, including a prior native edit',async()=>{
  const s=setup()
  const text='Make Birch blue. Put the blue nodes in a grid.'
  const r=await replay(s,text,[
    'draw-set target=$obj2 property=$p.colour value=$literal.blue',
    'draw-kind kind=$draw.kind.node',
    'draw-filter members=$bulk.2.selection property=$p.colour value=$literal.blue',
    'draw-layout members=$bulk.3.selection axis=$literal.grid'
  ])
  assert.deepEqual(chosen(r),['obj1','obj2','obj3'])
  assert.equal(r.session.scene.objects[1].colour,'blue')
  assert.equal(r.session.back.length,1)
  assert.equal(r.session.index,2)
  assert.deepEqual((await replay(r.session,'Undo this.',['draw-undo revision=$rev'])).session.scene.objects,s.scene.objects)
})

test('refusal of a mixed delete rolls back dialogue and every previous edit',async()=>{
  const s=setup(),before=save(s)
  const r=await replay(s,'My name is Mira. Delete every blue node.',[
    'frame-set subject=$party.user field=$field.name act=$act.write value=$literal.Mira',
    'draw-kind kind=$draw.kind.node',
    'draw-filter members=$bulk.2.selection property=$p.colour value=$literal.blue',
    'draw-many-delete members=$bulk.3.selection'
  ])
  assert(r.session.world.journal.some(f=>f.value==='Mira'))
  assert.deepEqual(r.consent.targets.map(o=>o.id),['obj1','obj3'])
  assert.equal(save((await confirmModelReset(s,r,async()=>false)).session),before)
})

test('move, place, shift, scale, copy, native layout after selection and signed deltas',async()=>{
  const s=setup()
  const moved=await replay(s,'Move blue nodes down.',[callAll,blue,'draw-many-move members=$bulk.2.selection position=$p.down'])
  assert.deepEqual(moved.session.scene.objects.map(o=>o.y),[320,0,320,0])
  const placed=await replay(s,'Put the blue nodes below Birch.',[callAll,blue,'draw-many-place members=$bulk.2.selection relation=$p.below anchor=$obj2'])
  assert.deepEqual(placed.session.scene.objects.map(o=>o.y),[320,0,640,0])
  const shifted=await replay(s,'Shift the nodes 12 pixels left.',[callAll,'draw-many-shift members=$d1 direction=$p.left distance=$literal.12'])
  assert.deepEqual(shifted.session.scene.objects.map(o=>o.x),s.scene.objects.map(o=>o.x-12))
  const scaled=await replay(s,'Make them all bigger.',[callAll,'draw-many-scale members=$d1 direction=$p.grow'])
  assert(scaled.session.scene.objects.every(o=>o.size==='large'))
  const copies=await replay(s,'Copy all blue nodes.',[callAll,blue,'draw-many-copy members=$bulk.2.selection'])
  assert.deepEqual(chosen(copies),['obj5','obj6'])
  const grid=await replay(s,'Put the nodes in a grid.',['draw-kind kind=$draw.kind.node','draw-layout members=$bulk.1.selection axis=$literal.grid'])
  assert.equal(grid.session.scene.layout.axis,'grid')
  const signed='Move Alder by 20 horizontally and -10 vertically.'
  const t=await replay(s,signed,['draw-translate target=$obj1 x=$literal.20 y=$literal._2d10'])
  assert.deepEqual([t.session.scene.objects[0].x,t.session.scene.objects[0].y],[20,-10])
  const z=await replay(s,'Enlarge Alder by 20 horizontally and -10 vertically.',[
    'draw-resize-by target=$obj1 width=$literal.20 height=$literal._2d10'])
  const [w,h]=dimensions(host,s.scene.objects[0])
  assert.deepEqual(dimensions(host,z.session.scene.objects[0]).slice(0,2),[w+20,h-10])
})

test('empty, stale, unapproved label writes and invalid later members abort the full request',async()=>{
  await assert.rejects(replay(setup(),'Select arrows.',['draw-kind kind=$draw.kind.edge']),/distinct nonempty/)
  await assert.rejects(replay(setup(),'Set the label to Elm.',[callAll,'draw-many-set members=$d1 property=$p.label value=$literal.Elm']),/individual rename/)
  await assert.rejects(replay(seed(),'Make all objects larger.',['draw-kind kind=$draw.kind.object','draw-many-scale members=$bulk.1.selection direction=$p.grow']),/stale object/)
  await assert.rejects(replay(setup(),'Copy the nodes.',[callAll,'draw-many-copy members=$d1',callAll]),/Stale revision/)
  await assert.rejects(replay(setup(),'Copy the nodes.',[...Array(12).fill(callAll),'draw-many-copy members=$d1']),/Operation limit/)
  const text='Connect Alder to every other node.',reading=await read(text),s=setup()
  const damaged=structuredClone(only.lib.effects)
  damaged['tool.draw-arrows'].many=['draw.edge']
  const bad={...only,lib:{...only.lib,effects:damaged}}
  const tx=bulkRequest(bad,s,reading,text,open(bad.host,bad.lib,bad.parse,s,reading))
  const [a,b]=program([callAll,connect])
  await tx.step(a)
  await assert.rejects(tx.step(b),/Unexpected result draw.view/)
  assert.throws(()=>tx.finish(),/Closed/)
  assert.equal(tx.published.length,2)
  assert.equal(s.index,0)
})

test('mixed operations preserve unrelated questions, memory and a single clock tick',async()=>{
  const pending=await replay(setup(),'Ask where an arrow from Alder should go.',[
    'question-link problem=$issue.to anchor=$obj1'])
  const text='My name is Mira. Also make every node red.'
  const write='frame-set subject=$party.user field=$field.name act=$act.write value=$literal.Mira'
  const set='draw-many-set members=$bulk.1.selection property=$p.colour value=$literal.red'
  const kind='draw-kind kind=$draw.kind.node'
  for(const operations of [[kind,set,write],[write,kind,set.replace('bulk.1','bulk.2')]]){
    const r=await replay(roundtrip(pending.session),text,operations)
    assert.equal(r.session.index,4)
    assert.equal(get(r.session.current.one('questions.issue'),'status'),'open')
    assert(r.session.world.journal.some(f=>f.value==='Mira'&&f.turn===2))
    assert(r.session.scene.objects.every(o=>o.colour==='red'))
    assert.deepEqual(all(find(r,'draw.changes'),'omitted'),['obj2'])
    assert.equal(r.session.back.length,1)
  }
})
