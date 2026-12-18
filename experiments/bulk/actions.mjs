// Selectors consume the public scene and typed arguments. Every mutation
// uses the same primitive as a direct edit. Only the last scene is published.
import {lookup,dimensions,edit,requireThat as need} from '../../browser/editor-scene.mjs'
import {all,get} from '../../browser/editor-wires.mjs'

const lower=s=>s.toLowerCase()
function unique(ids){
  need(ids.length&&new Set(ids).size===ids.length,'Expected distinct nonempty selection')
  return ids
}
export function checkedMembers(scene,row,kind){
  return unique(all(row,'member')).map(id=>lookup(scene,id,kind).id)
}
const exact=(scene,name)=>scene.objects.find(o=>o.label&&lower(o.label)===lower(name))
function select(c,scene,op,a,members,items){
  switch(op){
    case 'kind':
      return scene.objects.filter(o=>a.kind==='object'||o.kind===a.kind).map(o=>o.id)
    case 'filter':{
      need(Object.hasOwn(c.cat.property,a.property),'Unknown property')
      return members.filter(id=>{
        const item=lookup(scene,id)
        if(a.property==='shape'&&item.kind!=='node'||a.property==='style'&&item.kind!=='edge')return false
        const value=a.property==='shape'?c.book.shape[lower(a.value)]??a.value:a.value
        return lower(String(item[a.property]))===lower(value)
      })
    }
    case 'near':{
      lookup(scene,a.anchor,'node')
      need(a.kind==='node'||a.kind==='edge','Select neighbours or incident edges')
      const hits=new Set()
      for(const o of scene.objects)if(o.kind==='edge'){
        if(o.start===a.anchor&&a.direction!=='in')hits.add(a.kind==='edge'?o.id:o.end)
        if(o.end===a.anchor&&a.direction!=='out')hits.add(a.kind==='edge'?o.id:o.start)
      }
      return [...hits]
    }
    case 'members':return [...lookup(scene,a.group,'group').members]
    case 'except':
      need(members.includes(a.target),'Object outside selection')
      return members.filter(k=>k!==a.target)
    case 'named':return items.map(({value})=>{
      const o=exact(scene,value)
      need(o,'Missing named object '+value)
      return o.id
    })
    default:throw Error('Unknown selector')
  }
}

export function act(host,previous,call,mem,inputs,ordered,mutates){
  const op=call.type.slice('tool.draw-'.length)
  const args=Object.fromEntries(call.slots.map(([k,,v])=>[k,v]))
  const a=Object.create(null)
  const literal=id=>{
    const w=mem.get(id)
    need(w?.type==='vm.value'&&inputs.includes(w),'Current literal required')
    return get(w,'text')
  }
  for(const [key,id] of Object.entries(args)){
    const w=mem.get(id)
    a[key]=w.type==='vm.value'?get(w,'text'):
      w.type==='draw.kind'||w.type==='draw.direction'?get(w,'name'):id
  }
  let {scene,focus}=previous
  const items=a.list?all(mem.get(a.list),'item').map(id=>({id,value:literal(id)})):[]
  const members=a.members?checkedMembers(scene,mem.get(a.members)):[]
  if(!mutates)return {selection:unique(select(host,scene,op,a,members,items)),
    ordered:op==='named'||ordered.has(a.members)}

  const omitted=new Set(),skipped=[],bars=[]
  const apply=(operation,args)=>{
    try{
      ;[scene,focus]=edit(host,scene,operation,args)
      return focus
    }catch(error){
      // The existing primitive signals an exact no-op by this particular
      // refusal. Anything else (including a label conflict) aborts the batch.
      if(!args.target)throw error
      const o=lookup(scene,args.target)
      const label=o.kind==='edge'?lookup(scene,o.start).label+' → '+lookup(scene,o.end).label:o.label
      if(error.message!==label+' already has that '+(args.property||operation)+'.')throw error
      omitted.add(o.id)
    }
  }
  let selection,explicit=false
  if(op==='nodes'){
    unique(items.map(({value})=>lower(value)))
    selection=items.map(({value})=>{
      const found=exact(scene,value)
      if(!found)return apply('node',{name:value})
      need(found.kind==='node','Label belongs to another object type')
      omitted.add(found.id)
      return found.id
    })
    explicit=true
  }else if(op==='bars'){
    need(items.length>=2&&items.length%2===0,'Expected label and amount pairs')
    const seen=new Set()
    for(let i=0;i<items.length;i+=2){
      const label=items[i].value.trim(),amount=items[i+1].value
      need(!seen.has(lower(label)),'Duplicate bar label')
      seen.add(lower(label))
      const found=scene.bars.find(([k])=>lower(k)===lower(label))
      if(found){
        need(amount.trim()&&found[1]===Number(amount),'Existing bar conflicts with this amount')
        skipped.push(items[i].id)
      }else{
        apply('bar',{label,amount})
        bars.push(scene.bars.at(-1))
      }
    }
  }else if(op==='arrows'||op==='chain'){
    for(const id of members)lookup(scene,id,'node')
    const pairs=[]
    if(op==='chain'){
      need(ordered.has(a.members)&&members.length>=2,'Chain requires at least two explicitly ordered nodes')
      for(let i=1;i<members.length;i++)pairs.push([members[i-1],members[i]])
    }else{
      lookup(scene,a.anchor,'node')
      for(const id of members){
        if(a.anchor===id){omitted.add(id);continue}
        if(a.direction!=='in')pairs.push([a.anchor,id])
        if(a.direction!=='out')pairs.push([id,a.anchor])
      }
    }
    selection=[]
    for(const [from,to] of pairs){
      const edges=scene.objects.filter(o=>o.kind==='edge'&&o.start===from&&o.end===to)
      if(!edges.length)selection.push(apply('arrow',{from,to}))
      else for(const e of edges){selection.push(e.id);omitted.add(e.id)}
    }
  }else if(op==='translate'||op==='resize-by'){
    const o=lookup(scene,a.target,'node')
    const delta=k=>{
      const v=literal(args[k])
      need(/^[+-]?\d+$/u.test(v)&&Number.isSafeInteger(+v),'Signed integer displacement required')
      return +v
    }
    if(op==='translate')apply('at',{target:o.id,x:String(o.x+delta('x')),y:String(o.y+delta('y'))})
    else{
      const [w,h]=dimensions(host,o)
      const width=w+delta('width'),height=h+delta('height')
      if(width===w&&height===h)omitted.add(o.id)
      else apply('dimensions',{target:o.id,width:String(width),height:String(height)})
    }
  }else{
    need(op.startsWith('many-'),'Unknown bulk operation')
    const operation=op.slice('many-'.length)
    if(operation==='copy'){selection=[];explicit=ordered.has(a.members)}
    if(operation==='shift')literal(args.distance)
    if(operation==='set')need(a.property!=='label','Use an individual rename for each label')
    const {members:_,...shared}=a
    for(const target of members){
      // The primitive can remove an incident edge or a shrunken group as
      // a consequence of deleting a prior validated member.
      if(operation==='delete'&&!scene.objects.some(o=>o.id===target))continue
      const id=apply(operation,{...shared,target})
      if(selection)selection.push(id)
    }
  }
  if(selection)unique(selection)
  const changed=scene!==previous.scene
  if(changed)scene={...scene,revision:previous.scene.revision+1}
  return {scene,focus,selection,ordered:explicit,changed,omitted:[...omitted],skipped,bars}
}
