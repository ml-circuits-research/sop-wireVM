import {polygon} from './build/wire/editor-geometry.mjs?v=studio4'

function gallery(board,shape){
  const group=make('div',null,'shape-gallery wide')
  for(const key of board.shapes){
    const b=make('button')
    b.type='button'
    b.title=title(key)
    b.setAttribute('aria-label','Use '+key)
    const ns='http://www.w3.org/2000/svg'
    const svg=document.createElementNS(ns,'svg')
    svg.setAttribute('viewBox','0 0 44 32')
    const outline=(type,attrs)=>{
      const p=document.createElementNS(ns,type)
      for(const [k,v] of Object.entries(attrs))p.setAttribute(k,v)
      svg.append(p)
    }
    const square=['circle','square','star','pentagon','cross'].includes(key)
    const o={x:22,y:16,extent:[square?26:38,26],shape:key}
    if(key==='circle'||key==='ellipse')outline('ellipse',{cx:22,cy:16,rx:o.extent[0]/2,ry:13})
    else if(['square','rectangle','rounded'].includes(key))outline('rect',{x:square?9:3,y:3,width:o.extent[0],height:26,rx:key==='rounded'?6:0})
    else outline('polygon',{points:polygon(o,board.outlines[key]).join(' ')})
    if(board.details[key])outline('polyline',{points:polygon(o,board.details[key]).join(' '),fill:'none'})
    b.append(svg)
    b.onclick=()=>{
      shape.value=key
      shape.dispatchEvent(new Event('change',{bubbles:true}))
    }
    group.append(b)
  }
  function highlight(){
    for(const [i,b] of Array.from(group.children).entries())b.setAttribute('aria-pressed',String(board.shapes[i]===shape.value))
  }
  shape.addEventListener('change',highlight)
  highlight()
  return group
}
const make=(tag,label,cls)=>{
  const e=document.createElement(tag)
  if(label)e.textContent=label
  if(cls)e.className=cls
  return e
}
const title=value=>value[0].toUpperCase()+value.slice(1)
const label=(o,objects)=>o.kind!=='edge'?o.label:
  (o.label?o.label+' · ':'')+objects.find(a=>a.id===o.start).label+' → '+objects.find(a=>a.id===o.end).label

