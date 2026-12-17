// Persistent local Node adapter. All transitions and serialisation are the browser's.
import {createInterface} from 'node:readline'
import {parse} from '../sopworld/src/parser.mjs'
import {start,edit,add,dimensions,initial} from '../browser/editor-scene.mjs'
import {begin,parseProgram,context} from '../browser/editor-vm.mjs'
import {view as attributes,openState,readState,dump,restore} from '../browser/editor-state.mjs'
import {connector,rect,clear} from '../browser/editor-geometry.mjs'
import {render,verifyImage} from '../browser/editor-svg.mjs'
import {prompt,sceneText} from '../browser/editor.mjs'
import {emptyWorld,view} from '../browser/editor-dialogue.mjs'
import {perception,serialize,represent,syntaxGraph,occurrences} from '../browser/editor-wires.mjs'
import {constantFeatures} from '../browser/editor-network.mjs'
import {checkObservations} from '../browser/tool-contract.mjs'

const sessions=new Map(),transactions=new Map(),lexicons=new Map()
let serial=0,c
const decode=sop=>parse(sop,{ordered:true}).map(({id,type,slots=[]})=>({id,type,slots}))
const need=(map,id)=>{
  if(!map.has(id))throw Error('Expired state handle '+id)
  return map.get(id)
}

function facts(world){
  const {facts,links}=view(world)
  return {facts:[...facts.values()],links:[...links].map(([key,f])=>[key,f.category,f.turn])}
}
function projection(s){
  const world=s.world??emptyWorld()
  return {scene:s.scene,pending:s.pending,focus:s.focus,names:s.names,world,...facts(world)}
}
function store(s){
  const current=openState(c,s)
  s={...s,current,...readState(c,current)}
  sessions.set(++serial,s)
  return {id:serial,...projection(s),last:s.last,index:s.index,context:context(c,s),text:sceneText(s)}
}
function step(vm,call){
  if(call.type==='tool.draw-render')vm.preview(call.args.revision)
  else if(call.type==='tool.draw-check')vm.verify(call.args.image)
  else vm.step(call)
}
function transaction(s,request){
  const book=request.lexicon?{...c.book,'talk-role-types':need(lexicons,request.lexicon)}:c.book
  const config={...c,book,literalParts:request.parts}
  const instantiate=()=>begin(config,decode,s,request.sentences)
  return {instantiate,vm:instantiate(),actions:[]}
}
function apply(tx,call){
  const {vm}=tx,offset=vm.events.length
  try{
    step(vm,call)
    const {revision,response,reply,svg}=vm.projection
    const events=vm.events.slice(offset)
    if(events.length-1>call.room)throw Error('Working memory is full')
    tx.actions.push(call)
    return {events,revision,response,reply,svg,...projection(vm.projection)}
  }catch(error){
    // Discard any partial observations. Replay only the already successful prefix.
    tx.vm=tx.instantiate()
    for(const prior of tx.actions)step(tx.vm,prior)
    throw error
  }
}

function dispatch(q){
  for(const id of q.release??[]){sessions.delete(id);transactions.delete(id)}
  switch(q.op){
    case 'configure':checkObservations(q.catalog.observations);c=q.catalog;return true
    case 'constants':return constantFeatures(c)
    case 'graph':return syntaxGraph(q.syntax,c.observations,q.ordered)
    case 'occurrences':return [...occurrences(q.syntax)].map(([k,v])=>[k,[...v]])
    case 'representation':{
      const rep=represent(c,q.state,q.inputs)
      const steps=[rep.features.length-1]
      for(const group of q.groups){
        rep.add(group)
        steps.push(rep.features.length-1)
      }
      const n=c.public.length
      return {features:rep.features,types:rep.types.slice(n),handles:rep.handles.slice(n),steps,
        classified:q.query==null?null:rep.abstract(q.query)}
    }
    case 'lexicon':lexicons.set(q.key,q.types);return true
    case 'start':return store(start(q.scene))
    case 'load':return store(restore(c,q.text))
    case 'dump':return dump(c,need(sessions,q.id))
    case 'history':{
      const {initial,back,forward}=need(sessions,q.id)
      return {initial,back,forward}
    }
    case 'facts':return facts(q.world)
    case 'fixture':return store({...need(sessions,q.id),...q.patch,current:undefined})
    case 'view':return attributes(c,'view.'+q.item.id,q.item,q.rev).slots
    case 'render':return render(c,q.scene)
    case 'verify':verifyImage(c,q.scene,q.svg);return true
    case 'clear':return clear(q.p,q.q,q.boxes)
    case 'rect':return rect({...q.item,extent:dimensions(c,q.item)},q.pad)
    case 'connector':return connector(q.edge,q.scene.objects.filter(o=>o.kind==='node')
      .map(o=>({...o,extent:dimensions(c,o),primitive:c.book.primitives[o.shape]})),c.book.outline)
    case 'dimensions':return dimensions(c,q.item)
    case 'open':return store(start(initial(q.nodes)))
    case 'prompt':{
      const s=need(sessions,q.id)
      return prompt(s,q.text,perception(c,q.sentences,s.index))
    }
    case 'add':return add(q.scene,q.kind,q.label,q.attrs)
    case 'edit':return edit(c,q.scene,q.name,q.args)
    case 'perception':return perception({...c,literalParts:q.parts},q.sentences,q.index)
    case 'simulate':{
      // No saved responses, observations or later requests enter a transaction.
      const s=need(sessions,q.id)
      const {vm}=transaction(s,q)
      for(const action of parseProgram(q.program))vm.step(action)
      const result=vm.finish()
      const single=rows=>rows.map(serialize).join(' ')
      return {state:store(result.session),input:single(vm.inputs),trace:single(result.events),
        response:result.response,svg:result.svg}
    }
    case 'begin':{
      const tx=transaction(need(sessions,q.id),q)
      transactions.set(++serial,tx)
      return {id:serial,inputs:tx.vm.inputs}
    }
    case 'step':return apply(need(transactions,q.id),q.call)
    case 'finish':{
      const tx=need(transactions,q.id)
      const completed=tx.vm.finish()
      if(completed.calls.length!==tx.actions.length+1)throw Error('Missing checked revision')
      const state=store(completed.session)
      transactions.delete(q.id)
      return state
    }
    default:throw Error('Unknown runtime operation')
  }
}
for await(const line of createInterface({input:process.stdin})){
  try{process.stdout.write(JSON.stringify({value:dispatch(JSON.parse(line))})+'\n')}
  catch(e){process.stdout.write(JSON.stringify({error:e.message})+'\n')}
}
