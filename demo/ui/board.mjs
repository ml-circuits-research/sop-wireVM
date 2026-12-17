import {handles} from './handles.mjs?v=studio4'
import {floating} from './floating.mjs?v=studio4'
import {inspector,picker,legend} from './properties.mjs?v=studio4'
import {intent} from './build/wire/editor-intent.mjs?v=studio4'

const el=id=>document.getElementById(id)
const ns='http://www.w3.org/2000/svg'
const presets={
  row:[[7,18],[20,18],[33,18]],column:[[20,6],[20,18],[20,30]],
  grid:[[12,10],[28,10],[12,26],[28,26]],
  ring:[[20,5],[35,16],[29,30],[11,30],[5,16]],
  hub:[[20,18],[8,6],[32,6],[8,30],[32,30]],
  tree:[[20,6],[7,29],[20,29],[33,29]],flow:[[7,18],[32,6],[32,18],[32,30]]
}
function layoutIcon(name){
  const points=presets[name],svg=document.createElementNS(ns,'svg')
  svg.setAttribute('viewBox','0 0 40 36')
  svg.setAttribute('aria-hidden','true')
  const add=(tag,attrs)=>{
    const child=document.createElementNS(ns,tag)
    for(const [k,v] of Object.entries(attrs))child.setAttribute(k,v)
    svg.append(child)
  }
  if(['tree','hub','flow'].includes(name))
    for(const [x,y] of points.slice(1))add('line',{x1:points[0][0],y1:points[0][1],x2:x,y2:y,stroke:'#91b5ad'})
  for(const [i,[x,y]] of points.entries())add('circle',{cx:x,cy:y,r:4,fill:i?'#34786d':'#d88838'})
  return svg
}

