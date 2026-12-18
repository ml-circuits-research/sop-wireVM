// UI policy for a model proposal. The executor has already evaluated it in a
// private transaction. Only the caller can adopt the new session.
export async function confirmModelReset(before, result, ask=askPage) {
  const count=before.scene.objects.length+before.scene.bars.length
  if(!count||result.error)return result
  const reason=result.calls.find(c=>c.type==='tool.draw-reset'||c.type==='tool.draw-clear'||
    (c.type==='tool.draw-clear-chart'&&before.scene.bars.length))
  const removal=!reason&&result.calls.find(c=>c.type==='tool.draw-remove'||c.type==='tool.draw-delete')
  if(!reason&&!removal)return result
  const kept=removal&&new Set(result.session.scene.objects.map(o=>o.id))
  const lost=removal?before.scene.objects.filter(o=>!kept.has(o.id)):[]
  if(removal&&!lost.length)return result
  const names=lost.slice(0,4).map(o=>String(o.label||o.kind||o.id)
    .replace(/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g,' ').slice(0,64))
  let approved=false
  try{approved=await ask(lost.length||count,(reason||removal).type,names)===true}catch{}
  if(approved)return result
  const error=(removal?'Removal':'Diagram reset')+' cancelled. The entire request was discarded.'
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
    const reason=data.names?.length?'removing '+data.names.join(', ')+(data.count>data.names.length?' and others':''):
      data.action==='tool.draw-clear-chart'?'clearing the bar chart':
      data.action==='tool.draw-clear'?'clearing the entire diagram':'resetting the entire diagram to its initial state'
    approve=globalThis.confirm(title+' proposes '+reason+' ('+data.count+
      ' existing items). Apply this request? Cancel keeps everything unchanged.')===true
  }finally{
    data.port.postMessage(approve)
    data.port.close()
  }
}
