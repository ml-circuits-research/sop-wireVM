// Atomic immutable snapshots. Field rules come from the selected core.type/slot declarations.
import {parse,readValue,QID} from '../sopworld/src/parser.mjs'

const all=(w,k)=>w.slots.filter(s=>s[0]===k).map(s=>s[2])
const serialize=w=>['@'+w.id,w.type,...w.slots.map(([k,t,v])=>k+'='+(t==='ref'?'$'+v:t==='str'?JSON.stringify(v):v))].join(' ')

export function compileState(schemas,scopes){
  const types=new Map(),slots=new Map(),fields=Object.create(null),bases=Object.create(null)
  for(const text of schemas)for(const {id,type,attrs} of parse(text)){
    const name=attrs.of?.[0]
    if(type==='core.type'){
      require(name&&!types.has(name),'Missing or repeated type '+id)
      types.set(name,attrs.extends?.[0])
    }
    if(type==='core.slot'){
      const key=attrs.key?.[0]
      if(!slots.has(name))slots.set(name,new Map())
      require(key&&!slots.get(name).has(key),'Missing or repeated field '+id)
      const {of:_,key:__,...checks}=attrs
      slots.get(name).set(key,checks)
    }
  }
  for(const name of Object.values(scopes).flat()){
    require(!Object.hasOwn(fields,name),'Overlapping write scopes for '+name)
    const lineage=[]
    for(let t=name;t;t=types.get(t)){
      require(types.has(t)&&!lineage.includes(t),'Missing or cyclic base type '+t)
      lineage.push(t)
    }
    bases[name]=lineage
    fields[name]=Object.fromEntries([...lineage].reverse().flatMap(t=>Array.from(slots.get(t)||[])))
    for(const d of Object.values(fields[name]))for(const kind of d.kind||[])
      require(['ref','string','atom','integer','number'].includes(kind),'Unsupported slot kind '+kind)
  }
  return {scopes,fields,bases}
}

function freeze(value){
  if(value&&typeof value==='object'&&!Object.isFrozen(value)){
    for(const x of Object.values(value))freeze(x)
    Object.freeze(value)
  }
  return value
}

function require(value,message){if(!value)throw Error(message)}

export function validateReference(profile,w,key,id,byID){
  const decl=profile.fields[w.type]?.[key],type=byID.get(id)?.type
  const accepts=types=>!types||types.some(t=>profile.bases[type]?.includes(t))
  require(type&&decl?.kind?.includes('ref')&&accepts(decl.to)&&accepts(decl.type),
    'Bad reference '+key+'=$'+id+' ('+(type??'missing')+')')
}

