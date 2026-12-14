// Optional relevance score for generated circuits. Layout shared with E16 vectors.py.
import {dot} from './network.mjs'

export function normalize(array,scale=1){
  const divisor=Math.max(1e-6,Math.sqrt(dot(array,array)))
  for(let j=0;j<array.length;j++)array[j]*=scale/divisor
  return array
}

export function summarize(rows){
  const x=new Float32Array(2432)
  for(const {point} of rows)for(let i=0;i<x.length;i++)x[i]+=point[i]
  normalize(x.subarray(0,2048),.5)
  normalize(x.subarray(2048))
  return x
}

export function prompt(history,controls){
  const q=new Float32Array(3200)
  const past=q.subarray(2432)
  const user=controls.get('role:user'),assistant=controls.get('role:assistant')
  const end=controls.get('end:turn')
  let start=0,role=null,last
  for(let i=0;i<history.length;i++){
    const {point}=history[i]
    if(point===user||point===assistant){role=point;start=i+1}
    else if(point===end){
      const current=summarize(history.slice(start,i))
      if(role===user)last=current
      else if(role===assistant&&last){
        for(let j=0;j<384;j++){
          past[j]=.3*past[j]+.4*last[2048+j]
          past[j+384]=.3*past[j+384]+.4*current[2048+j]
        }
        last=null
      }
    }
  }
  if(!last)throw Error('Expected a user turn before generating replies')
  q.set(last)
  return q
}

export async function projections(bytes,signature){
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
  const data=await new Response(stream).arrayBuffer()
  if(new TextDecoder().decode(new Uint8Array(data,0,4))!==signature)throw Error('Unknown relevance format')
  let offset=4
  function layer(m,n,activate,scaleInput=1){
    const bias=new Float32Array(data,offset, n),scale=new Float32Array(data,offset+4*n,n)
    const weights=new Int8Array(data,offset+8*n,m*n)
    offset+=8*n+m*n
    return input=>{
      const y=new Float32Array(n)
      for(let i=0,k=0;i<n;i++){
        let sum=0
        for(let j=0;j<m;j++)sum+=weights[k++]*input[j]
        const h=bias[i]+scale[i]*sum*scaleInput
        y[i]=activate?h/(1+Math.exp(-h)):h
      }
      return y
    }
  }
  return {layer,finish(){
    if(offset!==data.byteLength)throw Error('Unexpected relevance model size')
  }}
}

export async function loadRelevance(bytes){
  const {layer,finish}=await projections(bytes,'VR01')
  function tower(width){
    const first=layer(width,192,true,16),last=layer(192,96,false)
    return x=>normalize(last(first(x)))
  }
  const query=tower(3200),reply=tower(2432)
  finish()
  return {
    query,reply,
    bind(history,controls){
      const context=query(prompt(history,controls))
      return rows=>dot(context,reply(summarize(rows)))
    }
  }
}
