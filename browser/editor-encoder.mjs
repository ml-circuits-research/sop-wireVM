// Structural SOP encoding. This module accepts only wire groups and tensor dimensions.
// No interpreter, vocabulary, slot selection, or tool result is available here.
const utf8=new TextEncoder()
const hashes=new Map()
export function seed(text){
  const cached=hashes.get(text)
  if(cached!==undefined)return cached
  let h=2166136261
  for(const b of utf8.encode(text))h=Math.imul(h^b,16777619)>>>0
  if(hashes.size>=65536)hashes.clear()
  hashes.set(text,h||1) // zero is reserved for padding
  return h||1
}

// Only the learned table has a bucket budget. The fixed VSA uses the entire seed.
export function hasher(bins){
  if(!Number.isInteger(bins)||bins<2)throw Error('Invalid learned table size')
  return (role,value)=>{
    const r=seed('r'+role),v=seed('v'+value)
    return [r,v,1+seed(JSON.stringify([role,value]))%(bins-1)]
  }
}

export function atomBytes(id,dim){
  if(!Number.isSafeInteger(dim)||dim<=0||dim%32)throw Error('Expected complete 32-bit words')
  const bytes=new Uint8Array(dim/8)
  const view=new DataView(bytes.buffer)
  if(id)for(let j=0;j<dim/32;j++){
    let u=id^Math.imul(j+1,0x9e3779b9)
    u=Math.imul(u^(u>>>16),0x7feb352d)
    u=Math.imul(u^(u>>>15),0x846ca68b)
    view.setUint32(4*j,u^(u>>>16),true)
  }
  return bytes
}

export function bundle(pairs,dim,cache=new Map()){
  function atom(id){
    if(!cache.has(id)){
      const bits=new Int8Array(dim)
      if(id){
        const bytes=atomBytes(id,dim)
        for(let j=0;j<dim;j++)bits[j]=((bytes[j>>3]>>>(j&7))&1)*2-1
      }
      cache.set(id,bits)
    }
    return cache.get(id)
  }
  const vector=new Float32Array(dim)
  for(const [r,v] of pairs){
    const a=atom(r),b=atom(v)
    for(let j=0;j<dim;j++)vector[j]+=a[j]*b[j]
  }
  return vector
}

// Addresses are local indices, never the spelling of an ID. Reserve the current
// group first so that references can point forwards inside a circuit. Later
// calls can only append features, never revise an earlier decision.
function memory({bins,classes}){
  const pair=hasher(bins)
  const handles=[],types=[],features=[],address=new Map()
  function reserve(rows){
    for(const {id} of rows){
      if(!id||address.has(id))throw Error('Duplicate or absent wire ID')
      address.set(id,handles.length)
      handles.push(id)
    }
  }
  function append(rows,origin){
    reserve(rows)
    for(const {id,type,slots} of rows){
      types.push(Math.max(0,classes.indexOf(type)))
      const f=[pair('type',type),pair('source',origin),pair('address',String(address.get(id)))]
      const seen=new Map()
      for(const [key,kind,value] of slots){
        const ordinal=seen.get(key)??0
        seen.set(key,ordinal+1)
        const role=JSON.stringify([type,key,kind,ordinal])
        if(kind==='ref'){
          if(!address.has(value))throw Error('Missing reference '+value)
          const target=String(address.get(value))
          f.push(pair(role,target),pair('address',target))
        }else{
          // Literal identity is shared across all keys, types and origins.
          // The bound contribution retains type, slot, kind and occurrence.
          f.push(pair(role,String(value)),pair('value',String(value)))
        }
      }
      features.push(f)
    }
  }
  function decision(){
    handles.push(null)
    types.push(0)
    features.push([pair('control','choose')])
  }
  return {handles,types,features,reserve,append,decision}
}

export function constantFeatures(config){
  const m=memory(config)
  m.append(config.public,'public')
  return m.features
}

export function encodeCircuit(config,state,inputs){
  const m=memory(config)
  // Public wires are encoded once by constantFeatures. Reserve their addresses
  // for references without copying the full catalog into every request.
  m.reserve(config.public)
  for(const w of config.public)m.types.push(Math.max(0,config.classes.indexOf(w.type)))
  m.append(state,'state')
  m.append(inputs,'input')
  m.decision()
  return {handles:m.handles,types:m.types,features:m.features,add(events){
    m.append(events,'execution')
    m.decision()
  }}
}
