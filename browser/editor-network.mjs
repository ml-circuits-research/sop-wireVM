// Compact CPU inference. Matrix products use the same portable SIMD kernel as the wire language model.
const enc=new TextEncoder(),dec=new TextDecoder()
export async function unpack(zip){
  const view=new DataView(zip), result=new Map()
  let p=0
  while(view.getUint32(p,true)===0x04034b50){
    if(view.getUint16(p+8,true)!==8)throw Error('Unsupported compression')
    const n=view.getUint16(p+26,true)
    const key=dec.decode(new Uint8Array(zip,p+30,n))
    const begin=p+30+n+view.getUint16(p+28,true), end=begin+view.getUint32(p+18,true)
    const stream=new Blob([zip.slice(begin,end)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))
    const content=await new Response(stream).arrayBuffer()
    if(content.byteLength!==view.getUint32(p+22,true))throw Error('Incomplete archive')
    result.set(key,key.endsWith('.json')?JSON.parse(dec.decode(content)):content)
    p=end
  }
  return result
}
const vector=n=>new Float32Array(n)
const add=(a,b)=>{for(let i=0;i<a.length;++i)a[i]+=b[i];return a}
const join=(a,b)=>{const c=vector(a.length+b.length);c.set(a);c.set(b,a.length);return c}
const dot=(a,b)=>{let sum=0;for(let i=0;i<a.length;++i)sum+=a[i]*b[i];return sum}
const peak=x=>{let j=0;for(let i=1;i<x.length;i++)if(x[i]>x[j])j=i;return j}
function gelu(row){
  // erf(x / sqrt(2)), maximum absolute error below 2e-7.
  return row.map(x=>{
    const z=Math.abs(x)*Math.SQRT1_2,t=1/(1+.3275911*z)
    const v=((((1.061405429*t-1.453152027)*t+1.421413741)*t-.284496736)*t+.254829592)*t
    return x*.5*(1+Math.sign(x)*(1-v*Math.exp(-z*z)))
  })
}

