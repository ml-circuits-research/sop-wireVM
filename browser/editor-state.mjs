// Durable SOP codec shared by direct actions and both policy input representations.
import {wire,atom,str,ref,get,all,object} from './editor-wires.mjs'
import {emptyWorld,view as conversationView} from './editor-dialogue.mjs'
import {requireThat as check,layouts,dimensions} from './editor-scene.mjs'
import {render,verifyImage} from './editor-svg.mjs'
import {SOPWorldInstance} from './sop-world-instance.mjs'
import profile from './state-profile.mjs'

export const handle=o=>wire(o.id,'draw.'+o.kind,str('id',o.id),str('label',o.label))
export function view(c,id,o,rev,stored=false){
  const [w,h]=stored?[o.width,o.height]:o.kind==='node'?dimensions(c,o):[0,0]
  const props=Object.keys(c.cat.property).filter(k=>k!=='label').map(k=>str(k==='background'?'fill':k,o[k]))
  return wire(id,'draw.view',ref('object',o.id),ref('revision',rev),str('label',o.label),...props,
    atom('x',o.x),atom('y',o.y),atom('width',w),atom('height',h),
    ...(o.font?[atom('font',o.font)]:[]),
    ...(o.tail!=null?[atom('tail',o.tail)]:[]),...(o.tip!=null?[atom('tip',o.tip)]:[]),
    ...(o.route?[str('route',o.route)]:[]),
    ...(o.kind==='edge'?[ref('from',o.start),ref('to',o.end)]:[]),...o.members.map(k=>ref('member',k)))
}
export function question(id,[field,anchor,ids]){
  return wire(id,'draw.pending',str('field',field),...(anchor?[ref('anchor',anchor)]:[]),...ids.map(k=>ref('candidate',k)))
}
export function memory(id,[owner,value,n]){
  return wire(id,'dialog.memory',str('owner',owner),str('value',value),atom('turn',n))
}
export function bar(id,[k,v]){
  return wire(id,'draw.bar',str('label',k),atom('amount',Number.isInteger(v)?v+'.0':v))
}

function document(c,{scene,focus,pending}){
  const rows=[wire('canvas','state.canvas',atom('serial',scene.serial),ref('revision','rev')),
    wire('rev','draw.revision',atom('number',scene.revision))]
  for(const o of scene.objects)rows.push(handle(o),view(c,'view.'+o.id,o,'rev',true))
  if(focus)rows.push(wire('focus','draw.focus',ref('object',focus)))
  if(pending)rows.push(question('pending',pending))
  scene.bars.forEach((b,i)=>rows.push(bar('bar'+i,b)))
  if(scene.layout){
    const {axis,order,manual}=scene.layout
    rows.push(wire('layout','state.layout',str('axis',axis),atom('manual',manual),...order.map(k=>ref('order',k))))
  }
  return rows
}

function drawing(g){
  const canvas=g.one('state.canvas'),rev=g.one('draw.revision'),serial=+get(canvas,'serial')
  const keys=new Set()
  const objects=g.select('draw.view').map(w=>{
    const o=g.get(get(w,'object'),'draw.object'),id=o.id,kind=o.type.slice(5)
    check(get(w,'revision')===rev.id&&get(o,'id')===id&&!keys.has(id)&&get(o,'label')===get(w,'label'),'Stale view')
    check(/^obj[1-9]\d*$/.test(id)&&+id.slice(3)<=serial,'Invalid serial')
    keys.add(id)
    const start=get(w,'from'),end=get(w,'to')
    check(kind==='edge'?start&&end&&start!==end:!start&&!end,'Bad endpoints')
    const values={}
    for(const k of ['x','y','width','height','font','tail','tip']){
      values[k]=get(w,k)===''&&(k==='tail'||k==='tip')?null:+get(w,k)
      check(values[k]===null||Number.isSafeInteger(values[k]),'Invalid geometry')
    }
    check(values.width>=0&&values.height>=0&&values.font>=0,'Invalid size')
    return {id,kind,label:get(w,'label'),colour:get(w,'colour'),background:get(w,'fill'),size:get(w,'size'),
      shape:get(w,'shape'),style:get(w,'style'),members:all(w,'member'),start,end,route:get(w,'route'),...values}
  })
  check(objects.length===[...g].filter(object).length,'Missing view')
  const scene={objects,serial,revision:+get(rev,'number'),bars:g.select('draw.bar').map(w=>[get(w,'label'),+get(w,'amount')])}
  const layout=g.one('state.layout',true)
  if(layout){
    const order=all(layout,'order'),axis=get(layout,'axis')
    check(new Set(order).size===order.length&&layouts.includes(axis),'Invalid layout')
    scene.layout={axis,order,manual:get(layout,'manual')==='true'}
  }
  const f=g.one('draw.focus',true),p=g.one('draw.pending',true)
  return {scene,focus:f?get(f,'object'):'',pending:p?[get(p,'field'),get(p,'anchor'),all(p,'candidate')]:null}
}

