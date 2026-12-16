import {dot} from './network.mjs'

const mul=(a,b)=>a.map((x,i)=>x*b[i])
const plus=(a,b)=>{for(let i=0;i<a.length;i++)a[i]+=b[i];return a}
export const unit=a=>{
  const n=Math.sqrt(dot(a,a))
  return n?a.map(x=>x*Math.sqrt(a.length)/n):a
}
const maxBy=(xs,f)=>{
  let best=-Infinity,result
  for(const x of xs){const s=f(x);if(s>best){best=s;result=x}}
  if(result===undefined)throw Error('No compatible field')
  return result
}
export const strings=slots=>slots.filter(s=>s[1]==='str').map(s=>s[2])
export const prefix=()=>({types:[],locals:[],pending:new Map(),incoming:new Map()})

export function parse(reading,parseCircuit) {
  const wires=parseCircuit(reading)
  const index=new Map(wires.map((w,i)=>[w.id,i]))
  if(!wires.length||index.size!==wires.length)throw Error('Missing or duplicate wire')
  return wires.map(({type,slots},i)=>[type,slots.map(([k,v])=>{
    if(v.startsWith('"'))return [k,'str',JSON.parse(v)]
    if(!v.startsWith('$'))return [k,'atom',v]
    const j=index.get(v.slice(1))
    if(j===undefined||j===i)throw Error('Invalid reference')
    return [k,'ref',j-i]
  })])
}

export function serialize(entries) {
  return entries.map(([type,slots],i)=>['@w'+i,type,...slots.map(([k,kind,v])=>
    k+'='+(kind==='str'?JSON.stringify(v):kind==='ref'?'$w'+(i+v):v))].join(' ')).join('\n')
}

// Each forward reference narrows the set of types at its future address.
export function advance(types,state,type,slots) {
  const pos=state.types.length, pending=new Map(state.pending)
  if(pending.has(pos)&&!pending.get(pos).includes(type))return null
  pending.delete(pos)
  for(const [key,kind,v] of slots) if(kind==='ref') {
    const j=pos+v,allowed=types[type].slots[key].targets
    if(j<0||j===pos)return null
    if(j<pos){if(!allowed.includes(state.types[j]))return null}
    else {
      const next=allowed.filter(t=>!pending.has(j)||pending.get(j).includes(t))
      if(!next.length)return null
      pending.set(j,next)
    }
  }
  return pending
}

export function options(types,state,type,slots,key) {
  const spec=types[type].slots[key]
  const choices=spec.options.map(v=>['atom',v])
  if(spec.kinds.includes('ref'))for(let j=0;j<(state.limit??48);j++){
    const v=j-state.types.length
    if(v&&advance(types,state,type,[...slots,[key,'ref',v]]))choices.push(['ref',v])
  }
  return choices
}

