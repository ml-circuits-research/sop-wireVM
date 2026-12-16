// Geometry and layout checks live together, apart from the learned model and the chat UI.
const escape=text=>text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const font='system-ui, sans-serif'
const ctx=typeof OffscreenCanvas==='undefined'?null:new OffscreenCanvas(1,1).getContext('2d')
function measure(text,size){
  if(!ctx)return Math.ceil([...text].length*size*.8)
  ctx.font='600 '+size+'px '+font
  return Math.ceil(ctx.measureText(text).width)
}
function light(hex){
  const c=hex.slice(1).match(/../g).map(s=>parseInt(s,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
  return c[0]*.2126+c[1]*.7152+c[2]*.0722
}
function check(ok){if(!ok)throw Error('Cannot fit that edit safely')}
export function renderChecked(scene,catalog){
  const nodes=scene.objects.filter(o=>o.kind==='node')
  const groups=scene.objects.filter(o=>o.kind==='group')
  const arrows=scene.objects.filter(o=>o.kind==='edge')
  const top=60+arrows.length*70, palette=catalog.colour
  const margin=Math.max(36,...arrows.map(l=>Math.ceil(measure(l.label,17)/2)+18))
  let x=margin
  const blocks=[],pos=new Map(),tags=[],parts=[]
  for(const node of nodes){
    if(pos.has(node.id))continue
    const group=groups.find(g=>g.members.includes(node.id))
    const set=group?nodes.filter(n=>group.members.includes(n.id)):[node]
    const left=x
    for(const o of set){
      const ratio=Number(catalog.size[o.size]),size=Math.round(20*ratio)
      const w=Math.max(Math.round(158*ratio),measure(o.label,size)+64)
      const h=Math.round(78*ratio)
      pos.set(o.id,{x,y:top+Math.round((106-h)/2),w,h,size})
      x+=w+50
    }
    if(group){
      const w=Math.max(x-50-left+48,measure(group.label,16)+52)
      blocks.push({group,x:left-24,y:top-20,w,h:175})
      x=left+w+42
    }else x+=24
  }
  const width=Math.max(300,x-74+margin),height=top+(groups.length?184:136)
  function inside(l,t,r,b){check(l>=0&&t>=0&&r<=width&&b<=height&&r>l&&b>t)}
  const boxes=[...pos.values()]
  for(const [i,a] of boxes.entries()){
    inside(a.x,a.y,a.x+a.w,a.y+a.h)
    for(const b of boxes.slice(i+1))check(a.x+a.w+12<=b.x||b.x+b.w+12<=a.x)
  }
  function rect(o,x,y,w,h,r,fill,ink,dash=''){
    inside(x,y,x+w,y+h)
    parts.push('<g id="'+o.id+'" data-kind="'+o.kind+'"><rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+
      '" rx="'+r+'" stroke="'+ink+'" stroke-width="2" fill="'+fill+'" '+dash+'/>')
  }
  function tag(text,x,y,size,bg){
    const half=measure(text,size)/2
    inside(x-half,y-size,x+half,y+size*.4)
    tags.push({left:x-half,right:x+half,top:y-size,bottom:y+size*.4})
    const color=light(bg)>.18?'#071a20':'#ffffff'
    parts.push('<text x="'+x+'" y="'+y+'" text-anchor="middle" font-size="'+size+'" fill="'+color+
      '" font-family="'+font+'" font-weight="600">'+escape(text)+'</text></g>')
  }
  for(const {group:g,x,y,w,h} of blocks){
    for(const [id,node] of pos){
      check(g.members.includes(id)?node.x>=x+12&&node.x+node.w<=x+w-12:node.x+node.w+12<=x||node.x>=x+w+12)
    }
    const bg=palette[g.background]??'#edf2fa'
    rect(g,x,y,w,h,18,bg,palette[g.colour],'stroke-dasharray="7 5"')
    tag(g.label,x+w/2,y+h-17,16,bg)
  }
  for(const o of nodes){
    const {x,y,w,h,size}=pos.get(o.id)
    const ink=palette[o.colour]
    const bg=palette[o.background]??('#'+ink.slice(1).match(/../g).map(s=>
      Math.round(255*.92+parseInt(s,16)*.08).toString(16)).join(''))
    rect(o,x,y,w,h,catalog.shape[o.shape],bg,ink)
    tag(o.label,x+w/2,y+h/2+Math.round(size*.34),size,bg)
  }
  const paths=[]
  arrows.forEach((o,i)=>{
    const a=pos.get(o.start),b=pos.get(o.end)
    check(a&&b&&a!==b)
    const x0=a.x+a.w/2,x1=b.x+b.w/2,lane=top-62-70*i,ink=palette[o.colour]
    const dash=o.style==='solid'?'':' stroke-dasharray="'+catalog.style[o.style]+' 5"'
    parts.push('<g id="'+o.id+'" data-kind="edge" data-from="'+o.start+'" data-to="'+o.end+'">'+
      '<path d="M'+x0+' '+a.y+' V'+lane+' H'+x1+' V'+(b.y-10)+'" stroke="'+ink+'" fill="none" stroke-width="3" stroke-linejoin="round"'+dash+'/>'+
      '<path d="M'+(x1-7)+' '+(b.y-14)+' l7 14 7 -14Z" fill="'+ink+'"/>')
    paths.push({x0,x1,lane,a,b})
    if(o.label)tag(o.label,(x0+x1)/2,lane-13,17,'#ffffff')
    else parts.push('</g>')
  })
  for(const {x0,x1,lane,a,b} of paths){
    check(lane>0&&lane<top)
    for(const box of tags)for(const [x,y] of [[x0,a.y],[x1,b.y]]){
      check(x<=box.left||x>=box.right||y<=box.top||lane>=box.bottom)
    }
  }
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+width+' '+height+'" width="'+width+
    '" height="'+height+'">'+parts.join('')+'</svg>'
}
