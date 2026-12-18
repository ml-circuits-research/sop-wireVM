// Serve the staged files at a GitHub Pages subpath, verify a real Worker against
// the selected development trace and exercise both UIs without external hosts.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {execFile,spawn} from 'node:child_process'
import {readFile,mkdtemp} from 'node:fs/promises'
import {createServer} from 'node:http'
import {extname,resolve,join,sep} from 'node:path'
import {promisify} from 'node:util'
import {tmpdir} from 'node:os'
import {sentences} from '../schema_tools/load.mjs'
import {serialize} from '../../browser/editor-wires.mjs'

const exec=promisify(execFile)
const stage=resolve(process.argv[2]),site=join(stage,'docs'),comparison=join(site,'model-comparison')
const here=import.meta.dirname
const text=path=>readFile(path,'utf8')
const receipt=JSON.parse(await text(join(stage,'receipt.json')))
const {default:main}=await import(join(site,'build/manifest.mjs'))
const catalog=JSON.parse(await text(join(comparison,'manifest.json')))
const active=catalog.items.find(x=>x.name===receipt.name)
assert.equal(catalog.files[active.name+'.zip'],receipt.sha256)
if(receipt.comparisonOnly){
  assert.equal(main.active[active.mode].name,receipt.previous)
  assert.equal(main.active[active.mode].sha256,receipt.previous_sha256)
}else{
  assert.equal(main.active[active.mode].sha256,receipt.sha256)
  assert.equal(main.active[active.mode].name,active.name)
}
assert.equal(active.arm,'typed')
assert.equal(receipt.release,main.release)
for(const [file,hash] of Object.entries(receipt.hashes)){
  const bytes=await readFile(join(comparison,receipt.folder,file))
  assert(bytes.equals(await readFile(join(here,file))))
  assert.equal(createHash('sha256').update(bytes).digest('hex'),hash)
}
const check=await exec(process.execPath,[join(stage,'scripts/build.mjs')],{env:{...process.env,WIREVM_SITE:''}})
assert(check.stdout.includes(receipt.release))
const roleModel=receipt.recipe==='roles'
const sample=roleModel?'../world_context/role_cases.py':'release-cases.py'
const panel=JSON.parse((await exec('python3',[join(here,sample),stage],{maxBuffer:16*1024*1024})).stdout)
const cases=roleModel?await (await import('../world_context/role_cases.mjs')).roleCases(stage,receipt,panel):panel
// Stored reader circuits are single-line SOP. Browser parseCircuit expects
// a newline per wire. Keep every slot and its order via the shared codec.
const samples=cases.map(({inputs,world})=>({world,inputs:inputs.map(({text,syntax})=>({
  text,syntax:sentences(syntax).map(xs=>xs.map(serialize).join('\n'))
}))}))

// This code only runs on loopback. Do not install the test route or fixtures.
async function probe(){
  const {loadPolicy}=await import('./loader.mjs')
  const {parseCircuit}=await import('./build/nlu/soplang-nlu.mjs')
  const {initial,start}=await import('./browser/editor-scene.mjs')
  const {restore}=await import('./browser/editor-state.mjs')
  const {reading}=await import('./browser/editor-wires.mjs')
  const {request}=await import('./experiments/compare/inference.mjs')
  const {name,sha256,samples}=await (await fetch('./_cases')).json()
  let refused=false
  try{await loadPolicy(name,parseCircuit,()=>{},'wrong digest')}
  catch(e){refused=e.message.includes('Updated model')}
  if(!refused)throw Error('Stale manifest accepted')
  const {runtime,model}=await loadPolicy(name,parseCircuit,()=>{},sha256)
  if(!runtime.lib?.observeTypes||runtime.lib.config.ops.length!==67)throw Error('Missing typed menu')
  const traces=[]
  for(const {world,inputs} of samples){
    let state=world===null?start(initial([])):restore(runtime.host,world)
    const trace=[]
    for(const {text,syntax} of inputs){
      const sentences=syntax.map(x=>reading(parseCircuit,x))
      const result=await request(runtime,state,sentences,text).predict(model)
      if(result.error&&result.session!==state)throw Error('Changed a refused transaction')
      trace.push({calls:result.calls,response:result.response,error:result.error??null})
      state=result.session
    }
    traces.push(trace)
  }
  await runtime.lib.close()
  return traces
}

