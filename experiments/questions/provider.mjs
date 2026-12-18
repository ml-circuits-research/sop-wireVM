// Transaction decorator. Only the caller's chosen operation identifies the
// referent. No parsing, lexical matching, or interpretation of assent here.
import {wire,get,all,ref,str,atom} from '../../browser/editor-wires.mjs'
import {checkDeclaredEffect} from '../../browser/tool-contract.mjs'
import {validateWire} from '../../browser/sop-world-instance.mjs'
import {checkAction} from '../../browser/policy-contract.mjs'
import {changeState,openState,readState} from '../../browser/editor-state.mjs'
import {conclude} from '../../browser/identity.mjs'
import {need,argument,done,history,currentArgument,alias,subjectInfo,memberIDs,
  openQuestions,questionSubjects,questionState,updateQuestions} from './state.mjs'
export {openQuestions,questionSubjects,questionState}

export function questionsRequest(runtime,state,reading,text,base){
  const {host,lib}=runtime,s=questionState(runtime,state)
  const ledger=new Map(history(s.current).map(w=>[w.id,w]))
  const initial=[...(base.initial??[]),...openQuestions(runtime,s),...questionSubjects(runtime,s)]
  const mem=new Map(base.mem),requested=[],published=[]
  for(const w of initial)mem.set(w.id,w)
  for(const w of initial)validateWire(lib.profile,w,mem)
  const currentValues=new Set(base.inputs.filter(w=>w.type==='vm.value').map(w=>w.id))
  const objects=new Map(s.scene.objects.map(o=>[o.id,o])),consent=new Map()
  const live=()=>({...s,scene:{objects:Array.from(objects.values())}})
  const objectArg=(slot,key)=>{
    const o=objects.get(key)
    need(o,'Missing board object')
    return [slot,'draw.'+o.kind,key,o.label]
  }
  const subjectArg=(key,category)=>{
    const who=subjectInfo(s,key,category)
    need(who.category&&key!=='*'&&key!=='?','Expected a single known subject')
    return ['subject',who.category,key,who.label]
  }
  const constants=lib.questionConstants??[]
  let busy=false,ended=false,hasBase=false,customReceipt
  let ownPending=false,ownWaiting=false,ownClarify=false
  async function execute({type,args}){
    need(requested.length<host.limit,'Too many operations')
    checkAction(lib.config,{type,args})
    const number=requested.length+1,call=wire('t'+number,type,...Object.entries(args).map(([k,v])=>ref(k,v)))
    validateWire(lib.profile,call,mem)
    const custom=type.startsWith('tool.question-')||type==='tool.session-selection'
    const out=[],writes=new Set(),id='q'+s.index+'.'+number
    const write=domain=>writes.add(domain)
    const change=(issue,status)=>{
      out.push(wire(id+'.change.'+status,'questions.change',ref('by',call.id),ref('question',issue.id),atom('status',status)))
      ledger.set(issue.id,status==='open'?issue:done(issue,status,s.index))
      write('questions')
    }
    const beginIssue=(author,reason,operation,missing,params,options=[])=>{
      const make=(prefix,a,i)=>argument(id+'.'+prefix+i,...a,s.index)
      const held=params.map((a,i)=>make('a',a,i)),candidates=options.map((a,i)=>make('c',a,i))
      const issue=wire(id,'questions.issue',atom('author',author),atom('turn',s.index+(author==='assistant'?1:0)),
        atom('reason',reason),str('operation',operation),str('missing',missing),
        ...held.map(a=>ref('argument',a.id)),...candidates.map(a=>ref('candidate',a.id)),atom('status','open'))
      for(const w of [...held,...candidates])ledger.set(w.id,w)
      out.push(...held,...candidates,issue)
      change(issue,'open')
    }
    const message=(name,status,label='')=>{
      const template=constants.find(w=>get(w,'name')===name)
      need(template,'Missing declared question text')
      customReceipt=wire(id+'.receipt','vm.result',ref('by',call.id),atom('status',status),
        str('text',get(template,'content').replace('{label}',()=>label)))
      out.push(customReceipt)
    }
    // Internal calls may have different numbers from public calls. Keep all
    // output IDs, but attribute every returned receipt to its actual public call.
    const delegate=async(type,args)=>{
      const before=base.published.length
      await base.step({type,args})
      const [original,...result]=base.published.slice(before)
      need(original?.type===type,'Invalid provider publication')
      hasBase=true
      customReceipt=undefined
      for(const w of result){
        if(custom&&w.type==='draw.pending')continue
        const row=wire(w.id,w.type,...w.slots.map(([k,t,v])=>[k,t,t==='ref'&&v===original.id?call.id:v]))
        out.push(row)
        if(row.type==='draw.view'){
          const key=get(row,'object'),item=base.mem.get(key)
          objects.set(key,{id:key,kind:item.type.slice(5),label:get(row,'label')})
        }
        if(row.type==='draw.result')for(const key of all(row,'removed'))objects.delete(key)
      }
      return result
    }
    const previous=()=>{
      const issue=ledger.get(args.question)
      need(issue?.type==='questions.issue'&&get(issue,'status')==='open'&&+get(issue,'turn')<s.index,'Expected a prior open question')
      need(memberIDs(issue).every(key=>currentArgument(live(),ledger.get(key))),'Stale question')
      const params=Object.fromEntries(all(issue,'argument').map(key=>{
        const a=ledger.get(key)
        return [get(a,'slot'),get(a,'key')]
      }))
      return {issue,params,operation:get(issue,'operation')}
    }
    if(!custom){
      // No second path into an issue being migrated in this transaction.
      need(!(ownWaiting&&type==='tool.dialog-pending'||ownClarify&&type==='tool.dialog-pick'||
        ownPending&&type==='tool.draw-complete-link'),'Use explicit question references')
      await delegate(type,args)
      if(type==='tool.draw-ask-link'||type==='tool.draw-ask')ownPending=false
      if(type==='tool.dialog-ask')ownWaiting=false
    }else if(type==='tool.question-link'){
      const direction=get(mem.get(args.problem),'field')
      need(direction==='from'||direction==='to','Expected a missing endpoint')
      const other=direction==='to'?'from':'to'
      const block=await delegate('tool.draw-ask-link',args)
      ownPending=true
      const matches=all(block.find(w=>w.type==='draw.pending'),'candidate')
      const choices=[...objects.values()].filter(o=>o.kind==='node'&&o.id!==args.anchor&&
        (!matches.length||matches.includes(o.id)))
      need(choices.length,'No other eligible endpoint')
      beginIssue('assistant','missing','tool.draw-arrow',direction,
        [objectArg(other,args.anchor)],choices.map(o=>objectArg(direction,o.id)))
    }else if(type==='tool.question-ask'||type==='tool.question-user'){
      const address=mem.get(args.address),subject=mem.get(get(address,'subject'))
      const key=get(subject,'key'),field=get(address,'field'),category=get(subject,'category')
      const fieldArg=['field','dialog.predicate',field,get(mem.get(field),'name')]
      write('memory')
      if(type==='tool.question-ask'){
        await delegate('tool.dialog-ask',args)
        ownWaiting=true
        beginIssue('assistant','missing','tool.frame-set','value',[subjectArg(key,category),fieldArg])
      }else{
        const finding=(await delegate('tool.frame-get',args)).find(w=>w.type==='dialog.finding')
        await delegate('tool.dialog-report',{finding:finding.id})
        if(get(finding,'status')==='ambiguous'){
          const binding=[...mem.values()].find(w=>w.type==='dialog.binding'&&get(w,'entity')===subject.id)
          const choices=all(binding??subject,'candidate')
          need(choices.length>=2,'No alternatives to clarify')
          beginIssue('user','clarify','tool.frame-lookup','subject',[fieldArg],choices.map(k=>subjectArg(k)))
          ownClarify=true
        }else if(get(finding,'status')==='unknown'){
          beginIssue('user','missing','tool.frame-set','value',[subjectArg(key,category),fieldArg])
        }
      }
    }else if(type==='tool.question-permission'){
      const target=objectArg('target',args.target)
      message('permission','question',target[3]||target[2])
      beginIssue('assistant','confirm','tool.draw-delete','approval',[target])
    }else if(type==='tool.session-selection'){
      const selection=ledger.get(args.selection)
      need(selection?.type==='questions.selection','No such selection')
      const members=all(selection,'member').map(k=>ledger.get(k))
      need(members.every(w=>currentArgument(live(),w)),'Stale selection')
      const row=wire(id+'.selection','draw.selection',ref('source',call.id),...members.map(w=>ref('member',get(w,'key'))))
      need(!base.mem.has(row.id),'Duplicate selection')
      base.mem.set(row.id,row)
      base.remember?.(row.id,get(selection,'ordered')==='true')
      out.push(row)
      message('selection','answer',members.map(w=>get(w,'label')||get(w,'key')).join(', '))
    }else{
      const {issue,params,operation}=previous()
      if(type==='tool.question-cancel'){
        message('cancel','answer')
      }else if(type==='tool.question-resume'){
        need(operation==='tool.frame-set'&&currentValues.has(args.value),'Need a value from this message')
        const result=await delegate(operation,{subject:alias(params.subject),field:params.field,act:'act.write',value:args.value})
        need(result.some(w=>w.type==='vm.result'&&get(w,'status')==='answer'),'Cannot confirm the missing value')
        write('memory')
      }else if(type==='tool.question-confirm'){
        need(operation==='tool.draw-delete'&&runtime.approvedDelete===true,'Human approval required for this deletion')
        const before=new Map(objects)
        await delegate(operation,{target:params.target})
        need(!objects.has(params.target),'Confirmed target not removed')
        for(const [id,{label}] of before)if(!objects.has(id))consent.set(id,{id,label})
        write('document')
      }else{
        need(type==='tool.question-pick'&&all(issue,'candidate').includes(args.choice),'Not a candidate for this question')
        const key=get(ledger.get(args.choice),'key')
        if(operation==='tool.draw-arrow'){
          await delegate(operation,{...params,[get(issue,'missing')]:key})
          write('document')
        }else{
          need(operation==='tool.frame-lookup','Unsupported continuation')
          const result=await delegate(operation,{subject:alias(key),field:params.field})
          const finding=result.find(w=>w.type==='dialog.finding')
          await delegate('tool.dialog-report',{finding:finding.id})
          // Unknown answers may become a separate missing-value question.
          if(get(finding,'status')==='unknown'){
            beginIssue('user','missing','tool.frame-set','value',[subjectArg(key),['field','dialog.predicate',params.field,get(mem.get(params.field),'name')]])
          }
          write('memory')
        }
      }
      change(issue,type==='tool.question-cancel'?'cancelled':'resolved')
    }
    const block=[call,...out]
    for(const row of block){
      need(!mem.has(row.id)&&mem.size<host.workingWires,'Repeated or excessive public result '+row.id)
      mem.set(row.id,row)
    }
    if(custom)checkDeclaredEffect(lib,block,mem,[...writes])
    requested.push(call)
    published.push(...block)
    return block
  }
  function finish(){
    need(!busy&&!ended&&requested.length,'No active request')
    ended=true
    const committed=hasBase?base.finish():conclude(host,s,openState(host,s),customReceipt,requested,published)
    let session=committed.session,graph=openState(host,session)
    // The older API maintains one pending record per domain. Consume it only
    // when the matching new operation actually captured it.
    if(ownPending)graph=changeState(host,graph,'document',{...session,pending:null})
    if(ownWaiting||ownClarify){
      const world={...session.world}
      if(ownWaiting)world.waiting=[]
      if(ownClarify)world.clarification=[]
      graph=changeState(host,graph,'memory',{world})
    }
    session=updateQuestions(host,{...session,current:graph,...readState(host,graph)},[...ledger.values()],published,id=>base.isOrdered?.(id))
    const result={...committed,session,requested,events:published,response:customReceipt?get(customReceipt,'text'):committed.response}
    if(consent.size){
      for(const target of committed.consent?.targets??[])consent.set(target.id,target)
      result.consent={type:'bulk-delete',targets:[...consent.values()]}
    }
    return result
  }
  return {initial,mem,published,inputs:base.inputs,markers:base.markers,state:base.state,finish,
    async step(action){
      need(!ended&&!busy,'Inactive request')
      busy=true
      try{return await execute(action)}catch(error){ended=true;throw error}finally{busy=false}
    }}
}
