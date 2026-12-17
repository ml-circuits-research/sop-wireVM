import stateSchema from './state-profile.mjs'
// A wire has an id, a type, and ordered slots of the form [key, str|atom|ref, value].
import {hasher} from './editor-network.mjs'
export const str=(k,v)=>[k,'str',v],ref=(k,v)=>[k,'ref',v],atom=(k,v)=>[k,'atom',String(v)]
export const wire=(id,type,...slots)=>({id,type,slots})
export const get=(w,k,d='')=>w.slots.find(s=>s[0]===k)?.[2]??d
export const all=(w,k)=>w.slots.filter(s=>s[0]===k).map(s=>s[2])
export const object=w=>['draw.node','draw.edge','draw.group'].includes(w.type)
export function serialize(w){
  return ['@'+w.id,w.type,...w.slots.map(([k,t,v])=>k+'='+(t==='ref'?'$'+v:t==='str'?JSON.stringify(v):v))].join(' ')
}
const lower=v=>v.toLowerCase()
const sort=(a,b)=>a<b?-1:a>b?1:0
const ascii=new TextEncoder()
export function handle(v){
  return [...ascii.encode(v)].map(n=>{
    const c=String.fromCharCode(n)
    return /[a-z0-9]/i.test(c)?c:'_'+n.toString(16).padStart(2,'0')
  }).join('')
}
export function reading(parse,sop){
  return parse(sop).map(w=>{
    if(!w.type.startsWith('syntax.'))throw Error('Expected syntax.')
    return wire(w.id,w.type,...w.slots.map(([k,v])=>v[0]==='$'?ref(k,v.slice(1)):v[0]==='"'?str(k,JSON.parse(v)):atom(k,v)))
  })
}
export function turn(words,index,speaker){
  const id='u'+index,rename=k=>id+'.'+k
  const sentences=words.map(w=>wire(rename(w.id),w.type,...w.slots.map(([k,t,v])=>t==='ref'?ref(k,rename(v)):[k,t,v])))
  return [wire(id,'dialog.turn',atom('speaker',speaker),atom('listener',speaker==='user'?'assistant':'user'),
    atom('index',index),...sentences.map(w=>ref('member',w.id))),...sentences]
}
export function perception(config,sentences,index){
  const syntax=sentences.flatMap((a,i)=>turn(a,i,'user').slice(1))
  const user=wire('user','dialog.turn',atom('speaker','user'),atom('listener','assistant'),atom('index',index),
    ...syntax.map(w=>ref('member',w.id)))
  const result=[user,...syntax],sources=new Map()
  for(const w of syntax){
    const values=w.slots.filter(s=>s[1]==='str').map(s=>s[2])
    if(config.literalParts){
      for(const field of [...values]){
        for(const word of field.split(/\s+/u)){
          const part=word.replace(/^[.,;:!?()\[\]{}"‘’“”]+|[.,;:!?()\[\]{}"‘’“”]+$/gu,'')
          if(part)values.push(part)
        }
      }
    }
    const {nominal}=config.observations
    const deps=all(w,nominal.parts)
    if(w.type===nominal.type&&deps.length)values.push([...deps,get(w,nominal.head)].join(' '))
    for(const value of values){
      if(!sources.has(value))sources.set(value,new Set())
      sources.get(value).add(w.id)
    }
  }
  for(const value of [...sources.keys()].sort(sort)){
    const ids=[...sources.get(value)],key=handle(value)
    let source=ids[0]
    if(ids.length>1){
      source='evidence.'+key
      result.push(wire(source,'vm.evidence',ref('turn','user'),...ids.map(k=>ref('source',k))))
    }
    result.push(wire('literal.'+key,'vm.value',str('text',value),ref('source',source)))
  }
  for(const k of Object.keys(config.book.issue))result.push(wire('issue.'+k,'draw.issue',ref('source','user'),str('field',k)))
  return result
}
function collect(map,id,value){
  if(!map.has(id))map.set(id,new Set())
  map.get(id).add(value)
}
// Only the order of occurrences inside a wire matters. Do not use the
// position of the word in the message, or the serial number of a wire.
function syntaxSlots(w){
  const total=new Map(),seen=new Map()
  for(const [k] of w.slots)total.set(k,(total.get(k)??0)+1)
  return w.slots.map(([k,t,v])=>{
    const n=(seen.get(k)??0)+1
    seen.set(k,n)
    return [total.get(k)===1?k:k+'['+n+']',t,v]
  })
}
export function occurrences(syntax){
  const words=new Map(syntax.map(w=>[w.id,w])),result=new Map()
  for(const w of syntax){
    const slots=syntaxSlots(w)
    w.slots.forEach(([k,t,v],i)=>{
      if(slots[i][0]===k)return
      const role=w.type+'/'+slots[i][0]+'/'+all(w,k).length
      if(t==='str')collect(result,lower(v),role)
      if(t==='ref')for(const [,type,value] of words.get(v)?.slots??[])
        if(type==='str')collect(result,lower(value),role)
    })
  }
  return result
}
export function syntaxGraph(syntax,spec,ordered=true){
  const {root,relation}=spec
  const outgoing=new Map(),links=new Map(),rows=[]
  for(const w of syntax){
    for(const [k,t,v] of (ordered?syntaxSlots(w):w.slots))if(t==='ref')collect(outgoing,w.id,[k,v])
    if(w.type===relation.type)for(const a of all(w,relation.start))for(const b of all(w,relation.end))
      collect(outgoing,a,[w.type+'/'+lower(get(w,relation.label)),b])
  }
  let count=0
  function visit(id,verb,path,seen){
    if(seen.has(id))return
    if(++count>spec.pathBudget)throw Error('Syntax graph is too large.')
    collect(links,id,[verb,path])
    seen.add(id)
    for(const [role,dest] of outgoing.get(id)??[])visit(dest,verb,path+'/'+role,seen)
    seen.delete(id)
  }
  if(spec.paths)for(const w of syntax)if(w.type===root.type)
    for(const v of all(w,root.field))visit(w.id,lower(v),'',new Set())
  for(const w of syntax){
    for(const [k,t,v] of (ordered?syntaxSlots(w):w.slots))if(t==='str'){
      rows.push([lower(v),w.type+'/'+k,[...links.get(w.id)??[]]])
    }
  }
  return rows
}
function evidenceOf(syntax,pair,ordered,spec){
  const evidence=new Map()
  for(const [value,role,links] of syntaxGraph(syntax,spec,ordered)){
      if(!evidence.has(value))evidence.set(value,new Map())
      const bag=evidence.get(value)
      const insert=entry=>bag.set(entry.toString(),entry)
      insert(pair('mention',role))
      for(const [verb,path] of links){
        insert(pair('path',path))
        insert(pair('verb-path',verb+path))
      }
  }
  return v=>evidence.get(v)?.values()??[]
}
export function represent(config,state,inputs){
  if(state.some(w=>!w.type.startsWith('draw.')&&!stateSchema.scopes.memory.includes(w.type)))
    throw Error('Expected only board and world observations')
  const pair=hasher(config.bins)
  const labels=new Set(),paths=new Map(),properties=new Map(),highlight=new Map()
  const handles=[],types=[],features=[],address=new Map(),history=[]
  const memory=new Map([...config.public,...state,...inputs].map(w=>[w.id,w]))
  const syntax=inputs.filter(w=>w.type.startsWith('syntax.'))
  const ordered=config.orderedRoles===true
  const shapes=new Set(config.shapeFeatures??Object.keys(config.book.shape))
  const evidence=evidenceOf(syntax,pair,ordered,config.observations)
  function register(w){
    if(address.has(w.id))throw Error('Duplicate wire ID')
    address.set(w.id,handles.length)
    handles.push(w.id)
    types.push(Math.max(0,config.classes.indexOf(w.type)))
  }
  config.public.forEach(register)
  for(const w of state){
    if(object(w))labels.add(lower(get(w,'label')))
    if(w.type==='draw.view')collect(properties,get(w,'object'),w)
    if(w.type==='draw.pending'||w.type==='draw.focus')
      for(const [k,t,v] of w.slots)if(t==='ref')collect(highlight,v,w.type+'/'+k)
  }
  for(const w of inputs)for(const [k,t,v] of w.slots)if(t==='ref')collect(paths,v,w.type+'/'+k)
  function abstract(v){
    if(labels.has(v))return '$object'
    if(Object.hasOwn(config.ink,v))return '$colour'
    if(shapes.has(v))return '$shape'
    return /^[+-]?\p{Decimal_Number}+$/u.test(v)?'$number':v
  }
  function append(w,source){
    register(w)
    const f=[pair('type',w.type),pair('source',source)]
    for(const k of paths.get(w.id)??[])f.push(pair('incoming',k))
    for(const k of highlight.get(w.id)??[])f.push(pair('marked',k))
    const slots=ordered&&w.type.startsWith('syntax.')?syntaxSlots(w):w.slots
    for(const [name,t,value] of slots){
      const role=w.type+'/'+name
      if(t==='ref'){
        const target=memory.get(value),index=address.get(value)
        if(!target)throw Error('Missing reference '+value)
        f.push(pair(role,target.type))
        if(target.type==='vm.value')f.push(pair(role,lower(get(target,'text'))))
        if(object(target))for(const item of evidence(lower(get(target,'label'))))f.push(pair(role+'/binding',String(item[2])))
        if(index<config.public.length)f.push(pair(role,value))
        else if(index!=null)f.push(pair(role+'/distance',String(handles.length-1-index)))
      }else{
        const v=lower(value)
        f.push(pair(role,v))
        if(w.type.startsWith('syntax.')){
          f.push(pair('word',v))
          if(config.observations.classes)f.push(pair('abstract/'+name,abstract(v)))
        }
        if(w.type==='vm.value'||object(w)&&name==='label'){
          if(config.observations.classes)f.push(pair('class',abstract(v)))
          f.push(...evidence(v))
        }
      }
    }
    for(const view of properties.get(w.id)??[]){
      if(config.version>=2)for(const [k,t,v] of view.slots)if(t==='ref'&&v!==w.id&&object(memory.get(v))){
        for(const item of evidence(lower(get(memory.get(v),'label'))))f.push(pair('linked/'+k,String(item[2])))
      }
      for(const [k,t,v] of view.slots)if(t==='str'&&k!=='label'&&v){
        f.push(pair('property/'+k,v))
        const found=[...evidence(lower(v))]
        if(found.length)f.push(pair('matched',k),...found)
      }
    }
    features.push(f)
  }
  function decision(){
    features.push([pair('control','choose'),pair('calls',String(history.length)),pair('last',history.at(-1)??'start')])
    types.push(0)
    handles.push(null)
  }
  for(const w of state)append(w,'state')
  for(const w of inputs)append(w,'input')
  decision()
  return {types,handles,features,abstract,add(events){
    for(const w of events)memory.set(w.id,w)
    for(const w of events){
      if(w.type.startsWith('tool.'))history.push(w.type)
      append(w,'execution')
    }
    decision()
  }}
}
