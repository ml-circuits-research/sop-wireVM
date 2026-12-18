// Import a completed, private native segment without advancing the public
// clock or history. A single request can straddle any number of bulk edits.
import {begin} from '../../browser/editor-vm.mjs'
import {wire,ref} from '../../browser/editor-wires.mjs'
import {clock} from '../../browser/editor-state.mjs'
import {requireThat as need} from '../../browser/editor-scene.mjs'
import {open} from '../schema_tools/frames.mjs'
import {checkedMembers} from './actions.mjs'

export function absorb(start,receipt){
  const {session}=receipt
  const draft={...session,index:start.index,back:start.back,forward:start.forward}
  draft.current=session.current.replace('clock',[clock(draft)])
  return draft
}

// Calls after a composite can reference new handles. Open the same typed VM
// on the tentative snapshot. A selection crossing this boundary is rebuilt
// by ordinary selectors, never invented as a user-supplied literal.
export function nativeRun(runtime,session,reading,revision,first,mem){
  const {host,parse,lib}=runtime
  const local=new Map([['rev',revision]]),reverse=new Map([[revision,'rev']])
  const ids=Object.values(first.args).filter(id=>mem.get(id)?.type==='draw.selection')
  const rows=ids.map(id=>checkedMembers(session.scene,mem.get(id),'node'))
  const tx=open({...host,limit:host.limit+rows.reduce((n,r)=>n+r.length,0)},lib,parse,session,reading)
  for(const [i,idsInOrder] of rows.entries()){
    const [a,b,...rest]=idsInOrder
    need(b,'A native pair needs two members')
    let [sel]=tx.step({type:'tool.draw-pair',args:{first:a,second:b}})
    for(const member of rest)[sel]=tx.step({type:'tool.draw-include',args:{selection:sel.id,member}})
    reverse.set(ids[i],sel.id)
    local.set(sel.id,ids[i])
  }
  return {
    async step(action,call,prefix){
      const args=Object.fromEntries(Object.entries(action.args).map(([k,id])=>[k,reverse.get(id)??id]))
      const start=tx.published.length
      await tx.step({type:action.type,args})
      const [raw,...outputs]=tx.published.slice(start)
      local.set(raw.id,call.id)
      for(const row of outputs){
        const id=row.id.startsWith('obj')?row.id:prefix+row.id
        local.set(row.id,id)
        reverse.set(id,row.id)
      }
      return outputs.map(w=>wire(local.get(w.id),w.type,...w.slots.map(([key,t,v])=>
        t==='ref'?ref(key,local.get(v)??v):[key,t,v])))
    },
    accepts:action=>Object.values(action.args).every(id=>mem.get(id)?.type!=='draw.selection'||reverse.has(id)),
    finish:()=>tx.finish()
  }
}

// The public request has exactly one user and one assistant turn. Reuse the
// host's preview/verify/halt path privately so the final SVG, world graph and
// clock receive the same checks even when the last primitive was a batch.
export function commit(runtime,start,draft,reading,changed,last){
  const {host,parse}=runtime
  const saved=changed?{...draft,last,back:[...start.back,[start.scene,start.focus]],forward:[]}:draft
  const verify=begin(host,parse,saved,reading)
  verify.preview('rev')
  verify.verify(verify.events.at(-1).id)
  const result=verify.finish()
  need(result.session.index===start.index+2,'Unexpected turn count')
  return {session:result.session,svg:changed?result.svg:''}
}
