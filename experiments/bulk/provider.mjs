import {all,atom,get,ref,serialize,str,wire} from '../../browser/editor-wires.mjs'
import {lookup,requireThat as need} from '../../browser/editor-scene.mjs'
import {bar,changeState,handle,openState,readState,view} from '../../browser/editor-state.mjs'
import {verifyEdits} from '../../browser/editor-vm.mjs'
import {checkAction} from '../../browser/policy-contract.mjs'
import {checkDeclaredEffect} from '../../browser/tool-contract.mjs'
import native from '../../browser/effect-profile.mjs'
import {validateWire} from '../../browser/sop-world-instance.mjs'
import {act} from './actions.mjs'
import {enumerate} from './lists.mjs'
import {absorb,commit,nativeRun} from './native.mjs'

const title=o=>o.label||o.id
const named=(scene,ids)=>ids.map(id=>{
  const o=lookup(scene,id)
  return o.kind==='edge'?title(lookup(scene,o.start))+' → '+title(lookup(scene,o.end)):title(o)
}).join(', ')
const calls=rows=>rows.filter(w=>w.type.startsWith('tool.'))
const selection=(id,call,ids)=>wire(id+'selection','draw.selection',ref('source',call.id),...ids.map(k=>ref('member',k)))
const result=(id,call,revision,status,text,ids=[],removed=[])=>wire(id+'result','draw.result',
  ref('by',call.id),ref('revision',revision),atom('status',status),str('text',text),
  ...ids.map(k=>ref('object',k)),...removed.map(k=>str('removed',k)))

function delta(host,before,batch,call,id,revision){
  const {scene,changed,focus,selection:ids,omitted,bars,skipped}=batch,outputs=[]
  const created=[],updated=[],removed=before.objects.filter(o=>!scene.objects.some(n=>n.id===o.id))
  if(changed){
    revision=id+'revision'
    outputs.push(wire(revision,'draw.revision',atom('number',scene.revision),ref('by',call.id)))
    for(const o of scene.objects){
      const old=before.objects.find(p=>p.id===o.id)
      const obs=view(host,id+'view.'+o.id,o,revision)
      if(!old){created.push(o.id);outputs.push(handle(o))}
      else if(serialize(obs)===serialize(view(host,obs.id,old,revision)))continue
      else updated.push(o.id)
      outputs.push(obs)
    }
    if(focus)outputs.push(wire(id+'focus','draw.focus',ref('object',focus)))
  }
  if(ids)outputs.push(selection(id,call,ids))
  const charts=bars.map((pair,i)=>bar(id+'bar.'+i,pair))
  outputs.push(...charts,wire(id+'changes','draw.changes',ref('by',call.id),ref('revision',revision),
    ...created.map(k=>ref('created',k)),...updated.map(k=>ref('updated',k)),
    ...omitted.map(k=>ref('omitted',k)),...removed.map(o=>str('removed',o.id)),
    ...charts.map(w=>ref('bar',w.id)),...skipped.map(k=>ref('skipped',k))))
  const parts=[]
  if(created.length)parts.push('Added '+named(scene,created))
  if(updated.length)parts.push('Updated '+named(scene,updated))
  if(removed.length)parts.push('Removed '+named(before,removed.map(o=>o.id)))
  if(bars.length)parts.push(bars.map(([k,v])=>k+' = '+v).join(', '))
  if(omitted.length)parts.push('Skipped '+named(scene,omitted))
  if(skipped.length)parts.push('Existing bars '+skipped.length)
  need(parts.length,'Empty edit')
  outputs.push(result(id,call,revision,changed?'changed':'unchanged',parts.join('. ')+'.',
    [...created,...updated],removed.map(o=>o.id)))
  verifyEdits(host,before,scene,outputs,revision)
  return {outputs,removed}
}

