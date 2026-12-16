// Optional additional score over the lexical channel of individual wire points.
import {normalize,projections} from './relevance.mjs'
import {dot} from './network.mjs'

export function activeChannels(rows){
  const out=[]
  for(const {point} of rows){
    const x=point.subarray(2048)
    if(dot(x,x)>0)out.push(x)
    if(out.length===12)break
  }
  return out
}

export async function loadCompatibility(bytes){
  const {layer,finish}=await projections(bytes,'VC01')
  const input=layer(384,512,true),project=layer(512,192,false)
  function tower(){
    const first=layer(192,192,true),last=layer(192,96,false)
    return channels=>{
      const sum=new Float32Array(192)
      if(!channels.length)return new Float32Array(96)
      for(const x of channels){
        const v=project(input(x))
        for(let i=0;i<sum.length;i++)sum[i]+=v[i]
      }
      const scale=Math.sqrt(channels.length)
      for(let i=0;i<sum.length;i++)sum[i]/=scale
      return normalize(last(first(sum)))
    }
  }
  const query=tower(),reply=tower()
  finish()
  return {
    query,reply,
    bind(history,controls){
      const start=history.findLastIndex(row=>row.point===controls.get('role:user'))
      if(start<0)throw Error('Missing user message')
      const context=query(activeChannels(history.slice(start+1)))
      return rows=>dot(context,reply(activeChannels(rows)))
    }
  }
}

// Preserve the transcript score while adding a current-message comparison.
export function combine(historyModel,adjacentModel){
  return {bind(history,controls){
    const full=historyModel.bind(history,controls),current=adjacentModel.bind(history,controls)
    return rows=>full(rows)+current(rows)
  }}
}
