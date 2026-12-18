import {answerReset} from './model-comparison/reset-consent.mjs'
import {attachDictation} from './dictation.mjs?v=studio5'
import {addFeedback} from './feedback.mjs?v=studio4'
import {origin,transcript} from './transcript.mjs?v=studio5'
import {readChatPreferences,chatPreferencesKey} from './chat-preferences.mjs?v=studio4'
import manifest from './build/manifest.mjs?v=state1'
import {attachBoard} from './board.mjs?v=studio5'
const el=id=>document.getElementById(id)
const initialPrefs=readChatPreferences()
const prefs={...initialPrefs}
const boardModes=['toolVSS','wireVSS','toolLLM']
const override=new URL(location.href).searchParams.get('mode')
// Respect explicit local links, even on reload. Start a fresh URL to apply new settings.
if(boardModes.includes(override))prefs.mode=override
const external=!!manifest.active&&prefs.mode==='apiLLM'
if(!external&&(prefs.mode==='apiLLM'||manifest.active&&!manifest.active[prefs.mode]))prefs.mode='toolVSS'
const api=external?await import('./model-comparison/api-settings.mjs'):null
const apiConfig=api?.apiSettings()
const directNL=external&&!prefs.apiSyntax
const active=external?{label:'apiLLM · '+(apiConfig?.model??'setup required'),name:'apiLLM · '+api.label(apiConfig)}:manifest.active?.[prefs.mode]
if(external){
  el('runtime').textContent='External API'
  document.querySelector('.about p').textContent=api.label(apiConfig)
  el('external-notice').hidden=false
  el('external-notice').textContent=api.notice(apiConfig)
}
if(active)el('comparison').hidden=false
el('mode-title').textContent=prefs.mode+' · English'
const model=active?.name??manifest.drawing
const language=prefs.mode==='toolLLM'
el('terms').hidden=!language
if(language)el('bytes').textContent=Math.ceil(manifest.gemma.parts.reduce((s,f)=>s+f.bytes,0)/1e6)+' MB'
let restored=false,blank=false
const board=attachBoard((control,label)=>submit(control,label))
const input=el('message'),log=el('log')
const turns=[]
let worker,busy=true,ready=false,waiting
const readerName=prefs.reader==='brainvss'?'brainVSS':'rVSS'
el('active-reader').textContent=directNL?'NL Direct · '+readerName+' values':readerName+' · syntax'
el('active-mode').textContent=active?.label??prefs.mode
el('active-build').textContent=manifest.release.slice(0,10)
input.spellcheck=prefs.spelling==='browser'
input.setAttribute('autocorrect',input.spellcheck?'on':'off')
el('spelling').textContent=({browser:'Browser',symbolic:'Hybrid',off:'Off'})[prefs.spelling]
function node(tag,content,cls='') {
  const n=document.createElement(tag)
  n.className=cls
  n.textContent=content
  return n
}
const spoken=[]
let draft='typed'
function voiceSource(keptText){
  return keptText&&draft!=='voice'?'mixed':'voice'
}
function useExample(text){
  if(busy||voice.listening)return
  input.value=text
  draft='example'
  update()
  input.focus()
}
function nextSpoken(){
  if(!busy&&ready&&spoken.length)submit(undefined,spoken.shift())
}
const voice=attachDictation({button:el('mic'),input,note:el('voice-note'),onChange:update,
  onDraft(keptText){draft=voiceSource(keptText)},
  onSend(text,keptText){
    spoken.push({text,source:voiceSource(keptText)})
    draft='typed'
    nextSpoken()
    update()
  }})

