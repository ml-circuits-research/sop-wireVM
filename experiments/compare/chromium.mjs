// Drive a real Chromium tab through its loopback DevTools endpoint.
import {spawn} from 'node:child_process'
import {readFileSync,mkdtempSync,writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {setTimeout as delay} from 'node:timers/promises'
const [url,kind,path]=process.argv.slice(2)
const profile=mkdtempSync(join(tmpdir(),'wirevm-chromium-'))
const processChrome=spawn('chromium',['--headless','--no-proxy-server','--disable-gpu','--no-first-run','--disable-background-networking',
  '--remote-debugging-port=0','--user-data-dir='+profile,'--disable-dev-shm-usage',
  ...(url.startsWith('http://127.0.0.1')?['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']:[]),
  ...(process.env.CHROMIUM_FLAGS||'').split(/\s+/).filter(Boolean),'about:blank'],{stdio:'ignore'})

async function tab(){
  const response=await fetch('./manifest.json',{cache:'no-cache'})
  if(!response.ok)throw Error('Preview unavailable')
  const releases=(await response.json()).items
  const wait=async fn=>{
    const deadline=performance.now()+240000
    while(!fn()){
      for(const el of document.querySelectorAll('section.failed'))throw Error(el.textContent.slice(0,600))
      if(performance.now()>deadline)throw Error('Page not ready '+document.body.innerText.slice(-600))
      await new Promise(r=>setTimeout(r,120))
    }
  }
  const select=()=>document.querySelector('#panes section:first-child select'),send=()=>document.querySelector('#send')
  await wait(()=>select()&&!send().disabled)
  const results=[]
  const input=document.querySelector('textarea')
  input.value='My name is Ada.'
  document.querySelector('form').requestSubmit()
  for(const item of releases){
    await wait(()=>!send().disabled)
    if(select().value!==item.name){
      select().value=item.name
      select().dispatchEvent(new Event('change'))
    }
    await wait(()=>!send().disabled)
    if(select().value!==item.name)throw Error('Policy switch failed for '+item.name)
    const pane=select().closest('section')
    const article=pane.querySelector('article')
    await pane.querySelector('img').decode()
    if(!article||!article.querySelector('pre')||!pane.querySelector('img').naturalWidth)
      throw Error(item.name+' failed to render '+pane.textContent.slice(-300))
    if(!results.length){
      article.querySelector('button[title="Dislike"]').click()
      const comment=article.querySelector('.feedback textarea')
      comment.value='Evaluation check'
      comment.dispatchEvent(new Event('input'))
    }
    results.push({name:item.name,answer:article.querySelector('h2').textContent,
      source:article.querySelector('.evidence')?.textContent,calls:article.querySelector('pre').textContent})
  }
  const save=HTMLAnchorElement.prototype.click
  let contents
  try{
    HTMLAnchorElement.prototype.click=function(){contents=fetch(this.href).then(r=>r.text())}
    document.querySelector('#export').click()
    const log=await contents
    if(!log?.includes('[Dislike]')||!log.includes('Feedback: Evaluation check')||
       results.some(r=>!log.includes('Model A · '+r.name+' ·')||!log.includes('Calls · '+r.calls.replaceAll('\n','\n  '))))
      throw Error('Export is missing a model, call or rating')
  }finally{HTMLAnchorElement.prototype.click=save}
  return {browser:navigator.userAgent,feedbackExport:true,results}
}

async function studio(){
  const wait=async fn=>{
    const end=performance.now()+240000
    while(!fn()){
      const message=document.querySelector('#state.error')
      if(message||performance.now()>end)throw Error(message?.innerText||document.body.innerText.slice(-430))
      await new Promise(r=>setTimeout(r,150))
    }
  }
  const state=()=>document.querySelector('#state')?.textContent??''
  await wait(()=>state().includes('ready'))
  const input=document.querySelector('#message')
  input.value='My name is Ada.'
  input.dispatchEvent(new Event('input'))
  document.querySelector('#composer').requestSubmit()
  await wait(()=>document.querySelector('button[title="Dislike"]'))
  document.querySelector('button[title="Dislike"]').click()
  const comment=document.querySelector('.feedback textarea')
  comment.value='Saved its model and calls'
  comment.dispatchEvent(new Event('input'))
  const save=HTMLAnchorElement.prototype.click
  let blob
  try{
    HTMLAnchorElement.prototype.click=function(){blob=fetch(this.href).then(r=>r.text())}
    document.querySelector('#export').click()
    const text=await blob
    if(!text?.includes('[Dislike]')||!text.includes('Feedback: Saved its model and calls')||
      !text.includes('Model · ')||!text.includes('Calls · @t1 tool.'))throw Error('Invalid transcript '+text)
    const mode=document.querySelector('#active-mode').textContent
    if(!document.querySelector('#board svg'))throw Error('Missing board')
    return {mode,export:text}
  }finally{HTMLAnchorElement.prototype.click=save}
}

async function board(){
  const worker=new Worker('./worker.mjs',{type:'module'})
  function ask(type,params={}){
    return new Promise((resolve,reject)=>{
      worker.onmessage=({data})=>{
        if(data.type==='stage')return
        if(data.type==='error')reject(Error(data.message))
        else resolve(data)
      }
      worker.onerror=e=>reject(Error(e.message))
      worker.postMessage({type,...params})
    })
  }
  try{
    const mode=new URL(location.href).searchParams.get('mode')||'wireVSS'
    const {board:start}=await ask('open',{reader:'brainvss',mode,spelling:'browser'})
    const {reply:edit}=await ask('ask',{text:'Add a star named Nova.',command:{kind:'node',label:'Nova',shape:'star',via:'direct'}})
    if(!edit.board.objects.some(o=>o.label==='Nova'&&o.shape==='star'))throw Error(JSON.stringify([edit.status,edit.text]))
    const {sop}=await ask('saveWorld')
    const {board:prev}=await ask('undo')
    const {board:next}=await ask('redo')
    if(prev.svg!==start.svg||edit.board.svg!==next.svg)throw Error('Undo or redo changed drawing')
    await ask('reset',{blank:true})
    if((await ask('loadWorld',{sop})).board.svg!==next.svg)throw Error('Restore failed')
    const {reply}=await ask('ask',{text:'Arrange all nodes in a grid.',command:{kind:'layout',preset:'grid',via:'translated'}})
    if(!reply.comparison?.lines.length||reply.comparison.via!=='translated'||!reply.input.length)throw Error('Missing translation trace')
    return {mode,direct:edit.program,world:true,translated:reply.program,reader:reply.reader}
  }finally{worker.terminate()}
}

async function bench(sample){
  const {loadGemma}=await import('./function-gemma.mjs')
  const {unpack}=await import('./browser/editor-network.mjs')
  const {Wllama}=await import('./build/gemma/wllama.mjs?v=4.1.0')
  const {verified}=await import('./browser/knowledge-context.mjs')
  const {files}=await (await fetch('./manifest.json')).json()
  const load=async file=>verified(await (await fetch('./build/'+file)).arrayBuffer(),files[file])
  const info=JSON.parse(new TextDecoder().decode(await load('gemma/model.json')))
  if(info.limits.languageTokens!==4096)throw Error('Wrong context')
  let first,full,out='',finished
  // Change only the notification mode, keeping the production tokenization,
  // stop strings, maximum length, seed and greedy choice.
  const original=Wllama.prototype.createCompletion
  Wllama.prototype.createCompletion=async function(options){
    const chunks=await original.call(this,{...options,stream:true})
    for await(const event of chunks){
      const choice=event.choices?.[0]
      if(choice?.text&&!first)first=performance.now()
      if(choice?.text)out+=choice.text
      if(choice?.finish_reason)finished=choice.finish_reason
    }
    full=performance.now()
    return {choices:[{text:out,finish_reason:finished}]}
  }
  const start=performance.now()
  const model=await loadGemma({info,load,unpack,stage:()=>{}})
  const ready=performance.now()
  const actual=await model.tokenize(sample.prompt)
  const run=performance.now()
  try{await model.generate(sample.prompt)}catch(error){if(!full)throw error}
  await model.close()
  return {browser:navigator.userAgent,quantization:info.gguf,context:info.limits.languageTokens,
    text:sample.text,fixture:sample.tokens,tokens:actual.length,load_ms:Math.round(ready-start),
    first_ms:first?Math.round(first-run):null,complete_ms:Math.round(full-run),finish:finished,characters:out.length}
}
try{
  let port
  for(let i=0;i<120&&!port;i++){
    await delay(200)
    try{port=readFileSync(join(profile,'DevToolsActivePort'),'utf8').split('\n')[0]}catch{}
    if(processChrome.exitCode!=null)throw Error('Chromium exited')
  }
  const tabs=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json()
  const ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl)
  await new Promise((ok,fail)=>{ws.onopen=ok;ws.onerror=fail})
  let id=0
  const pending=new Map()
  ws.onmessage=e=>{
    const msg=JSON.parse(e.data)
    if(msg.id)pending.get(msg.id)(msg)
  }
  const invoke=(method,params)=>new Promise(resolve=>{
    pending.set(++id,resolve)
    ws.send(JSON.stringify({id,method,params}))
  })
  await invoke('Page.navigate',{url})
  await delay(1400)
  const test=kind==='test'?tab:kind==='studio'?studio:kind==='board'?board:null
  const expr=test?'('+test.toString()+')()':'('+bench.toString()+')('+JSON.stringify(JSON.parse(readFileSync(path))[kind])+')'
  const result=await invoke('Runtime.evaluate',{expression:expr,awaitPromise:true,returnByValue:true,timeout:800000})
  ws.close()
  if(result.result?.exceptionDetails||!result.result?.result?.value)throw Error(result.result?.exceptionDetails?.exception?.description??JSON.stringify(result).slice(0,900))
  console.log(JSON.stringify(result.result.result.value,null,2))
}finally{processChrome.kill()}
