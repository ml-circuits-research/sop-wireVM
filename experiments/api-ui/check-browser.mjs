// Static loopback fixture, real Chromium, production UI, reader, transaction
// and catalog. Resolve no external hosts and stub both vendor endpoints.
import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {readFile,mkdtemp} from 'node:fs/promises'
import {createServer} from 'node:http'
import {tmpdir} from 'node:os'
import {extname,join,resolve,sep} from 'node:path'
import {setTimeout as delay} from 'node:timers/promises'

const root=resolve(process.argv[2]||'../nlu-demo/docs')
const types={'.mjs':'application/javascript','.html':'text/html','.json':'application/json','.css':'text/css','.wasm':'application/wasm','.svg':'image/svg+xml'}
const events=[]
function stub(){
  const local=self.fetch.bind(self)
  self.fetch=async(url,options)=>{
    const endpoint=new URL(url,self.location.href)
    if(endpoint.origin===self.location.origin)return local(url,options)
    const native=endpoint.href==='https://api.anthropic.com/v1/messages'
    const provider=native?'anthropic':'openai'
    const secret='test-key-'+provider
    const {headers,body,redirect,credentials,referrerPolicy}=options
    const data=JSON.parse(body)
    const prompt=data.messages.at(-1).content
    const system=native?data.system:data.messages[0].content
    const current=prompt.match(/\nRequest (.+?)\nSpelling /s)?.[1]
    const syntax=prompt.includes('Request SOP syntax for the current user request\n')
    const inputOK=syntax?prompt.includes(' syntax.')&&prompt.includes('Pine')&&prompt.includes('Oak')&&
      !body.includes('Link Pine to Oak.')&&!body.includes('Link Pine to Oak'):!prompt.includes('Request SOP syntax')
    const accepted=prompt.endsWith('Next @t2 or STOP')
    const rejected=prompt.includes('\nRejected ')
    const correct=inputOK&&(native?headers['x-api-key']===secret&&headers['anthropic-dangerous-direct-browser-access']==='true':
      endpoint.href==='https://api.openai.com/v1/chat/completions'&&headers.authorization==='Bearer '+secret)
      &&redirect==='error'&&credentials==='omit'&&referrerPolicy==='no-referrer'
      &&!body.includes('test-key-')&&!body.includes('private feedback')&&data.model==='browser-'+provider
      &&!('tools' in data)&&!('tool_choice' in data)&&!('parallel_tool_calls' in data)&&!('functions' in data)
      &&system.includes('exactly one SOP wire')&&system.match(/^tool\./gm)?.length===95
      &&data.messages.length===(native?1:2)&&data.messages.at(-1).role==='user'
      &&prompt.startsWith('Board\n')&&prompt.includes('Client')&&prompt.includes('Cache')
      &&prompt.includes('Available references by argument type\n')&&prompt.includes('channel.turn $user')
      &&/Next @t\d+ or STOP$/.test(prompt)&&!!current
      &&!prompt.includes('Previous turns')&&(current==='Hello!'||!prompt.includes('Hello!'))
    const issue=prompt.match(/@(q\d+\.\d+) questions\.issue [^\n]*status=open/)?.[1]
    const expanded={
      'Start at Client and ask where the arrow should point.':['@t1 tool.question-link problem=$issue.to anchor=$obj1','STOP'],
      'Make all nodes blue.':['@t1 tool.draw-kind kind=$draw.kind.node','@t2 tool.draw-many-set members=$bulk.1.selection property=$p.colour value=$literal.blue','STOP'],
      'Point the arrow at Cache.':['@t1 tool.question-pick question=$'+issue+' choice=$'+issue+'.c1','STOP'],
      'Delete all nodes.':['@t1 tool.draw-kind kind=$draw.kind.node','@t2 tool.draw-many-delete members=$bulk.1.selection','STOP'],
      'Ask me to approve deleting Cache.':['@t1 tool.question-permission target=$obj3','STOP'],
      'Yes, delete Cache.':['@t1 tool.question-confirm question=$'+issue,'STOP']
    }[current]
    const compound=expanded??(current==='My name is Petra and I live in Porto.'?[
      '@t1 tool.frame-set subject=$party.user field=$field.name act=$act.write value=$literal.Petra',
      '@t2 tool.frame-set subject=$party.user field=$field.city act=$act.write value=$literal.Porto','STOP'
    ]:current==='What is my name and where do I live?'?[
      '@t1 tool.frame-lookup subject=$party.user field=$field.name',
      '@t2 tool.frame-lookup subject=$party.user field=$field.city',
      '@t3 tool.dialog-report finding=$d2','@t4 tool.dialog-report finding=$d4','STOP'
    ]:null)
    const next=+prompt.match(/Next @t(\d+) or STOP$/)?.[1]
    const denied=current==='Denied'
    await local('/probe',{method:'POST',body:JSON.stringify({correct,provider,syntax,expanded:!!expanded,
      rollback:denied&&accepted,repaired:!compound&&!denied&&accepted&&current!=='Reset it',feedback:rejected})})
    if(denied&&(accepted||rejected))return Response.json({error:secret},{status:401})
    let wire='@t1 tool.dialog-reply source=$user choice=$speech.invalid'
    if(compound)wire=compound[next-1]
    else if(denied)wire='@t1 tool.draw-select target=$obj2'
    else if(accepted)wire='STOP'
    else if(current==='Reset it')wire='@t1 tool.draw-reset revision=$rev'
    else if(rejected)wire='@t1 tool.dialog-reply source=$user choice=$speech.greet'
    else if(current==='Hi!')wire='malformed private prose'
    const result=native?{stop_reason:'end_turn',content:[{type:'text',text:wire}],usage:{input_tokens:11,output_tokens:1}}:
      {choices:[{finish_reason:'stop',message:{content:wire}}],usage:{prompt_tokens:11,completion_tokens:1}}
    return Response.json(result)
  }
}
const server=createServer(async(req,res)=>{
  try{
    if(req.url==='/probe'){
      let body=''
      for await(const chunk of req)body+=chunk
      events.push(JSON.parse(body))
      return res.end()
    }
    const url=new URL(req.url,'http://localhost')
    const file=resolve(root,'.'+url.pathname+(url.pathname.endsWith('/')?'index.html':''))
    if(!file.startsWith(root+sep))throw Error()
    const body=await readFile(file)
    res.setHeader('Content-Type',types[extname(file)]??'application/octet-stream')
    if(url.pathname==='/worker.mjs'||url.pathname==='/model-comparison/worker.mjs')
      res.write('('+stub.toString()+')();\n')
    res.end(body)
  }catch{res.writeHead(404).end()}
})
await new Promise(done=>server.listen(0,'127.0.0.1',done))
const base='http://127.0.0.1:'+server.address().port
const profile=await mkdtemp(join(tmpdir(),'wirevm-API-check-'))
const chrome=spawn('chromium',['--headless','--no-proxy-server','--disable-gpu','--no-first-run',
  '--disable-background-networking','--remote-debugging-port=0','--user-data-dir='+profile,
  '--disable-dev-shm-usage','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',...(process.env.CHROMIUM_FLAGS||'').split(/\s+/).filter(Boolean),'about:blank'],
  {stdio:'ignore'})

