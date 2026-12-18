// UI policy for a model proposal. The executor has already evaluated it in a
// private transaction. Only the caller can adopt the new session.
export async function confirmModelReset(before, result, ask=askPage) {
  if(result.error)return result
  const count=before.scene.objects.length+before.scene.bars.length
  const reason=result.calls.find(c=>c.type==='tool.draw-reset'||c.type==='tool.draw-clear'||
    (c.type==='tool.draw-clear-chart'&&before.scene.bars.length))
  const removal=result.calls.find(c=>c.type==='tool.draw-remove'||c.type==='tool.draw-delete'||
    c.type==='tool.draw-many-delete'||c.type==='tool.question-confirm')
  if(!reason&&!removal&&!result.consent)return result
  // Include collateral losses (incident edges and dissolved groups) and
  // objects created then removed inside a single composite transaction.
  const lost=new Map(),kept=new Set(result.session.scene.objects.map(o=>o.id))
  for(const o of result.consent?.targets??[])lost.set(o.id,o)
  for(const o of before.scene.objects)if(!kept.has(o.id))lost.set(o.id,o)
  if(!lost.size&&(!count||!reason)&&!result.consent)return result
  const names=Array.from(lost.values(),o=>{
    const name=String(o.label||o.kind||o.id).replace(/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g,' ')
    return name+' ['+o.id+']'
  })
  const action=reason?.type??removal?.type??'tool.draw-many-delete'
  let approved=false
  if(!result.consent||result.consent.type==='bulk-delete'&&names.length){
    try{approved=await ask(reason?count:lost.size,action,names)===true}catch{}
  }
  if(approved)return result
  const error=(reason?'Diagram reset':'Removal')+' cancelled. The entire request was discarded.'
  const lines=result.apiLines?.filter(s=>s!=='Committed after a correction')
  if(lines)lines.push(error)
  return {error,cancelled:true,changed:false,session:before,calls:result.calls,observations:[],
    response:'',apiLines:lines}
}

function askPage(count,action,names) {
  const {port1,port2}=new MessageChannel()
  return new Promise(resolve=>{
    const done=value=>{port1.close();resolve(value)}
    port1.onmessage=event=>done(event.data===true)
    port1.onmessageerror=()=>done(false)
    try{globalThis.postMessage({type:'confirmDiagramReset',count,action,names,port:port2},[port2])}
    catch{port2.close();done(false)}
  })
}

export function answerReset(data,title) {
  let approve=false
  try{
    const reason=data.action==='tool.draw-clear-chart'?'clearing the bar chart':
      data.action==='tool.draw-clear'?'clearing the entire diagram':
      data.action==='tool.draw-reset'?'resetting the entire diagram to its initial state':'removing the listed objects'
    // Keep each prompt short enough for a browser dialog. Nothing is applied
    // unless the user explicitly agrees to every page of the same proposal.
    const names=data.names??[],pages=Math.max(1,Math.ceil(names.length/6))
    for(let i=0;i<pages;i++){
      const list=names.slice(i*6,i*6+6)
      const targets=list.length?'\n'+list.join('\n')+'\n':' '
      const label=pages>1?' ('+(i+1)+'/'+pages+')':''
      if(globalThis.confirm(title+' proposes '+reason+' ('+data.count+' items).'+targets+
        'Approve this request'+label+'? Cancel keeps everything unchanged.')!==true)return
    }
    approve=true
  }finally{
    data.port.postMessage(approve)
    data.port.close()
  }
}