function update(){
  voice.lock(busy)
  input.readOnly=busy||voice.listening
  el('queued').textContent=spoken.length?spoken.length+' queued':''
  const locked=busy||voice.listening
  el('send').disabled=locked||!input.value.trim()
  el('export').disabled=!turns.length
  board?.lock(locked)
  el('help').disabled=locked
  el('save-world').disabled=locked||!ready
  el('load-world').disabled=locked||!ready
}
function scroll(){el('scroll').scrollTop=el('scroll').scrollHeight}
window.addEventListener("resize",()=>{if(turns.length)scroll()})
function state(message,active=false,error=false) {
  busy=active
  el('state').textContent=message
  el('state').className=error?'error':active?'busy':''
  update()
}
function fail(message) {
  if(!ready){spoken.length=0;voice.abort()}
  waiting?.container.remove()
  waiting=null
  if(!ready)resetLabel('Retry loading')
  state(message,!ready,true)
  nextSpoken()
}
function show(turn) {
  const block=node('article','','reply')
  const title=node('div',turn.apiLines?active.label:turn.failure?'No decoded reply':turn.lesson?'Drawing guide':turn.command?'Direct tool':prefs.mode,'who')
  block.append(title)
  if(turn.lesson){
    const list=node('div','','lesson')
    for(const {body,example} of turn.lesson.parts){
      const line=node(example?'button':'p',body)
      if(example){
        line.title='Put this example in the message box'
        line.onclick=()=>useExample(body)
      }
      list.append(line)
    }
    const follow=node('div','','follow')
    for(const topic of turn.lesson.topics){
      const button=node('button','Help '+topic)
      button.onclick=()=>submit({kind:'help',topic},button.textContent)
      follow.append(button)
    }
    list.append(follow)
    block.append(list)
  }else block.append(node('p',turn.failure||turn.text))
  if(turn.comparison){
    const {lines,same}=turn.comparison
    const comparison=node('div','','delta'+(same===false?' different':''))
    for(const line of lines)comparison.append(node('p',line))
    block.append(comparison)
  }
  if(!turn.failure&&(!turn.fromBoard||turn.comparison?.via==='translated'))addFeedback(block,turn)
  const details=node('details','')
  details.append(node('summary','Inspect steps · '+turn.status))
  if(turn.input.length&&turn.spellChecked){
    const changed=turn.clean!==turn.user
    details.append(node('h3',changed?'Hybrid corrected the input':'Hybrid checked the input · unchanged'))
    if(changed)details.append(node('p',turn.clean))
  }else if(turn.input.length&&turn.spelling==='browser')details.append(node('p','Browser spelling · received the submitted text. Native edits are unavailable.'))
  for(const text of turn.sources??[])details.append(node('p',text))
  if(turn.input.length)details.append(node('h3',(language||directNL?'Executor evidence · ':'Input · ')+readerName),node('pre',turn.input.join('\n\n')))
  if(turn.bindings?.length)details.append(node('h3','Values from the controls'),node('pre',turn.bindings.join('\n')))
  details.append(node('h3',turn.command?'Direct tool':'Proposed calls'),node('pre',turn.program||'No complete program.'))
  details.append(node('h3','Execution'),node('pre',turn.trace.map(t=>t.action+(t.result?' → '+t.result:'')).join('\n')))
  if(turn.apiLines)details.append(node('h3','API steps'),node('pre',turn.apiLines.join('\n')))
  if(turn.status==='refused')details.append(node('p','The entire turn was rolled back.'))
  if(turn.output.length)details.append(node('h3','Speech · SOP Lang'),node('pre',turn.output.join('\n\n')))
  block.append(details)
  log.append(block)
}
function resetLabel(label){
  el('reset').title=label
  el('reset').setAttribute('aria-label',label)
}
function start(reload,empty=false) {
  restored=false
  blank=empty
  el('examples').hidden=blank
  el('empty-examples').hidden=!blank
  turns.length=0
  log.replaceChildren()
  waiting=null
  el('intro').hidden=false
  el('timing').textContent=''
  resetLabel('New chat')
  state('Starting…',true)
  if(external&&(!apiConfig||apiChanged)){
    fail('Configure the API in Settings, then reopen this page.')
    return
  }
  if(!reload&&ready){worker.postMessage({type:'reset',blank});return}
  worker?.terminate()
  ready=false
  worker=new Worker(new URL('./worker.mjs?v=state1',import.meta.url),{type:'module'})
  worker.onerror=e=>{ready=false;fail(e.message||'Cannot open the local worker. Reload to retry.')}
  worker.onmessage=({data})=>{
    if(data.type==='confirmDiagramReset'){answerReset(data,prefs.mode);return}
    if(data.type==='error'){fail(data.message);return}
    if(data.type==='stage'){state(data.message+'…',true);return}
    if(data.type==='saved')download(new Blob([data.sop],{type:'text/plain;charset=utf-8'}),'world-'+Date.now()+'.sop')
    if(data.type==='loaded'){
      restored=true
      turns.length=0
      log.replaceChildren(node('p','World restored. Previous messages stay in the saved chat.','correction'))
      el('intro').hidden=true
      el('timing').textContent=''
      input.value=''
      draft='typed'
    }
    if(data.board)board.paint(data.board,data.type==='ready'||data.type==='loaded')
    if(data.type==='reply'){
      const {board:scene,...reply}=data.reply
      if(scene)board.paint(scene,false,reply)
      const {text:user,source,fromBoard,dictated}=waiting
      const turn={user,...reply,rating:null,fromBoard,source}
      waiting.tag.textContent=origin(turn)
      turns.push(turn)
      if(turn.spellChecked&&turn.user!==turn.clean)log.append(node('p','Hybrid → '+turn.clean,'correction'))
      waiting=null
      show(turn)
      el('timing').textContent=turn.readingMs+turn.generationMs+' ms'
      if(!fromBoard&&!dictated){input.value='';draft='typed'}
      scroll()
      if(turn.lesson)log.lastElementChild.scrollIntoView({block:'start'})
    }
    ready=true
    state(prefs.mode+' ready')
    nextSpoken()
    if(!busy&&!voice.listening&&matchMedia('(pointer:fine)').matches)input.focus()
  }
  worker.postMessage({type:'open',...prefs,api:apiConfig?{...apiConfig,syntax:!!prefs.apiSyntax}:undefined})
}
function restart(empty){
  voice.abort()
  if((restored||turns.length)&&!confirm('Reset this chat and diagram? Download your SVG first if you want to keep it.'))return
  if(settingsChanged||apiChanged){location.replace('./');return}
  spoken.length=0
  input.value=''
  draft='typed'
  input.readOnly=false
  start(busy,empty)
}
el('reset').onclick=()=>restart(false)
el('blank').onclick=()=>restart(true)
el('save-world').onclick=()=>{
  state('Saving…',true)
  worker.postMessage({type:'saveWorld'})
}
el('load-world').onclick=()=>el('world-file').click()
el('world-file').onchange=async e=>{
  const [file]=e.target.files
  e.target.value=''
  if(!file||busy||voice.listening)return
  if((turns.length||restored)&&!confirm('Replace the board, facts and current chat with the selected world?'))return
  const active=worker
  state('Opening…',true)
  try{
    const sop=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer())
    if(active===worker)worker.postMessage({type:'loadWorld',sop})
  }catch(error){if(active===worker)fail(error.message)}
}
el('export').onclick=()=>{
  const header=[prefs.mode,model+(restored?' · restored':blank?' · blank':' · sample'),external?'menu 66 · '+manifest.release.slice(0,12):(active??(language?manifest.gemma:manifest.files['wire/'+prefs.mode+'.zip'])).sha256.slice(0,12),
    external?(directNL?'NL Direct · values from ':'SOP syntax · ')+readerName:readerName,manifest.versions[prefs.reader]].join(' · ')
  const history=turns.map(t=>{
    if(t.control)return t
    const lines=[...(t.comparison?.lines??[]),'Model · '+(t.command?'Direct tool':model),'Calls · '+(t.program||'No valid calls'),
      ...(t.apiLines??[]),
      ...(t.sources??[]).map(value=>'Source · '+value)]
    return {...t,comparison:{...t.comparison,lines}}
  })
  const file=new Blob([transcript(header,prefs.spelling,history)],{type:'text/plain;charset=utf-8'})
  download(file,'circuit-chat-'+prefs.reader+'-'+Date.now()+'.txt')
}
function download(file,name){
  const a=node('a','')
  a.href=URL.createObjectURL(file)
  a.download=name
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
input.oninput=()=>{
  draft=input.value.trim()&&['voice','mixed'].includes(draft)?'mixed':'typed'
  update()
}
input.onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!busy)el('composer').requestSubmit()}
}
el('composer').onsubmit=e=>{e.preventDefault();submit()}
el('help').onclick=()=>submit({kind:'help'},'Help & examples')
function submit(command,label){
  const dictated=!command&&!!label
  const text=command?label:dictated?label.text:input.value.trim()
  const source=command?(command.via||'help'):dictated?label.source:draft
  if(busy||voice.listening&&!dictated||!text)return
  el('intro').hidden=true
  input.readOnly=true
  const container=node('div','','request')
  const tag=node('small',origin({source}),'origin')
  container.append(tag,node('p',text,command&&command.via!=='translated'?'correction':'user'))
  waiting={text,source,fromBoard:!!command,dictated,container,tag}
  log.append(container)
  state('Reading…',true)
  scroll()
  worker.postMessage({type:'ask',text,command})
}
for(const b of document.querySelectorAll('.starters button'))b.onclick=()=>useExample(b.textContent)
let apiChanged=false,settingsChanged=false
function checkPreferences(){
  const next=readChatPreferences()
  settingsChanged=JSON.stringify(initialPrefs)!==JSON.stringify(next)
  const panel=el('changed-settings')
  panel.hidden=!settingsChanged&&!apiChanged
  el('apply-settings').textContent='Start new chat with '+next.mode
  if(settingsChanged&&external&&next.mode!=='apiLLM'&&!apiChanged)revokeApi()
}
function revokeApi(){
  apiChanged=true
  worker?.terminate()
  ready=false
  fail('API settings changed. Save chat, then start a new chat.')
  checkPreferences()
}
el('apply-settings').onclick=()=>restart(false)
addEventListener('storage',e=>{if(e.key===chatPreferencesKey||e.key===null)checkPreferences()})
addEventListener('pageshow',e=>{if(e.persisted)checkPreferences()})
if(external){
  api.watchApi(revokeApi)
  addEventListener('pageshow',e=>{
    if(e.persisted&&JSON.stringify(apiConfig)!==JSON.stringify(api.apiSettings()))revokeApi()
  })
}
start(true)
