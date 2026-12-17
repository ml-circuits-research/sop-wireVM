// Serve only the static distribution. Prevent accidental downloads in offline tests.
import {createServer} from 'node:http'
import {readFile} from 'node:fs/promises'
import {resolve,extname,sep} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const {chromium}=await import(process.env.PLAYWRIGHT_PATH?pathToFileURL(process.env.PLAYWRIGHT_PATH):'playwright-core')
const root=resolve(import.meta.dirname,'dist')
const mime={'.html':'text/html','.mjs':'text/javascript','.svg':'image/svg+xml','.css':'text/css','.wasm':'application/wasm'}
const server=createServer(async(req,res)=>{
  try{
    const path=resolve(root,'.'+new URL(req.url,'http://localhost').pathname)
    if(!path.startsWith(root+sep))throw Error()
    const data=await readFile(path)
    res.setHeader('Content-Type',mime[extname(path)]??'application/octet-stream')
    res.end(data)
  }catch{res.writeHead(404).end()}
})
const browser=await chromium.launch({executablePath:process.env.CHROMIUM??'/usr/bin/chromium',headless:true})
try{
  await new Promise(done=>server.listen(0,'127.0.0.1',done))
  const origin='http://127.0.0.1:'+server.address().port
  const errors=[]
  for(const [mode,reader] of [['toolVSS','rvss'],['wireVSS','rvss'],['toolLLM','rvss'],['toolVSS','brainvss']]){
    const page=await browser.newPage({serviceWorkers:'block'})
    page.on('pageerror',e=>errors.push(e.message))
    await page.route('**/*',route=>{
      const url=route.request().url()
      if(!url.startsWith(origin+'/')&&!url.startsWith('blob:')){
        errors.push('external request '+url)
        return route.abort()
      }
      return route.continue()
    })
    await page.goto(origin+'/guide.html')
    const result=await page.evaluate(async({mode,reader})=>{
      const {createSession}=await import('./session.mjs')
      const session=await createSession(reader,'browser',undefined,mode)
      try{
        const answer=await session.respond('Hello!')
        const edit=await session.respond('Add a star named Spark.')
        const direct=await session.respond('Select API.',{kind:'select',target:'obj2'})
        const before=session.snapshot(),sop=session.saveWorld()
        session.reset([])
        const after=session.loadWorld(sop)
        return {mode,reader,answer:answer.text,edit:edit.text,direct:direct.status,
          calls:[answer.trace.length,edit.trace.length],focus:after.focus,
          stable:session.saveWorld()===sop&&before.svg===after.svg,undo:after.canUndo}
      }finally{await session.close()}
    },{mode,reader})
    console.log(JSON.stringify(result))
    assert.ok(result.stable&&result.focus==='obj2'&&result.calls.every(n=>n>0))
    await page.close()
  }
  const page=await browser.newPage({serviceWorkers:'block'})
  page.on('pageerror',e=>errors.push(e.message))
  await page.route('**/*',route=>{
    const url=route.request().url()
    if(url.startsWith(origin+'/')||url.startsWith('blob:'))return route.continue()
    errors.push(url)
    return route.abort()
  })
  await page.goto(origin+'/index.html')
  const save=async()=>{
    const waiting=page.waitForEvent('download')
    await page.click('#save-world')
    return readFile(await (await waiting).path())
  }
  const bytes=await save()
  await page.setInputFiles('#world-file',{name:'sample.sop',mimeType:'text/plain',buffer:bytes})
  await page.getByText('World restored.',{exact:false}).waitFor()
  assert.ok(bytes.equals(await save()))
  page.on('dialog',dialog=>dialog.accept())
  await page.setInputFiles('#world-file',{name:'invalid.sop',mimeType:'text/plain',buffer:Buffer.from('@bad state.clock')})
  await page.waitForSelector('#state.error')
  assert.ok(bytes.equals(await save()))
  console.log('UI round trip and atomic refusal passed')
  assert.deepEqual(errors,[])
}finally{await browser.close();server.close()}
