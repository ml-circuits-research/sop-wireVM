// Presentation only. Call after commit and reset consent. A finding is not an
// answer until a real vm.result reports it. Neither API attempts nor the
// executor's private (possibly expanded) call stream are answer sources.
export function committedReplies(result,{get,activeMemory,evidence,catalog}){
  const rows=result.observations
  if(result.error||result.cancelled||!result.session?.current)
    return {text:'',dialogue:[],sources:[]}
  const linkedAsk=w=>w.type==='draw.result'&&get(w,'status')==='question'&&
    rows.some(c=>c.id===get(w,'by')&&c.type==='tool.question-link')
  if(!rows.some(w=>w.type==='vm.result'||linkedAsk(w)))
    return {text:result.response,dialogue:[],sources:evidence(result)}

  // A write publishes its finding and receipt together. A report can instead
  // point at ANY earlier finding, even after another answer or a correction.
  const wires=new Map(catalog.map(w=>[w.id,w])),produced=new Map(),answers=[]
  let call,lastDrawing,lastAsk
  for(const w of rows){
    wires.set(w.id,w)
    if(w.type.startsWith('tool.'))call=w
    if(w.type==='dialog.finding')produced.set(call.id,w)
    if(w.type==='draw.result'||w.type==='draw.outcome'&&call.type==='tool.draw-find')
      lastDrawing=call
    if(w.type!=='vm.result'&&!linkedAsk(w))continue
    const by=wires.get(get(w,'by'))
    const finding=wires.get(get(by,'finding'))??produced.get(by.id)
    if(by.type==='tool.dialog-ask')lastAsk=by
    answers.push({by,finding,receipt:w})
    lastDrawing=undefined
  }

  // Validate receipts against the same final active-claim projection used
  // by the VM. Keep different fields and different subjects independent.
  const active=activeMemory(result.session)
  const key=(subject,field)=>JSON.stringify([subject,field])
  const slot=w=>key(get(w,'subject'),get(w,'field'))
  const claims=new Map()
  for(const w of active)if(w.type==='dialog.claim'){
    const entity=result.session.current.get(get(w,'subject'))
    claims.set(key(get(entity,'key'),get(w,'field')),w)
  }
  const writes=new Map()
  for(const {by,finding} of answers)if(finding&&produced.get(by.id)===finding&&
    by.type!=='tool.question-user'&&by.type!=='tool.question-pick')
    writes.set(slot(finding),finding)
  const dialogue=[],sources=[]
  let speech
  for(const {by,finding,receipt} of answers){
    let source='@'+by.id+' '+by.type+' · @'+receipt.id
    const changes=rows.filter(w=>w.type==='questions.change'&&get(w,'by')===by.id)
    if(changes.some(w=>get(w,'status')==='open'&&
      get(result.session.current.get(get(w,'question')),'status')!=='open'))continue
    for(const change of changes)source+=' · @'+get(change,'question')+' '+get(change,'status')
    if(finding){
      const id=slot(finding),latest=writes.get(id),claim=claims.get(id)
      if(latest&&rows.indexOf(finding)<rows.indexOf(latest)){
        // An internally valid earlier answer may have become stale, including
        // an unknown or yes/no answer. Never replace it with inferred text.
        if(!claim||get(claim,'turn')!==get(finding,'turn')||
          get(claim,'value')!==get(finding,'content')||get(claim,'polarity')!=='positive')continue
      }
      const turn=get(finding,'turn')
      source+=' · Session · @'+finding.id+' · '+get(finding,'subject')+' · '+get(finding,'field')+
        ' · '+get(finding,'status')+(turn!==''?' · stored turn '+turn:'')
    }else if(get(by,'choice'))source+=' · Reply catalogue · '+get(by,'choice')
    else if(by.type==='tool.dialog-ask'){
      if(by!==lastAsk||!active.some(w=>w.type==='dialog.question'))continue
    }else{
      // A conflict prompt or a repeated write may have no finding of its
      // own. Follow the declared address to suppress already resolved prompts.
      const address=wires.get(get(by,'address'))??by
      const subject=wires.get(get(address,'subject')),field=wires.get(get(address,'field'))
      if(subject&&field){
        const latest=writes.get(key(get(subject,'key'),get(field,'name')))
        if(latest&&rows.indexOf(latest)>rows.indexOf(by))continue
      }
    }
    if(get(receipt,'utterance'))speech=get(receipt,'text')
    dialogue.push(get(receipt,'text'))
    sources.push(source)
  }
  const lines=dialogue.slice()
  // Keep the app's existing final board message for mixed requests.
  if(lastDrawing){
    lines.push(result.response)
    sources.push('@'+lastDrawing.id+' · Drawing · '+lastDrawing.type)
  }
  return {text:lines.join('\n'),dialogue,speech,
    sources:sources.map((s,i)=>sources.length>1?'Answer '+(i+1)+' · '+s:s)}
}