async function testPage(action){
  const el=q=>document.querySelector(q)
  const all=q=>[...document.querySelectorAll(q)]
  const wait=async fn=>{
    const until=performance.now()+30000
    while(!fn()){
      if(performance.now()>until)throw Error('Timeout: '+String(fn)+' · '+[el('#state')?.textContent,...all('.status').map(a=>a.textContent)].join(' '))
      await new Promise(done=>setTimeout(done,80))
    }
  }
  function check(ok,reason){if(!ok)throw Error(reason)}
  const select=(node,value)=>{node.value=value;node.dispatchEvent(new Event('change'))}
  const fill=(node,value)=>{node.value=value;node.dispatchEvent(new Event('input'))}
  const settings=provider=>{
    el('#api-settings').click()
    const key=el('#api-key')
    check(key.type==='password'&&!key.value,'key must be masked and empty')
    select(el('#api-provider'),provider)
    select(el('#api-preset'),'custom')
    check(!el('#api-custom').hidden,'cannot enter a custom model')
    fill(el('#api-model'),'browser-'+provider)
    fill(key,'test-key-'+provider)
    check(!el('#api-history'),'unexpected transcript switch')
    el('#api-save').click()
    check(!el('dialog')?.open,'settings dialog failed')
  }
  const compare=location.pathname.includes('model-comparison')
  let downloaded
  HTMLAnchorElement.prototype.click=function(){downloaded=fetch(this.href).then(r=>r.text())}
  const send=async text=>{
    const box=el(compare?'#request':'#message')
    const n=all(compare?'#panes section:first-child article':'#log article').length
    fill(box,text)
    el('#send').click()
    await wait(()=>all(compare?'#panes section:first-child article':'#log article').length>n)
    if(compare)await wait(()=>!el('#send').disabled)
    else await wait(()=>!el('#message').readOnly)
  }
  const declineReset=async()=>{
    let asked=0
    const confirm=window.confirm
    window.confirm=message=>{if(message.includes('initial state'))asked++;return false}
    await send('Reset it')
    window.confirm=confirm
    check(asked===1&&el(compare?'#panes section:first-child':'#log').textContent.includes('Diagram reset cancelled'),'reset not declined')
    el('#export').click()
    const chat=await downloaded
    check(chat.includes('tool.draw-reset')&&chat.includes('Diagram reset cancelled'),'missing cancelled proposal')
  }
  const twoReplies=async()=>{
    const last=()=>el(compare?'#panes section:first-child article:first-child h2':'#log article:last-child > p')
    await send('My name is Petra and I live in Porto.')
    check(last()?.textContent==='Your name is Petra.\nYou live in Porto.','missing write receipts: '+last()?.textContent)
    await send('What is my name and where do I live?')
    check(last()?.textContent==='Petra.\nPorto.','missing reported answers: '+last()?.textContent)
    check(getComputedStyle(last()).whiteSpace==='pre-wrap','reply lines collapsed')
    el('#export').click()
    const saved=await downloaded
    check(saved.includes('Bot: Petra.\n  Porto.'),'missing answers in Save chat')
    check(saved.includes('Source · Answer 1 · @t3 tool.dialog-report')&&
      saved.includes('Source · Answer 2 · @t4 tool.dialog-report'),'missing corresponding sources')
    check(!saved.includes('test-key-'),'key in compound transcript')
  }
  const extensionFlow=async()=>{
    const world=async()=>{
      el('#save-world').click()
      await wait(()=>!el('#save-world').disabled)
      return downloaded
    }
    const approve=window.confirm
    const restore=async rows=>{
      window.confirm=()=>true
      const transfer=new DataTransfer()
      transfer.items.add(new File([rows],'session.sop'))
      const file=el('#world-file')
      file.files=transfer.files
      file.dispatchEvent(new Event('change'))
      await wait(()=>el('#log').textContent.includes('World restored.'))
      window.confirm=approve
    }
    if(compare){
      await send('Make all nodes blue.')
      const card=el('#panes section:first-child article:first-child')
      check(card.textContent.includes('draw.changes')&&!card.querySelector('.fail'),'bulk comparison failed')
      el('#export').click()
      const transcript=await downloaded
      check(transcript.includes('95 tools')&&transcript.includes('tool.draw-many-set')&&/Profile SHA-256 · [a-f0-9]{64}/.test(transcript),'API comparison export lost profile')
      return
    }
    check(/^95 tools · [a-f0-9]{12}$/.test(el('#active-build').textContent),'API header missing profile')
    await send('Start at Client and ask where the arrow should point.')
    await send('Make all nodes blue.')
    const saved=await world()
    check(saved.includes('questions.issue ')&&saved.includes('status=open')&&saved.includes('questions.selection '),'unfinished action missing')
    check(el('#preview').alt.includes('blue node Cache'),'bulk recolouring lost')
    el('#export').click()
    const exported=await downloaded
    check(exported.includes('95 tools')&&/Profile SHA-256 · [a-f0-9]{64}/.test(exported),'profile digest missing')
    check(!saved.includes('test-key-')&&!exported.includes('test-key-'),'export leaked credentials')
    select(el('#objects'),'obj2')
    await wait(()=>!el('#message').readOnly&&!!el('#properties input[name=label]'))
    const label=el('#properties input[name=label]')
    label.value='Relay'
    label.dispatchEvent(new Event('input',{bubbles:true}))
    el('#properties button[type=submit]').click()
    await wait(()=>!el('#message').readOnly)
    const changed=await world()
    check(changed.includes('Relay')&&changed.includes('status=stale')&&!changed.includes('questions.selection '),'direct rename did not invalidate offers and selection')
    el('#undo').click()
    await wait(()=>!el('#message').readOnly)
    check((await world()).includes('status=stale'),'Undo reactivated old offering')
    await restore(saved)
    check(await world()===saved,'Save/Open changed a pending question')
    await send('Point the arrow at Cache.')
    check(el('#preview').alt.includes('Client → Cache'),'previous question could not resume')
    const before=await world()
    let asked=[]
    window.confirm=message=>{asked.push(message);return false}
    await send('Delete all nodes.')
    check(asked.length===1&&['obj1','obj2','obj3','obj4'].every(k=>asked[0].includes('['+k+']')),'removed IDs missing from bulk consent')
    check(await world()===before,'rejected bulk deletion changed the world')
    await send('Ask me to approve deleting Cache.')
    const proposal=await world()
    await send('Yes, delete Cache.')
    check(asked.length===2&&asked[1].includes('[obj3]')&&asked[1].includes('[obj4]'),'missing confirmation targets')
    check(await world()===proposal,'user utterance bypassed consent')
    window.confirm=message=>message===asked[1]
    await send('Yes, delete Cache.')
    window.confirm=approve
    check(!el('#preview').alt.includes('Cache')&&el('#preview').alt.includes('Client'),'accepted exact removal failed')
  }
  const validate=async provider=>{
    const dislike=el('button[title=Dislike]')
    check(dislike,'no review button')
    dislike.click()
    fill(el('.feedback textarea'),'private feedback')
    el('#export').click()
    const chat=await downloaded
    for(const text of ['apiLLM','browser-'+provider,'Rejected','Committed after a correction','Step 1 · @t1 tool.dialog-reply source=$user choice=$speech.invalid','Step 2 · @t1 tool.dialog-reply source=$user choice=$speech.greet','Step 3 · STOP','[invalid response omitted]','[Dislike]','private feedback'])
      check(chat.includes(text),'missing from transcript: '+text)
    check(/@\w+ [\w-]+\.[\w-]+ [^\n]+/.test(chat),'expected SOP lines')
    check(!chat.includes('malformed private prose'),'provider prose retained')
    check(!chat.includes('test-key-')&&!document.body.textContent.includes('test-key-'),'key visible outside settings')
  }
  if(action==='settings'){
    await wait(()=>el('#api-settings')?.onclick)
    check(el('#mode').value==='toolVSS','local default changed')
    check(!el('#reader option[value=direct]'),'local strategies expose raw language')
    select(el('#mode'),'apiLLM')
    check(el('#reader').value==='direct','API must default to natural language')
    select(el('#reader'),'brainvss')
    select(el('#mode'),'wireVSS')
    check(el('#reader').value==='brainvss'&&!el('#reader option[value=direct]'),'local reader changed')
    select(el('#mode'),'apiLLM')
    check(el('#reader').value==='brainvss','syntax choice was lost')
    select(el('#reader'),'rvss')
    select(el('#reader'),'direct')
    for(const [provider,choices] of Object.entries({
      openai:['gpt-6.1-terra','gpt-6.2-sol','gpt-6-luna'],
      anthropic:['claude-opus-5-5','claude-sonnet-5-5','claude-haiku-5-5']
    })){
      for(const [index,model] of choices.entries()){
        el('#api-settings').click()
        if(index){
          check(el('#api-preset').value===choices[index-1],'previous preset lost')
        }else{
          select(el('#api-provider'),provider)
          check(!el('#api-preset').value&&!el('#api-key').value,'provider switch reused selection')
          fill(el('#api-key'),'test-key-'+provider)
        }
        check(all('#api-preset option').map(x=>x.value).join()===['',...choices,'custom'].join(),'wrong presets')
        select(el('#api-preset'),model)
        check(el('#api-custom').hidden,'custom input shown for known model')
        el('#api-save').click()
        const saved=JSON.parse(localStorage.getItem('circuit-chat.api.v1'))
        check(saved.model===model&&saved.provider===provider&&saved.key==='test-key-'+provider,'incorrect settings')
      }
    }
    settings('openai')
    check(!el('#use-api').hidden&&el('#use-api').textContent.includes('browser-openai'),'missing API start action')
    check(el('#api-in-use').textContent.includes('Selected'),'wrong provider status')
    // The previous release may have stored this flag. It must be ignored.
    const old=JSON.parse(localStorage.getItem('circuit-chat.api.v1'))
    localStorage.setItem('circuit-chat.api.v1',JSON.stringify({...old,history:true}))
    // Activate only through the explicit button, after this assertion returns.
    setTimeout(()=>el('#use-api').click(),100)
  }else if(action==='main'){
    await wait(()=>el('#state')?.textContent.includes('ready'))
    check(el('#active-reader').textContent.includes('NL Direct'),'direct mode not identified')
    check(el('#runtime').textContent==='External API'&&!el('#external-notice').hidden,'missing external notice')
    check(el('#active-mode').textContent.includes('browser-openai'),'active provider model missing')
    check(all('.tools button[aria-label][title] svg').length===4,'missing toolbar icon or accessible name')
    await send('Hello!')
    await send('Hi!')
    el('#save-world').click()
    await wait(()=>!el('#save-world').disabled)
    const before=await downloaded
    await send('Denied')
    check(el('#log').textContent.includes('HTTP 401'),'provider failure suppressed')
    await validate('openai')
    el('#save-world').click()
    await wait(()=>!el('#save-world').disabled)
    check(!(await downloaded).includes('test-key-'),'key in world')
    check((await downloaded)===before,'provider error left a partial change')
    await declineReset()
    el('#save-world').click()
    await wait(()=>!el('#save-world').disabled)
    check((await downloaded)===before,'reset affected the saved session')
    await twoReplies()
    el('#help').click()
    await wait(()=>!el('#message').readOnly)
    check(all('#log article').length===7,'direct tool failed')
    await extensionFlow()
  }else if(action.startsWith('local-')){
    const mode=action.slice(6)
    await wait(()=>el('#state')?.textContent.includes('ready'))
    check(el('#external-notice').hidden&&el('#active-mode').textContent.includes(mode),'local model changed')
    check(!el('#active-build').textContent.includes('95 tools'),'local display claims extended profile')
    await send('Hello!')
    el('#export').click()
    const transcript=await downloaded
    check(transcript.includes(mode)&&transcript.includes('@t1 tool.')&&!transcript.includes('apiLLM')&&
      !transcript.includes('test-key-')&&!transcript.includes('Profile SHA-256'),'unexpected local transcript')
  }else if(action==='rekey'){
    await wait(()=>el('#api-settings')?.onclick)
    settings('openai')
  }else if(action.startsWith('reader-')){
    await wait(()=>el('#use-api')?.onclick)
    const formalizer=action.slice(7)
    select(el('#reader'),formalizer)
    setTimeout(()=>el('#use-api').click(),100)
  }else if(action.startsWith('syntax-')){
    await wait(()=>el('#state')?.textContent.includes('ready'))
    const name=action==='syntax-rvss'?'rVSS':'brainVSS'
    check(el('#active-reader').textContent===name+' · syntax','syntax not active')
    await send('Link Pine to Oak.')
    el('#export').click()
    const chat=await downloaded
    check(chat.includes('SOP syntax · '+name)&&!chat.includes('test-key-'),'format not saved')
  }else if(action==='comparison'){
    await wait(()=>all('.pick select').length===2&&!el('#send').disabled)
    const [a,b]=all('.pick select')
    check(a.value==='typed-toolVSS'&&b.value==='typed-wireVSS','comparison defaults changed')
    await send('Hello!')
    window.confirm=()=>false
    select(a,'apiLLM')
    check(a.value==='typed-toolVSS','replay without consent')
    settings('anthropic')
    await wait(()=>!el('dialog'))
    window.confirm=()=>true
    select(a,'apiLLM')
    await wait(()=>!el('#send').disabled)
    check(!el('#api-warning').hidden&&el('#api-warning').textContent.includes('Earlier chat text is excluded'),'missing privacy notice')
    await send('Hi!')
    await validate('anthropic')
    await declineReset()
    await twoReplies()
    await extensionFlow()
    el('#reset').click()
    await wait(()=>!el('#send').disabled)
    await send('Hi!')
    el('#api-settings').click()
    el('#api-clear').click()
    check(!localStorage.getItem('circuit-chat.api.v1')&&el('#send').disabled,'key not cleared')
  }else if(action==='missing'){
    await wait(()=>el('#state')?.classList.contains('error'))
    check(el('#send').disabled&&el('#message').readOnly,'missing key must block API')
  }
  return true
}