const encoder=new TextEncoder()
const entityID=key=>'entity.'+Array.from(encoder.encode(key),b=>b.toString(16).padStart(2,'0')).join('')
function claims(c,{world=emptyWorld(),names}){
  if(!c.dialogue)return names.map((e,i)=>memory('memory'+i,e))
  const entities=new Map()
  function entity(key){
    if(!entities.has(key)){
      const sep=key.lastIndexOf('/'),slots=[str('key',key)]
      if(sep>=0)slots.push(ref('parent',entity(key.slice(0,sep))),str('role',key.slice(sep+1)))
      entities.set(key,wire(entityID(key),'state.entity',...slots))
    }
    return entities.get(key).id
  }
  // Addresses within one turn do not change if a previous turn is absent.
  const counts=new Map()
  function claimID(turn){
    const n=counts.get(turn)??0
    counts.set(turn,n+1)
    return 'claim.'+turn+'.'+n
  }
  const rows=world.journal.map(f=>wire(claimID(f.turn),'state.claim',ref('subject',entity(f.subject)),ref('speaker',entity(f.speaker)),
    str('category',f.category),str('field',f.field),str('value',f.value),atom('turn',f.turn),atom('polarity',f.positive?'positive':'negative')))
  world.mentions.forEach(([key,field,turn],i)=>rows.push(wire('mention.'+i,'state.mention',
    ref('subject',entity(key)),str('field',field),atom('turn',turn))))
  if(world.topic)rows.push(wire('topic','state.topic',ref('subject',entity(world.topic))))
  if(world.waiting.length){
    const [key,kind,field]=world.waiting
    rows.push(wire('open','state.question',ref('subject',entity(key)),str('category',kind),str('field',field)))
  }
  if(world.clarification?.length){
    const [field,keys]=world.clarification
    rows.push(wire('clarification','state.clarify',str('field',field),...keys.map(k=>ref('candidate',entity(k)))))
  }
  return [...entities.values(),...rows]
}

// A projection selects existing wires. Only the journal includes superseded
// claims. Keep the subject, speaker, parents and open questions as references.
export function activeMemory(s){
  const graph=s.current
  check(graph instanceof SOPWorldInstance,'Expected a session graph')
  const ledger=graph.select('state.claim')
  const wanted=conversationView({journal:ledger.map(w=>({
    id:w.id,subject:get(w,'subject'),field:get(w,'field'),value:get(w,'value'),
    positive:get(w,'polarity')==='positive'
  }))}).facts.values()
  const activeIDs=new Set(Array.from(wanted,f=>f.id))
  return [...graph].filter(w=>profile.scopes.memory.includes(w.type)&&
    (w.type!=='state.claim'||activeIDs.has(w.id)))
}

function conversation(c,g){
  if(!c.dialogue){
    check(![...g].some(w=>profile.scopes.memory.includes(w.type)&&w.type!=='dialog.memory'),'Dialogue disabled')
    return {names:g.select('dialog.memory').map(w=>[get(w,'owner'),get(w,'value'),+get(w,'turn')])}
  }
  check(!g.select('dialog.memory').length,'Legacy memory')
  const key=id=>get(g.get(id,'state.entity'),'key'),subject=w=>key(get(w,'subject'))
  for(const w of g.select('state.entity')){
    const v=key(w.id),sep=v.lastIndexOf('/')
    check(v&&w.id===entityID(v),'Bad entity identity')
    check(sep<0?!get(w,'parent')&&!get(w,'role'):key(get(w,'parent'))===v.slice(0,sep)&&get(w,'role')===v.slice(sep+1)&&get(w,'role'),'Bad parent')
  }
  const world=emptyWorld()
  world.journal=g.select('state.claim').map(w=>({subject:subject(w),speaker:key(get(w,'speaker')),
    value:get(w,'value'),field:get(w,'field'),category:get(w,'category'),positive:get(w,'polarity')==='positive',turn:+get(w,'turn')}))
  world.mentions=g.select('state.mention').map(w=>[subject(w),get(w,'field'),+get(w,'turn')])
  check(new Set(world.mentions.map(([k])=>k)).size===world.mentions.length,'Repeated mention')
  const t=g.one('state.topic',true),q=g.one('state.question',true),a=g.one('state.clarify',true)
  if(t)world.topic=subject(t)
  if(q)world.waiting=[subject(q),get(q,'category'),get(q,'field')]
  if(a)world.clarification=[get(a,'field'),all(a,'candidate').map(key)]
  const names=[...conversationView(world).facts.values()].filter(f=>f.field==='name'&&f.positive).map(f=>[f.subject,f.value,f.turn])
  return {world,names}
}