export function validateWire(profile,w,byID){
  require(typeof w.id==='string'&&QID.test(w.id)&&Array.isArray(w.slots),'Invalid wire '+w.id)
  require(typeof w.type==='string','Missing type')
  const fields=profile.fields[w.type],seen=new Set()
  require(Object.hasOwn(profile.fields,w.type),'Unknown state type '+w.type)
  for(const slot of w.slots){
    require(Array.isArray(slot)&&slot.length===3&&typeof slot[0]==='string','Malformed slot')
    const [key,kind,v]=slot
    const decl=fields[key]
    require(typeof v==='string'&&Object.hasOwn(fields,key)&&(!seen.has(key)||decl.many?.[0]==='true'),'Invalid field '+key)
    seen.add(key)
    const allowed=decl.kind||[]
    if(kind==='ref'){
      validateReference(profile,w,key,v,byID)
    }else if(kind==='str')require(allowed.includes('string'),'Unexpected string')
    else{
      require(kind==='atom'&&/^[^?$@#"\s]\S*$/.test(v),'Invalid atom')
      if(allowed.includes('integer')||allowed.includes('number')){
        const n=Number(v)
        require(/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(v)&&Number.isFinite(n)&&
          (!allowed.includes('integer')||Number.isSafeInteger(n))&&n>=(decl.min?.[0]??-Infinity)&&n<=(decl.max?.[0]??Infinity),'Invalid number')
      }else require(allowed.includes('atom')||decl.enum,'Unexpected atom')
    }
    if(decl.enum)require(decl.enum.includes(v),'Unknown state value')
  }
  for(const k in fields)if(fields[k].required?.[0]==='true'||fields[k].present?.[0]==='true')require(seen.has(k),'Missing field '+k)
}

export class SOPWorldInstance{
  #byID=new Map()
  #byType=new Map()
  #profile
  #incoming=new Map()
  constructor(profile,rows=[]){
    this.#profile=freeze(profile)
    for(const row of rows){
      require(typeof row.id==='string'&&QID.test(row.id)&&!this.#byID.has(row.id),'Invalid or repeated ID')
      const slots=Object.freeze(row.slots.map(s=>Object.freeze([...s])))
      const w=Object.freeze({id:row.id,type:row.type,slots})
      this.#byID.set(w.id,w)
      if(!this.#byType.has(w.type))this.#byType.set(w.type,[])
      this.#byType.get(w.type).push(w)
    }
    for(const w of this){
      validateWire(profile,w,this.#byID)
      for(const [key,kind,target] of w.slots)if(kind==='ref'){
        if(!this.#incoming.has(target))this.#incoming.set(target,[])
        this.#incoming.get(target).push([key,w.id])
      }
    }
  }
  [Symbol.iterator](){return this.#byID.values()}
  get(id,type){
    const w=this.#byID.get(id)
    require(w&&(!type||this.#profile.bases[w.type].includes(type)),'Missing or incompatible @'+id)
    return w
  }
  select(type,match={}){
    require(Object.hasOwn(this.#profile.fields,type),'Unknown state type')
    return (this.#byType.get(type)||[]).filter(w=>Object.entries(match).every(([k,v])=>all(w,k).includes(v)))
  }
  one(type,optional=false){
    const list=this.select(type)
    require(list.length===1||optional&&!list.length,'Invalid cardinality '+type)
    return list[0]
  }
  replace(scope,rows){
    const allowed=this.#profile.scopes[scope]
    require(Array.isArray(allowed)&&rows.every(w=>allowed.includes(w.type)),'Outside write scope')
    for(const w of rows){
      const prior=this.#byID.get(w.id)
      require(!prior||prior.type===w.type,'Changed type of existing wire '+w.id)
    }
    return new SOPWorldInstance(this.#profile,[...[...this].filter(w=>!allowed.includes(w.type)),...rows])
  }
  // A provider receives live references. A refused patch cannot change this instance.
  patch(scope,{put=[],remove=[]}){
    const allowed=this.#profile.scopes[scope]
    require(Array.isArray(allowed),'Unknown write scope')
    const delta=new Map()
    for(const w of put){
      const old=this.#byID.get(w.id)
      require(!delta.has(w.id)&&allowed.includes(w.type)&&(!old||old.type===w.type),'Invalid write '+w.id)
      delta.set(w.id,w)
    }
    for(const id of remove){
      require(!delta.has(id)&&allowed.includes(this.get(id).type),'Invalid removal '+id)
      delta.set(id,null)
    }
    const next=new Map(this.#byID)
    for(const [id,w] of delta)if(w)next.set(id,w);else next.delete(id)
    return new SOPWorldInstance(this.#profile,next.values())
  }
  related(id,key,{reverse=false,type}={}){
    const origin=this.get(id)
    const refs=reverse?this.#incoming.get(id)||[]:origin.slots.filter(s=>s[1]==='ref').map(([k,,v])=>[k,v])
    return refs.filter(([k])=>key===undefined||k===key).map(([,v])=>this.get(v))
      .filter(w=>!type||this.#profile.bases[w.type].includes(type))
  }
  connected(ids,{hops,keys,reverse=true}){
    require(Number.isSafeInteger(hops)&&hops>=0,'Invalid radius')
    const seen=new Set(ids.map(k=>this.get(k).id))
    let frontier=[...seen]
    for(let n=0;frontier.length&&n<hops;n++){
      const next=[]
      for(const id of frontier){
        const edges=this.get(id).slots.filter(s=>s[1]==='ref').map(([k,,v])=>[k,v])
        if(reverse)edges.push(...this.#incoming.get(id)||[])
        for(const [k,v] of edges)if(!seen.has(v)&&(!keys||keys.includes(k))){
          seen.add(v)
          next.push(v)
        }
      }
      frontier=next
    }
    return [...this].filter(w=>seen.has(w.id))
  }
  toSOP(){return [...this].map(serialize).join('\n')}
  toBuffer(){return new TextEncoder().encode(this.toSOP())}
  static fromBuffer(profile,bytes){
    return SOPWorldInstance.fromSOP(profile,new TextDecoder('utf-8',{fatal:true}).decode(bytes))
  }
  static fromSOP(profile,text){
    const rows=parse(text,{ordered:true}).map(({id,type,slots:tokens=[],pattern})=>{
      require(!pattern,'A pattern cannot be a state fact')
      const slots=tokens.map(([key,token])=>{
        const {kind,v}=readValue(token)
        return [key,kind==='string'?'str':kind,v]
      })
      return {id,type,slots}
    })
    return new SOPWorldInstance(profile,rows)
  }
}
