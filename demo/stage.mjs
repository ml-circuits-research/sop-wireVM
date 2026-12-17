// Swap archives only on a local test page. Keep the same browser reader, UI and runtime.
import {createHash} from 'node:crypto'
import {readFile} from 'node:fs/promises'
import {resolve} from 'node:path'
export async function stage(page,root,modes){
  const candidate=process.env.EDITOR_CANDIDATE
  if(!candidate)return
  if(!['localhost','127.0.0.1'].includes(new URL(root).hostname)||!modes.length||
     modes.some(mode=>!['toolVSS','wireVSS','toolLLM'].includes(mode)))throw Error('Choose a local editor model')
  const manifest=structuredClone((await import('./dist/build/manifest.mjs')).default)
  const release=JSON.parse(await readFile(resolve(candidate,'release.json')))
  manifest.dataset=release.dataset
  async function part(group,dir,info){
    const body=await readFile(resolve(dir,info.name))
    const hash=createHash('sha256').update(body).digest('hex')
    if(hash!==info.sha256||body.length!==info.bytes)throw Error('Archive mismatch '+info.name)
    const name=group+'/'+info.name
    manifest.files[name]={bytes:body.length,sha256:hash}
    await page.route('**/build/'+name+'*',r=>r.fulfill({body,contentType:'application/zip'}))
  }
  for(const name of ['catalog',...modes.filter(k=>k!=='toolLLM')]){
    await part('wire',candidate,release.archives[name])
  }
  if(modes.includes('toolLLM')){
    const dir=process.env.EDITOR_GEMMA??resolve(candidate,'toolLLM')
    const info=JSON.parse(await readFile(resolve(dir,'model.json')))
    if(info.dataset!==manifest.dataset)throw Error('Incompatible editor and toolLLM')
    for(const p of info.parts)await part('gemma',dir,p)
    manifest.gemma=info
  }
  console.log('Local candidate',manifest.dataset)
  await page.route('**/build/manifest.mjs*',r=>r.fulfill({body:'export default '+JSON.stringify(manifest),
    contentType:'application/javascript'}))
}
