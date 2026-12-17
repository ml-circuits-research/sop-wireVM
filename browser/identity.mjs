// Extended session scope. Additional edges never duplicate the entity or its claims.
import schema from './state-profile.mjs'
import {get,all,str,atom,wire,ref} from './editor-wires.mjs'
import {readState,clock,changeState,activeMemory} from './editor-state.mjs'

const need=(ok,reason)=>{if(!ok)throw Error(reason)}
export function roles(c,lib){
  const add=k=>({...schema[k],'frames.role':lib.profile[k]['frames.role']})
  return {...c,sessionProfile:{fields:add('fields'),bases:add('bases'),scopes:{...schema.scopes,associations:['frames.role']}}}
}
export function conclude(c,s,graph,receipt,requested,events){
  const session={...s,...readState(c,graph),index:s.index+2}
  session.current=graph.replace('clock',[clock(session)])
  return {session,requested,calls:requested,events,changed:false,response:get(receipt,'text'),reply:'',svg:''}
}
export function identity(c,s,vm,mem,call,args,literal){
  const graph=vm.circuit,active=activeMemory({current:graph})
  const reports=c.book['talk-report'],user=get(mem.get('user'),'speaker')
  const byKey=key=>{
    const found=graph.select('dialog.entity',{key})
    need(found.length===1,'Identity must be unique')
    return found[0]
  }
  const receipt=(text,status='answer',claim)=>wire('receipt.'+call.id,'frames.receipt',ref('by',call.id),
    atom('status',status),str('text',text),...(claim?[ref('proof',claim.id)]:[]))
  if(call.type==='tool.identity-also'){
    const subject=byKey(get(mem.get(args.subject),'key')),parent=byKey(get(mem.get(args.parent),'key'))
    const role=literal(args.role)
    const edge=wire('role.'+s.index,'frames.role',ref('subject',subject.id),ref('parent',parent.id),str('role',role),
      ref('speaker',byKey(user).id),atom('turn',s.index))
    const next=graph.patch('associations',{put:[edge]})
    readState(c,next)
    return {graph:next,writes:['associations'],results:[edge,receipt(reports.yes)]}
  }
  need(call.type==='tool.identity-except','Unexpected identity operation')
  const exclude=literal(args.choice),pending=graph.one('dialog.clarify')
  const field=get(pending,'field'),options=all(pending,'candidate')
  const fact=(id,property)=>active.find(w=>w.type==='dialog.claim'&&get(w,'subject')===id&&
      get(w,'polarity')==='positive'&&get(w,'field')===property)
  const matches=options.filter(id=>get(fact(id,'name')??{slots:[]},'value').toLowerCase()===exclude)
  need(matches.length===1,'Exclusion must identify one of the current candidates')
  const rest=options.filter(id=>id!==matches[0])
  need(rest.length,'No remaining candidate')
  const {world}=readState(c,graph)
  const keys=rest.map(id=>get(graph.get(id),'key'))
  world.clarification=keys.length===1?[]:[field,keys]
  let result
  if(keys.length===1){
    const proof=fact(rest[0],field)
    if(proof){
      world.topic=keys[0]
      world.mentions=world.mentions.filter(([key])=>key!==world.topic)
      world.mentions.push([world.topic,field,s.index])
    }
    result=receipt(proof?get(proof,'value')+'.':reports.unknown,'answer',proof)
  }else result=receipt(reports.ambiguous,'question')
  return {graph:changeState(c,graph,'memory',{world}),writes:['memory'],results:[result]}
}
