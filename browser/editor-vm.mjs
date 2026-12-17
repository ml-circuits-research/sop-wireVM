// Transactional tool executor. Never expose the proposed calls or their results to an earlier decision.
import {wire,str,atom,ref,get,all,object,turn,perception,reading,serialize} from './editor-wires.mjs'
import {edit,lookup,requireThat as check} from './editor-scene.mjs'
import {render,verifyImage} from './editor-svg.mjs'
import {emptyWorld,perform} from './editor-dialogue.mjs'
import {checkEffect,checkMenu,checkLinks} from './tool-contract.mjs'
const lower=s=>s.toLowerCase()
// Records can come back from a snapshot with another field order. Arrays stay ordered.
const same=(a,b)=>a===b||Boolean(a&&b&&typeof a==='object'&&typeof b==='object'&&
  Array.isArray(a)===Array.isArray(b)&&Object.keys(a).length===Object.keys(b).length&&
  Object.keys(a).every(k=>Object.hasOwn(b,k)&&same(a[k],b[k])))
import {handle,view,question,activeMemory,bar,clock,openState,changeState,readState} from './editor-state.mjs'
export function context(c,s){
  const state=[wire('rev','draw.revision',atom('number',s.scene.revision))]
  for(const o of s.scene.objects)state.push(handle(o),view(c,'view.'+o.id,o,'rev'))
  if(s.focus)state.push(wire('focus','draw.focus',ref('object',s.focus)))
  state.push(wire('history','draw.history',atom('undo',s.back.length),atom('redo',s.forward.length),str('last',s.last)))
  if(s.pending)state.push(question('pending',s.pending))
  s.scene.bars.forEach((entry,i)=>state.push(bar('bar'+i,entry)))
  const current=s.current??openState(c,s)
  state.push(...current.select('draw.layout'),...activeMemory({current}))
  return state
}
// Every changed object must publish a complete, linked observation immediately.
export function verifyEdits(c,before,after,results,revision){
  const changes=after.objects.filter(o=>!before.objects.some(q=>same(o,q)))
  const published=results.filter(w=>w.type==='draw.view')
  check(changes.length===published.length,'Incomplete or unexpected drawing view')
  for(const o of changes){
    const event=published.find(w=>get(w,'object')===o.id)
    check(event&&same(event,view(c,event.id,o,revision)),'Observation differs from the edit')
    if(!before.objects.some(q=>q.id===o.id))check(results.some(w=>same(w,handle(o))),'Missing object handle')
  }
}
function describe(o){
  return o.kind==='node'?o.label+' ('+o.shape+', '+o.colour+', '+o.size+', x='+o.x+', y='+o.y+')':o.kind+' '+(o.label||o.id)
}
function direction(s,op){
  const stack=op==='undo'?s.back:s.forward
  check(op==='reset'||stack.length,'Empty history')
  const [target,focus]=op==='reset'?[s.initial,'']:stack.at(-1)
  return [{...target,serial:Math.max(s.scene.serial,target.serial),revision:s.scene.revision+1},focus]
}
function stacks(s,op,changed){
  const last=[s.scene,s.focus]
  if(op==='undo')return {back:s.back.slice(0,-1),forward:[...s.forward,last]}
  if(op==='redo')return {forward:s.forward.slice(0,-1),back:[...s.back,last]}
  return changed?{back:[...s.back,last],forward:[]}:{}
}
export function control(s,op){
  if(op==='undo'&&s.pending)return {...s,current:undefined,pending:null}
  const [scene,focus]=direction(s,op)
  return {...s,current:undefined,...stacks(s,op,true),scene,focus,pending:null,last:op+'.'}
}
export function parseProgram(program){
  const calls=[]
  for(const tok of program.trim().split(/\s+/)){
    if(tok[0]==='@'){
      check(tok==='@t'+(calls.length+1),'Unexpected call ID')
      calls.push({args:Object.create(null)})
    }else{
      const current=calls.at(-1)
      check(current,'Expected SOP calls')
      if(!current.type){
        check(/^tool\.[a-z-]+$/.test(tok),'Invalid tool type')
        current.type=tok
      }else{
        const parts=/^([a-z]+)=\$([A-Za-z0-9_.-]+)$/.exec(tok)
        check(parts&&!Object.hasOwn(current.args,parts[1]),'Invalid or repeated argument')
        current.args[parts[1]]=parts[2]
      }
    }
  }
  check(calls.length&&calls.at(-1).type,'Incomplete program')
  return calls
}
export function begin(c,parse,s,sentences,provided=[]){
  checkMenu(c)
  const parent=openState(c,s)
  let graph=parent
  s={...s,...readState(c,graph)}
  const state=context(c,s),inputs=[...perception(c,sentences,s.index),...provided]
  for(const w of provided)check(['vm.value','draw.selection'].includes(w.type)&&get(w,'source')==='user',
    'Controls can only supply current literal values and selections')
  const mem=new Map(),calls=[],events=[]
  for(const w of [...c.public,...state,...inputs]){
    check(!mem.has(w.id),'Duplicate input wire')
    mem.set(w.id,w)
  }
  check(mem.size<c.workingWires,'Input exceeds working memory')
  checkLinks(state,mem)
  checkLinks(inputs,mem)
  const evidence=new Set(inputs.map(w=>w.id))
  let {scene,focus,pending,names}=s
  let world=s.world??emptyWorld()
  let d=0,revision='rev',matches=[],response='',history='',reply='',svg=''
  const id=()=>'d'+(++d)
  const put=w=>{
    check(!mem.has(w.id)&&mem.size<c.workingWires,'Invalid wire identity or board too large')
    events.push(w)
    mem.set(w.id,w)
    return w
  }
  const add=(type,...slots)=>put(wire(id(),'draw.'+type,...slots))
  const item=k=>lookup(scene,k)
  function unpack(key){
    const w=mem.get(key)
    if(w.type==='draw.selection')return all(w,'member')
    if(w.type==='draw.issue')return get(w,'field')
    if(w.type==='vm.value')return get(w,'text')
    return get(w,'id')
  }
  const call=(type,args)=>{
    const w=wire('t'+(calls.length+1),type,...Object.entries(args).map(([k,v])=>ref(k,v)))
    put(w)
    calls.push(w)
    return w.id
  }
  function performStep({type,args}){
    const previous={scene,focus,pending,world,names}
    const i=c.ops.indexOf(type)
    check(i>0&&calls.length<c.limit,'Unknown tool or too many calls')
    check(same(Object.keys(args).sort(),[...c.slots[i]].sort()),'Wrong arguments')
    const a=Object.create(null)
    for(const [k,v] of Object.entries(args)){
      const w=mem.get(v),target=c.types[i][k]
      check(w&&(w.type===target||target==='draw.object'&&object(w)),'Missing or incompatible reference '+v)
      if(k==='distance')check(evidence.has(v),'Distance needs explicit evidence')
      if(object(w))item(v)
      if(w.type==='draw.revision')check(v===revision,'Stale revision')
      if(w.type==='channel.turn')check(v==='user','Wrong turn')
      if(k!=='revision')a[k]=unpack(v)
    }
    const from=events.length
    const by=call(type,args)
    let op=type.slice(type.indexOf('-')+1)
    if(op==='complete-link'){
      check(pending,'No open link')
      const [field,anchor,ids]=pending
      check((field==='from'||field==='to')&&anchor,'Missing direction or anchor')
      check(ids.length<2||ids.includes(a.choice),'Not one of the proposed nodes')
      a[field]=a.choice
      a[field==='from'?'to':'from']=anchor
      delete a.choice
      op='arrow'
    }
    function answer(text,status='answer',ids=[],removed=[]){
      check(text,'Empty response')
      response=text
      if(type.startsWith('tool.dialog-'))return put(wire(id(),'vm.result',ref('by',by),atom('status',status),str('text',text)))
      return add('result',ref('by',by),ref('revision',revision),atom('status',status),str('text',text),
                 ...ids.map(k=>ref('object',k)),...removed.map(k=>str('removed',k)))
    }
    if(c.dialogue?.includes(type)){
      const associations=s.associations?.map(w=>[get(graph.get(get(w,'subject')),'key'),get(graph.get(get(w,'parent')),'key'),get(w,'role')])
      const updated=perform({book:c.book,op,args,mem,evidence,id,put,answer,index:s.index,associations},world,names)
      world=updated.world
      names=updated.names
    }else if(op==='help'||op==='examples'){
      const entries=op==='help'?c.book.help:c.book.example
      answer(Object.entries(entries).map(([k,v])=>k+' — '+v.replaceAll('|',' → ')).join(' / '))
    }else if(op==='cancel'){
      pending=null
      answer('I left the drawing unchanged.','unchanged')
    }else if(op==='reply'){
      const entries=c.replies[get(mem.get(args.choice),'group')]
      const entry=entries[Math.floor(s.index/2)%entries.length]
      reply=entry.syntax.replace(/ +(?=@[a-zA-Z0-9_.-]+ syntax\.)/g,'\n')
      for(const w of turn(reading(parse,reply),s.index+1,'assistant')){
        put(wire('reply.'+w.id,w.type,...w.slots.map(([k,t,v])=>t==='ref'?ref(k,'reply.'+v):[k,t,v])))
      }
      answer(entry.text).slots.push(ref('utterance','reply.u'+(s.index+1)))
    }else if(op==='export'){
      svg=render(c,scene)
      add('svg',ref('by',by),ref('revision',revision),str('digest',digest(svg)))
    }else if(op==='all'){
      const list=scene.objects.filter(o=>o.kind==='node')
      check(list.length>=2,'Not enough nodes')
      add('selection',ref('source',by),...list.map(n=>ref('member',n.id)))
    }else if(op==='pair'||op==='include'){
      const list=op==='pair'?[a.first,a.second]:[...a.selection,a.member]
      check(new Set(list).size===list.length,'Select distinct nodes.')
      add('selection',ref('source',by),...list.map(k=>ref('member',k)))
    }else if(op==='find'){
      const query=lower(a.query)
      matches=scene.objects.filter(o=>o.kind==='node'&&(lower(o.label)===query||o.colour===query)).map(o=>o.id)
      response=matches.map(k=>item(k).label).join(', ')||'No match.'
      add('outcome',ref('by',by),ref('revision',revision),atom('status',!matches.length?'missing':matches.length===1?'found':'ambiguous'),
          ...matches.map(k=>ref('object',k)))
    }else if(op==='ask'||op==='ask-link'){
      pending=[a.problem,a.anchor||'',matches]
      put(question(id(),pending))
      const custom=(a.problem==='which'&&matches.length)||(a.anchor&&matches.length>1)
      answer(custom?'Which one, '+matches.map(k=>item(k).label).join(' or ')+'?':c.book.issue[a.problem],'question')
    }else if(op==='select'){
      focus=a.target
      add('focus',ref('object',focus))
      answer('Selected '+describe(item(focus))+'.')
    }else if(op==='count'){
      check(Object.hasOwn(c.book.category,a.kind),'Unknown kind')
      const list=scene.objects.filter(o=>a.kind==='object'||o.kind===a.kind||a.kind==='box'&&o.kind==='node'&&c.book.primitives[o.shape]==='box')
      answer(list.length+'.','answer',list.map(o=>o.id))
    }else if(op==='explain'){
      answer(s.last||'No change yet.')
    }else if(op==='inspect'||op==='inventory'){
      const list=op==='inspect'?[item(a.target)]:scene.objects
      const lines=list.map(o=>{
        let line=describe(o)
        if(o.kind==='edge')line+=' '+item(o.start).label+' → '+item(o.end).label
        else if(o.kind==='group')line+=' ('+o.members.map(k=>item(k).label).join(', ')+')'
        else{
          for(const e of scene.objects)if(e.start===o.id)line+=' → '+item(e.end).label
          for(const e of scene.objects)if(e.end===o.id)line+=' ← '+item(e.start).label
        }
        return line
      })
      if(op==='inventory')for(const [k,v] of scene.bars)lines.push(k+' = '+v)
      answer(lines.join(' / ')||'The board is empty.','answer',list.map(o=>o.id))
    }else{
      check(!history,'Use history commands separately.')
      const old=scene
      if(['undo','redo','reset'].includes(op)){
        check(revision==='rev','History must be first')
        history=op
        ;[scene,focus]=direction(s,op)
      }else{
        if(op==='bar')check(Object.values(args).every(k=>evidence.has(k)),'Bar chart needs explicit values.')
        const newInTurn=op==='set'&&a.property==='shape'&&!s.scene.objects.some(o=>o.id===a.target)
        ;[scene,focus]=edit(c,scene,op,a,newInTurn)
      }
      const removed=old.objects.filter(o=>!scene.objects.some(n=>o.id===n.id)).map(o=>o.id)
      matches=[]
      pending=null
      revision=add('revision',atom('number',scene.revision),ref('by',by)).id
      for(const o of scene.objects){
        if(!mem.has(o.id))put(handle(o))
        if(!old.objects.some(q=>same(q,o)))put(view(c,id(),o,revision))
      }
      if(focus)add('focus',ref('object',focus))
      if(op==='bar')put(bar(id(),[a.label,new Map(scene.bars).get(a.label)]))
      const name=focus?item(focus).label:''
      answer(op+(name?' '+name:'')+'.','changed',focus?[focus]:[],removed)
    }
    const changedDocument=scene!==previous.scene||focus!==previous.focus||pending!==previous.pending
    const changedMemory=world!==previous.world||names!==previous.names
    const results=events.slice(from)
    checkEffect(results,mem,[...(changedDocument?['document']:[]),...(changedMemory?['memory']:[])])
    if(changedDocument){
      if(previous.scene!==scene)verifyEdits(c,previous.scene,scene,results,revision)
      graph=changeState(c,graph,'document',{scene,focus,pending})
      ;({scene,focus,pending}=readState(c,graph))
    }
    if(changedMemory){
      graph=changeState(c,graph,'memory',{world,names})
      const state=readState(c,graph)
      world=state.world??emptyWorld()
      names=state.names
    }
    return results
  }
  function performPreview(revisionID){
    check(revisionID===revision,'Stale revision')
    const by=call('tool.draw-render',{revision})
    svg=render(c,scene)
    add('svg',ref('by',by),ref('revision',revision),str('digest',digest(svg)))
  }
  function performVerify(key){
    const image=events.at(-1)
    check(image?.id===key&&image.type==='draw.svg'&&get(image,'revision')===revision&&get(image,'digest')===digest(svg),'Stale SVG')
    verifyImage(c,scene,svg)
    const by=call('tool.draw-check',{image:image.id})
    add('outcome',ref('by',by),ref('revision',revision),atom('status','valid'))
    if(!response)response='SVG ready.'
  }
  function performFinish(){
    check(calls.length,'Empty plan')
    const requested=calls.slice()
    const changed=revision!=='rev',exporting=calls.at(-1).type==='tool.draw-export'
    if((changed||exporting)&&calls.at(-1).type!=='tool.draw-check'){
      if(!exporting)preview(revision)
      verify(events.at(-1).id)
    }
    const lastWire=events.at(-1)
    check(response&&get(lastWire,'by')===calls.at(-1).id,'Unfinished program')
    call('tool.halt',{answer:lastWire.id})
    checkEffect(events.slice(-1),mem,['clock'])
    const last=changed?events.filter(w=>w.type==='draw.result'&&get(w,'status')==='changed').map(w=>get(w,'text')).join(' '):s.last
    const session={...s,...stacks(s,history,changed),scene,focus,pending,names,last,index:s.index+2}
    session.current=graph.replace('clock',[clock(session)])
    session.world=world
    return {session,requested,calls,events,changed,response,reply,svg}
  }
  // On a failed call, discard its unpublished wires and invalidate this transaction.
  // A caller can start another one on the same immutable parent.
  let aborted=false,finished=false
  const guarded=(fn,host=false)=>(...args)=>{
    check(!aborted&&!finished,'Transaction has ended')
    const n=events.length,m=calls.length
    try{
      const result=fn(...args)
      if(host)checkEffect(events.slice(n),mem)
      if(fn===performFinish)finished=true
      return result
    }catch(error){
      aborted=true
      graph=parent
      for(const w of events.splice(n))mem.delete(w.id)
      calls.length=m
      throw error
    }
  }
  const step=guarded(performStep),preview=guarded(performPreview,true),verify=guarded(performVerify,true),finish=guarded(performFinish)
  return {state,inputs,step,finish,events,calls,preview,verify,get circuit(){return graph},
    get projection(){check(!aborted,'Transaction has ended');return {scene,focus,pending,names,world,revision,response,reply,svg}}}
}
import {sha256} from './drawing-hashes.mjs'
const encoder=new TextEncoder()
const digest=svg=>Array.from(sha256(encoder.encode(svg)),b=>b.toString(16).padStart(2,'0')).join('')
export const program=calls=>calls.map(serialize).join('\n')