export const clock=s=>wire('clock','state.clock',atom('turn',s.index),atom('version','one'),str('last',s.last))
export function openState(c,s){
  if(s.current instanceof SOPWorldInstance)return s.current
  return new SOPWorldInstance(profile,[clock(s),...document(c,s),...claims(c,s)])
}
export function changeState(c,graph,domain,projection){
  if(domain==='memory')return graph.replace(domain,claims(c,projection))
  if(domain==='document')return graph.replace(domain,document(c,projection))
  throw Error('Undeclared state scope')
}
export const readState=(c,graph)=>({...drawing(graph),...conversation(c,graph)})
function rename(w,fn){
  return wire(fn(w.id),w.type,...w.slots.map(([k,t,v])=>[k,t,t==='ref'?fn(v):v]))
}

export function dump(c,s){
  const rows=[...openState(c,s)]
  function save(stack,scene,focus){
    const prefix='save'+rows.length+'.'
    const frame=document(c,{scene,focus}).map(w=>rename(w,k=>prefix+k))
    rows.push(wire(prefix+'frame','state.checkpoint',atom('stack',stack),...frame.map(w=>ref('member',w.id))),...frame)
  }
  save('initial',s.initial,'')
  for(const frame of s.back)save('undo',...frame)
  for(const frame of s.forward)save('redo',...frame)
  return new SOPWorldInstance(profile,rows).toSOP()
}

export function restore(c,text){
  const allState=SOPWorldInstance.fromSOP(profile,text),frames=new Set(),stacks={initial:[],undo:[],redo:[]}
  for(const w of allState.select('state.checkpoint')){
    check(w.id.endsWith('.frame'),'Invalid checkpoint')
    frames.add(w.id)
    const prefix=w.id.slice(0,-5),rows=all(w,'member').map(id=>{
      check(id.startsWith(prefix)&&!frames.has(id),'Invalid member')
      frames.add(id)
      const row=allState.get(id)
      check(profile.scopes.document.includes(row.type),'Invalid history type')
      return rename(row,k=>{check(k.startsWith(prefix),'External history reference');return k.slice(prefix.length)})
    })
    const {scene,focus}=drawing(new SOPWorldInstance(profile,rows))
    stacks[get(w,'stack')].push([scene,focus])
  }
  check(stacks.initial.length===1,'Invalid initial state')
  const graph=new SOPWorldInstance(profile,[...allState].filter(w=>!frames.has(w.id)))
  const h=graph.one('state.clock'),index=+get(h,'turn'),last=get(h,'last')
  const s={...readState(c,graph),index,last,initial:stacks.initial[0][0],back:stacks.undo,forward:stacks.redo}
  for(const scene of [s.scene,s.initial,...s.back.map(f=>f[0]),...s.forward.map(f=>f[0])]){
    const ids=new Set()
    for(const o of scene.objects){
      check(Object.hasOwn(c.ink,o.colour)&&(!o.background||Object.hasOwn(c.ink,o.background)),'Invalid colour')
      check(Object.hasOwn(c.book.primitives,o.shape)&&Object.hasOwn(c.book.scale,o.size)&&
        Object.hasOwn(c.cat.style,o.style),'Invalid appearance')
      check(o.kind==='edge'||!(o.tail!=null||o.tip!=null||o.route),'Misplaced connector')
      check(!o.route||/^-?\d+,-?\d+( -?\d+,-?\d+)*$/.test(o.route)&&
        o.route.split(/[ ,]/).every(n=>Number.isSafeInteger(+n)&&Math.abs(+n)<=100000),'Invalid route')
      check([o.tail,o.tip].every(n=>n===null||n>=0&&n<360),'Bad connector angle')
      check(o.kind==='group'?o.members.length>1&&new Set(o.members).size===o.members.length:!o.members.length,'Invalid members')
      if(o.kind==='node')ids.add(o.id)
    }
    if(scene.layout)check(scene.layout.order.length===ids.size&&scene.layout.order.every(id=>ids.has(id)),'Incomplete layout')
    verifyImage(c,scene,render(c,scene))
  }
  check(!s.world?.journal.some(f=>f.turn>=index),'Future assertion')
  check(!s.world?.mentions.some(([, ,turn])=>turn>=index),'Future mention')
  return {...s,current:graph}
}
