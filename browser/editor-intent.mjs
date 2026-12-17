import L from './gesture-profile.mjs'
import {dimensions} from './editor-scene.mjs'

const article=word=>(/^[aeiou]/i.test(word)?L.an:L.a)+word
const pixels=d=>Math.abs(d)+L.pixel+(Math.abs(d)===1?'':L.plural)
function offsets(dx,dy){
  return [dx&&pixels(dx)+(dx>0?L.toTheRight:L.toTheLeft),dy&&pixels(dy)+(dy>0?L.down:L.up)].filter(Boolean).join(L.and)
}
function side(angle){
  const i=Math.round(angle/45)
  const near=L.sides[i]
  const delta=angle-i*45
  return Math.abs(delta)<3?L.the+near:Math.abs(delta)+L.degrees+(delta>0?L.clockwise:L.counterclockwise)+L.fromThe+near
}
function reshape(name,f,o,grip){
  const [w,h]=o.extent,dw=f.width-w,dh=f.height-h
  const changes=[dw&&pixels(dw)+(dw>0?L.wider:L.narrower),dh&&pixels(dh)+(dh>0?L.taller:L.shorter)].filter(Boolean)
  const anchor=L.anchors[grip]
  return changes.length?L.make+name+' '+changes.join(L.and)+(anchor?L.keepingThe+anchor+L.inPlace:''):
    L.keep+name+L.atItsCurrentSize
}
function describeBend(name,f,o,gesture,board){
  if(f.route==='auto')return L.removeAllTheBendsFrom+name
  const points=v=>v?v.split(' ').map(p=>p.split(',').map(Number)):[]
  const a=points(o.route),b=points(f.route)
  if(b.length<a.length){
    const i=b.findIndex((p,k)=>p.join()!==a[k].join())
    return L.removeThe+(i<0?L.last:L.number+(i+1))+L.bendIn+name
  }
  const index=Number(gesture.grip?.split('-')[1]??0)
  const to=b[index]
  if(!to)throw Error('Missing bend')
  if(b.length===a.length){
    const [x,y]=a[index]
    return L.move+(a.length===1?L.theBend:L.bend+(index+1))+L.in+name+' '+offsets(to[0]-x,to[1]-y)
  }
  const source=board.objects.find(obj=>obj.id===o.start)
  const dest=board.objects.find(obj=>obj.id===o.end)
  const [x,y]=gesture.origin??[Math.round((source.x+dest.x)/2),Math.round((source.y+dest.y)/2)]
  return L.bendPrefix+name+L.byPulling+(!a.length?L.theLine:L.segment+(index+1))+' '+offsets(to[0]-x,to[1]-y)
}
// A description of a user gesture. Only this string enters the natural language path.
export function intent(board,gesture){
  const {kind,target,fields:f={}}=gesture
  const o=board.objects.find(x=>x.id===target)
  const label=id=>board.objects.find(x=>x.id===id)?.label||id
  const link=o?.kind==='edge'
  const name=link?L.theArrowFrom+label(o.start)+L.to+label(o.end):o?.label
  if(Object.hasOwn(L.simple,kind))return L.simple[kind].replace('{name}',()=>name)
  switch(kind){
    case 'layout': {
      const name=L.layouts[gesture.preset]
      return L.arrangeAllNodesIn+name+(gesture.first?L.with+label(gesture.first)+L.inTheCentre:'')+'.'
    }
    case 'node':return L.add+article(gesture.shape==='rounded'?L.box:gesture.shape)+L.named+gesture.label+'.'
    case 'arrow':return L.connect+name+L.to+label(gesture.to)+'.'
    case 'properties':break
    default:throw Error('Unknown gesture')
  }
  const parts=[]
  if(!link&&(f.x!=null||f.y!=null)&&!(gesture.grip&&f.width!=null)){
    const movement=offsets((f.x??o.x)-o.x,(f.y??o.y)-o.y)
    if(movement)parts.push(L.move+name+' '+movement)
  }
  if(f.width!=null)parts.push(reshape(name,f,o,gesture.grip))
  if(f.shape)parts.push(L.turn+name+L.into+article(f.shape==='rounded'?L.roundedBox:f.shape))
  if(f.colour)parts.push(L.make+name+' '+f.colour)
  if(f.background)parts.push(f.background==='auto'?L.restoreTheOriginalFillOf+name:L.fill+name+L.with+f.background)
  if(f.style)parts.push(L.make+name+' '+f.style)
  if(f.font!=null)parts.push(f.font==='auto'?L.letTheTextIn+name+L.resizeAutomatically:L.setTheTextIn+name+L.to+pixels(f.font))
  if(f.label!=null)parts.push(f.label?(link?L.label+name+L.as:L.rename+name+L.to)+f.label:L.removeTheLabelFrom+name)
  if(f.route==='auto'&&f.tail==='auto'&&f.tip==='auto')parts.push(L.resetThePathAndBothEndsOf+name)
  else{
    if(f.route)parts.push(describeBend(name,f,o,gesture,board))
    for(const [end,k] of [['start','tail'],['end','tip']]){
      if(f[end]==null&&f[k]==null)continue
      const node=label(f[end]??o[end])
      const which=k==='tail'?L.start:L.arrowhead
      if(f[k]==='auto')parts.push(L.letThe+which+L.attachAutomaticallyTo+node)
      else{
        const where=f[k]!=null?side(f[k])+L.of+node:node
        const source=label(o.start),dest=label(o.end)
        if(k==='tail')parts.push(f.start?L.startTheArrowTo+dest+L.at+where+L.insteadOf+source:
          L.moveTheStartOfTheArrowPointingTo+dest+L.to+where)
        else parts.push(f.end?L.pointTheArrowFrom+source+L.at+where+L.insteadOf+dest:
          L.moveTheArrowheadFrom+source+L.to+where)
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
  for(const [id,o] of old)if(!now.has(id))entries.push(L.removed+describe(old,o))
  for(const [id,o] of now){
    const a=old.get(id)
    if(!a){entries.push(L.added+describe(now,o));continue}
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
  if(before.focus!==after.focus)entries.push(L.selection+title(old,before.focus)+' → '+title(now,after.focus))
  if(JSON.stringify(before.scene.bars)!==JSON.stringify(after.scene.bars))entries.push(L.chart+JSON.stringify(after.scene.bars))
  if(JSON.stringify(before.pending)!==JSON.stringify(after.pending))entries.push(after.pending?L.questionAbout+after.pending[0]:L.questionClosed)
  if(JSON.stringify(before.names)!==JSON.stringify(after.names))entries.push(L.namesChanged)
  return entries.join(' · ')
}
export function compareGesture(c,via,before,after,result,reference){
  const direct=via==='direct'
  const effect=diff(c,before,after)||L.noVisibleChange
  const lines=[(direct?L.direct:L.translated)+' · '+(result.program||L.noCalls).split('\n').map(t=>t.split(' ')[1]||'?').join(' → ')]
  if(direct)return {via,lines:[...lines,effect]}
  const expected=reference.error?L.refused+reference.error:diff(c,before,reference.session)||L.noVisibleChange
  const gap=reference.error?L.directEditUnavailable:diff(c,reference.session,after)
  const target=reference.requested?.map(w=>w.type).join(' → ')
  const used=(result.program||'').split('\n').map(t=>t.split(' ')[1]).join(' → ')
  if(target&&target!==used)lines.push(L.directCalls+target)
  const same=!gap&&result.status!=='refused'&&(effect!==L.noVisibleChange||target===used)
  lines.push(L.directPrefix+expected,L.actual+effect,same?L.matchesDirectResult:gap?L.difference+gap:result.status==='refused'?L.theModelRefusedTheEdit:L.differentActionNoVisibleChange)
  return {via,lines,same}
}
