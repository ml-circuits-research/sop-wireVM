import {nodes,lookup,requireThat as check,round} from './editor-scene.mjs'
const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const tags=(name,attrs,body='')=>'<'+name+' '+Object.entries(attrs).map(([k,v])=>k+'="'+escape(v)+'"').join(' ')+(body?'>'+body+'</'+name+'>':'/>')
const box=(x,y,width,height,fill,stroke,rx,other={})=>tags('rect',{x,y,width,height,fill,stroke,'stroke-width':2,rx,...other})
const label=(text,x,y,size,fill,align='middle')=>tags('text',{x,y,fill,'font-family':'DejaVu Sans, sans-serif','font-size':size,'text-anchor':align},escape(text))
function light(hex){
  const c=hex.slice(1).match(/../g).map(s=>parseInt(s,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
  return c[0]*.2126+c[1]*.7152+c[2]*.0722
}
const contrast=(a,b)=>(Math.max(light(a),light(b))+.05)/(Math.min(light(a),light(b))+.05)
const tint=hex=>'#'+hex.slice(1).match(/../g).map(s=>round(255*.91+.09*parseInt(s,16)).toString(16).padStart(2,'0')).join('')
const pair=(a,b)=>Math.floor((a+b)/2)
function measure(c,text,size){
  let length=0,prev=''
  for(const s of text){
    length+=(c.widths[s]??32)+(c.kern[prev+s]??0)
    prev=s
  }
  return Math.ceil(length*size/32)
}
export function dimensions(c,o){
  const ratio=Number(c.book.scale[o.size]),size=round(17*ratio)
  let w=Math.max(round(156*ratio),measure(c,o.label,size)+42)
  if(Object.hasOwn(c.book.wide,o.shape))w*=2
  const h=Object.hasOwn(c.book.equal,o.shape)?w:round(86*ratio)
  return [o.width||w,o.height||h,size]
}
function bounds(c,o){
  const [w,h]=dimensions(c,o)
  return [o.x-Math.floor(w/2),o.y-Math.floor(h/2),o.x+Math.ceil(w/2),o.y+Math.ceil(h/2)]
}
function extent(rects){
  return [0,1,2,3].map(i=>(i<2?Math.min:Math.max)(...rects.map(b=>b[i])))
}
function arrow(c,scene,o,positions){
  const a=lookup(scene,o.start,'node'),b=lookup(scene,o.end,'node')
  const dx=b.x-a.x,dy=b.y-a.y,sx=dx>0?1:-1,sy=dy>0?1:-1
  const [aw,ah]=dimensions(c,a).map(v=>Math.floor(v/2)),[bw,bh]=dimensions(c,b).map(v=>Math.floor(v/2))
  const obstacles=nodes(scene)
  let route
  if(Math.abs(dx)>Math.abs(dy)){
    const x0=a.x+sx*aw,x1=b.x-sx*bw,m=pair(x0,x1)
    route=[[x0,a.y],[m,a.y],[m,b.y],[x1,b.y]]
    if(obstacles.some(q=>Math.min(a.x,b.x)<q.x&&q.x<Math.max(a.x,b.x)&&Math.abs(q.y-a.y)<Math.floor(dimensions(c,q)[1]/2)+8)){
      const lane=extent([...positions.values()])[1]-60
      route=[[a.x,a.y-ah],[a.x,lane],[b.x,lane],[b.x,b.y-bh]]
    }
  }else{
    const y0=a.y+sy*ah,y1=b.y-sy*bh,m=pair(y0,y1)
    route=[[a.x,y0],[a.x,m],[b.x,m],[b.x,y1]]
    if(obstacles.some(q=>Math.min(a.y,b.y)<q.y&&q.y<Math.max(a.y,b.y)&&Math.abs(q.x-a.x)<Math.floor(dimensions(c,q)[0]/2)+8)){
      const lane=extent([...positions.values()])[0]-60
      route=[[a.x-aw,a.y],[lane,a.y],[lane,b.y],[b.x-bw,b.y]]
    }
  }
  const style=o.style==='solid'?{}:{'stroke-dasharray':o.style==='dashed'?'7 5':'2 5'}
  let svg=tags('polyline',{points:route.join(' '),fill:'none',stroke:c.ink[o.colour],'stroke-width':3,'marker-end':'url(#arrow)',...style})
  if(o.label){
    const x=pair(route[1][0],route[2][0]),y=pair(route[1][1],route[2][1]),w=measure(c,o.label,15)+10
    svg+=box(x-w/2,y-14,w,26,'#fff','none',5)+label(o.label,x,y+5,15,'#101522')
  }
  return svg
}
function shape(c,o,fill,stroke,text){
  const [w,h,size]=dimensions(c,o),{x,y}=o
  check(w>=measure(c,o.label,size)+8&&h>=size+6,'The label would not fit.')
  const primitive=c.book.primitives[o.shape]
  const paint={fill,stroke,'stroke-width':2}
  let svg
  if(primitive==='oval')svg=tags('ellipse',{cx:x,cy:y,rx:w/2,ry:h/2,...paint})
  else if(primitive==='box')svg=box(x-Math.floor(w/2),y-Math.floor(h/2),w,h,fill,stroke,o.shape==='rounded'?14:0)
  else{
    const n={star:10,triangle:3,diamond:4,pentagon:5,hexagon:6,octagon:8}[o.shape]
    check(n,'Unknown shape')
    const points=Array.from({length:n},(_,i)=>{
      const a=2*Math.PI*i/n,r=o.shape==='star'&&i%2?.51:1
      return [round(x+w/2*r*Math.sin(a)),round(y-h/2*r*Math.cos(a))]
    }).join(' ')
    svg=tags('polygon',{points,...paint})
  }
  return svg+label(o.label,x,y+round(size*.34),size,text)
}
export function render(c,scene){
  const positions=new Map(nodes(scene).map(o=>[o.id,bounds(c,o)]))
  const rects=[...positions.values()]
  const pad=Math.max(130,...scene.objects.filter(o=>o.kind!=='node').map(o=>measure(c,o.label,16)+50))
  const [left,top,right,bottom]=extent(rects.length?rects:[[0,0,120,60]])
  const x=left-pad,y=top-pad
  let width=right+pad-x,height=bottom+pad-y
  if(scene.bars.length){
    width=Math.max(width,...scene.bars.map(([k])=>measure(c,k,16)+540))
    height+=40*scene.bars.length+40
  }
  const parts=[tags('rect',{x,y,width,height,fill:'#fafbfd'}),
    '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L7 4 L0 8 Z" fill="#334155"/></marker></defs>']
  for(const kind of ['group','edge','node'])for(const o of scene.objects){
    if(o.kind!==kind)continue
    const stroke=c.ink[o.colour],fill=c.ink[o.background]||tint(stroke)
    const text=[c.ink.white,c.ink.black,'#000000'].sort((a,b)=>contrast(b,fill)-contrast(a,fill))[0]
    check(contrast(text,fill)>=4.5,'Insufficient contrast')
    const attrs={id:o.id,'data-kind':kind}
    let content
    if(kind==='group'){
      const [l,t,r,b]=extent(o.members.map(k=>positions.get(k)))
      attrs['data-members']=o.members.join(' ')
      content=box(l-18,t-18,r-l+36,b-t+60,fill,stroke,12,{'stroke-dasharray':'6 5'})+label(o.label,pair(l,r),b+29,16,text)
    }else if(kind==='edge'){
      attrs['data-from']=o.start;attrs['data-to']=o.end
      content=arrow(c,scene,o,positions)
    }else{
      attrs['data-shape']=o.shape
      content=shape(c,o,fill,stroke,text)
    }
    parts.push(tags('g',attrs,content))
  }
  const max=Math.max(1,...scene.bars.map(([,n])=>n))
  scene.bars.forEach(([k,n],i)=>{
    const tx=x+width-440,ty=bottom+pad+40*i,w=round(n/max*320)
    parts.push(tags('g',{'data-kind':'bar','data-label':k,'data-value':n},
      label(k,tx-10,ty+14,16,'#101522','end')+box(tx,ty,w,18,'#1759ab','none',2)+label(n,tx+w+10,ty+14,15,'#101522','start')))
  })
  return tags('svg',{xmlns:'http://www.w3.org/2000/svg',width,height,viewBox:[x,y,width,height].join(' ')},parts.join(''))
}
export function verifyImage(c,scene,svg){
  const rects=nodes(scene).map(o=>bounds(c,o))
  for(let i=0;i<rects.length;i++)for(let j=0;j<i;j++){
    const a=rects[i],b=rects[j]
    check(a[2]+8<=b[0]||b[2]+8<=a[0]||a[3]+8<=b[1]||b[3]+8<=a[1],'Shapes would overlap.')
  }
  const groups=[...svg.matchAll(/<g id="(obj\d+)" data-kind="(\w+)"([^>]*)>([\s\S]*?)<\/g>/g)]
  check(groups.length===scene.objects.length,'Incomplete drawing')
  for(const [,id,kind,attrs,inside] of groups){
    const o=lookup(scene,id,kind)
    check(inside.includes('>'+escape(o.label)+'</text>')||!o.label,'Incorrect label')
    if(kind==='node')check(attrs.includes('data-shape="'+o.shape+'"')&&inside.includes('stroke="'+c.ink[o.colour]+'"'),'Wrong node appearance')
    if(kind==='edge')check(attrs.includes('data-from="'+o.start+'" data-to="'+o.end+'"')&&inside.includes('<polyline '),'Wrong arrow')
    if(kind==='group')check(attrs.includes('data-members="'+o.members.join(' ')+'"'),'Wrong members')
  }
  const bars=[...svg.matchAll(/<g data-kind="bar" data-label="([^"]*)" data-value="([^"]*)">/g)]
  check(bars.length===scene.bars.length&&bars.every(([,k,v],i)=>escape(scene.bars[i][0])===k&&scene.bars[i][1]===Number(v)),'Wrong chart')
}