export function geometry(net) {
  const {cfg:{types,words},atoms,dim}=net
  const vocab=new Map(words.map((w,i)=>[w,i]))
  const roles=new Map()
  const role=(name,k)=>roles.get(name+' '+k)
  for(const [t,desc] of Object.entries(types)) for(const [k,s] of Object.entries(desc.slots))
    roles.set(t+' '+k,mul(mul(atoms.get('type:'+t),atoms.get('key:'+k)),atoms.get('domain:'+s.domain)))
  const tag=(t,i,k)=>mul(atoms.get('slot:'+i),role(t,k))
  const dynamic=new Map()
  async function ensure(label,n) {
    if(!atoms.has(label)&&!dynamic.has(label))dynamic.set(label,await net.atom(label,n))
  }
  function code(kind,v) {
    if(kind==='str'&&vocab.has(v))return net.literals.vector(vocab.get(v))
    const key=({str:'literal:',ref:'offset:',atom:'enum:'})[kind]+v
    return atoms.get(key)??dynamic.get(key)
  }
  function local(type,slots) {
    const base=plus(atoms.get('type:'+type).slice(),atoms.get('arity:'+slots.length))
    for(let i=0;i<slots.length;i++) {
      const [key,kind,v]=slots[i],bound=tag(type,i,key),value=code(kind,v)
      if(!value)throw Error('Unknown SOP value '+v)
      for(let j=0;j<dim;j++)base[j]+=bound[j]*(1+value[j])
    }
    return unit(base)
  }
  async function prepare(slots) {
    for(const [,kind,v] of slots){
      if(kind==='str'&&!vocab.has(v))await ensure('literal:'+v,dim)
      if(kind==='ref'&&Math.abs(v)>48)await ensure('offset:'+v,dim)
    }
  }
  async function compose(state,type,slots) {
    const pos=state.types.length,specs=types[type]?.slots
    if(!specs||slots.some(([k])=>!Object.hasOwn(specs,k)))throw Error('Reader schema mismatch')
    const pending=advance(types,state,type,slots)
    if(!pending)throw Error('Invalid reference type')
    await prepare(slots)
    const base=local(type,slots)
    const edges=[...(state.incoming.get(pos)??[])]
    for(const [key,kind,v] of slots)
      if(kind==='ref'&&v<0)edges.push(mul(role(type,key),state.locals[pos+v]))
    const point=edges.length?unit(plus(base.slice(),unit(edges.reduce(plus,new Float32Array(dim))).map(x=>x*.35))):base
    return {point,local:base,pending}
  }
  function append(state,type,slots,{local,pending}) {
    for(const [k,kind,v] of slots)if(kind==='ref'&&v>0){
      const j=state.types.length+v
      if(!state.incoming.has(j))state.incoming.set(j,[])
      state.incoming.get(j).push(mul(mul(atoms.get('inverse'),role(type,k)),local))
    }
    state.pending=pending
    state.locals.push(local)
    state.types.push(type)
  }
  async function features(point,values) {
    const x=new Float32Array(dim+384)
    x.set(point)
    const lex=x.subarray(dim)
    for(const v of values)for(const token of v.toLowerCase().split(/\s+/u).filter(Boolean)){
      const k='input:'+token
      await ensure(k,384)
      plus(lex,dynamic.get(k))
    }
    const scale=Math.max(1,Math.sqrt(dot(lex,lex)/384))
    for(let i=0;i<lex.length;i++)lex[i]/=scale
    return x
  }
  // Decode from the point and prefix alone. No predicted template or target arity is passed in.
  function unbind(point,state,extra) {
    const allowed=state.pending.get(state.types.length)??Object.keys(types)
    const type=maxBy(allowed,t=>dot(point,atoms.get('type:'+t)))
    const specs=types[type].slots,all=Object.keys(specs).sort()
    const required=new Set(all.filter(k=>specs[k].required))
    const max=all.some(k=>specs[k].many)?32:Math.min(32,all.length)
    const n=maxBy(Array.from({length:max-required.size+1},(_,i)=>i+required.size),i=>dot(point,atoms.get('arity:'+i)))
    const slots=[]
    for(let i=0;i<n;i++) {
      const valid=all.filter(k=>(required.size!==n-i||required.has(k))&&(specs[k].many||!slots.some(s=>s[0]===k)))
      const key=maxBy(valid,k=>dot(point,tag(type,i,k)))
      required.delete(key)
      const query=mul(point,tag(type,i,key))
      const choices=options(types,state,type,slots,key).map(([kind,v])=>[kind,v,dot(query,code(kind,v))])
      if(specs[key].kinds.includes('string')) {
        const [idx,score]=net.literals.best(query)
        choices.push(['str',words[idx],score])
        for(const v of extra)if(!vocab.has(v))choices.push(['str',v,dot(query,code('str',v))])
      }
      const [kind,v]=maxBy(choices,c=>c[2])
      slots.push([key,kind,v])
    }
    return [type,slots]
  }
  return {local,role,prepare,compose,append,features,unbind,clear:()=>dynamic.clear()}
}
