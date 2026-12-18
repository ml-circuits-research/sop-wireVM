import {answerReset} from './reset-consent.mjs'
import {apiMenu,apiProfile,apiSettings,configureApi,notice,label,watchApi} from './api-settings.mjs'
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
  const api=panes.find(p=>p.select.value==='apiLLM')
  $('.local').classList.toggle('external',!!api)
  set($('.local'),api?'External API selected':'Runs in this browser')
  $('#api-warning').hidden=!api
  $('#api-input-group').hidden=!api
  $('#api-input').disabled=busy
  if(api){
    set($('#api-warning'),'Model '+api.letter+' · '+notice(apiSettings()))
    if(!api.worker)button.disabled=true
  }
  for(const p of panes){
    p.select.disabled=busy&&!p.failed
    p.select.querySelector('[value="apiLLM"]').disabled=!!api&&api!==p
  }
}
// Never replay existing requests through a paid service without consent.
function switchModel(p){
  if(p.select.value==='apiLLM'){
    const config=apiSettings()
    if(!config){
      p.select.value=p.selected
      configureApi(config=>{
        if(config){
          p.select.value='apiLLM'
          switchModel(p)
        }else refresh()
      })
      return
    }
    if(requests.length&&!confirm('Replay all '+requests.length+' previous requests through '+label(config)+'? This sends their content and may incur API charges.')){
      p.select.value=p.selected
      if(p.inputMode)$('#api-input').value=p.inputMode
      return
    }
  }
  open(p)
}
function suspendApi(){
  for(const p of panes)if(p.selected==='apiLLM'){
    p.worker?.terminate()
    p.worker=null
    p.busy=false
    p.failed=true
    set(p.status,'API settings changed. Choose another model or reopen API settings.')
  }
  refresh()
}
$('#api-input').onchange=()=>{
  const pane=panes.find(p=>p.selected==='apiLLM')
  if(pane)switchModel(pane)
}
watchApi(suspendApi)
$('#api-settings').onclick=()=>configureApi(config=>{
  suspendApi()
  if(config)for(const p of panes)if(p.selected==='apiLLM')switchModel(p)
})
function open(p){
  p.worker?.terminate()
  p.worker=null
  p.log.replaceChildren()
  p.count=0
  p.busy=false
  p.failed=false
  p.node.classList.remove('failed')
  const selected=p.selected=p.select.value
  const external=selected==='apiLLM'
  const config=external?apiSettings():undefined
  p.inputMode=$('#api-input').value
  const syntax=p.inputMode==='syntax'
  const model=external?'apiLLM · '+label(config)+' · '+(syntax?'rVSS syntax':'NL Direct')+' · '+apiMenu:selected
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
  worker.onerror=e=>p.worker===worker&&fail(e.message||'Worker could not load. Please reload.')
  p.valid=()=>!external||JSON.stringify(apiSettings())===JSON.stringify(config)
  worker.onmessage=({data})=>{
    if(p.worker!==worker)return
    if(data.type==='confirmDiagramReset'){answerReset(data,p.select.selectedOptions[0].textContent);return}
    if(data.booted){worker.postMessage({start:selected,api:config?{...config,syntax}:undefined});return}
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
      if(data.apiLines){
        const steps=block(card,'details','')
        block(steps,'summary','API steps')
        block(steps,'pre',data.apiLines.join('\n'))
      }
      const digest=external?apiProfile:files[selected==='toolLLM'?'gemma/model.json':selected+'.zip']
      const key=JSON.stringify([p.letter,p.count,model,digest,reply.textContent,calls,data.evidence,data.apiLines])
      if(!reviews.has(key)){
        const lines=['Model '+p.letter+' · '+model+' · '+digest.slice(0,12)+' · turn '+p.count,
          'Calls · '+calls,...(data.apiLines??(data.events?['Results · '+data.events]:[])),...(data.evidence??[]).map(t=>'Source · '+t)]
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
  set(p.status,p.busy?'Processing turn '+(p.count+1)+' of '+requests.length:p.selected==='apiLLM'?label(apiSettings())+' · '+apiMenu+' · Ready':'Ready')
  if(p.busy){
    if(!p.valid())return suspendApi()
    p.worker.postMessage({text:requests[p.count]})
  }
  refresh()
}
for(const [i,letter] of ['A','B'].entries()){
  const node=$('#pane').content.firstElementChild.cloneNode(true)
  $('#panes').append(node)
  set(node.querySelector('b'),letter)
  const p={node,letter,select:node.querySelector('select'),log:node.querySelector('.results'),status:node.querySelector('.status')}
  p.select.setAttribute('aria-label','Model '+letter)
  for(const m of items)p.select.add(new Option(m.label??m.mode+' · '+describe[m.arm],m.name))
  p.select.add(new Option('apiLLM · LLM via API (external)','apiLLM'))
  if(i)p.select.add(new Option('Compare later',''))
  p.select.value=items.find(m=>m.mode===(i?'wireVSS':'toolVSS')&&m.arm==='typed')?.name??items[i]?.name??''
  p.select.onchange=()=>switchModel(p)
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
