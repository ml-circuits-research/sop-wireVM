// A description of a user gesture. Only this string enters the natural language path.
export function intent(board,gesture){
  const {kind,target,fields:f={}}=gesture
  const o=board.objects.find(x=>x.id===target)
  const label=id=>board.objects.find(x=>x.id===id)?.label||id
  const link=o?.kind==='edge'
  const name=link?'the arrow from '+label(o.start)+' to '+label(o.end):o?.label
  switch(kind){
    case 'layout': {
      const name={row:'a row',column:'a column',grid:'a grid',tree:'a top-down tree',
        flow:'a left-to-right flow',ring:'a circle',hub:'a hub-and-spoke layout'}[gesture.preset]
      return 'Arrange all nodes in '+name+(gesture.first?' with '+label(gesture.first)+' in the centre':'')+'.'
    }
    case 'node':return 'Add a '+(gesture.shape==='rounded'?'box':gesture.shape)+' named '+gesture.label+'.'
    case 'arrow':return 'Connect '+name+' to '+label(gesture.to)+'.'
    case 'select':return 'Select '+name+'.'
    case 'reverse':return 'Reverse '+name+'.'
    case 'copy':return 'Copy '+name+'.'
    case 'delete':return 'Delete '+name+'.'
    case 'ungroup':return 'Ungroup '+name+'.'
    case 'undo':return 'Undo.'
    case 'redo':return 'Redo.'
    case 'cancel':return 'Cancel.'
    case 'properties':break
    default:throw Error('Unknown gesture')
  }
  const parts=[]
  if(f.x!=null||f.y!=null)parts.push('Move '+name+' to x '+(f.x??o.x)+' and y '+(f.y??o.y))
  if(f.width!=null)parts.push('Set the width of '+name+' to '+f.width+' and height to '+f.height)
  if(f.shape)parts.push('Change the shape of '+name+' to '+f.shape)
  if(f.colour)parts.push('Make '+name+' '+f.colour)
  if(f.background)parts.push('Set the background of '+name+' to '+f.background)
  if(f.style)parts.push('Make '+name+' '+f.style)
  if(f.font)parts.push('Set the text size of '+name+' to '+(f.font==='auto'?'automatic':f.font+' pixels'))
  if(f.label!=null)parts.push(f.label?(link?'Label '+name+' as ':'Rename '+name+' to ')+f.label:'Remove the label from '+name)
  if(f.start)parts.push('Change the start of '+name+' to '+label(f.start))
  if(f.end)parts.push('Change the end of '+name+' to '+label(f.end))
  return parts.join('. ')+'.'
}

const signed=n=>n>0?'+'+n:String(n)
function diff(before,after){
  const entries=[]
  const old=new Map(before.scene.objects.map(o=>[o.id,o]))
  const now=new Map(after.scene.objects.map(o=>[o.id,o]))
  function title(map,key){
    const o=map.get(key)
    return !o?key||'none':o.kind==='edge'?(o.label?o.label+' ':'')+'('+map.get(o.start)?.label+' → '+map.get(o.end)?.label+')':o.label
  }
  const describe=(map,o)=>title(map,o.id)+(o.kind==='node'?' · '+o.colour+' '+o.shape+' ('+o.x+', '+o.y+')':'')
  for(const [id,o] of old)if(!now.has(id))entries.push('Removed '+describe(old,o))
  for(const [id,o] of now){
    const a=old.get(id)
    if(!a){entries.push('Added '+describe(now,o));continue}
    const list=[]
    if(a.x!==o.x||a.y!==o.y)list.push('('+a.x+', '+a.y+') → ('+o.x+', '+o.y+') [Δx '+signed(o.x-a.x)+', Δy '+signed(o.y-a.y)+']')
    for(const k of ['label','shape','colour','background','size','width','height','font','style','start','end','members']){
      if(JSON.stringify(a[k])===JSON.stringify(o[k]))continue
      const val=(map,v)=>k==='start'||k==='end'?title(map,v):k==='members'?v.map(id=>title(map,id)).join(', '):v||(k==='label'?'none':'auto')
      list.push(k+' '+val(old,a[k])+' → '+val(now,o[k]))
    }
    if(list.length)entries.push(title(old,id)+' · '+list.join(', '))
  }
  if(before.focus!==after.focus)entries.push('Selection '+title(old,before.focus)+' → '+title(now,after.focus))
  if(JSON.stringify(before.scene.bars)!==JSON.stringify(after.scene.bars))entries.push('Chart '+JSON.stringify(after.scene.bars))
  if(JSON.stringify(before.pending)!==JSON.stringify(after.pending))entries.push(after.pending?'Question about '+after.pending[0]:'Question closed')
  if(JSON.stringify(before.names)!==JSON.stringify(after.names))entries.push('Names changed')
  return entries.join(' · ')
}
export function compareGesture(via,before,after,result,reference){
  const direct=via==='direct'
  const effect=diff(before,after)||'No visible change'
  const lines=[(direct?'Direct':'Translated')+' · '+(result.program||'No calls').split('\n').map(t=>t.split(' ')[1]||'?').join(' → ')]
  if(direct)return {via,lines:[...lines,effect]}
  const expected=reference.error?'Refused · '+reference.error:diff(before,reference.session)||'No visible change'
  const gap=reference.error?'Direct edit unavailable':diff(reference.session,after)
  const target=reference.requested?.map(w=>w.type).join(' → ')
  const used=(result.program||'').split('\n').map(t=>t.split(' ')[1]).join(' → ')
  if(target&&target!==used)lines.push('Direct calls · '+target)
  const same=!gap&&result.status!=='refused'&&(effect!=='No visible change'||target===used)
  lines.push('Direct · '+expected,'Actual · '+effect,same?'Matches direct result':gap?'Difference · '+gap:result.status==='refused'?'The model refused the edit.':'Different action, no visible change.')
  return {via,lines,same}
}
