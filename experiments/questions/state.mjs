// Durable continuation metadata. A removed object may still occur as a historical
// argument, but must not be a live edge of the session graph.
import {all,atom,get,ref,str,wire} from '../../browser/editor-wires.mjs'
import {openState} from '../../browser/editor-state.mjs'
import {view} from '../../browser/editor-dialogue.mjs'

export function need(ok,reason){if(!ok)throw Error(reason)}
export const argument=(id,slot,kind,key,label,turn)=>wire(id,'questions.argument',
  str('slot',slot),str('kind',kind),str('key',key),str('label',label),atom('turn',turn))
export const history=graph=>[...graph].filter(w=>w.type.startsWith('questions.'))
export const memberIDs=w=>w.type==='questions.issue'?[...all(w,'argument'),...all(w,'candidate')]:all(w,'member')
export const done=(w,status,turn)=>wire(w.id,w.type,...w.slots.filter(([k])=>k!=='status'),
  atom('status',status),atom('closed',turn))

export function subjectInfo(s,key,category){
  const {facts,links}=view(s.world??{journal:[]})
  const name=facts.get(JSON.stringify([key,'name']))
  const exists=key==='user'||key==='assistant'||s.world?.entities.some(([id])=>id===key)
  return {exists,category:links.get(key)?.category??category,label:name?.positive?name.value:key}
}
export function currentArgument(s,arg){
  const kind=get(arg,'kind'),key=get(arg,'key'),label=get(arg,'label')
  if(kind.startsWith('draw.'))return s.scene.objects.some(o=>o.id===key&&o.label===label&&'draw.'+o.kind===kind)
  if(kind==='dialog.predicate')return true
  const item=subjectInfo(s,key,kind)
  return item.exists&&item.category===kind&&item.label===label
}
function validateIssue(w,args,choices){
  const operation=get(w,'operation'),missing=get(w,'missing'),reason=get(w,'reason')
  const bySlot=(slot,kind)=>args.some(a=>get(a,'slot')===slot&&(!kind||get(a,'kind')===kind))
  need(choices.every(a=>get(a,'slot')===missing)&&new Set(choices.map(a=>get(a,'key'))).size===choices.length,'Invalid alternatives')
  if(operation==='tool.draw-arrow'){
    need(reason==='missing'&&args.length===1&&(missing==='from'||missing==='to')&&
      bySlot(missing==='from'?'to':'from','draw.node')&&choices.length&&
      choices.every(a=>get(a,'kind')==='draw.node'&&get(a,'key')!==get(args[0],'key')),'Invalid pending link')
  }else if(operation==='tool.frame-set'){
    need(reason==='missing'&&missing==='value'&&args.length===2&&bySlot('subject')&&bySlot('field','dialog.predicate')&&!choices.length,'Invalid pending field')
  }else if(operation==='tool.frame-lookup'){
    need(reason==='clarify'&&missing==='subject'&&args.length===1&&bySlot('field','dialog.predicate')&&choices.length>=2,'Invalid pending clarification')
  }else{
    need(operation==='tool.draw-delete'&&reason==='confirm'&&missing==='approval'&&args.length===1&&
      bySlot('target')&&get(args[0],'kind').startsWith('draw.')&&!choices.length,'Invalid pending confirmation')
  }
}
function checkHistory(rows,index){
  const map=new Map(rows.map(w=>[w.id,w])),owners=new Set()
  for(const w of rows){
    if(w.type==='questions.argument')continue
    const at=+get(w,'turn')
    need(at<index,'Future question or topic')
    for(const id of memberIDs(w)){
      const a=map.get(id)
      need(a?.type==='questions.argument'&&+get(a,'turn')<=at&&!owners.has(id),'Invalid argument ownership or turn')
      owners.add(id)
    }
    if(w.type==='questions.issue'){
      const closed=get(w,'closed'),user=get(w,'author')==='user'
      need(at%2===(user?0:1)&&w.id.startsWith('q'+(user?at:at-1)+'.'),'Invalid author or question turn')
      need(get(w,'status')==='open'?closed==='':closed!==''&&+closed>=at&&+closed<index,'Invalid closure')
      validateIssue(w,all(w,'argument').map(k=>map.get(k)),all(w,'candidate').map(k=>map.get(k)))
    }else{
      const ids=all(w,'member').map(k=>get(map.get(k),'key'))
      need(ids.length&&new Set(ids).size===ids.length,'Repeated or empty selection')
      need(w.type==='questions.selection'?w.id==='last.selection':w.id==='topic.'+get(w,'domain'),'Invalid recent marker')
    }
  }
  need(rows.every(w=>w.type!=='questions.argument'||owners.has(w.id)),'Orphaned question argument')
}
function setRecent(rows,s,events,isOrdered){
  const turn=s.index-2
  const add=(key,domain,items,ordered=false)=>{
    const old=rows.get(key)
    if(old)for(const id of all(old,'member'))rows.delete(id)
    rows.delete(key)
    if(!items.length||items.some(x=>!x))return
    const args=items.map((o,i)=>argument(key+'.'+i,'member',o.kind,o.key,o.label,turn))
    for(const a of args)rows.set(a.id,a)
    rows.set(key,wire(key,domain?'questions.topic':'questions.selection',
      ...(domain?[atom('domain',domain)]:[atom('ordered',ordered)]),atom('turn',turn),...args.map(a=>ref('member',a.id))))
  }
  const drawing=id=>{
    const o=s.scene.objects.find(o=>o.id===id)
    return o&&{kind:'draw.'+o.kind,key:o.id,label:o.label}
  }
  const replayed=new Set(events.filter(w=>w.type==='tool.session-selection').map(w=>w.id))
  const selection=events.findLast(w=>w.type==='draw.selection'&&!replayed.has(get(w,'source')))
  if(selection)add('last.selection',null,all(selection,'member').map(drawing),!!isOrdered?.(selection.id))
  const focus=events.findLast(w=>w.type==='draw.focus')
  if(focus)add('topic.drawing','drawing',[drawing(get(focus,'object'))])
  const dialog=events.findLast(w=>w.type==='dialog.finding'&&get(w,'subject')&&get(w,'status')!=='ambiguous')
  if(dialog){
    const key=get(dialog,'subject'),v=subjectInfo(s,key)
    if(v.exists&&v.category)add('topic.dialogue','dialogue',[{key,kind:v.category,label:v.label}])
  }
}
// The same validation runs after restore and after every commit. Revalidate all
// alternatives, including the ones the model did not pick.
export function updateQuestions(host,s,rows,events=[],isOrdered){
  checkHistory(rows,s.index)
  const next=new Map(rows.map(w=>[w.id,w]))
  for(const w of rows){
    if(w.type==='questions.argument'||(w.type==='questions.issue'&&get(w,'status')!=='open'))continue
    const ids=memberIDs(w)
    if(ids.every(k=>currentArgument(s,next.get(k))))continue
    if(w.type==='questions.issue')next.set(w.id,done(w,'stale',s.index-1))
    else{
      next.delete(w.id)
      for(const id of ids)next.delete(id)
    }
  }
  setRecent(next,s,events,isOrdered)
  const current=openState(host,s)
  const prior=history(current)
  if(next.size===prior.length&&prior.every(w=>next.get(w.id)===w))return {...s,current}
  checkHistory([...next.values()],s.index)
  return {...s,current:current.replace('questions',[...next.values()])}
}
export function questionState(runtime,s){
  const graph=openState(runtime.host,s)
  return updateQuestions(runtime.host,s,history(graph))
}
export function openQuestions(runtime,s){
  const graph=questionState(runtime,s).current
  const rows=history(graph),ids=new Set()
  for(const w of rows){
    if(w.type==='questions.argument'||(w.type==='questions.issue'&&get(w,'status')!=='open'))continue
    ids.add(w.id)
    for(const id of memberIDs(w))ids.add(id)
  }
  return rows.filter(w=>ids.has(w.id))
}
export const alias=key=>key==='user'||key==='assistant'?'party.'+key:'question.subject.'+key
// Existing people, not new claims. Expose role-independent identities only for
// subjects a live continuation can cite. No ephemeral syntax ID crosses turns.
export function questionSubjects(runtime,s){
  const subjects=new Map()
  for(const w of openQuestions(runtime,s)){
    if(w.type!=='questions.argument'||get(w,'slot')!=='subject')continue
    const key=get(w,'key'),id=alias(key)
    if(id.startsWith('party.'))continue
    subjects.set(id,wire(id,'dialog.subject',str('key',key),str('category',get(w,'kind'))))
  }
  return [...subjects.values()]
}
