import {addFeedback} from './feedback.mjs'
import {transcript} from './transcript.mjs'
const $=q=>document.querySelector(q)
const {items,files}=await (await fetch('./manifest.json',{cache:'no-cache'})).json()
const describe={baseline:'60 operations',plain:'66 · without value types',typed:'66 · with value types'}
const requests=[],panes=[],reviews=new Map()
const button=$('#send'),input=$('#request')
const set=(el,text)=>{el.textContent=text}
function block(parent,tag,text){
  const el=document.createElement(tag)
  set(el,text)
  parent.append(el)
  return el
}
function refresh(){
  const busy=panes.some(p=>p.busy)
  const active=panes.filter(p=>p.worker)
  button.disabled=busy||active.length===0
  button.firstChild.textContent=active.length===2?'Send to both ':'Send '
  $('#reset').disabled=busy||requests.length===0
  $('#export').disabled=busy||reviews.size===0
  for(const p of panes)p.select.disabled=busy&&!p.failed
}
function open(p){
  p.worker?.terminate()
  p.worker=null
  p.log.replaceChildren()
  p.count=0
  p.busy=false
  p.failed=false
  p.node.classList.remove('failed')
  const selected=p.select.value
  if(!selected){
    p.node.classList.add('idle')
    set(p.status,'Single model mode')
    refresh()
    return
  }
  p.node.classList.remove('idle')
  p.busy=true
  refresh()
  const worker=p.worker=new Worker('./worker.mjs',{type:'module'})
  const fail=reason=>{
    worker.terminate()
    p.worker=null
    p.busy=false
    p.failed=true
    p.node.classList.add('failed')
    set(p.status,reason)
    refresh()
  }
  worker.onerror=e=>fail(e.message||'Worker could not load. Please reload.')
  worker.onmessage=({data})=>{
    if(data.booted){worker.postMessage({start:selected});return}
    if(data.stage){set(p.status,data.stage);return}
    if(data.error&&!p.initialized){fail(data.error);return}
    if(data.svg){
      if(p.url)URL.revokeObjectURL(p.url)
      p.url=URL.createObjectURL(new Blob([data.svg],{type:'image/svg+xml'}))
      p.node.querySelector('img').src=p.url
    }
    if(data.ready)p.initialized=true
    if(data.done||data.error){
      const card=document.createElement('article')
      p.log.prepend(card)
      block(card,'small','Turn '+(p.count+1)+(data.elapsed!=null?'  ·  '+data.elapsed+' ms':''))
      block(card,'p',requests[p.count++])
      const reply=block(card,'h2',data.answer||data.error)
      if(data.failed||data.error)reply.classList.add('fail')
      for(const source of data.evidence||['No result'])block(card,'div',source).className='evidence'
      const detail=block(card,'details','')
      block(detail,'summary','Tool calls')
      const calls=data.calls||'No valid calls'
      block(detail,'pre',calls)
      if(data.events){
        const output=block(card,'details','')
        block(output,'summary','Returned wires')
        block(output,'pre',data.events)
      }
      const digest=files[selected==='toolLLM'?'gemma/model.json':selected+'.zip']
      const key=JSON.stringify([p.letter,p.count,selected,digest,reply.textContent,calls,data.evidence])
      if(!reviews.has(key)){
        const lines=['Model '+p.letter+' · '+selected+' · '+digest.slice(0,12)+' · turn '+p.count,
          'Calls · '+calls,...(data.evidence??[]).map(t=>'Source · '+t)]
        const turn={user:requests[p.count-1],source:'typed',text:reply.textContent,rating:null,comparison:{lines}}
        const controls=document.createElement('div')
        addFeedback(controls,turn)
        reviews.set(key,{turn,controls,number:p.count,letter:p.letter})
      }
      card.append(reviews.get(key).controls)
    }
    next(p)
  }
  p.initialized=false
  set(p.status,'Opening model…')
}
function next(p){
  p.busy=p.count<requests.length
  set(p.status,p.busy?'Processing turn '+(p.count+1)+' of '+requests.length:'Ready')
  if(p.busy)p.worker.postMessage({text:requests[p.count]})
  refresh()
}
for(const [i,letter] of ['A','B'].entries()){
  const node=$('#pane').content.firstElementChild.cloneNode(true)
  $('#panes').append(node)
  set(node.querySelector('b'),letter)
  const p={node,letter,select:node.querySelector('select'),log:node.querySelector('.results'),status:node.querySelector('.status')}
  p.select.setAttribute('aria-label','Model '+letter)
  for(const m of items)p.select.add(new Option(m.mode+' · '+describe[m.arm],m.name))
  if(i)p.select.add(new Option('Compare later',''))
  p.select.value=items.find(m=>m.mode===(i?'wireVSS':'toolVSS')&&m.arm==='typed')?.name??items[i]?.name??''
  p.select.onchange=()=>open(p)
  panes.push(p)
  open(p)
}
$('form').onsubmit=e=>{
  e.preventDefault()
  if(!input.value.trim()||button.disabled)return
  requests.push(input.value.trim())
  input.value=''
  for(const p of panes)if(p.worker)next(p)
  input.focus()
}
input.onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('form').requestSubmit()}
}
$('#export').onclick=()=>{
  const turns=[...reviews.values()].sort((a,b)=>a.number-b.number||a.letter.localeCompare(b.letter)).map(r=>r.turn)
  const file=new Blob([transcript('WireVM · Model comparison · rVSS','browser',turns)],{type:'text/plain;charset=utf-8'})
  const a=document.createElement('a')
  a.href=URL.createObjectURL(file)
  a.download='circuit-chat-rvss-'+Date.now()+'.txt'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
$('#reset').onclick=()=>{
  if([...reviews.values()].some(r=>r.turn.rating)&&!confirm('Start over and clear ratings? Use Save chat first to keep them.'))return
  reviews.clear()
  requests.length=0
  for(const p of panes)if(p.worker){
    p.log.replaceChildren()
    p.count=0
    p.busy=true
    p.worker.postMessage({reset:true})
  }
  refresh()
}
