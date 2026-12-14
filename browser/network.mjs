// Portable inference for wireVSS and the bidirectional decodeNL pointer model.
const floats = n => new Float32Array(n)
const add = (a, b) => { for (let i=0; i<a.length; ++i) a[i]+=b[i]; return a }
export function dot(a,b) {
  let sum=0
  for(let i=0;i<a.length;++i) sum+=a[i]*b[i]
  return sum
}
function half(v) {
  const sign=v&32768?-1:1, exponent=v>>10&31, fraction=v&1023
  return exponent ? sign*(1+fraction/1024)*2**(exponent-15) : sign*fraction*2**-24
}

async function unpack(zip) {
  const v=new DataView(zip)
  if(v.getUint32(0,true)!==0x04034b50 || v.getUint16(8,true)!==8) throw Error('Invalid wireVM ZIP')
  const start=30+v.getUint16(26,true)+v.getUint16(28,true)
  const stream=new Blob([zip.slice(start,start+v.getUint32(18,true))]).stream()
  const bytes=await new Response(stream.pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()
  if(bytes.byteLength!==v.getUint32(22,true)) throw Error('Incomplete wireVM model')
  const n=new DataView(bytes).getUint32(0,true)
  const cfg=JSON.parse(new TextDecoder().decode(new Uint8Array(bytes,4,n)))
  if(cfg.version!==1) throw Error('Unknown wireVM format')
  return {cfg,bytes,base:n+4}
}

export async function loadNetwork(zip,wasm) {
  const {cfg,bytes,base}=await unpack(zip)
  const k=(await WebAssembly.instantiate(wasm)).instance.exports
  const circuit=cfg.architecture==='circuitVSS-reply'
  const dim=circuit?8192:2048,width=circuit?512:384
  let offset=k.__heap_base.value
  const spaces=Object.values(cfg.tensors).reduce((n,[,,shape])=>n+shape.reduce((a,b)=>a*b,1)*4+16,0)
  k.memory.grow(Math.ceil((spaces+cfg.words.length*(dim/8+48)+12*1024*1024)/65536))
  function allocate(n) {
    const p=offset
    offset+=Math.ceil(n/16)*16
    if(offset>k.memory.buffer.byteLength)throw Error('Insufficient inference memory')
    return p
  }
  const mem=k.memory.buffer
  const scratch=allocate(2*dim*4+16), tmp=new Float32Array(mem,scratch,2*dim+4)
  const weights=new Map()
  function raw(name) {
    const [pos,dtype,shape]=cfg.tensors[name]
    const T={'<f4':Float32Array,'<f2':Uint16Array,'|i1':Int8Array,'<u8':Uint8Array}[dtype]
    if (!T) throw Error('Unsupported tensor '+dtype)
    return new T(bytes,base+pos,shape.reduce((a,b)=>a*b,1)*(dtype==='<u8'?8:1))
  }
  for(const [name,[,dtype,shape]] of Object.entries(cfg.tensors)) {
    if(name.endsWith('.scale')||name.endsWith('Seeds')) continue
    const source=raw(name)
    const dest=new Float32Array(mem,allocate(source.length*4),source.length)
    if(dtype==='|i1') {
      const scales=raw(name+'.scale')
      for(let i=0,p=0;i<shape[0];++i)
        for(let j=0;j<shape[1];++j,++p) dest[p]=source[p]*scales[i]
    } else if(dtype==='<f2') {
      for(let i=0;i<dest.length;++i)dest[i]=half(source[i])
    } else dest.set(source)
    weights.set(name,dest)
  }
  function book(name,dim) {
    const seeds=raw(name+'Seeds'),count=seeds.length/8
    const p=allocate(count*dim/8)
    // Seeds are needed only during initialization.
    const block=new Uint8Array(mem,scratch,tmp.byteLength)
    for(let i=0;i<count;i+=2048) {
      block.set(seeds.subarray(i*8,(i+2048)*8))
      k.bipolar(p+i*dim/8,Math.min(2048,count-i),dim,scratch)
    }
    const view=new Uint8Array(mem,p,count*dim/8)
    return {
      vector(index){return expand(view,index*dim/8,dim)},
      best(q,skip=0,end=count){
        tmp.set(q)
        const i=k.best(p+skip*dim/8,scratch,end-skip,dim,scratch+dim*4)
        return [skip+i,tmp[dim]]
      }
    }
  }
  function expand(view,pos,dim) {
    const v=floats(dim)
    for(let j=0;j<dim;j++)v[j]=((view[pos+(j>>3)]>>(j&7))&1)*2-1
    return v
  }
  const symbols=cfg.symbols.length?book('symbol',384):null, literals=book('literal',dim), codes=book('atom',dim)
  const atoms=new Map(cfg.atoms.map((s,i)=>[s,codes.vector(i)]))
  const encoder=new TextEncoder()
  async function atom(label,dim) {
    if(atoms.has(label))return atoms.get(label)
    const seed=new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(label)),0,8).reverse()
    new Uint8Array(mem,scratch,8).set(seed)
    k.bipolar(scratch+16,1,dim,scratch)
    return expand(new Uint8Array(mem,scratch+16,dim/8),0,dim)
  }
  function linear(name,x,w=name+'.weight',b=name+'.bias') {
    const matrix=weights.get(w),bias=weights.get(b)
    if(matrix.length!==bias.length*x.length||x.length%8)throw Error('Invalid projection '+w)
    tmp.set(x)
    k.linear(scratch+4*x.length,matrix.byteOffset,scratch,bias.byteOffset,bias.length,x.length)
    return tmp.slice(x.length,x.length+bias.length)
  }
  function norm(name,x) {
    const w=weights.get(name+'.weight'),b=weights.get(name+'.bias')
    let mean=0,variance=0
    for(let i=0;i<x.length;i++) mean+=x[i]
    mean/=x.length
    for(let i=0;i<x.length;i++) variance+=(x[i]-mean)**2
    const scale=1/Math.sqrt(variance/x.length+1e-5)
    return x.map((v,i)=>(v-mean)*scale*w[i]+b[i])
  }
  const sigmoid=x=>1/(1+Math.exp(-x))
  function gru(name,suffix,x,h) {
    const mul=(side,input)=>linear(name,input,name+'.weight_'+side+suffix,name+'.bias_'+side+suffix)
    const a=mul('ih',x),b=mul('hh',h),n=h.length
    return h.map((v,j)=>{
      const reset=sigmoid(a[j]+b[j]),z=sigmoid(a[n+j]+b[n+j])
      return z*v+(1-z)*Math.tanh(a[2*n+j]+reset*b[2*n+j])
    })
  }
  function realize(attrs) {
    const embedding=weights.get('nl.embedding.weight')
    let seq=attrs.map(a=>{
      const v=floats(96)
      for(const key of a) {
        const index=cfg.nl.vocab[key]||0
        add(v,embedding.subarray(index*96,(index+1)*96))
      }
      return v
    })
    for(let layer=0;layer<2;layer++) {
      const out=seq.map(()=>floats(128))
      for(const reverse of [false,true]) {
        const suffix='_l'+layer+(reverse?'_reverse':'')
        let h=floats(64)
        for(let step=0;step<seq.length;step++) {
          const i=reverse?seq.length-step-1:step
          h=gru('nl.encoder',suffix,seq[i],h)
          out[i].set(h,reverse?64:0)
        }
      }
      seq=out
    }
    return seq.map((x,i)=>{
      const y=linear('nl.out',x)
      let best=1
      for(let j=2;j<y.length;j++)if(y[j]>y[best])best=j
      return {i,pos:Math.fround(i+y[0]),gap:cfg.nl.gaps[best-1]}
    }).sort((a,b)=>a.pos-b.pos)
  }
  // GELU via an approximation of the normal CDF with absolute error below 1e-7.
  function gelu(x) {
    const z=Math.abs(x),t=1/(1+.2316419*z)
    const p=t*(.319381530+t*(-.356563782+t*(1.781477937+t*(-1.821255978+1.330274429*t))))
    const tail=p*.3989422804014327*Math.exp(-.5*z*z)
    return x*(x>0?1-tail:tail)
  }
  function transformer() {
    const layers=cfg.layers??6
    if(![6,12].includes(layers))throw Error('Unsupported transformer depth')
    const cache=Array.from({length:layers},()=>[]),pos=weights.get(circuit?'position.weight':'pos.weight'),roles=weights.get('role.weight')
    return {
      truncate(n){for(const c of cache)c.length=n},
      step(point,role) {
        const i=cache[0].length
        if(i>=(circuit?128:160))throw Error('Context exhausted')
        let x=add(point?linear('proj',point):floats(width),pos.subarray(i*width,(i+1)*width))
        if(circuit)add(x,roles.subarray(role*width,(role+1)*width))
        for(let j=0;j<layers;j++) {
          const name='blocks.'+j+'.', states=cache[j]
          const qkv=linear(name+'attn',norm(name+'ln1',x))
          states.push(qkv)
          const y=floats(width),scores=floats(states.length)
          for(let start=0;start<width;start+=64) {
            let max=-Infinity
            for(let a=0;a<states.length;a++) {
              const past=states[a]
              let s=0
              for(let d=start;d<start+64;d++) s+=qkv[d]*past[d+width]
              scores[a]=s/8
              max=Math.max(max,scores[a])
            }
            let sum=0
            for(let a=0;a<states.length;a++)sum+=(scores[a]=Math.exp(scores[a]-max))
            for(let a=0;a<states.length;a++) {
              const v=states[a],p=scores[a]/sum
              for(let d=start;d<start+64;d++) y[d]+=p*v[d+2*width]
            }
          }
          add(x,linear(name+'proj',y))
          const hidden=linear(name+'mlp.0',norm(name+'ln2',x))
          for(let a=0;a<hidden.length;a++) hidden[a]=gelu(hidden[a])
          add(x,linear(name+'mlp.2',hidden))
        }
        return norm('blocks.'+layers,x)
      }
    }
  }
  return {cfg,dim,atoms,atom,symbols,literals,linear,transformer,realize,
    field:(prev,h)=>gru('fields','_l0',symbols.vector(prev),h),
    query:h=>linear('query.1',norm('query.0',h)), memory:mem.byteLength}
}
