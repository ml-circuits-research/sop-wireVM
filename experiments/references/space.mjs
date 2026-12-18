// Re-index declared links in the native structural stream. A reference uses two
// consecutive triples, bound role then shared address. A literal, even a numeric
// literal, is followed by the value tag. Verify the complete address triple.
import {hasher,seed} from '../../browser/editor-encoder.mjs'
export function space(config){
  const {bins,positions}=config
  const count=config.public?.length??config.constants
  const gaps=config.sessionGaps??0
  const boundary=count-gaps
  const pair=hasher(bins),tag=seed('raddress')
  const physical=new Map()
  const local=[],linked=[]
  for(let i=0;i<count+positions;i++){
    const a=pair('address',String(i))
    if(physical.has(a[1]))throw Error('Ambiguous address code')
    const name=i<boundary?'catalog':'session'
    // Skip physical holes in the local sequence. KV positions and the actual
    // candidate table are never renumbered in the executor.
    const id=i<boundary?i:i-boundary-gaps
    physical.set(a[1],{i,check:a[2],address:name+'/'+id})
    local.push(pair('address',name+'/'+id))
    linked.push(pair('address',name))
  }
  function number(t){
    const found=physical.get(t[1])
    if(!found||t[0]!==tag||t[2]!==found.check)throw Error('Unknown or corrupt structural address')
    return found
  }
  const roles=new Map()
  return f=>{
    if(f.length===1)return {separate:f,linked:f,edges:[]}
    if(f.length<3||f.length%2===0)throw Error('Invalid wire features')
    const self=number(f[2]).i
    const a=f.slice(),b=f.slice(),edges=[]
    a[2]=local[self]
    // The sender and its reference carry only a namespace in the linked
    // arm. Physical indices are used exclusively for the graph gather.
    b[2]=linked[self]
    for(let j=4;j<f.length;j+=2){
      if(f[j][0]!==tag)continue
      const ref=number(f[j])
      const role=f[j-1][0]
      if(f[j-1][1]!==f[j][1])throw Error('Address tag without matching role')
      let map=roles.get(role)
      if(!map){map=new Map();roles.set(role,map)}
      let item=map.get(ref.i)
      if(!item){
        const bound=name=>[role,seed('v'+name),pair(String(role),name)[2]]
        item=[bound(ref.address),bound('reference')]
        map.set(ref.i,item)
      }
      a[j-1]=item[0];a[j]=local[ref.i]
      b[j-1]=item[1];b[j]=linked[ref.i]
      edges.push([ref.i,role])
    }
    return {separate:a,linked:b,edges,self}
  }
}
