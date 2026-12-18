// Optional terminal composition. All mutations, rendering, history and commit
// belong to one instance of the existing editor transaction, including no-ops.
import {all,atom,get,ref,represent,serialize,str,wire} from '../../browser/editor-wires.mjs'
import {nodes,requireThat as need} from '../../browser/editor-scene.mjs'
import {context,verifyEdits} from '../../browser/editor-vm.mjs'
import {openState,readState,view} from '../../browser/editor-state.mjs'
import {checkDeclaredEffect} from '../../browser/tool-contract.mjs'
import {validateWire} from '../../browser/sop-world-instance.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import base from '../../browser/effect-profile.mjs'
import {open} from '../schema_tools/frames.mjs'

function membersFor(call,mem){
  const selection=mem.get(get(call,'members'))
  const members=all(selection,'member'),from=get(call,'from')
  need(members.length>=2&&new Set(members).size===members.length&&
    members.every(id=>mem.get(id)?.type==='draw.node'),'Expected a selection of distinct nodes')
  return members.filter(id=>id!==from)
}

// This reads the same typed views as the planner. Parallel edges survive.
function arrows(rows,from){
  const targets=new Map()
  for(const w of rows)if(w.type==='draw.view'&&get(w,'from')===from){
    const to=get(w,'to')
    if(!targets.has(to))targets.set(to,[])
    targets.get(to).push(get(w,'object'))
  }
  return targets
}

// Present one complete checked delta. The primitive events remain separate
// because their local call IDs and intermediate revisions belong to the VM.
function publish(host,ext,mem,call,before,completed,members,missing){
  const {changed,session}=completed
  const from=get(call,'from'),by=ref('by',call.id),out=[call]
  const final=context(host,session),links=arrows(final,from)
  need(changed===Boolean(missing.length)&&members.every(id=>links.has(id)),'Incomplete link effect')
  const added=final.filter(w=>w.type==='draw.edge'&&!mem.has(w.id))
  need(added.length===missing.length&&missing.every(id=>links.get(id).length===1&&
    added.some(w=>w.id===links.get(id)[0])),'Incorrect new edges')
  const revision=changed?'links.revision':'rev'
  if(changed){
    out.push(wire(revision,'draw.revision',atom('number',session.scene.revision),by),...added)
    const objects=new Map(session.scene.objects.map(o=>[o.id,o]))
    for(const w of final)if(w.type==='draw.view'){
      if(mem.has(w.id)&&serialize(mem.get(w.id))===serialize(w))continue
      out.push(view(host,'links.'+w.id,objects.get(get(w,'object')),revision))
    }
    if(session.focus)out.push(wire('links.focus','draw.focus',ref('object',session.focus)))
  }
  const describe=id=>get(mem.get(id),'label')
  const status=changed?'changed':'unchanged'
  const summary=describe(from)+' → '+members.map(describe).join(', ')
  const response=ext.messages[status].replaceAll('{count}',String(missing.length)).replaceAll('{links}',()=>summary)
  out.push(wire('links.result','draw.result',by,ref('revision',revision),atom('status',status),
    str('text',response),...members.flatMap(id=>links.get(id)).map(id=>ref('object',id))))
  for(const w of out){
    need(!mem.has(w.id)&&mem.size<host.workingWires,'Duplicate or excessive public result')
    mem.set(w.id,w)
  }
  checkDeclaredEffect(ext,out,mem,changed?['document']:[])
  verifyEdits(host,before,session.scene,out,revision)
  return out
}

// The proposed program is an input, never inferred here from text. A strict
// native budget is the default. The expanded budget is private and opt-in.
export function linkSelection({host,lib,parse},ext,session,reading,calls,{expand=false}={}){
  const {config}=ext
  need(config.limit===host.limit&&calls.length>=2&&calls.length<=config.limit,'Invalid public call count')
  need(calls.at(-1).type===ext.type,'Expected a terminal link operation')
  const before=readState(host,openState(host,session)).scene
  // At most one primitive per other node. One slot already belongs to the
  // terminal call. Prefix selectors still count against the public limit.
  const limit=expand?host.limit+Math.max(0,nodes(before).length-2):host.limit
  const tx=open({...host,limit},lib,parse,session,reading)
  const enc=represent(config,tx.state,[...tx.inputs,...tx.markers])
  const targets=[]
  function target(action){
    need(enc.features.length<=config.positions,'Public position limit exceeded')
    targets.push(wireTarget(config,enc,action))
  }
  for(const action of calls.slice(0,-1)){
    const effect=base.effects[action.type]
    need(effect?.must.includes('draw.selection')&&!effect.writes.length,'Only selection calls are allowed before linking')
    target(action)
    const n=tx.published.length
    tx.step(action)
    enc.add(tx.published.slice(n))
  }
  const last=calls.at(-1)
  target(last)
  const call=wire('t'+calls.length,ext.type,...Object.entries(last.args).map(([k,v])=>ref(k,v)))
  const publicMem=new Map(tx.mem),prefix=tx.published.slice()
  validateWire(ext.profile,call,publicMem)
  const from=get(call,'from'),members=membersFor(call,publicMem)
  const existing=arrows(tx.state,from),missing=members.filter(id=>!existing.has(id))
  // No session leaves this function on failure, including failures in the
  // final contract or at the STOP position after native verification.
  if(!missing.length)tx.step({type:'tool.draw-inspect',args:{target:from}})
  for(const to of missing)tx.step({type:'tool.draw-arrow',args:{from,to}})
  const execution=tx.finish()
  const delta=publish(host,ext,publicMem,call,before,execution,members,missing)
  enc.add(delta)
  target(null)
  return {session:execution.session,changed:execution.changed,svg:execution.svg,
    response:get(delta.at(-1),'text'),observations:[...prefix,...delta],calls,targets,
    positions:enc.features.length,internalLimit:limit,execution}
}