let ws
try{
  let port
  for(let i=0;i<100&&!port;i++){
    await delay(100)
    try{port=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]}catch{}
    if(chrome.exitCode!=null)throw Error('Chromium exited')
  }
  const tabs=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json()
  ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl)
  await new Promise((ok,fail)=>{ws.onopen=ok;ws.onerror=fail})
  let id=0
  const pending=new Map()
  ws.onmessage=e=>{
    const msg=JSON.parse(e.data)
    if(msg.id){pending.get(msg.id)(msg);pending.delete(msg.id)}
  }
  const invoke=(method,params)=>new Promise(resolve=>{
    pending.set(++id,resolve)
    ws.send(JSON.stringify({id,method,params}))
  })
  const evaluate=async expression=>{
    const {error,result}=await invoke('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,timeout:65000})
    if(error||result.exceptionDetails)throw Error(error?.message??result.exceptionDetails.exception.description)
    return result.result.value
  }
  const page=async(path,action)=>{
    if(action!=='main'&&!action.startsWith('syntax-'))await invoke('Page.navigate',{url:base+path})
    await delay(300)
    for(let i=0;i<100&&!await evaluate("document.readyState==='complete'&&location.pathname==="+JSON.stringify(path.split('?')[0]));i++)await delay(100)
    assert(await evaluate('('+testPage.toString()+')('+JSON.stringify(action)+')'))
    console.log('PASS',action,'·',events.length,'mock provider requests')
  }
  await page('/settings.html','settings')
  assert.equal(events.length,0)
  await page('/','main')
  assert.equal(events.filter(e=>e.expanded).length,16)
  assert.equal(events.length,34)
  assert(events.every(e=>e.provider==='openai'&&e.correct))
  assert.equal(events.filter(e=>e.rollback).length,1)
  for(const mode of ['toolVSS','wireVSS']){
    await page('/?mode='+mode,'local-'+mode)
    assert.equal(events.length,34,'A local policy attempted to use external inference')
  }
  await page('/model-comparison/','comparison')
  assert.equal(events.length,56)
  assert(events.slice(34).every(e=>e.provider==='anthropic'&&e.correct))
  assert.equal(events.filter(e=>e.feedback).length,5)
  assert.equal(events.filter(e=>e.repaired).length,5)
  await page('/','missing')
  assert.equal(events.length,56)
  assert(events.every(e=>!e.syntax))
  await page('/settings.html','rekey')
  for(const reader of ['rvss','brainvss']){
    await page('/settings.html','reader-'+reader)
    await page('/','syntax-'+reader)
  }
  assert.equal(events.length,62)
  assert(events.slice(56).every(e=>e.correct&&e.syntax))
}finally{
  ws?.close()
  chrome.kill()
  server.close()
  server.closeAllConnections()
}
