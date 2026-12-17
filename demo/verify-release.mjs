// Check the exact production build in a clean Chromium context per policy.
// Exercise the public UI. Report wrong content separately from transport failures.
import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {createHash} from 'node:crypto'
import manifest from './dist/build/manifest.mjs'
import {restore} from '../browser/editor-state.mjs'
import {unpack} from '../browser/editor-network.mjs'
const {chromium}=await import(process.env.PLAYWRIGHT_PATH?pathToFileURL(process.env.PLAYWRIGHT_PATH):'playwright-core')
const base=new URL(process.argv[2]??'http://127.0.0.1:8789/')
const catalog=(await unpack(Uint8Array.from(await readFile(new URL('./dist/build/wire/catalog.zip',import.meta.url))).buffer)).get('catalog.json')
const report={url:base.href,release:manifest.release,dataset:manifest.dataset,modes:{}}
const browser=await chromium.launch({executablePath:process.env.CHROMIUM??'/usr/bin/chromium',headless:true})
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
try{
  for(const mode of ['toolVSS','wireVSS','toolLLM']){
    const page=await browser.newPage({serviceWorkers:'block',viewport:{width:1400,height:900}})
    const errors=[],requests=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('request',r=>{if(!r.url().startsWith('blob:'))requests.push(new URL(r.url()))})
    const ready=async()=>{
      await page.waitForFunction(()=>/ready$/.test(document.querySelector('#state')?.textContent)||document.querySelector('#state.error'),null,{timeout:240000})
      assert.match(await page.textContent('#state'),/ready$/)
    }
    const save=async()=>{
      const when=page.waitForEvent('download')
      await page.click('#save-world')
      return readFile(await (await when).path())
    }
    const url=new URL(base)
    url.searchParams.set('mode',mode)
    url.searchParams.set('build',manifest.release)
    await page.goto(url.href,{timeout:120000})
    await ready()
    assert.equal(await page.textContent('#active-build'),manifest.release.slice(0,10))
    assert.equal(await page.textContent('#active-mode'),mode)
    assert.equal(await page.textContent('#active-reader'),'rVSS')
    const steps=[]
    async function send(text){
      const n=await page.locator('.reply').count()
      await page.fill('#message',text)
      await page.press('#message','Enter')
      await page.waitForFunction(n=>document.querySelectorAll('.reply').length>n,n,{timeout:120000})
      await ready()
      const reply=page.locator('.reply').last()
      const answer=await reply.locator('p').first().textContent()
      const program=await reply.locator('pre').nth(1).textContent()
      const status=await reply.locator('summary').textContent()
      const world=await save()
      const s=restore(catalog,world.toString())
      steps.push({text,answer,program,status,state:sha(world)})
      console.log(mode,text,answer)
      return {world,s,answer}
    }
    const initial=restore(catalog,(await save()).toString())
    const intro=await send('My name is Mia.')
    const edit=await send('Make API bigger and red.')
    const star=await send('Add a star named Spark.')
    page.on('dialog',d=>d.accept())
    await page.setInputFiles('#world-file',{name:'sample.sop',mimeType:'text/plain',buffer:star.world})
    await page.getByText('World restored.',{exact:false}).waitFor()
    assert.ok((await save()).equals(star.world))
    const recall=await send('What is my name?')
    const find=(s,label)=>s.scene.objects.find(o=>o.label===label)
    const api=find(edit.s,'API')
    const checks={
      introKeepsDrawing:JSON.stringify(initial.scene)===JSON.stringify(intro.s.scene),
      recolouredAndEnlarged:api?.colour==='red'&&api.size==='large',
      starAdded:find(star.s,'Spark')?.shape==='star',
      savedWorldReloaded:true,
      recalledAfterReload:/\bMia\b/i.test(recall.answer),
      recallKeepsDrawing:JSON.stringify(star.s.scene)===JSON.stringify(recall.s.scene)
    }
    const downloads=requests.filter(r=>/\/(toolVSS|wireVSS|toolLLM[-0-9]*)\.zip$/.test(r.pathname))
    assert.ok(requests.every(r=>r.origin===base.origin))
    assert.equal(downloads.length,mode==='toolLLM'?4:1)
    assert.ok(downloads.every(r=>r.pathname.includes('/'+mode)))
    assert.deepEqual(errors,[])
    report.modes[mode]={checks,steps}
    console.log(mode,checks)
    await page.close()
  }
  if(process.argv[3])await writeFile(process.argv[3],JSON.stringify(report,null,2)+'\n')
}finally{await browser.close()}
