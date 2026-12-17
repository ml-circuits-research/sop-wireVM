// Geometry is shared by the committed SVG and the pointer preview. Angles follow SVG y-down.
import {round} from './editor-scene.mjs'

export function polygon(o,custom){
  const [w,h]=o.extent
  if(custom)return custom.split(' ').map(p=>{
    const [x,y]=p.split(',').map(Number)
    return [round(o.x+w*(x-50)/100),round(o.y+h*(y-50)/100)]
  })
  const n={star:10,triangle:3,diamond:4,pentagon:5,hexagon:6,octagon:8}[o.shape]
  if(!n)throw Error('Unknown shape')
  return Array.from({length:n},(_,i)=>{
    const a=2*Math.PI*i/n,r=o.shape==='star'&&i%2?.51:1
    return [round(o.x+w/2*r*Math.sin(a)),round(o.y-h/2*r*Math.cos(a))]
  })
}
export const rect=(o,pad=0)=>[o.x-o.extent[0]/2-pad,o.y-o.extent[1]/2-pad,o.x+o.extent[0]/2+pad,o.y+o.extent[1]/2+pad]
const inside=([x,y],[l,t,r,b])=>l<x&&x<r&&t<y&&y<b
const same=(p,q)=>p[0]===q[0]&&p[1]===q[1]
const distance=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1])
const cross=(x,y,u,v)=>x*v-y*u

// Intersect the actual outline, including a star's notches, with the ray from its centre.
function port(o,degrees,outlines){
  const angle=degrees*Math.PI/180,dx=Math.cos(angle),dy=Math.sin(angle)
  const [w,h]=o.extent,a=w/2,b=h/2
  const edge=Math.min(a/Math.abs(dx),b/Math.abs(dy))
  let t=edge
  if(o.primitive==='oval')t=1/Math.hypot(dx/a,dy/b)
  if(o.shape==='rounded'){
    const r=Math.min(14,a,b),x=a-r,y=b-r
    if(Math.abs(dx)*edge>x&&Math.abs(dy)*edge>y){
      const m=x*Math.abs(dx)+y*Math.abs(dy)
      t=m+Math.sqrt(Math.max(0,m*m-x*x-y*y+r*r))
    }
  }
  if(o.primitive==='polygon'){
    const points=polygon(o,outlines[o.shape])
    t=0
    for(let i=0;i<points.length;i++){
      const [x,y]=points[i],[u,v]=points[(i+1)%points.length]
      const d=cross(dx,dy,u-x,v-y)
      if(Math.abs(d)<1e-8)continue
      const f=cross(x-o.x,y-o.y,dx,dy)/d
      if(f>=-1e-7&&f<=1.0000001)t=Math.max(t,cross(x-o.x,y-o.y,u-x,v-y)/d)
    }
  }
  const at=d=>[round(o.x+dx*d),round(o.y+dy*d)]
  return [at(t),at(edge+18)]
}

// Open interiors are blocked. Border travel lets adjacent segments share a lane.
export function clear(p,q,boxes){
  return !boxes.some(box=>{
    let enter=0,leave=1
    for(let k=0;k<2;k++){
      const d=q[k]-p[k]
      if(!d){
        if(p[k]<=box[k]||p[k]>=box[k+2])return false
      }else{
        const a=(box[k]-p[k])/d,b=(box[k+2]-p[k])/d
        enter=Math.max(enter,Math.min(a,b))
        leave=Math.min(leave,Math.max(a,b))
      }
    }
    return enter<leave
  })
}
function between(p,q,boxes,manual){
  if((manual||p[0]===q[0]||p[1]===q[1])&&clear(p,q,boxes))return [p,q]
  // Fast path for a single elbow, then search the visibility grid around obstructing nodes.
  for(const m of [[p[0],q[1]],[q[0],p[1]]])if(clear(p,m,boxes)&&clear(m,q,boxes))return [p,m,q]
  const axes=[0,1].map(i=>[...new Set([p[i],q[i],...boxes.flatMap(b=>[b[i],b[i+2]])])].sort((a,b)=>a-b))
  const open=[{p,cost:0,score:0,axis:-1,path:[p]}],best=new Map()
  while(open.length){
    open.sort((a,b)=>b.score-a.score)
    const cur=open.pop()
    if(same(cur.p,q))return cur.path
    const key=cur.p+':'+cur.axis
    if(best.has(key))continue
    best.set(key,cur.cost)
    for(let i=0;i<2;i++)for(const step of [-1,1]){
      const n=cur.p.slice(),axis=axes[i]
      n[i]=axis[axis.indexOf(n[i])+step]
      if(n[i]==null||best.has(n+':'+i)||!clear(cur.p,n,boxes))continue
      const cost=cur.cost+distance(cur.p,n)+(cur.axis<0||i===cur.axis?0:16)
      open.push({p:n,axis:i,cost,score:cost+distance(n,q),path:[...cur.path,n]})
    }
  }
  return null
}
export const bends=o=>o.route?o.route.split(' ').map(s=>s.split(',').map(Number)):[]
export function connector(edge,nodes,outlines){
  const a=nodes.find(o=>o.id===edge.start),b=nodes.find(o=>o.id===edge.end)
  const centre=o=>[o.x,o.y]
  const turns=bends(edge).filter(p=>!nodes.some(o=>inside(p,rect(o))))
  function end(o,angle,toward){
    const x=toward[0]-o.x,y=toward[1]-o.y
    const side=Math.abs(x)>Math.abs(y)?(x>0?0:180):(y>0?90:270)
    return port(o,angle??side,outlines)
  }
  const [p,u]=end(a,edge.tail,turns[0]??centre(b)),[q,v]=end(b,edge.tip,turns.at(-1)??centre(a))
  const boxes=nodes.map(o=>rect(o,6)),tight=nodes.map(o=>rect(o))
  if(!turns.length&&(p[0]===q[0]||p[1]===q[1])&&clear(p,q,tight))return [p,q]
  const anchors=[u,...turns,v]
  const path=[p]
  for(let i=1;i<anchors.length;i++){
    const start=anchors[i-1],end=anchors[i]
    const leg=between(start,end,boxes,!!turns.length)||between(start,end,tight,!!turns.length)||[start,end]
    for(const point of leg)if(!same(point,path.at(-1)))path.push(point)
  }
  path.push(q)
  const result=[]
  for(const point of path){
    const r=result.at(-2),s=result.at(-1)
    if(r&&((r[0]===s[0]&&s[0]===point[0])||(r[1]===s[1]&&s[1]===point[1]))&&
      !turns.some(t=>same(t,s))&&distance(r,point)>=distance(r,s))result.pop()
    result.push(point)
  }
  return result
}
export function midpoint(points){
  let half=points.slice(1).reduce((s,p,i)=>s+distance(p,points[i]),0)/2
  for(let i=1;i<points.length;i++){
    const a=points[i-1],b=points[i],length=distance(a,b)
    if(half<=length&&length)return a.map((v,k)=>round(v+(b[k]-v)*half/length))
    half-=length
  }
  return points[0]
}
