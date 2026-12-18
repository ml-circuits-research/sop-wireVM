import {initial,start,add} from '../../browser/editor-scene.mjs'
import {isDeepStrictEqual} from 'node:util'

const labels=['Elm','Oak','Ash','Maple']
const problems={
  fan:'Draw an arrow from Elm to every other node.',
  filter:'Make all red nodes blue.',
  incident:'Delete only the arrows that start at Elm.',
  create:'Add five nodes named Alder, Fern, Birch, Rowan, and Pine.',
  chain:'Connect Elm, Oak, Ash and Maple in that order with arrows.'
}
const sizes=[4,8,15,28]
export const cases=sizes.flatMap(n=>Object.entries(problems).map(([kind,text])=>({
  name:kind+'-'+n,kind,n,turns:[{text,approvedDelete:kind==='incident'}]})))

export function seed({kind,n}){
  let s=initial(Array.from({length:n},(_,i)=>[labels[i]??'Bay '+i,i%2?'red':'teal']))
  if(kind==='incident'){
    for(let i=2;i<=n;i++) [s]=add(s,'edge','',{start:'obj1',end:'obj'+i})
    ;[s]=add(s,'edge','keep',{start:'obj2',end:'obj1'})
  }
  return start(s)
}
const names=['Alder','Fern','Birch','Rowan','Pine']
const prefix=items=>items.map((command,i)=>'@t'+(i+1)+' tool.'+command)
export function reference({kind,n},wide){
  const ids=Array.from({length:n-1},(_,i)=>i+2)
  let old,bulk
  if(kind==='fan'){
    old=ids.map(i=>'draw-arrow from=$obj1 to=$obj'+i)
    bulk=['draw-all revision=$rev','draw-arrows anchor=$obj1 members=$d1 direction=$draw.direction.out']
  }else if(kind==='filter'){
    old=ids.filter(i=>i%2===0).map(i=>'draw-set target=$obj'+i+' property=$p.colour value=$literal.blue')
    bulk=['draw-all revision=$rev','draw-filter members=$d1 property=$p.colour value=$literal.red',
          'draw-many-set members=$bulk.2.selection property=$p.colour value=$literal.blue']
  }else if(kind==='incident'){
    old=ids.map(i=>'draw-delete target=$obj'+(n+i-1))
    bulk=['draw-near anchor=$obj1 direction=$draw.direction.out kind=$draw.kind.edge','draw-many-delete members=$bulk.1.selection']
  }else if(kind==='create'){
    old=names.map(k=>'draw-node name=$literal.'+k)
    bulk=['draw-list first=$literal.Alder last=$literal.Pine','draw-nodes list=$bulk.1.list']
  }else{
    old=[1,2,3].map(i=>'draw-arrow from=$obj'+i+' to=$obj'+(i+1))
    bulk=['draw-list first=$literal.Elm last=$literal.Maple','draw-named list=$bulk.1.list','draw-chain members=$bulk.2.selection']
  }
  return prefix(wide&&bulk.length<=old.length?bulk:old)
}
export function check(item,before,result){
  if(result.error||!result.response)return false
  const {kind}=item,old=before.scene.objects,now=result.session.scene.objects
  const nodes=old.filter(o=>o.kind==='node')
  const existing=old.filter(o=>!(kind==='incident'&&o.kind==='edge'&&o.start==='obj1'))
  for(const obj of existing){
    const target=kind==='filter'&&obj.colour==='red'?{...obj,colour:'blue'}:obj
    if(!isDeepStrictEqual(target,now.find(o=>o.id===obj.id)))return false
  }
  const extra=now.filter(o=>!existing.some(k=>k.id===o.id))
  if(JSON.stringify(result.session.world?.journal??[])!==JSON.stringify(before.world?.journal??[])||
    result.session.scene.bars.length||result.session.pending)return false
  if(kind==='create')return extra.every(o=>o.kind==='node')&&
    isDeepStrictEqual(extra.map(o=>o.label).sort(),[...names].sort())
  const expected=kind==='fan'?nodes.slice(1).map(o=>'obj1/'+o.id):kind==='chain'?['obj1/obj2','obj2/obj3','obj3/obj4']:[]
  return extra.every(o=>o.kind==='edge')&&isDeepStrictEqual(extra.map(o=>o.start+'/'+o.end).sort(),expected.sort())
}