const done=Promise.withResolvers()
const prefix='/nlu-demo/',fixtures=prefix+'model-comparison/'
const types={'.html':'text/html','.mjs':'application/javascript','.css':'text/css','.json':'application/json',
  '.svg':'image/svg+xml','.wasm':'application/wasm'}
const server=createServer(async(req,res)=>{
  try{
    const path=new URL(req.url,'http://localhost').pathname
    if(process.env.RELEASE_DEBUG)console.error(req.method,path)
    if(!path.startsWith(prefix))throw Error('Outside demo')
    if(path===fixtures+'_check'){
      res.setHeader('Content-Type','text/html')
      return res.end(`<!doctype html><script>
        const send=body=>fetch('./_results',{method:'POST',body:JSON.stringify(body)})
        window.onerror=message=>send({error:message})
        const w=new Worker('./_probe.mjs',{type:'module'})
        w.onmessage=event=>send(event.data)
        w.onerror=event=>send({error:event.message})
      </script>`)
    }
    if(path===fixtures+'_probe.mjs'){
      res.setHeader('Content-Type','application/javascript')
      return res.end('('+probe.toString()+')().then(x=>postMessage({traces:x}),e=>postMessage({error:e.stack||e.message}))')
    }
    if(path===fixtures+'_cases'){
      res.setHeader('Content-Type','application/json')
      return res.end(JSON.stringify({name:receipt.name,sha256:receipt.sha256,samples}))
    }
    if(path===fixtures+'_results'&&req.method==='POST'){
      let body=''
      for await(const chunk of req)body+=chunk
      res.end('ok')
      done.resolve(JSON.parse(body))
      return
    }
    const file=resolve(site,path.slice(prefix.length)+(path.endsWith('/')?'index.html':''))
    if(!file.startsWith(site+sep))throw Error('Bad path')
    res.setHeader('Content-Type',types[extname(file)]??'application/octet-stream')
    res.end(await readFile(file))
  }catch{res.writeHead(404).end()}
})
await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
const host='http://127.0.0.1:'+server.address().port
const observed={release:receipt.release,verified:check.stdout.trim(),cases:cases.length}
try{
  const profile=await mkdtemp(join(tmpdir(),'release-check-'))
  const proc=spawn('chromium',['--headless','--no-proxy-server','--disable-gpu','--no-first-run',
    '--remote-debugging-port=0','--disable-background-networking','--disable-dev-shm-usage','--user-data-dir='+profile,
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
    ...(process.env.CHROMIUM_FLAGS||'').split(/\s+/).filter(Boolean),host+fixtures+'_check'],{stdio:'ignore'})
  const timer=setTimeout(()=>done.reject(Error('Timed out waiting for browser parity')),120000)
  proc.on('exit',code=>done.reject(Error('Chromium exited early with '+code)))
  try{
    const result=await done.promise
    if(result.error)throw Error(result.error)
    assert.deepEqual(result.traces,cases.map(x=>x.expected))
    const turns=result.traces.flat()
    observed.browserParity={requests:turns.length,calls:turns.reduce((n,r)=>n+r.calls.length,0),
      rollbacks:turns.filter(r=>r.error).length,operations:66,types:true}
  }finally{clearTimeout(timer);proc.kill()}
  async function smoke(url,kind){
    const result=await exec(process.execPath,[join(here,'../compare/chromium.mjs'),host+prefix+url,kind],{timeout:240000})
    return JSON.parse(result.stdout)
  }
  const all=await smoke('model-comparison/','test')
  assert.equal(all.feedbackExport,true)
  observed.comparison=all.results.map(x=>x.name)
  assert.deepEqual(observed.comparison,catalog.items.map(x=>x.name))
  observed.main={}
  for(const mode of ['toolVSS','wireVSS']){
    const url=mode==='toolVSS'?'':'?mode='+mode
    const ui=await smoke(url,'studio')
    const item=main.active[mode]
    assert.equal(ui.mode,item.label)
    assert(ui.export.includes(item.sha256.slice(0,12))&&ui.export.includes(item.name))
    assert((await smoke('?mode='+mode,'board')).world)
    observed.main[mode]=item.name
  }
}finally{server.closeAllConnections();server.close()}
const api=await exec(process.execPath,[join(here,'../api-ui/check-browser.mjs'),site],{timeout:240000})
observed.mockAPI=api.stdout.trim()
console.log(JSON.stringify(observed,null,2))
