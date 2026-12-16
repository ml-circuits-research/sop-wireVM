// Browser implementation of the drawing world. One typed action per policy call.
// A write commits only after rendering and validation. No phrase dispatch in the chat host.
import {loadPolicy,analyse,orderMoves,moveKey} from './drawing-model.mjs'
import {renderChecked} from './drawing-svg.mjs'

const initial=()=>({objects:[],serial:0,revision:0})
const label=s=>s.toLowerCase()
const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
function check(condition,reason){if(!condition)throw Error(reason)}
const keys=Object.keys

function menu(frame,catalog,rules){
  const {objects,messages,found,question}=frame
  const words=new Set(messages.flat().map(x=>x.raw))
  const terms=new Set([...words].map(label))
  const known=objects.filter(o=>o.label&&terms.has(label(o.label)))
  const seen=new Set(objects.map(o=>label(o.label)))
  const names=[...words].filter(w=>!seen.has(label(w)))
  const shades=keys(catalog.colour).filter(w=>terms.has(w))
  const nodes=objects.filter(o=>o.kind==='node')
  const links=objects.filter(o=>o.kind==='edge')
  const candidates=new Map()
  function add(op,args={}){
    if(op!=='stop'&&!same(rules.get(op),keys(args)))throw Error('Invalid arguments for tool.draw-'+op)
    const key=moveKey(op,args)
    candidates.set(key,{op,args,key})
  }
  add('stop')
  if(found==null)for(const query of shades)add('find',{query})
  if(!question)for(const problem of keys(catalog.question))add('ask',{problem})
  for(const a of nodes)for(const b of nodes)if(a!==b)add('arrow',{from:a.id,to:b.id})
  const members=known.filter(o=>o.kind==='node').map(o=>o.id)
  for(const name of names){
    add('node',{name})
    if(members.length>1)add('group',{members,name})
    for(const edge of links)add('set',{target:edge.id,property:'label',value:name})
  }
  for(const obj of known){
    const target=obj.id
    for(const name of names)add('rename',{target,name})
    add('remove',{target})
    if(obj.kind==='group')add('ungroup',{target})
    for(const value of shades){
      add('set',{target,property:'colour',value})
      if(obj.kind!=='edge')add('set',{target,property:'background',value})
    }
    if(obj.kind==='node'){
      for(const l of links)if(l.start!==target)add('redirect',{edge:l.id,to:target})
      for(const value of keys(catalog.size))if(value!==obj.size)add('set',{target,property:'size',value})
      for(const position of keys(catalog.position))if(terms.has(position))add('move',{target,position})
    }
    for(const property of keys(catalog.property)){
      if(property==='size'||property==='colour'||!catalog[property])continue
      for(const value of keys(catalog[property]))if(terms.has(value))add('set',{target,property,value})
    }
  }
  return [...candidates.values()].sort(orderMoves)
}

function edit(previous,c,catalog){
  const scene=structuredClone(previous)
  const {objects}=scene,{op,args:x}=c
  const get=(id,kind)=>{
    const o=objects.find(v=>v.id===id)
    check(o&&(!kind||kind===o.kind),'Missing diagram reference')
    return o
  }
  function validate(name,except){
    check(name&&name.length<=80&&!/[\x00-\x1f\x7f]/.test(name),'Invalid name')
    check(!objects.some(o=>o.id!==except&&label(o.label)===label(name)),'That name is already in use')
  }
  function add(kind,name,values={}){
    if(kind!=='edge'||name)validate(name)
    const obj={id:'obj'+(++scene.serial),kind,label:name,colour:'grey',size:'medium',shape:'rounded',
      style:'solid',background:'',members:[],start:'',end:'',...values}
    objects.push(obj)
    return obj
  }
  let text
  switch(op){
    case 'node':
      add('node',x.name)
      text='Added '+x.name+'.'
      break
    case 'arrow':{
      const a=get(x.from,'node'),b=get(x.to,'node')
      check(a!==b,'Choose different endpoints')
      add('edge','',{start:a.id,end:b.id})
      text=a.label+' → '+b.label+'.'
      break
    }
    case 'redirect':{
      const edge=get(x.edge,'edge'),to=get(x.to,'node')
      check(edge.start!==x.to,'Choose different endpoints')
      edge.end=x.to
      text=get(edge.start).label+' → '+to.label+'.'
      break
    }
    case 'group':{
      const members=x.members.map(k=>get(k,'node'))
      check(members.length>1&&new Set(members).size===members.length,'Choose distinct members')
      check(!objects.some(o=>o.members.some(k=>x.members.includes(k))),'A node is already grouped')
      add('group',x.name,{members:[...x.members].sort()})
      text=x.name+' now contains '+members.map(o=>o.label).join(', ')+'.'
      break
    }
    case 'rename':
      validate(x.name,x.target)
      text='Renamed '+get(x.target).label+' to '+x.name+'.'
      get(x.target).label=x.name
      break
    case 'move':{
      const o=get(x.target,'node'),idx=objects.indexOf(o)
      const ids=objects.flatMap((item,i)=>item.kind==='node'?[i]:[])
      const j=ids[ids.indexOf(idx)+Number(catalog.position[x.position])]
      check(j!=null,'Already at the edge')
      ;[objects[idx],objects[j]]=[objects[j],objects[idx]]
      text='Moved '+o.label+' '+x.position+'.'
      break
    }
    case 'remove':case 'ungroup':{
      const o=get(x.target,op==='ungroup'?'group':null)
      check(!objects.some(v=>v.members.includes(o.id)||v.start===o.id||v.end===o.id),'The object is in use')
      objects.splice(objects.indexOf(o),1)
      text=(op==='remove'?'Removed ':'Ungrouped ')+(o.label||o.kind)+'.'
      break
    }
    case 'set':{
      const o=get(x.target),k=x.property
      if(k==='label')validate(x.value,o.id)
      else check(k in catalog.property&&Object.hasOwn(catalog[k==='background'?'colour':k]??{},x.value),'Invalid value')
      check(!(k==='style'&&o.kind!=='edge'||k==='shape'&&o.kind!=='node'||
        o.kind==='edge'&&!['label','style','colour'].includes(k)),'Incompatible property')
      o[k]=x.value
      text=k==='label'?'The label is now “'+x.value+'”.':(o.label||o.kind)+' · '+k+' = '+x.value+'.'
      break
    }
    default:throw Error('Unknown edit')
  }
  check(!same(previous.objects,objects),'Already set')
  scene.revision++
  return {scene,text}
}