export function attachBoard(submit) {
  const preview=el('preview'),link=el('svg'),sheet=el('sheet'),hits=el('hit-map'),panel=el('inspector')
  const menu=el('layout-list'),select=el('objects')
  let current,zoom=1,busy=true,via='direct',selected='',frame
  const place=floating(panel,el('surface'))
  const edit=handles(hits,(id,fields,gesture)=>{
    selected=id
    send({kind:'properties',target:id,fields,...gesture})
  },choose)
  function mode(next){
    via=next
    for(const id of ['direct','translated']){
      el(id).setAttribute('aria-selected',String(id===via))
      el(id).tabIndex=id===via?0:-1
    }
    el('surface').setAttribute('aria-labelledby',via)
    el('mode-note').textContent=via==='direct'?'Board actions run tools directly. Chat and voice use the model or a shortcut.':
      'The model reads your edit in English. It may ignore distances. Use Direct for precision.'
    el('board').dataset.mode=via
  }
  for(const id of ['direct','translated']){
    el(id).onclick=()=>mode(id)
    el(id).onkeydown=e=>{
      if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){
        e.preventDefault()
        mode(e.key==='Home'?'direct':e.key==='End'?'translated':via==='direct'?'translated':'direct')
        el(via).focus()
      }
    }
  }
  function scale(value) {
    zoom=Math.max(.5,Math.min(4,value))
    sheet.style.width=sheet.style.height=zoom*100+'%'
    el('fit').textContent=zoom===1?'Fit':Math.round(100*zoom)+'%'
    el('fit').ariaLabel='Fit to board. Current zoom '+Math.round(100*zoom)+' percent'
    el('smaller').disabled=zoom===.5
    el('bigger').disabled=zoom===4
  }
  el('smaller').onclick=()=>scale(zoom-.25)
  el('bigger').onclick=()=>scale(zoom+.25)
  el('fit').onclick=()=>{scale(1);frame=null;if(current)paint(current)}
  function send(action){
    if(!current||busy)return
    submit({...action,via},intent(current,action))
  }
  el('undo').onclick=()=>send({kind:current.pending?'cancel':'undo'})
  el('redo').onclick=()=>send({kind:'redo'})
  function showLayouts(open){
    menu.hidden=!open
    el('layouts').setAttribute('aria-expanded',String(open))
  }
  el('layouts').onclick=()=>showLayouts(menu.hidden)
  document.addEventListener('pointerdown',e=>{if(!e.target.closest('.layout-picker'))showLayouts(false)})
  document.addEventListener('keydown',e=>{
    if(e.key!=='Escape')return
    if(!menu.hidden)showLayouts(false)
    else if(!edit.cancel()&&!busy)choose('')
  })
  function layoutButtons(){
    menu.replaceChildren()
    for(const preset of current.layouts){
      const b=document.createElement('button')
      b.dataset.layout=preset
      b.append(layoutIcon(preset),preset[0].toUpperCase()+preset.slice(1))
      b.onclick=()=>{
        showLayouts(false)
        const picked=current.objects.find(o=>o.id===selected&&o.kind==='node')
        const first=preset==='hub'?picked?.id||current.objects.find(o=>o.id===current.focus&&o.kind==='node')?.id:undefined
        send({kind:'layout',preset,first})
      }
      menu.append(b)
    }
  }
  function lock(active){
    busy=active
    el('blank').disabled=el('add-object').disabled=busy||!current
    el('undo').disabled=busy||!current?.canUndo
    el('redo').disabled=busy||!current?.canRedo
    el('layouts').disabled=busy||!current
    select.disabled=el('legend').disabled=busy||!current?.objects.length
    menu.inert=panel.inert=busy
    hits.style.pointerEvents=busy?'none':''
    if(busy){edit.cancel();showLayouts(false)}
  }
  function choose(key,notify=false){
    if(!current)return
    const resetPanel=key!==selected
    selected=key
    el('legend').setAttribute('aria-pressed',String(key==='legend'))
    picker(select,current,selected)
    if(key==='legend')legend(panel,current,id=>choose(id,!!id))
    else inspector(panel,current,key,send,()=>choose(''))
    for(const target of hits.children)target.classList.toggle('picked',target.dataset.id===key)
    if(resetPanel)panel.scrollTop=0
    place(Array.from(hits.children).find(g=>g.dataset.id===key),resetPanel)
    edit.display(current,key)
    if(notify&&key)send({kind:'select',target:key})
  }
  select.onchange=()=>choose(select.value,true)
  el('legend').onclick=()=>choose(selected==='legend'?'':'legend')
  el('add-object').onclick=()=>choose('new')

  // Keep generated SVG in the image. Only whitelisted geometry enters the pointer overlay.
  function overlay(doc){
    hits.setAttribute('viewBox',doc.documentElement.getAttribute('viewBox'))
    hits.replaceChildren()
    for(const g of doc.querySelectorAll('g[id][data-kind]')){
      const target=document.createElementNS(ns,'g')
      target.dataset.id=g.id
      target.dataset.kind=g.dataset.kind
      for(const e of g.children){
        if(!['rect','polygon','ellipse','polyline'].includes(e.localName))continue
        if(e.localName==='polyline'&&g.dataset.kind!=='edge')continue
        const item=document.createElementNS(ns,e.localName)
        for(const k of ['x','y','width','height','rx','ry','cx','cy','points'])
          if(e.hasAttribute(k))item.setAttribute(k,e.getAttribute(k))
        target.append(item)
      }
      hits.append(target)
    }
  }
  // Freeze the on-screen frame across selections and edits that fit. The downloaded
  // SVG always has its own tightly fitted viewBox. Fit explicitly recentres the board.
  function project(svg,reset){
    const doc=new DOMParser().parseFromString(svg,'image/svg+xml'),root=doc.documentElement
    const next=root.getAttribute('viewBox').split(' ').map(Number)
    if(reset||!frame||next.some((v,i)=>i<2?v<frame[i]-92:v+next[i-2]>frame[i]+frame[i-2]+92))
      frame=next
    const [x,y,w,h]=frame
    for(const [k,v] of Object.entries({width:w,height:h,viewBox:frame.join(' ')}))root.setAttribute(k,v)
    root.firstElementChild.setAttribute('fill','transparent')
    overlay(doc)
    return new XMLSerializer().serializeToString(root)
  }
  function paint(board,reset=false,turn){
    if(reset){scale(1);selected=''}
    edit.cancel()
    const fresh=!current?.objects.length||!board.objects.length||turn?.program?.includes('tool.draw-layout')
    current=board
    const {objects,svg,pending,bars=[]}=board
    const count=kind=>objects.filter(o=>o.kind===kind).length
    const number=(n,word)=>n+' '+word+(n===1?'':'s')
    el('counts').textContent=[number(count('node'),'node'),number(count('edge'),'arrow'),
      ...(count('group')?[number(count('group'),'group')]:[]),...(bars.length?[number(bars.length,'bar')]:[])].join(' · ')
    el('undo').textContent=pending?'Cancel':'Undo'
    const labels=new Map(objects.map(o=>[o.id,o.label]))
    preview.alt=objects.map(o=>o.kind==='edge'?labels.get(o.start)+' → '+labels.get(o.end)+' '+o.label:o.colour+' '+o.kind+' '+o.label).concat(bars.map(([k,v])=>k+' '+v)).join(', ')
    if(preview.src)URL.revokeObjectURL(preview.src)
    if(link.hasAttribute('href'))URL.revokeObjectURL(link.href)
    const image=text=>URL.createObjectURL(new Blob([text],{type:'image/svg+xml;charset=utf-8'}))
    link.href=image(svg)
    preview.src=image(project(svg,reset||fresh))
    link.hidden=preview.hidden=!objects.length&&!bars.length
    el('empty').hidden=!preview.hidden
    el('empty').textContent='Add your first node in the chat or use + Add.'
    el('message').placeholder=pending?'Answer the question…':'Chat or describe a change…'
    if(!menu.children.length)layoutButtons()
    const preset=board.layout||'row'
    const name=preset[0].toUpperCase()+preset.slice(1)
    const layouts=el('layouts')
    layouts.textContent=name+' ▾'
    layouts.title='Layout · '+name+(board.manualLayout?' · manual positions preserved':' · used for new nodes')
    layouts.setAttribute('aria-label',layouts.title)
    for(const b of menu.children)b.setAttribute('aria-pressed',String(b.dataset.layout===preset))
    if(selected==='new'&&turn?.status==='changed')selected=current.focus
    if(selected!=='new'&&selected!=='legend'&&!labels.has(selected))selected=''
    if(!objects.length&&selected==='legend')selected=''
    if(turn?.status!=='refused'||panel.hidden||selected==='legend')choose(selected)
    else{
      for(const target of hits.children)target.classList.toggle('picked',target.dataset.id===selected)
      edit.display(current,selected)
    }
  }
  return {paint,lock}
}
