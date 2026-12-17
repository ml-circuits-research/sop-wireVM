import stateSchema from './state-profile.mjs'
// A wire has an id, a type, and ordered slots of the form [key, str|atom|ref, value].
import {encodeCircuit} from './editor-encoder.mjs'
export const str=(k,v)=>[k,'str',v],ref=(k,v)=>[k,'ref',v],atom=(k,v)=>[k,'atom',String(v)]
export const wire=(id,type,...slots)=>({id,type,slots})
export const get=(w,k,d='')=>w.slots.find(s=>s[0]===k)?.[2]??d
export const all=(w,k)=>w.slots.filter(s=>s[0]===k).map(s=>s[2])
export const object=w=>['draw.node','draw.edge','draw.group'].includes(w.type)
export function serialize(w){
  return ['@'+w.id,w.type,...w.slots.map(([k,t,v])=>k+'='+(t==='ref'?'$'+v:t==='str'?JSON.stringify(v):v))].join(' ')
}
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
  return [wire(id,'channel.turn',atom('speaker',speaker),atom('listener',speaker==='user'?'assistant':'user'),
    atom('index',index),...sentences.map(w=>ref('member',w.id))),...sentences]
}
export function perception(config,sentences,index){
  const syntax=sentences.flatMap((a,i)=>turn(a,i,'user').slice(1))
  const user=wire('user','channel.turn',atom('speaker','user'),atom('listener','assistant'),atom('index',index),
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
    const nominal=config.copyGroup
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

// The application boundary constrains the origin of inputs. The encoder itself
// receives no dictionary, type-specific rules, raw question or answer.
export function represent(config,state,inputs){
  if(state.some(w=>!stateSchema.scopes.document.includes(w.type)&&w.type!=='draw.history'&&!stateSchema.scopes.memory.includes(w.type)))
    throw Error('Expected only board and world observations')
  const {bins,classes,public:catalog}=config
  return encodeCircuit({bins,classes,public:catalog},state,inputs)
}
