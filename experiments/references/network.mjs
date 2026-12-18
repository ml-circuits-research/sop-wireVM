// Research inference based on the frozen 17 December SIMD policy. The
// distribution uses the original executable until a candidate is selected.
import {argumentWidth} from '../../browser/policy-contract.mjs'
import {constantFeatures,bundle} from '../../browser/editor-encoder.mjs'
import {unpack} from '../../browser/editor-network.mjs'
import {space} from './space.mjs'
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

export async function referenceNetwork(zip,wasm,config,{trace,alpha=0}={}){
  const files=await unpack(zip),body=files.get('weights')
  const {mode,tensors,dataset,variant='control',roles=[]}=files.get('manifest.json')
  const stride=argumentWidth(config)
  if(tensors['role.weight']?.shape[0]!==stride*config.ops.length||
     tensors['op.weight']?.shape[0]!==config.ops.length)throw Error('Action dimensions disagree with contracts')
  if(tensors.pos&&tensors.pos.shape[0]!==config.positions)throw Error('Mismatched position table')
  if(files.has('order.json'))throw Error('External score adjustments are not supported')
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
  function embed(pairs){
    if(cache.size>8192)cache.clear()
    const x=bundle(pairs,config.dim,cache),words=vector(index['words.weight'].d)
    for(const [,,k] of pairs)add(words,row('words',k))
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
  const rolesByCode=new Map(roles.map((k,i)=>[k,i+1]))
  const transform=space(config)
  const convert=f=>variant==='control'?{x:embed(f),edges:[]}:(()=>{
    const z=transform(f)
    return {x:embed(z[variant]),edges:variant==='linked'?z.edges:[]}
  })()
  const items=constantFeatures(config).map(convert)
  const constants=items.map(r=>mat('keys',r.x))
  const layers=Object.keys(index).filter(k=>k.endsWith('.attn.weight')).length
  if(alpha&&layers!==5)throw Error('Recirculation requires the five-block policy')
  function messages(input){
    const delta=new Map()
    function send(i,j,k){
      if(!delta.has(i))delta.set(i,vector(width))
      const dst=delta.get(i),src=input[j]?.x,m=row('messages',k)
      if(!src)throw Error('Reference outside visible prefix')
      for(let l=0;l<width;l++)dst[l]+=src[l]*m[l]
    }
    for(const [i,v] of input.entries()){
      for(const [j,role] of v.edges){
        const k=2*(rolesByCode.get(role)??0)
        send(i,j,k)
        send(j,i,k+1)
      }
    }
    return delta
  }
  return {mode,begin(){
    const keys=constants.slice(),input=items.slice()
    const kv=Array.from({length:layers},()=>[])
    const sum=vector(width)
    let step=0,state
    return rep=>{
      if(rep.features.length>config.positions)throw Error('Context limit')
      while(input.length<items.length+rep.features.length)input.push(convert(rep.features[input.length-items.length]))
      let delta
      if(variant==='linked'){
        // The incoming neighbourhood may have changed. Recompute the prefix
        // with the currently visible wires only, just as in the training batch.
        step=0
        for(const layer of kv)layer.length=0
        sum.fill(0)
        delta=messages(input)
        keys.length=items.length
        for(let i=0;i<items.length;i++)keys[i]=delta.has(i)?mat('keys',add(input[i].x.slice(),delta.get(i))):constants[i]
      }
      for(;step<rep.features.length;step++){
        const at=items.length+step
        let x=input[at].x.slice()
        if(delta?.has(at))add(x,delta.get(at))
        if(layers){
          add(x,row('pos',step))
          let lower,upper
          for(let i=0;i<layers;i++){
            x=attention('blocks.'+i+'.',x,kv[i])
            if(alpha&&i===1)lower=x.slice()
            if(alpha&&i===3)upper=x.slice()
          }
          if(alpha){
            const scale=alpha*Math.sqrt(dot(lower,lower)/dot(upper,upper))
            const corrected=add(lower,upper.map(t=>t*scale))
            for(let i=2;i<layers;i++){
              kv[i].pop()
              attention('blocks.'+i+'.',corrected,kv[i])
            }
          }
          state=norm('read',x)
        }else{
          add(sum,ff('project',x))
          const z=join(sum.map(a=>a/Math.sqrt(step+1)),x)
          state=norm('read.4',ff('read',norm('read.0',z),1))
        }
        keys.push(mat('keys',x))
      }
      const logits=mat('op',state)
      const op=peak(logits)
      const args={},scores=[]
      config.slots[op].forEach((slot,i)=>{
        const q=ff('query',join(state,row('role',stride*op+i)))
        let at=-1,score=-Infinity
        const allowed={}
        for(let j=0;j<keys.length-1;j++){
          if(!config.domain[op][i][rep.types[j]])continue
          const z=dot(q,keys[j])
          if(trace)allowed[rep.handles[j]]=z/Math.sqrt(width)
          if(z>score){score=z;at=j}
        }
        scores.push(allowed)
        if(at===-1){trace?.({logits:[...logits],scores});throw Error('Missing argument for '+slot)}
        args[slot]=rep.handles[at]
      })
      trace?.({logits:[...logits],scores})
      return op?{type:config.ops[op],args}:null
    }
  }}
}
