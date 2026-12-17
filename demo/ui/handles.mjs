import {bends,connector,polygon} from './build/wire/editor-geometry.mjs?v=studio4'

const ns='http://www.w3.org/2000/svg'
function svg(parent,tag,attrs){
  const child=document.createElementNS(ns,tag)
  for(const [k,v] of Object.entries(attrs))child.setAttribute(k,v)
  parent.append(child)
  return child
}
const point=(e,matrix)=>new DOMPoint(e.clientX,e.clientY).matrixTransform(matrix)
const corners={nw:[-1,-1],n:[0,-1],ne:[1,-1],e:[1,0],se:[1,1],s:[0,1],sw:[-1,1],w:[-1,0]}
const degrees=(node,p)=>(Math.round(Math.atan2(p.y-node.y,p.x-node.x)*180/Math.PI)+360)%360
const length=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])
const encoded=points=>points.map(p=>p.join(',')).join(' ')||'auto'

export function handles(hits,commit,select){
  let state,selected,layer,drag,tap
  const nodeList=()=>state.objects.filter(o=>o.kind==='node')
  const selectedItem=()=>state?.objects.find(o=>o.id===selected)
  const target=id=>Array.from(hits.children).find(g=>g.dataset.id===id)
  const unit=()=>1/hits.getScreenCTM().a
  const corner=(o,[x,y])=>[o.x+Math.floor(o.extent[0]*x/2),o.y+Math.floor(o.extent[1]*y/2)]
  function grip(handle,[x,y],label,cursor){
    const r=(handle in corners?5:6)*unit()
    const attrs={'data-handle':handle,style:'cursor:'+cursor}
    const el=handle in corners?
      svg(layer,'rect',{...attrs,x:x-r,y:y-r,width:2*r,height:2*r,rx:unit()*1.5}):
      svg(layer,'circle',{...attrs,cx:x,cy:y,r})
    svg(el,'title',{}).textContent=label
  }
  function display(board=state,id=selected){
    state=board
    selected=id
    if(drag||!state)return
    layer?.remove()
    const o=selectedItem()
    if(!o||o.kind==='group'||!hits.clientWidth)return
    layer=svg(hits,'g',{'class':'handles'})
    if(o.kind==='node'){
      const [x,y]=corner(o,corners.nw)
      svg(layer,'rect',{x,y,width:o.extent[0],height:o.extent[1],class:'selection-frame'})
      for(const [key,direction] of Object.entries(corners))
        grip(key,corner(o,direction),'Drag to resize · Shift keeps proportions',key+'-resize')
    }else{
      const line=target(id).querySelector('polyline')
      const p=Array.from(line.points,({x,y})=>[x,y])
      const turns=bends(o)
      const close=20*unit()
      let index=0
      for(let j=0;j<p.length-1;j++){
        if(turns[index]&&length(turns[index],p[j])<1)index++
        if(length(p[j],p[j+1])>close*2){
          const mid=p[j].map((v,k)=>v+(p[j+1][k]-v)*(o.label ? .28 : .5))
          grip('insert-'+index,mid,'Drag to add a bend','move')
        }
      }
      turns.forEach((p,i)=>grip('bend-'+i,p,'Drag to reshape · double-click to remove','move'))
      grip('tail',p[0],'Move start on this shape or drag to another node','crosshair')
      grip('tip',p.at(-1),'Move end on this shape or drag to another node','crosshair')
    }
  }
  function near(p,current){
    // A drop on another box changes its reference. Otherwise slide along the original perimeter.
    const pad=10*unit()
    const hit=nodeList().find(o=>Math.abs(o.x-p.x)<=o.extent[0]/2+pad&&Math.abs(o.y-p.y)<=o.extent[1]/2+pad)
    return hit??state.objects.find(o=>o.id===current)
  }
  function insertion(o,pos){
    const line=target(o.id).querySelector('polyline')
    const points=Array.from(line.points,({x,y})=>[x,y]),turns=bends(o)
    let best=Infinity,result=0,index=0
    for(let i=1;i<points.length;i++){
      const a=points[i-1],b=points[i]
      if(turns[index]&&length(turns[index],a)<1)index++
      const d=length(a,[pos.x,pos.y])+length(b,[pos.x,pos.y])-length(a,b)
      if(d<best){best=d;result=index}
    }
    return 'insert-'+result
  }
  hits.onpointerdown=e=>{
    if(e.button!==0||drag||hits.style.pointerEvents==='none')return
    const handle=e.target.dataset.handle
    const id=handle?selected:e.target.closest('[data-id]')?.dataset.id
    const o=state?.objects.find(o=>o.id===id)
    if(!o){select('');return}
    const matrix=hits.getScreenCTM().inverse(),p=point(e,matrix)
    const action=handle||(o.kind==='edge'?insertion(o,p):'move')
    drag={o,action,p,matrix,pid:e.pointerId,x:e.clientX,y:e.clientY,handle}
    hits.setPointerCapture(e.pointerId)
    e.preventDefault()
  }
  function resize(o,key,dx,dy,shift){
    const [mx,my]=corners[key],[w,h]=o.extent
    let width=Math.max(1,w+mx*dx),height=Math.max(1,h+my*dy)
    if(o.shape==='circle'||o.shape==='square')width=height=Math.abs(mx*dx)>=Math.abs(my*dy)?width:height
    else if(shift){
      if(Math.abs(mx*dx/w)>=Math.abs(my*dy/h))height=Math.max(1,Math.round(h*width/w))
      else width=Math.max(1,Math.round(w*height/h))
    }
    const x=o.x+Math.round(mx*(width-w)/2),y=o.y+Math.round(my*(height-h)/2)
    const fields={width,height}
    if(x!==o.x||y!==o.y)Object.assign(fields,{x,y})
    return fields
  }
  function preview(o,fields){
    const updated={...o,...fields}
    if(fields.width)updated.extent=[fields.width,fields.height]
    const nodes=nodeList().map(n=>n===o?updated:n)
    layer?.remove()
    layer=svg(hits,'g',{class:'edit-preview'})
    if(o.kind==='node'){
      const [width,height]=updated.extent
      const [x,y]=corner(updated,corners.nw)
      if(o.primitive==='polygon')svg(layer,'polygon',{points:polygon(updated,state.outlines[o.shape]).join(' ')})
      else if(o.primitive==='oval')svg(layer,'ellipse',{cx:updated.x,cy:updated.y,rx:width/2,ry:height/2})
      else svg(layer,'rect',{x,y,width,height,rx:o.shape==='rounded'?14:0})
      svg(layer,'text',{x:updated.x,y:y-13*unit(),'font-size':13*unit(),'text-anchor':'middle'}).textContent=
        fields.width?width+' × '+height:updated.x+', '+updated.y
    }
    for(const edge of state.objects)if(edge.kind==='edge'&&(edge===o||edge.start===o.id||edge.end===o.id)){
      const path=connector(edge===o?updated:edge,nodes,state.outlines)
      svg(layer,'polyline',{points:path.join(' ')})
      if(edge===o)for(const p of [path[0],path.at(-1),...bends(updated)])
        svg(layer,'circle',{cx:p[0],cy:p[1],r:5*unit()})
    }
  }
  hits.onpointermove=e=>{
    if(!drag||drag.pid!==e.pointerId||drag.o.kind==='group')return
    const {o,action,p,matrix}=drag
    if(!drag.fields&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<4)return
    const pos=point(e,matrix)
    const dx=Math.round(pos.x-p.x),dy=Math.round(pos.y-p.y)
    let fields
    if(o.kind==='node'){
      fields=action==='move'?{x:o.x+dx,y:o.y+dy}:resize(o,action,dx,dy,e.shiftKey)
    }else if(action==='tail'||action==='tip'){
      const k=action==='tail'?'start':'end',other=k==='start'?'end':'start'
      const next=near(pos,o[k])
      if(next.id===o[other]){drag.invalid=true;return}
      drag.invalid=false
      fields={}
      if(next.id!==o[k])fields[k]=next.id
      if(o[action]!==degrees(next,pos))fields[action]=degrees(next,pos)
    }else{
      const [op,index]=action.split('-')
      const pts=bends(o)
      pts.splice(+index,op==='bend'?1:0,[Math.round(pos.x),Math.round(pos.y)])
      fields={route:encoded(pts)}
    }
    drag.fields=fields
    preview(o,fields)
  }
  function cancel(){
    if(!drag)return false
    const {pid,fields}=drag
    drag=null
    if(hits.hasPointerCapture(pid))hits.releasePointerCapture(pid)
    if(fields)display()
    return true
  }
  hits.onpointercancel=hits.onlostpointercapture=cancel
  hits.onpointerup=e=>{
    if(!drag||drag.pid!==e.pointerId)return
    const {o,fields,handle,invalid,action,p}=drag
    cancel()
    const prior=tap
    tap=null
    if(invalid)return
    if(fields){
      if(Object.keys(fields).length)commit(o.id,fields,{grip:action,origin:[Math.round(p.x),Math.round(p.y)]})
    }else if(handle?.startsWith('bend-')){
      // Capture retargets click and dblclick to the SVG. Use the original pointer target.
      if(prior?.edge===o&&prior.handle===handle&&e.timeStamp-prior.at<500){
        const pts=bends(o)
        pts.splice(+handle.split('-')[1],1)
        commit(o.id,{route:encoded(pts)})
      }else tap={edge:o,handle,at:e.timeStamp}
    }else if(!handle)select(o.id,true)
  }
  new ResizeObserver(()=>display()).observe(hits)
  return {display,cancel}
}
