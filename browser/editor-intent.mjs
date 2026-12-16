import {dimensions} from './editor-scene.mjs'

const article=word=>(/^[aeiou]/i.test(word)?'an ':'a ')+word
const pixels=d=>Math.abs(d)+' pixel'+(Math.abs(d)===1?'':'s')
function offsets(dx,dy){
  return [dx&&pixels(dx)+(dx>0?' to the right':' to the left'),dy&&pixels(dy)+(dy>0?' down':' up')].filter(Boolean).join(' and ')
}
function side(angle){
  const i=Math.round(angle/45)
  const near=['right side','bottom right','bottom','bottom left','left side','top left','top','top right','right side'][i]
  const delta=angle-i*45
  return Math.abs(delta)<3?'the '+near:Math.abs(delta)+' degrees '+(delta>0?'clockwise':'counterclockwise')+' from the '+near
}
function reshape(name,f,o,grip){
  const [w,h]=o.extent,dw=f.width-w,dh=f.height-h
  const changes=[dw&&pixels(dw)+(dw>0?' wider':' narrower'),dh&&pixels(dh)+(dh>0?' taller':' shorter')].filter(Boolean)
  const fixed={nw:'bottom right corner',n:'bottom edge',ne:'bottom left corner',e:'left edge',
    se:'top left corner',s:'top edge',sw:'top right corner',w:'right edge'}
  const anchor=fixed[grip]
  return changes.length?'Make '+name+' '+changes.join(' and ')+(anchor?', keeping the '+anchor+' in place':''):
    'Keep '+name+' at its current size'
}
function describeBend(name,f,o,gesture,board){
  if(f.route==='auto')return 'Remove all the bends from '+name
  const points=v=>v?v.split(' ').map(p=>p.split(',').map(Number)):[]
  const a=points(o.route),b=points(f.route)
  if(b.length<a.length){
    const i=b.findIndex((p,k)=>p.join()!==a[k].join())
    return 'Remove the '+(i<0?'last':'number '+(i+1))+' bend in '+name
  }
  const index=Number(gesture.grip?.split('-')[1]??0)
  const to=b[index]
  if(!to)throw Error('Missing bend')
  if(b.length===a.length){
    const [x,y]=a[index]
    return 'Move '+(a.length===1?'the bend':'bend '+(index+1))+' in '+name+' '+offsets(to[0]-x,to[1]-y)
  }
  const source=board.objects.find(obj=>obj.id===o.start)
  const dest=board.objects.find(obj=>obj.id===o.end)
  const [x,y]=gesture.origin??[Math.round((source.x+dest.x)/2),Math.round((source.y+dest.y)/2)]
  return 'Bend '+name+' by pulling '+(!a.length?'the line':'segment '+(index+1))+' '+offsets(to[0]-x,to[1]-y)
}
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
    case 'node':return 'Add '+article(gesture.shape==='rounded'?'box':gesture.shape)+' named '+gesture.label+'.'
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
  if(!link&&(f.x!=null||f.y!=null)&&!(gesture.grip&&f.width!=null)){
    const movement=offsets((f.x??o.x)-o.x,(f.y??o.y)-o.y)
    if(movement)parts.push('Move '+name+' '+movement)
  }
  if(f.width!=null)parts.push(reshape(name,f,o,gesture.grip))
  if(f.shape)parts.push('Turn '+name+' into '+article(f.shape==='rounded'?'rounded box':f.shape))
  if(f.colour)parts.push('Make '+name+' '+f.colour)
  if(f.background)parts.push(f.background==='auto'?'Restore the original fill of '+name:'Fill '+name+' with '+f.background)
  if(f.style)parts.push('Make '+name+' '+f.style)
  if(f.font!=null)parts.push(f.font==='auto'?'Let the text in '+name+' resize automatically':'Set the text in '+name+' to '+pixels(f.font))
  if(f.label!=null)parts.push(f.label?(link?'Label '+name+' as ':'Rename '+name+' to ')+f.label:'Remove the label from '+name)
  if(f.route==='auto'&&f.tail==='auto'&&f.tip==='auto')parts.push('Reset the path and both ends of '+name)
  else{
    if(f.route)parts.push(describeBend(name,f,o,gesture,board))
    for(const [end,k] of [['start','tail'],['end','tip']]){
      if(f[end]==null&&f[k]==null)continue
      const node=label(f[end]??o[end])
      const which=k==='tail'?'start':'arrowhead'
      if(f[k]==='auto')parts.push('Let the '+which+' attach automatically to '+node)
      else{
        const where=f[k]!=null?side(f[k])+' of '+node:node
        const source=label(o.start),dest=label(o.end)
        if(k==='tail')parts.push(f.start?'Start the arrow to '+dest+' at '+where+' instead of '+source:
          'Move the start of the arrow pointing to '+dest+' to '+where)
        else parts.push(f.end?'Point the arrow from '+source+' at '+where+' instead of '+dest:
          'Move the arrowhead from '+source+' to '+where)
      }
    }
  }
  return parts.join('. ')+'.'
}

const signed=n=>n>0?'+'+n:String(n)
function diff(c,before,after){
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
    if(o.kind==='node'){
      const from=dimensions(c,a),to=dimensions(c,o)
      for(const [i,k] of ['width','height','font'].entries()){
        if(from[i]!==to[i]||a[k]!==o[k])list.push(k+' '+from[i]+(a[k]?'':' auto')+' → '+to[i]+(o[k]?'':' auto')+' [Δ '+signed(to[i]-from[i])+']')
      }
    }
    for(const k of ['label','shape','colour','background','size','style','start','end','members','tail','tip','route']){
      if(JSON.stringify(a[k])===JSON.stringify(o[k]))continue
      const val=(map,v)=>k==='start'||k==='end'?title(map,v):k==='members'?v.map(id=>title(map,id)).join(', '):v===0?0:v||(k==='label'?'none':'auto')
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
export function compareGesture(c,via,before,after,result,reference){
  const direct=via==='direct'
  const effect=diff(c,before,after)||'No visible change'
  const lines=[(direct?'Direct':'Translated')+' · '+(result.program||'No calls').split('\n').map(t=>t.split(' ')[1]||'?').join(' → ')]
  if(direct)return {via,lines:[...lines,effect]}
  const expected=reference.error?'Refused · '+reference.error:diff(c,before,reference.session)||'No visible change'
  const gap=reference.error?'Direct edit unavailable':diff(c,reference.session,after)
  const target=reference.requested?.map(w=>w.type).join(' → ')
  const used=(result.program||'').split('\n').map(t=>t.split(' ')[1]).join(' → ')
  if(target&&target!==used)lines.push('Direct calls · '+target)
  const same=!gap&&result.status!=='refused'&&(effect!=='No visible change'||target===used)
  lines.push('Direct · '+expected,'Actual · '+effect,same?'Matches direct result':gap?'Difference · '+gap:result.status==='refused'?'The model refused the edit.':'Different action, no visible change.')
  return {via,lines,same}
}
