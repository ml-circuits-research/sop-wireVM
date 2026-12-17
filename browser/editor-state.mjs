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
export function bar(id,[k,v]){
  return wire(id,'draw.bar',str('label',k),atom('amount',Number.isInteger(v)?v+'.0':v))
}

function document(c,{scene,focus,pending}){
  const rows=[wire('canvas','draw.canvas',atom('serial',scene.serial),ref('revision','rev')),
    wire('rev','draw.revision',atom('number',scene.revision))]
  for(const o of scene.objects)rows.push(handle(o),view(c,'view.'+o.id,o,'rev',true))
  if(focus)rows.push(wire('focus','draw.focus',ref('object',focus)))
  if(pending)rows.push(question('pending',pending))
  scene.bars.forEach((b,i)=>rows.push(bar('bar'+i,b)))
  if(scene.layout){
    const {axis,order,manual}=scene.layout
    rows.push(wire('layout','draw.layout',str('axis',axis),atom('manual',manual),...order.map(k=>ref('order',k))))
  }
  return rows
}

function drawing(g){
  const canvas=g.one('draw.canvas'),rev=g.one('draw.revision'),serial=+get(canvas,'serial')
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
  const layout=g.one('draw.layout',true)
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
function claims(c,{world=emptyWorld()}){
  const entities=new Map()
  function entity(key){
    if(!entities.has(key)){
      check(key==='user'||key==='assistant','Unknown participant')
      const slots=[str('key',key)]
      entities.set(key,wire(entityID(key),'dialog.entity',...slots))
    }
    return entities.get(key).id
  }
  // Addresses within one turn do not change if a previous turn is absent.
  const counts=new Map()
  for(const [key,parent,role] of world.entities){
    check(/^e[1-9]\d*$/.test(key)&&!entities.has(key)&&role.trim(),'Invalid identity')
    entities.set(key,wire(entityID(key),'dialog.entity',str('key',key),ref('parent',entity(parent)),str('role',role)))
  }
  function claimID(turn){
    const n=counts.get(turn)??0
    counts.set(turn,n+1)
    return 'claim.'+turn+'.'+n
  }
  const rows=world.journal.map(f=>wire(claimID(f.turn),'dialog.claim',ref('subject',entity(f.subject)),ref('speaker',entity(f.speaker)),
    str('category',f.category),str('field',f.field),str('value',f.value),atom('turn',f.turn),atom('polarity',f.positive?'positive':'negative')))
  world.mentions.forEach(([key,field,turn],i)=>rows.push(wire('mention.'+i,'dialog.mention',
    ref('subject',entity(key)),str('field',field),atom('turn',turn))))
  if(world.topic)rows.push(wire('topic','dialog.topic',ref('subject',entity(world.topic))))
  if(world.waiting.length){
    const [key,kind,field]=world.waiting
    rows.push(wire('open','dialog.question',ref('subject',entity(key)),str('category',kind),str('field',field)))
  }
  if(world.clarification?.length){
    const [field,keys]=world.clarification
    rows.push(wire('clarification','dialog.clarify',str('field',field),...keys.map(k=>ref('candidate',entity(k)))))
  }
  return [...entities.values(),...rows]
}

// A projection selects existing wires. Only the journal includes superseded
// claims. Keep the subject, speaker, parents and open questions as references.
export function activeMemory(s){
  const graph=s.current
  check(graph instanceof SOPWorldInstance,'Expected a session graph')
  const ledger=graph.select('dialog.claim')
  const wanted=conversationView({journal:ledger.map(w=>({
    id:w.id,subject:get(w,'subject'),field:get(w,'field'),value:get(w,'value'),
    positive:get(w,'polarity')==='positive'
  }))}).facts.values()
  const activeIDs=new Set(Array.from(wanted,f=>f.id))
  return [...graph].filter(w=>profile.scopes.memory.includes(w.type)&&
    (w.type!=='dialog.claim'||activeIDs.has(w.id)))
}

function conversation(c,g){
  const key=id=>get(g.get(id,'dialog.entity'),'key'),subject=w=>key(get(w,'subject'))
  const world=emptyWorld(),seen=new Set()
  for(const w of g.select('dialog.entity')){
    const v=key(w.id),parent=get(w,'parent'),role=get(w,'role')
    check(v&&w.id===entityID(v)&&!seen.has(v),'Bad entity identity')
    if(v==='user'||v==='assistant')check(!parent&&!role,'Invalid participant')
    else{
      check(/^e[1-9]\d*$/.test(v)&&parent&&seen.has(key(parent))&&role.trim(),'Bad parent or role')
      world.entities.push([v,key(parent),role])
    }
    seen.add(v)
  }
  world.journal=g.select('dialog.claim').map(w=>({subject:subject(w),speaker:key(get(w,'speaker')),
    value:get(w,'value'),field:get(w,'field'),category:get(w,'category'),positive:get(w,'polarity')==='positive',turn:+get(w,'turn')}))
  check(world.journal.every(f=>f.speaker==='user'||f.speaker==='assistant'),'Invalid speaker')
  world.mentions=g.select('dialog.mention').map(w=>[subject(w),get(w,'field'),+get(w,'turn')])
  check(new Set(world.mentions.map(([k])=>k)).size===world.mentions.length,'Repeated mention')
  const t=g.one('dialog.topic',true),q=g.one('dialog.question',true),a=g.one('dialog.clarify',true)
  if(t)world.topic=subject(t)
  if(q)world.waiting=[subject(q),get(q,'category'),get(q,'field')]
  if(a)world.clarification=[get(a,'field'),all(a,'candidate').map(key)]
  const names=[...conversationView(world).facts.values()].filter(f=>f.field==='name'&&f.positive).map(f=>[f.subject,f.value,f.turn])
  if(c.sessionProfile){
    const associations=g.select('frames.role')
    const keys=new Set(world.entities.map(row=>JSON.stringify(row)))
    for(const w of associations){
      const tuple=[subject(w),key(get(w,'parent')),get(w,'role')]
      const [id,parent,role]=tuple
      check(id!==parent&&world.entities.some(([k])=>k===id)&&role.trim()&&role===role.toLowerCase()&&
        key(get(w,'speaker'))==='user'&&!keys.has(JSON.stringify(tuple)),'Invalid secondary role')
      keys.add(JSON.stringify(tuple))
    }
    return {world,names,associations}
  }
  return {world,names}
}

export const clock=s=>wire('clock','host.clock',atom('turn',s.index),atom('version','one'),str('last',s.last))
export function openState(c,s){
  if(s.current instanceof SOPWorldInstance)return s.current
  return new SOPWorldInstance(c.sessionProfile??profile,[clock(s),...document(c,s),...claims(c,s),...(s.associations??[])])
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
    rows.push(wire(prefix+'frame','host.checkpoint',atom('stack',stack),...frame.map(w=>ref('member',w.id))),...frame)
  }
  save('initial',s.initial,'')
  for(const frame of s.back)save('undo',...frame)
  for(const frame of s.forward)save('redo',...frame)
  return new SOPWorldInstance(c.sessionProfile??profile,rows).toSOP()
}

export function restore(c,text){
  const allState=SOPWorldInstance.fromSOP(c.sessionProfile??profile,text),frames=new Set(),stacks={initial:[],undo:[],redo:[]}
  for(const w of allState.select('host.checkpoint')){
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
  const graph=new SOPWorldInstance(c.sessionProfile??profile,[...allState].filter(w=>!frames.has(w.id)))
  const h=graph.one('host.clock'),index=+get(h,'turn'),last=get(h,'last')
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
  check(!s.associations?.some(w=>+get(w,'turn')>=index),'Future association')
  return {...s,current:graph}
}