export function bulkRequest(runtime,state,reading,text,base){
  const {host,lib}=runtime,{mem,published,inputs}=base
  const ordered=new Set(),removed=new Map(),summaries=[]
  const graph=openState(host,state)
  const start={...state,...readState(host,graph),current:graph}
  let draft=start,revision='rev',changed=false,closed=false,response=''
  let segment=base,nativeSteps=0,seen=0,history=false,needsFinish=false
  const remember=(id,explicit)=>{if(explicit)ordered.add(id);else ordered.delete(id)}
  const displayed=()=>published.findLast(w=>w.type==='draw.selection')
  function observe(action,out){
    const sel=out.find(w=>w.type==='draw.selection')
    if(sel)remember(sel.id,action.type==='tool.draw-pair'||action.type==='tool.draw-include'&&ordered.has(action.args.selection))
    const rev=out.find(w=>w.type==='draw.revision')
    if(rev)revision=rev.id
    const receipt=out.findLast(w=>w.type==='draw.result'||w.type==='vm.result')
    if(receipt)response=get(receipt,'text')
    if(receipt&&rev)summaries.push(response)
  }
  function flush(){
    if(segment&&nativeSteps&&needsFinish){
      const receipt=segment.finish()
      draft=absorb(start,receipt)
      changed||=receipt.changed
      response=receipt.response||response
    }
    segment=null
    nativeSteps=0
    needsFinish=false
  }
  function publish(call,out,scopes){
    const staged=new Map(mem),rows=[call,...out]
    for(const w of rows){
      need(!staged.has(w.id)&&staged.size<host.workingWires,'Repeated or excessive output '+w.id)
      staged.set(w.id,w)
    }
    const effects=lib.effects[call.type]?lib.effects:native.effects
    if(effects[call.type])checkDeclaredEffect({profile:lib.profile,effects},rows,staged,scopes)
    else for(const w of rows)validateWire(lib.profile,w,staged)
    for(const w of rows){mem.set(w.id,w);published.push(w)}
    return rows
  }
  function composite(action,call,id){
    flush()
    const op=call.type.slice('tool.draw-'.length)
    if(op==='list'){
      const items=enumerate(inputs,mem,text,action.args.first,action.args.last)
      response=''
      return publish(call,[wire(id+'list','draw.list',ref('source',call.id),...items.map(k=>ref('item',k)))],[])
    }
    const writes=lib.effects[action.type].writes.includes('document')
    const batch=act(host,draft,call,mem,inputs,ordered,writes)
    if(batch.selection)remember(id+'selection',batch.ordered)
    if(!writes){
      response='Selected '+named(draft.scene,batch.selection)+'.'
      return publish(call,[selection(id,call,batch.selection),
        result(id,call,revision,'answer',response,batch.selection)],[])
    }
    const {outputs,removed:lost}=delta(host,draft.scene,batch,call,id,revision)
    const current=batch.changed?changeState(host,draft.current,'document',{scene:batch.scene,focus:batch.focus,pending:null}):draft.current
    const next=batch.changed?{...draft,...readState(host,current),current}:draft
    const rows=publish(call,outputs,batch.changed?['document']:[])
    response=get(rows.at(-1),'text')
    if(batch.changed){
      draft=next
      revision=id+'revision'
      changed=true
      summaries.push(response)
      for(const {id,label} of lost)removed.set(id,{id,label})
    }
    return rows
  }
  async function apply(action){
    const {type,args}=action
    const n=calls(published).length+1,id='bulk.'+n+'.'
    need(n<=lib.config.limit,'Public operation limit exceeded')
    checkAction(lib.config,action)
    const call=wire('t'+n,type,...Object.entries(args).map(([k,v])=>ref(k,v)))
    validateWire(lib.profile,call,mem)
    for(const k of Object.values(args))if(mem.get(k).type==='draw.revision')need(k===revision,'Stale revision')
    // A sibling session tool may have published a validated selection.
    if(n!==seen+1||segment===base&&Object.values(args).some(k=>mem.get(k).type==='draw.selection'&&
      !published.some(w=>w.id===k)))flush()
    seen=n
    if(type.startsWith('tool.draw-')&&!native.effects[type]){
      need(!history,'Use history commands separately')
      return composite(action,call,id)
    }
    history||=type==='tool.draw-undo'||type==='tool.draw-redo'||type==='tool.draw-reset'
    need(!history||segment===base,'Use history commands separately')
    if(segment&&segment!==base&&!segment.accepts(action))flush()
    nativeSteps++
    if(segment===base){
      const at=published.length
      await base.step(action)
      const rows=published.slice(at)
      needsFinish||=!rows.some(w=>w.type==='draw.selection')
      observe(action,rows)
      return rows
    }
    segment??=nativeRun(runtime,draft,reading,revision,action,mem)
    const out=await segment.step(action,call,id)
    const rows=publish(call,out,[])
    needsFinish||=!out.some(w=>w.type==='draw.selection')
    observe(action,out)
    return rows
  }
  let busy=false
  return {initial:[],mem,published,inputs,state:base.state,markers:base.markers,remember,isOrdered:id=>ordered.has(id),
    get scene(){return draft.scene},
    get selection(){
      const row=displayed()
      if(!row)return null
      const ids=all(row,'member')
      return ids.every(id=>draft.scene.objects.some(o=>o.id===id))?ids:[]
    },
    async step(action){
      need(!closed&&!busy,'Closed or busy drawing transaction')
      busy=true
      try{return await apply(action)}
      catch(error){closed=true;throw error}
      finally{busy=false}
    },
    finish(){
      need(!closed&&!busy,'Closed or busy drawing transaction')
      closed=true
      if(segment===base){
        const result=base.finish()
        draft=result.session
        return result
      }
      flush()
      need(response,'Unfinished bulk program')
      const last=changed?summaries.join(' '):start.last
      const final=commit(runtime,start,draft,reading,changed,last)
      draft=final.session
      const requested=calls(published)
      const receipt={...final,requested,calls:requested,events:published,changed,response,reply:''}
      if(removed.size)receipt.consent={type:'bulk-delete',targets:[...removed.values()]}
      return receipt
    }}
}