export function inspector(root,board,selection,send,close){
  root.replaceChildren()
  root.hidden=!selection
  if(!selection)return
  const adding=selection==='new',o=board.objects.find(a=>a.id===selection)
  if(!adding&&!o){close();return}
  const node=o?.kind==='node',edge=o?.kind==='edge'
  const targets=board.objects.filter(a=>a.kind==='node')
  const head=make('div',null,'inspect-head')
  const dismiss=make('button','×')
  dismiss.setAttribute('aria-label','Close properties')
  dismiss.onclick=close
  head.append(make('h3',adding?'Add a node':'Properties'),dismiss)
  const form=make('form')
  form.id='properties'
  const initial={},inputs={}
  const field=(key,name,value,options=null,type='text',wide=false)=>{
    const wrap=make('label',name,wide?'wide':'')
    const edit=make(options?'select':'input')
    edit.name=key
    if(options){
      for(const v of options)edit.add(typeof v==='string'?new Option(title(v),v):new Option(v.label,v.id))
    }else{
      edit.type=type
      if(type==='text')edit.maxLength=80
      if(type==='number')edit.step=1
      edit.required=!(key==='label'&&edge||key==='font')
    }
    edit.value=initial[key]=String(value)
    inputs[key]=edit
    wrap.append(edit)
    form.append(wrap)
    return edit
  }
  const button=(name,run,cls)=>{
    const b=make('button',name,cls)
    b.type='button'
    b.onclick=run
    return b
  }
  const apply=make('button',adding?'Add to diagram':'Apply changes','primary wide')
  apply.type='submit'
  root.append(head)
  if(o){
    root.append(make('p',title(o.kind)+' · '+label(o,board.objects),'selected-name'))
    if(o.kind==='group')root.append(make('p',o.members.map(k=>board.objects.find(a=>a.id===k).label).join(', '),'members'))
  }
  const name=field('label',edge?'Arrow label':'Label',o?.label??'',null,'text',true)
  name.placeholder=adding?'New name':edge?'Optional':'Name'
  if(node||adding)field('shape','Shape',o?.shape??'rounded',board.shapes,'text',adding)
  if(adding)form.append(gallery(board,inputs.shape))
  if(edge)field('style','Line',o.style,board.styles)
  if(!adding){
    const inks=Object.keys(board.ink)
    field('colour','Stroke',o.colour,inks,'text',o.kind==='group')
    const swatches=make('div',null,'swatches wide')
    function highlight(){
      for(const b of swatches.children)b.setAttribute('aria-pressed',String(b.title===inputs.colour.value))
    }
    for(const k of inks){
      if(k==='gray')continue
      const b=button('',()=>{inputs.colour.value=k;inputs.colour.dispatchEvent(new Event('change',{bubbles:true}))})
      b.style.backgroundColor=board.ink[k]
      b.title=k
      b.setAttribute('aria-label','Stroke '+k)
      swatches.append(b)
    }
    form.append(swatches)
    inputs.colour.onchange=highlight
    highlight()
    if(!edge)field('background','Fill',o.background||'auto',['auto',...inks],'text',!node)
    if(node){
      const [w,h,font]=o.extent
      const size=field('font','Text px',o.font||'',null,'number')
      size.placeholder='Auto · '+font
      size.min=1
      field('width','Width',w,null,'number').min=1
      field('height','Height',h,null,'number').min=1
      for(const [dim,other] of [['width','height'],['height','width']])
        inputs[dim].oninput=()=>{if(['square','circle'].includes(inputs.shape.value))inputs[other].value=inputs[dim].value}
      field('x','Centre X',o.x,null,'number')
      field('y','Centre Y',o.y,null,'number')
    }
    if(edge){
      field('start','From',o.start,targets)
      field('end','To',o.end,targets)
    }
  }
  form.append(apply)
  root.append(form)
  const changes=()=>{
    const result={}
    for(const [k,input] of Object.entries(inputs)){
      const v=input.value.trim()
      if(v!==initial[k])result[k]=k==='font'&&!v?'auto':v
    }
    if('width' in result||'height' in result){
      result.width=inputs.width.value
      result.height=inputs.height.value
    }
    return result
  }
  const update=()=>{
    apply.disabled=adding?!name.value.trim():!Object.keys(changes()).length
    if(edge)inputs.end.setCustomValidity(inputs.start.value===inputs.end.value?'Choose two different nodes.':'')
  }
  form.oninput=form.onchange=update
  update()
  form.onsubmit=e=>{
    e.preventDefault()
    if(adding)send({kind:'node',shape:inputs.shape.value,label:name.value.trim()})
    else send({kind:'properties',target:o.id,fields:changes()})
  }
  if(adding){name.focus();return}
  if(node&&targets.length>1){
    const line=make('div',null,'connect-to')
    const to=make('select')
    to.setAttribute('aria-label','Connect to')
    for(const t of targets)if(t.id!==o.id)to.add(new Option(t.label,t.id))
    line.append(to,button('Connect',()=>send({kind:'arrow',target:o.id,to:to.value})))
    root.append(line)
  }
  if(edge){
    root.append(make('p','Drag a line to bend it. Move either orange end along the shape or onto another node.'))
    const fields={}
    if(o.route)fields.route='auto'
    for(const k of ['tail','tip'])if(o[k]!=null)fields[k]='auto'
    if(o.route)root.append(button('Remove last bend',()=>send({kind:'properties',target:o.id,fields:{route:o.route.split(' ').slice(0,-1).join(' ')||'auto'}})))
    if(Object.keys(fields).length)root.append(button('Auto route',()=>send({kind:'properties',target:o.id,fields}),'auto-route'))
  }
  const actions=make('div',null,'actions')
  const kind=node?'copy':edge?'reverse':'ungroup'
  actions.append(button(title(kind),()=>send({kind,target:o.id})),button('Delete',()=>send({kind:'delete',target:o.id}),'remove'))
  root.append(actions)
}

export function picker(select,board,selected){
  select.replaceChildren(new Option('Objects',''))
  for(const o of board.objects)select.add(new Option(label(o,board.objects),o.id))
  select.value=selected==='new'?'':selected
}

// The key is a view of the current connections. Its entries always follow the object IDs.
export function legend(root,board,select){
  root.hidden=false
  const head=make('div',null,'inspect-head')
  const close=make('button','×')
  close.setAttribute('aria-label','Close legend')
  close.onclick=()=>select('')
  head.append(make('h3','Legend'),close)
  root.replaceChildren(head)
  for(const kind of ['edge','node','group']){
    const entries=board.objects.filter(o=>o.kind===kind)
    if(!entries.length)continue
    root.append(make('h4',kind==='edge'?'Connections':title(kind)+'s'))
    for(const o of entries){
      const b=make('button',null,'key-entry'),sample=make('span',null,'key-'+kind)
      sample.style.borderColor=board.ink[o.colour]
      if(kind==='edge')sample.style.borderTopStyle=o.style
      if(o.background)sample.style.backgroundColor=board.ink[o.background]
      b.append(sample,document.createTextNode(label(o,board.objects)))
      b.onclick=()=>select(o.id)
      root.append(b)
    }
  }
}
