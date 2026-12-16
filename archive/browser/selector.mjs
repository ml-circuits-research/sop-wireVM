// One learned logit per candidate. The archive holds projections and a scalar head only.
import {dot} from './network.mjs'
import {projections,normalize,prompt,summarize} from './relevance.mjs'

export async function loadSelector(bytes){
  const {layer,finish}=await projections(bytes,'VS01')
  function tower(n){
    const first=layer(n,288,true,16),last=layer(288,128,false)
    return x=>normalize(last(first(x)))
  }
  const query=tower(3200),reply=tower(2432)
  const hidden=layer(4,32,true),out=layer(32,1,false)
  finish()
  function score(q,r,margin,reused,complete){
    return out(hidden([dot(q,r),Math.tanh(margin),Number(reused),Number(complete)]))[0]
  }
  return {query,reply,score,bind(history,controls){
    const q=query(prompt(history,controls))
    return (rows,margin,reused,complete)=>score(q,reply(summarize(rows)),margin,reused,complete)
  }}
}