export async function network(zip,wasm,config){
  const files=await unpack(zip),body=files.get('weights')
  const {mode,tensors,dataset}=files.get('manifest.json')
  if(tensors.pos&&tensors.pos.shape[0]!==config.positions)throw Error('Mismatched position table')
  const roles=files.get('order.json')
  if(roles&&(roles.dataset!==dataset||roles.mode!==mode||config.orderedRoles))throw Error('Incompatible role weights')
  if(dataset!==config.dataset)throw Error('Incompatible editor catalog')
  const {memory,linear,__heap_base:heap}=(await WebAssembly.instantiate(wasm)).instance.exports
  const index={},base=Number(heap),scratch=2048*4
  const need=base+3*scratch+4*body.byteLength
  if(need>memory.buffer.byteLength)memory.grow(Math.ceil((need-memory.buffer.byteLength)/65536))
  const input=new Float32Array(memory.buffer,base,2048)
  const output=new Float32Array(memory.buffer,base+scratch,2048)
  const zero=base+2*scratch
  let p=base+3*scratch
  for(const [key,{offset,shape:[n,d]}] of Object.entries(tensors)){
    const size=n*(d??1),w=new Float32Array(memory.buffer,p,size)
    const values=new Float32Array(body,offset,n)
    if(!d)w.set(values)
    else{
      const q=new Int8Array(body,offset+4*n,size)
      for(let i=0;i<n;i++)for(let j=0;j<d;j++)w[i*d+j]=q[i*d+j]*values[i]
    }
    index[key]={n,d,w,p}
    p+=size*4
  }
  function mat(key,x){
    const {n,d,p}=index[key+'.weight']
    if(x.length!==d||d%8)throw Error('Incompatible tensor '+key)
    input.set(x)
    linear(base+scratch,p,base,index[key+'.bias']?.p??zero,n,d)
    return output.slice(0,n)
  }
  function row(key,j){
    const {w,d}=index[key+'.weight']
    return w.subarray(j*d,j*d+d)
  }
  function norm(key,x){
    const a=index[key+'.weight'].w,b=index[key+'.bias'].w
    const avg=x.reduce((t,z)=>t+z,0)/x.length
    const inv=1/Math.sqrt(1e-5+x.reduce((t,z)=>t+(z-avg)**2,0)/x.length)
    return x.map((v,j)=>(v-avg)*inv*a[j]+b[j])
  }
  function ff(key,x,start=0){
    return mat(key+'.'+(start+2),gelu(mat(key+'.'+start,x)))
  }
  const width=index['op.weight'].d,head=64
  const cache=new Map()
  function atom(id){
    if(cache.has(id))return cache.get(id)
    const bits=new Int8Array(config.dim)
    if(id)for(let i=0;i<bits.length;i+=32){
      let u=id*(config.dim/32)+i/32+731
      u=Math.imul(u^(u>>>16),0x7feb352d)
      u=Math.imul(u^(u>>>15),0x846ca68b)
      u=u^(u>>>16)
      for(let j=0;j<32;++j)bits[i+j]=((u>>>j)&1)*2-1
    }
    cache.set(id,bits)
    return bits
  }
  function embed(pairs){
    const x=vector(config.dim),words=vector(index['words.weight'].d)
    for(const [r,v,k] of pairs){
      const a=atom(r),b=atom(v)
      for(let j=0;j<x.length;j++)x[j]+=a[j]*b[j]
      add(words,row('words',k))
    }
    const scale=1/Math.sqrt(pairs.length)
    return norm('start',add(mat('lexical',words.map(v=>v*scale)),mat('bundle',x.map(v=>v*scale))))
  }
  function attention(name,x,kv){
    const z=mat(name+'attn',norm(name+'ln1',x))
    kv.push(z)
    const y=vector(width)
    for(let j=0;j<width;j+=head){
      const q=z.subarray(j,j+head)
      const scores=kv.map(k=>dot(q,k.subarray(width+j,width+j+head))/Math.sqrt(head))
      const max=Math.max(...scores)
      let sum=0
      scores.forEach((a,k)=>{sum+=scores[k]=Math.exp(a-max)})
      for(let k=0;k<kv.length;k++)for(let i=j;i<j+head;i++)y[i]+=kv[k][2*width+i]*(scores[k]/sum)
    }
    add(x,mat(name+'proj',y))
    return add(x,ff(name+'mlp',norm(name+'ln2',x)))
  }
  const pair=hasher(config.bins)
  const constants=config.public.map(w=>mat('keys',embed([pair('type',w.type),pair('constant',w.id)])))
  const layers=Object.keys(index).filter(k=>k.endsWith('.attn.weight')).length
  return {mode,begin(){
    const kv=Array.from({length:layers},()=>[]),keys=constants.slice()
    const sum=vector(width)
    let step=0,state
    return rep=>{
      if(rep.features.length>config.positions)throw Error('This decision needs '+rep.features.length+' positions. Model limit '+config.positions+'.')
      for(;step<rep.features.length;step++){
        let x=embed(rep.features[step])
        if(layers){
          add(x,row('pos',step))
          for(let i=0;i<layers;i++)x=attention('blocks.'+i+'.',x,kv[i])
          state=norm('read',x)
        }else{
          add(sum,ff('project',x))
          const z=join(sum.map(a=>a/Math.sqrt(step+1)),x)
          state=norm('read.4',ff('read',norm('read.0',z),1))
        }
        keys.push(mat('keys',x))
      }
      const op=peak(mat('op',state))
      if(!op)return null
      const args={}
      config.slots[op].forEach((slot,i)=>{
        const q=ff('query',join(state,row('role',3*op+i)))
        const weights=roles?.weights[config.ops[op]+'/'+slot]
        let at=-1,score=-Infinity
        for(let j=0;j<keys.length-1;j++){
          if(!config.domain[op][i][rep.types[j]])continue
          let z=dot(q,keys[j])
          if(weights)for(const key of rep.candidates.get(j)??[])z+=Math.sqrt(width)*(weights[key]??0)
          if(z>score){score=z;at=j}
        }
        if(at===-1)throw Error('Missing argument for '+slot)
        args[slot]=rep.handles[at]
      })
      return {type:config.ops[op],args}
    }
  }}
}

export function hasher(bins){
  const known=new Map()
  function hash(s){
    if(known.has(s))return known.get(s)
    let n=2166136261
    for(const b of enc.encode(s))n=Math.imul(n^b,16777619)>>>0
    const value=1+n%(bins-1)
    if(known.size>32768)known.clear()
    known.set(s,value)
    return value
  }
  return (role,value)=>[hash(role),hash(value),hash(role+'='+value)]
}
