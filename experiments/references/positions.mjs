// Adapted from the paired address control at a98220af. Never expose a
// padding handle as an argument or insert a timestep into the policy.
import {represent} from '../../browser/editor-wires.mjs'
export function offset(c,space,n=5,encode=represent){
  if(!['catalog','session'].includes(space)||!Number.isSafeInteger(n)||n<0)throw Error('Invalid address control')
  if(c.domain.some(op=>op.some(slot=>slot[0])))throw Error('Reserved type must be inaccessible')
  const holes=Array.from({length:n},(_,i)=>({id:'__gap.'+i,type:'',slots:[]}))
  // A hole before the first local handle also needs a masked key. Storing
  // these keys after public keys keeps attention and prefix lengths intact.
  const config={...c,public:c.public.concat(holes),sessionGaps:space==='session'?n:0}
  return {config,encode(tx){
    const enc=encode(config,tx.state,[...tx.inputs,...tx.markers])
    enc.types.fill(0,c.public.length,config.public.length)
    return enc
  }}
}
