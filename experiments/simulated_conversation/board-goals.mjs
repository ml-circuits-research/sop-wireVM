// Private assessment only. Use the executor's committed board, history and
// published observations. Never inspect a human message, policy prompt or plan.
import {get} from '../../browser/editor-wires.mjs'

const objects=(scene,kind)=>scene.objects.filter(o=>o.kind===kind)
const matches=(object,fields)=>!!object&&Object.entries(fields).every(([k,v])=>object[k]===v)
const byId=(scene,id)=>scene.objects.find(o=>o.id===id)
function bars(scene,items){
  const values=new Map(scene.bars)
  return values.size===items.length&&items.every(([label,value])=>values.get(label)===value)
}

// A committed appearance can be duplicated by an unrelated operation.
// For explicit copy and undo/redo objectives require the linked receipt too.
function receipts(records,action,target){
  return records.flatMap(({observations:ws,clock})=>{
    const found=[]
    for(const result of ws){
      if(result.type!=='draw.result'||get(result,'status')!=='changed')continue
      const call=ws.find(w=>w.id===get(result,'by')&&w.type==='tool.draw-'+action)
      if(!call)continue
      const rev=ws.find(w=>w.id===get(result,'revision')&&w.type==='draw.revision'&&get(w,'by')===call.id)
      if(!rev)continue
      const view=ws.find(w=>w.type==='draw.view'&&get(w,'revision')===rev.id&&get(w,'object')===target)
      if(view)found.push({call,result,clock,revision:Number(get(rev,'number')),colour:get(view,'colour')})
    }
    return found
  })
}

export function boardCheck(goal,session,records=[]){
  const {scene,back,forward}=session
  const changes=goal.changes
  if(!changes||Object.keys(changes).length!==1||session.pending)return false
  const nodes=objects(scene,'node'),edges=objects(scene,'edge'),groups=objects(scene,'group')
  if(scene.objects.length!==nodes.length+edges.length+groups.length||
     nodes.length!==goal.nodes.length||edges.length!==goal.arrows.length||
     groups.length!==Number(!!changes.finalGroup)||!bars(scene,changes.chart?.final??[]))return false
  const node=label=>nodes.find(n=>n.label===label)
  if(!goal.nodes.every(n=>matches(node(n.label),n)))return false
  const directed=(edge,[a,b])=>edge?.start===node(a)?.id&&edge?.end===node(b)?.id
  if(!goal.arrows.every(pair=>edges.some(e=>directed(e,pair))))return false
  const previous=fn=>back.some(([s])=>s.revision<scene.revision&&fn(s))
  const kept=(s,label)=>node(label)&&byId(s,node(label).id)?.label===label
  const sameGroup=(s,g)=>objects(s,'group').some(o=>o.label===g.label&&o.members.length===g.members.length&&
    g.members.every(label=>kept(s,label)&&o.members.includes(node(label).id)))
  const [kind]=Object.keys(changes),x=changes[kind]
  switch(kind){
    case 'sameArrowInitiallyFromTo':
      return edges.length===1&&!directed(edges[0],x)&&previous(s=>x.every(label=>kept(s,label))&&
        directed(byId(s,edges[0].id),x))
    case 'finalArrow':return edges.length===1&&matches(edges[0],x)
    case 'finalGroup':return sameGroup(scene,x)
    case 'earlierGroupNowSeparate':return previous(s=>sameGroup(s,x))
    case 'chart':
      return previous(s=>bars(s,x.initial)&&(!x.keepNode||kept(s,x.keepNode)))
    case 'duplicate':{
      const original=node(x.original),copy=node(x.copy)
      if(!original||!copy||original===copy||
         !['shape','colour','background','size','width','height','font'].every(k=>copy[k]===original[k]))return false
      return previous(s=>kept(s,x.original)&&!byId(s,copy.id))&&
        receipts(records,'copy',copy.id).some(({call,result})=>get(call,'target')===original.id&&get(result,'object')===copy.id)
    }
    case 'undoColourChange':
    case 'redoColourChange':{
      const target=node(x.node)
      if(!target||x.initial===x.changedTo)return false
      const undo=receipts(records,'undo',target.id).filter(r=>r.colour===x.initial)
      if(kind==='undoColourChange'){
        const future=forward.at(-1)?.[0]
        return target.colour===x.initial&&!!future&&byId(future,target.id)?.colour===x.changedTo&&
          undo.some(r=>r.revision===scene.revision)
      }
      return target.colour===x.changedTo&&receipts(records,'redo',target.id).some(r=>
        r.revision===scene.revision&&r.colour===x.changedTo&&
        undo.some(u=>u.clock<r.clock&&u.revision+1===r.revision))
    }
    case 'move':{
      const a=node(x.node),b=node(x.anchor)
      return !!a&&!!b&&a.x===b.x&&(x.to==='above'?a.y<b.y:x.to==='below'&&a.y>b.y)
    }
    case 'exchangePositionsOfLeftAndRight':{
      const [a,b]=x.map(node)
      return !!a&&!!b&&previous(s=>{
        if(!x.every(label=>kept(s,label)))return false
        const left=byId(s,a.id),right=byId(s,b.id)
        return left.x<right.x&&left.x===b.x&&left.y===b.y&&right.x===a.x&&right.y===a.y
      })
    }
    case 'pixelSize':return matches(node(x.node),{width:x.width,height:x.height})
    default:return false
  }
}