export async function createDrawing(buffer,parse,seed=[],validate){
  const {choose,catalog,rules,speech}=await loadPolicy(buffer,parse)
  const spoken=new Map()
  const acts=[]
  for(const [op,entry] of speech){
    for(const {text,sop} of entry.forms){
      if(!validate?.(text,sop).valid)throw Error('Bad speech reading for '+op)
    }
    acts.push({op,args:{},key:entry.tool+'(source='+op+')'})
  }
  const history=[],future=[]
  let scene,pending=null
  function snapshot(){
    const svg=renderChecked(scene,catalog)
    return {svg,objects:scene.objects,revision:scene.revision,canUndo:!!history.length||!!pending,
            canRedo:!!future.length&&!pending,pending:pending?.question||''}
  }
  function reset(nodes=seed){
    const target=initial()
    for(const [name,colour] of nodes){
      check(colour in catalog.colour,'Unknown initial colour')
      const result=edit(target,{op:'node',args:{name}},catalog)
      Object.assign(target,result.scene)
      target.objects.at(-1).colour=colour
    }
    scene={...target,revision:0}
    history.length=future.length=0
    spoken.clear()
    pending=null
    return snapshot()
  }
  function undo(){
    if(pending)pending=null
    else if(history.length){future.push(scene);scene=history.pop()}
    return snapshot()
  }
  function redo(){
    if(!pending&&future.length){history.push(scene);scene=future.pop()}
    return snapshot()
  }
  function respond(input){
    const terms=analyse(parse(input.join('\n')))
    check(terms.length,'No usable reading. Try a short command.')
    const frame=pending?{...pending,messages:[...pending.messages,terms]}:
      {objects:scene.objects,messages:[terms],question:'',found:null}
    const trace=[]
    function reply(text,status){
      return {text,status,trace,board:snapshot(),sentences:[],output:[],wires:trace.length}
    }
    for(let i=0;i<3;i++){
      const c=choose(frame,menu(frame,catalog,rules).concat(acts))
      const {op,args}=c
      const event={action:c.key,result:''}
      trace.push(event)
      if(speech.has(op)){
        // A social turn does not consume a pending question or the redo history.
        const {forms}=speech.get(op)
        const index=spoken.get(op)??0
        const {sop,text,source}=forms[index]
        spoken.set(op,(index+1)%forms.length)
        event.result=source
        trace.push({action:'tool.say',result:text})
        return {...reply(text,'chat'),sentences:[text],output:[sop]}
      }
      if(op==='find'){
        const matches=scene.objects.filter(o=>label(o.label)===args.query||o.kind==='node'&&o.colour===args.query)
        frame.found=matches.map(o=>o.id)
        event.result=matches.map(o=>o.label).join(', ')||'No match'
        continue
      }
      pending=null
      if(op==='ask'){
        frame.question=args.problem
        pending=frame
        const names=frame.found?.map(id=>scene.objects.find(o=>o.id===id).label)
        event.result=catalog.question[args.problem]+(args.problem==='which'&&names?.length?' '+names.join(' or ')+'?':'')
        return reply(event.result,'question')
      }
      if(op==='stop'){
        event.result='No change'
        return reply('I left the diagram unchanged.','stop')
      }
      try{
        const result=edit(scene,c,catalog)
        renderChecked(result.scene,catalog)
        event.result=result.text
        trace.push({action:'render',result:'SVG'},{action:'check',result:'Valid'})
        history.push(scene)
        future.length=0
        scene=result.scene
        return reply(result.text,'valid')
      }catch(error){
        event.result=error.message
        return reply('No change. '+error.message+'.','refused')
      }
    }
    throw Error('Edit budget exhausted')
  }
  reset()
  return {reset,snapshot,respond,undo,redo}
}
