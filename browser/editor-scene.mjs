// Public state and immutable transitions. All coordinates refer to the centres of nodes.
const step=320
const maxExtent=2**24-1 // float32 viewport retains pixel precision
export function requireThat(valid,reason){if(!valid)throw Error(reason)}
const require=requireThat
const lower=s=>s.toLowerCase()
export const round=x=>Number.isInteger(x-.5)?2*Math.round(x/2):Math.round(x)
export const nodes=scene=>scene.objects.filter(o=>o.kind==='node')
export const lookup=(scene,id,kind)=>{
  const o=scene.objects.find(q=>q.id===id&&(!kind||q.kind===kind))
  require(o,'Missing or stale object')
  return o
}
export function measure(c,text,size){
  let length=0,prev=''
  for(const s of text){
    length+=(c.widths[s]??32)+(c.kern[prev+s]??0)
    prev=s
  }
  return Math.ceil(length*size/32)
}
export function dimensions(c,o){
  const ratio=Number(c.book.scale[o.size]),size=o.font||round(17*ratio)
  let w=Math.max(round(156*ratio),measure(c,o.label,size)+42)
  if(Object.hasOwn(c.book.wide,o.shape))w*=2
  const h=Object.hasOwn(c.book.equal,o.shape)?w:round(86*ratio)
  return [o.width||w,o.height||h,size]
}
function number(s,min,max,integer=true){
  const v=Number(s)
  require(/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(s.trim())&&v>=min&&v<=max&&(!integer||Number.isInteger(v)),'Number outside range')
  return v
}
function label(scene,name,id=''){
  require(name.trim()&&[...name].length<=80&&!/[\p{C}\p{Zl}\p{Zp}]/u.test(name),'Invalid label')
  require(!scene.objects.some(o=>o.id!==id&&lower(o.label)===lower(name)),'Duplicate name')
}
function fresh(scene,base){
  const used=new Set(scene.objects.map(o=>lower(o.label)))
  for(let n=1;;n++){
    const name=base+(n===1?'':' '+n)
    if(!used.has(lower(name)))return name
  }
}
function add(scene,kind,name,attrs={}){
  if(kind!=='edge'||name)label(scene,name)
  const id='obj'+(scene.serial+1),list=nodes(scene)
  const x=kind!=='node'||!list.length?0:Math.max(...list.map(o=>o.x))+step
  const item={id,kind,label:name,colour:'grey',background:'',size:'medium',shape:'rounded',style:'solid',
    members:[],tail:null,tip:null,route:'',start:'',end:'',x,y:0,width:0,height:0,font:0,...attrs}
  return [{...scene,objects:[...scene.objects,item],serial:scene.serial+1,revision:scene.revision+1},id]
}
export function initial(list){
  let scene={objects:[],serial:0,revision:0,bars:[]}
  for(const [name,colour] of list)[scene]=add(scene,'node',name,{colour})
  // Interactive boards carry their own layout. Training fixtures with fixed coordinates
  // have no layout metadata and continue to replay exactly as recorded.
  return {...scene,revision:0,layout:{axis:'row',order:nodes(scene).map(o=>o.id),manual:false}}
}
export function start(scene){
  return {scene,initial:scene,focus:'',back:[],forward:[],pending:null,names:[],last:'',index:0,previous:[]}
}
// Coordinates are relative to the first node. Use the largest actual box for spacing.
export const layouts=['row','column','grid','ring','hub','tree','flow']
function arrange(c,seq,objects,axis){
  const n=seq.length,rects=seq.map(o=>dimensions(c,o))
  const w=Math.max(...rects.map(r=>r[0])),h=Math.max(...rects.map(r=>r[1]))
  let cells
  if(axis==='row')cells=seq.map((_,i)=>[i*Math.max(step,w+48),0])
  else if(axis==='column')cells=seq.map((_,i)=>[0,i*Math.max(step,h+48)])
  else if(axis==='grid'){
    const cols=Math.ceil(Math.sqrt(n))
    cells=seq.map((_,i)=>[(i%cols)*(w+96),Math.floor(i/cols)*(h+88)])
  }else if(axis==='ring'||axis==='hub'){
    const hub=Number(axis==='hub'),count=n-hub,gap=Math.sqrt(w*w+h*h)+68
    const radius=Math.ceil(Math.max(hub*gap,count>1?gap/(2*Math.sin(Math.PI/count)):gap))
    cells=hub?[[0,0]]:[]
    for(let i=0;i<count;i++){
      const angle=2*Math.PI*i/count
      cells.push([round(radius*Math.sin(angle)),-round(radius*Math.cos(angle))])
    }
  }else if(axis==='tree'||axis==='flow'){
    const children=new Map(seq.map(o=>[o.id,[]])),incoming=new Set()
    for(const {start,end} of objects)if(children.has(start)&&children.has(end)){
      children.get(start).push(end)
      incoming.add(end)
    }
    let queue=[...children.keys()].filter(k=>!incoming.has(k))
    const levels=new Map(queue.map(k=>[k,0]))
    for(const root of [null,...children.keys()]){
      if(root){
        if(levels.has(root))continue
        queue=[root]
        levels.set(root,0)
      }
      for(const node of queue)for(const child of children.get(node))if(!levels.has(child)){
        levels.set(child,levels.get(node)+1)
        queue.push(child)
      }
    }
    const rows=[],positions=new Map()
    for(const [key,depth] of levels)(rows[depth]??=[]).push(key)
    rows.forEach((row,d)=>row.forEach((k,i)=>{
      const offset=2*i-row.length+1
      positions.set(k,axis==='tree'?[Math.floor(offset*(w+76)/2),d*(h+112)]:[d*(w+128),Math.floor(offset*(h+76)/2)])
    }))
    cells=seq.map(o=>positions.get(o.id))
  }else throw Error('Unknown layout')
  const x=seq[0].x-cells[0][0],y=seq[0].y-cells[0][1]
  return seq.map((o,i)=>({...o,x:x+cells[i][0],y:y+cells[i][1]}))
}
// The preset is part of the scene, so a failed transaction, undo or redo restores
// both geometry and placement policy. Never feed a hidden action to the predictor.
function positionNew(c,scene,ordered,item){
  const fixed=ordered.filter(o=>o!==item)
  if(!fixed.length)return item
  const {axis}=scene.layout
  const [w,h]=dimensions(c,item)
  const boxes=fixed.map(o=>[o,...dimensions(c,o)])
  const free=p=>boxes.every(([o,a,b])=>
    2*Math.abs(o.x-p.x)>=a+w+16||2*Math.abs(o.y-p.y)>=b+h+16)
  if(axis!=='row'&&axis!=='column'){
    const candidates=arrange(c,[...fixed,item],scene.objects,axis)
    for(const p of candidates.reverse())if(free(p))return {...item,x:p.x,y:p.y}
  }
  // After a drag, keep every existing position. Extend the outer row or column
  // with enough room for wide shapes even when their centre gap exceeds a grid step.
  const vertical=axis==='column'||axis==='flow'
  const edge=vertical?'y':'x',cross=vertical?'x':'y'
  const bound=([o,a,b])=>o[edge]+(vertical?b:a)/2
  const outside=boxes.reduce((a,b)=>bound(a)>=bound(b)?a:b)
  const size=Math.max(vertical?h:w,...boxes.map(([,a,b])=>vertical?b:a))
  const centre=outside[0][edge]+Math.max(step,size+48)
  return {...item,[edge]:centre,[cross]:outside[0][cross]}
}
export function edit(config,scene,op,a,newInTurn=false){
  const [next,focus]=apply(config,scene,op,a)
  if(!scene.layout||op==='layout')return [next,focus]
  const {axis,manual}=scene.layout
  const remaining=new Map(nodes(next).map(o=>[o.id,o]))
  const order=scene.layout.order.filter(k=>remaining.has(k))
  const known=new Set(order)
  for(const k of remaining.keys())if(!known.has(k))order.push(k)
  const moved=['at','shift','move','swap','place'].includes(op)||
    op==='stretch'&&remaining.get(focus)&&['x','y'].some(k=>remaining.get(focus)[k]!==lookup(scene,focus)[k])
  const added=['node','shape','copy'].includes(op)
  const reshaped=newInTurn&&op==='set'&&a.property==='shape'
  const graphChange=['tree','flow'].includes(axis)&&['arrow','redirect','reconnect','reverse'].includes(op)
  const layout={axis,order,manual:!!(manual||moved)}
  let objects=next.objects
  if(order.length>=2&&(added||reshaped||graphChange&&!layout.manual)){
    const seq=order.map(k=>remaining.get(k))
    const appendOnly=layout.manual||axis==='row'||axis==='column'
    const positions=appendOnly?[positionNew(config,next,seq,remaining.get(focus))]:
      arrange(config,seq,objects,axis)
    const placed=new Map(positions.map(o=>[o.id,o]))
    objects=objects.map(o=>placed.get(o.id)??o)
  }
  return [{...next,objects,layout},focus]
}
function apply(config,scene,op,a){
  const {book,ink,cat}=config
  const {objects}=scene
  const find=(id,kind)=>lookup(scene,id,kind)
  const node=k=>find(k,'node')
  const next=patch=>({...scene,...patch,revision:scene.revision+1})
  function update(changes){
    return [next({objects:objects.map(o=>changes.find(c=>c.id===o.id)??o)}),changes[0].id]
  }
  function change(o,patch){
    if(!Object.entries(patch).some(([k,v])=>v!==o[k])){
      const target=o.kind==='edge'?node(o.start).label+' → '+node(o.end).label:o.label
      if(op==='redirect'||op==='reconnect')throw Error('That arrow already runs from '+node(o.start).label+' to '+node(o.end).label+'.')
      throw Error(target+' already has that '+(a.property||Object.keys(patch)[0])+'.')
    }
    return update([{...o,...patch}])
  }
  if(op==='shift'||op==='bend'){
    const n=number(a.distance,1,100000)
    const [dx,dy]=(book.direction[a.direction]??'0 0').split(' ').map(Number)
    require(dx||dy,'Unknown direction')
    if(op==='shift'){
      const o=node(a.target)
      return apply(config,scene,'at',{target:o.id,x:String(o.x+n*dx),y:String(o.y+n*dy)})
    }
    const e=find(a.edge,'edge')
    require(!e.route.includes(' '),'Choose a bend first')
    const start=node(e.start),end=node(e.end)
    const [x,y]=e.route?e.route.split(',').map(Number):[Math.round((start.x+end.x)/2),Math.round((start.y+end.y)/2)]
    return apply(config,scene,'set',{target:e.id,property:'route',value:(x+n*dx)+','+(y+n*dy)})
  }
  if(op==='stretch'){
    const n=number(a.distance,1,100000),o=node(a.target)
    require(Object.hasOwn(book.stretch,a.change),'Unknown resize')
    const [dw,dh,anchor]=book.stretch[a.change].split(' ').map(Number)
    const [w,h]=dimensions(config,o)
    const [s]=apply(config,scene,'dimensions',{target:o.id,width:String(w+n*dw),height:String(h+n*dh)})
    const x=number(String(o.x+Math.round(anchor*n*dw/2)),-100000,100000)
    const y=number(String(o.y+Math.round(anchor*n*dh/2)),-100000,100000)
    return update([{...lookup(s,o.id),x,y}])
  }
  if(op==='node')return add(scene,'node',a.name)
  if(op==='shape'){
    const k=lower(a.shape)
    require(Object.hasOwn(book.shape,k),'Unknown shape')
    return add(scene,'node',fresh(scene,k[0].toUpperCase()+k.slice(1)),{shape:book.shape[k]})
  }
  if(op==='arrow'){
    node(a.from);node(a.to)
    require(a.from!==a.to,'Two different nodes required')
    return add(scene,'edge','',{start:a.from,end:a.to})
  }
  if(['redirect','reverse','reconnect'].includes(op)){
    const edge=find(a.edge,'edge')
    if(op==='reverse')return change(edge,{start:edge.end,end:edge.start,tail:edge.tip,tip:edge.tail,
      route:edge.route?.split(' ').reverse().join(' ')})
    const start=op==='redirect'?edge.start:node(a.start).id,end=op==='redirect'?node(a.to).id:edge.end
    require(start!==end,'Self link')
    return change(edge,{start,end})
  }
  if(op==='layout'||op==='group'){
    const seq=a.members.map(node)
    const whole=op==='layout'&&scene.layout&&seq.length===nodes(scene).length
    require((whole||seq.length>=2)&&new Set(a.members).size===seq.length,'Distinct members required')
    if(op==='group'){
      require(!objects.some(o=>o.members.some(k=>a.members.includes(k))),'Already grouped')
      return add(scene,'group',a.name,{members:[...a.members].sort()})
    }
    require(layouts.includes(a.axis),'Unknown layout')
    const [result,focus]=seq.length<2?[next({}),seq[0]?.id??'']:update(arrange(config,seq,objects,a.axis))
    if(!scene.layout)return [result,focus]
    const layout=whole?{axis:a.axis,order:[...a.members],manual:false}:{...scene.layout,manual:true}
    return [{...result,layout},focus]
  }
  if(op==='clear'||op==='clear-chart')return [next({bars:[],objects:op==='clear'?[]:objects}),'']
  if(op==='bar'){
    const bars=new Map(scene.bars),key=a.label.trim()
    require(key&&[...key].length<=40&&!/\p{C}/u.test(key),'Bad bar label')
    bars.set(key,number(a.amount,0,1e9,false))
    return [next({bars:[...bars]}),'']
  }
  const item=find(a.target),id=item.id
  if(op==='delete'){
    const kept=[]
    for(let o of objects){
      if(o===item||o.start===id||o.end===id)continue
      if(o.members.includes(id)){
        o={...o,members:o.members.filter(k=>k!==id)}
        if(o.members.length<2)continue
      }
      kept.push(o)
    }
    return [next({objects:kept}),'']
  }
  if(op==='remove'||op==='ungroup'){
    require(op!=='ungroup'||item.kind==='group','Expected a group')
    require(!objects.some(o=>o.members.includes(id)||o.start===id||o.end===id),'Object still referenced')
    return [next({objects:objects.filter(o=>o!==item)}),'']
  }
  if(op==='rename'||op==='set'&&a.property==='label'){
    const name=op==='rename'?a.name:a.value
    if(name!==''||item.kind!=='edge'||op==='rename')label(scene,name,id)
    return change(item,{label:name})
  }
  if(op==='set'){
    const key=a.property,v=lower(a.value)
    if(item.kind==='edge'&&['tail','tip','route'].includes(key)){
      if(v==='auto')return change(item,{[key]:key==='route'?'':null})
      if(key!=='route')return change(item,{[key]:number(book.compass?.[v]??v,0,359)})
      require(/^-?\d+,-?\d+( -?\d+,-?\d+)*$/.test(v),'Use x,y pairs for the bends.')
      for(const n of v.split(/[ ,]/))number(n,-100000,100000)
      for(const point of v.split(' ')){
        const [x,y]=point.split(',').map(Number)
        require(!nodes(scene).some(n=>2*Math.abs(n.x-x)<dimensions(config,n)[0]&&2*Math.abs(n.y-y)<dimensions(config,n)[1]),'Place bends outside nodes.')
      }
      return change(item,{route:v})
    }
    if(key==='font'&&item.kind==='node')return change(item,{font:v==='auto'?0:number(v,1,maxExtent)})
    if(key==='background'&&item.kind!=='edge'&&v==='auto')return change(item,{background:''})
    if(key==='shape'&&item.kind==='node'&&Object.hasOwn(book.shape,v))
      return change(item,{shape:book.shape[v],width:0,height:0})
    if((key==='colour'||key==='background')&&Object.hasOwn(ink,v)){
      require(item.kind!=='edge'||key==='colour','No background on edges')
      return change(item,{[key]:v})
    }
    if(key==='size'&&item.kind==='node'&&Object.hasOwn(book.scale,a.value))
      return change(item,{size:a.value,width:0,height:0})
    require(key==='style'&&item.kind==='edge'&&Object.hasOwn(cat.style,v),'Cannot set '+key+' to '+a.value+' on '+(item.label||item.kind)+'.')
    return change(item,{style:v})
  }
  node(id)
  if(op==='copy'){
    const {shape,colour,background,size,width,height,y,font}=item
    return add(scene,'node',fresh(scene,item.label+' copy'),{shape,colour,background,size,width,height,y,font})
  }
  if(op==='scale'){
    const delta=Number(book.delta[a.direction])
    require(delta,'Invalid direction')
    const sizes=Object.keys(book.scale),size=sizes[sizes.indexOf(item.size)+delta]
    if(!item.width&&size)return change(item,{size})
    const [width,height]=dimensions(config,item).slice(0,2).map(v=>round(v*1.25**delta))
    require(Math.max(width,height)<=maxExtent,'SVG pixel precision exceeded')
    return change(item,{width,height})
  }
  if(op==='dimensions'){
    const width=number(a.width,1,maxExtent),height=number(a.height,1,maxExtent)
    require(!['circle','square'].includes(item.shape)||width===height,'Equal sides required')
    return change(item,{width,height})
  }
  if(op==='at')return change(item,{x:number(a.x,-100000,100000),y:number(a.y,-100000,100000)})
  if(op==='swap'){
    const other=node(a.other)
    require(item!==other,'Expected distinct nodes')
    return update([{...item,x:other.x,y:other.y},{...other,x:item.x,y:item.y}])
  }
  require(op==='move'||op==='place','Unknown action')
  const origin=op==='place'?node(a.anchor):item,rel=a.relation??a.position
  require(op==='move'||origin!==item,'Cannot place a node relative to itself')
  const ns=nodes(scene)
  if(op==='move'&&!Object.hasOwn(book.direction,rel)){
    const xs=ns.map(o=>o.x),ys=ns.map(o=>o.y)
    const edge={bottom:{y:Math.max(...ys)+step},top:{y:Math.min(...ys)-step},farleft:{x:Math.min(...xs)-step},farright:{x:Math.max(...xs)+step}}
    require(Object.hasOwn(edge,rel),'Unknown direction')
    return change(item,edge[rel])
  }
  require(Object.hasOwn(book.direction,rel),'Unknown direction')
  const [dx,dy]=book.direction[rel].split(' ').map(Number)
  require(dx||dy||op==='place'&&['row','column'].includes(rel),'Unknown direction')
  let x=rel==='row'?item.x:origin.x+dx*step,y=rel==='column'?item.y:origin.y+dy*step
  while(ns.some(o=>o!==item&&o.x===x&&o.y===y)){
    x+=(dx||Number(rel==='row'))*step
    y+=(dy||Number(rel==='column'))*step
  }
  return change(item,{x,y})
}
