// One action layout for target generation, exported archives and runtime checks.
export function argumentWidth(config){
  const {slots,ops,domain}=config
  if(!slots.length||slots.length!==ops.length||ops[0]!==null||slots[0].length)
    throw Error('Incomplete operation table')
  const width=Math.max(...slots.map(row=>row.length))
  if(!width||domain?.length!==ops.length||domain.some(row=>row.length!==width))
    throw Error('Inconsistent argument stride')
  return width
}
export function compileMenu(config,operations,profile){
  const ops=[null,...operations]
  if(new Set(ops).size!==ops.length)throw Error('Duplicate operation')
  const types=ops.map(op=>op?Object.fromEntries(Object.entries(profile.fields[op]).map(([key,slot])=>{
    if(slot.to?.length!==1||slot.many||!slot.required)throw Error('Need a single typed target for '+op+'.'+key)
    return [key,slot.to[0]]
  })): {})
  const slots=types.map(row=>Object.keys(row))
  const width=Math.max(...slots.map(row=>row.length))
  const classes=[...new Set([...config.classes,...types.flatMap(Object.values)])]
  const domain=types.map(row=>Array.from({length:width},(_,index)=>{
    const target=Object.values(row)[index]
    return classes.map(t=>!!target&&!!profile.bases[t]?.includes(target))
  }))
  return {...config,ops,slots,types,domain,classes}
}
export function checkAction(config,{type,args}){
  const op=config.ops.indexOf(type)
  if(op<=0||Object.keys(args).length!==config.slots[op].length||!config.slots[op].every(k=>Object.hasOwn(args,k)))
    throw Error('Action outside the selected contract '+type)
  return op
}
// Public constants and executed prefix only. Both wire encoders use the same target.
export function wireTarget(config,enc,call){
  const width=argumentWidth(config),step=enc.features.length-1
  const result=[step,0,...Array(width).fill(-1)]
  if(!call)return result
  const op=checkAction(config,call)
  result[1]=op
  for(const [i,key] of config.slots[op].entries()){
    const at=enc.handles.indexOf(call.args[key])
    if(at<0||at>=enc.handles.length-1||!config.domain[op][i][enc.types[at]])
      throw Error('Unreachable pointer '+call.type+'.'+key)
    result[2+i]=at
  }
  return result
}
