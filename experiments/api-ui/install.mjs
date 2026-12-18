// Upgrade a previously verified six-model site without rebuilding any release assets.
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {resolve,join,dirname,posix} from 'node:path'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'

const root=resolve(import.meta.dirname,'../..')
const site=resolve(process.argv[2]||'../nlu-demo/docs')
const check=process.argv.includes('--check')
const source=async path=>readFile(path,'utf8')
const manifest=await source(join(site,'build/manifest.mjs'))
const catalog=await source(join(site,'model-comparison/manifest.json'))
assert(JSON.parse(catalog).items.some(item=>item.arm==='typed'),'Install a release with the 66-operation typed menu first.')
const files=new Map()
async function include(folder,target,paths){
  for(const name of paths)files.set(target+name,await source(join(root,folder,name)))
}
await include('demo/ui','',['chat-preferences.mjs','chat.css','chat.mjs','guide.html','index.html',
  'session.mjs','settings.html','settings.mjs','specifications.html','worker.mjs'])
await include('experiments/compare/ui','model-comparison/',['api-policy.mjs','api-settings.css',
  'api-settings.mjs','app.mjs','committed-replies.mjs','compare.css','index.html','loader.mjs','studio.mjs','worker.mjs','reset-consent.mjs'])
await include('experiments/api','model-comparison/experiments/api/',['engine.mjs','single.mjs','transport.mjs'])
const stamp=createHash('sha256').update(await source(import.meta.filename)).update(manifest).update(catalog)
  .update(JSON.stringify([...files])).digest('hex').slice(0,16)
for(const [name,raw] of files){
  const file=join(site,name)
  const text=raw.replaceAll('./build/wire/','./model-comparison/browser/')
    .replace(/(['"])(\.\.?\/[\w./-]+\.(?:mjs|css))(?:\?v=[\w.-]+)?\1/g,(match,q,path)=>{
      if(name.startsWith('model-comparison/')&&!files.has(posix.join(posix.dirname(name),path)))return match
      return q+path+'?v='+stamp+q
    })
  if(check){
    if(await source(file)!==text)throw Error('UI source differs for '+name)
  }else{
    await mkdir(dirname(file),{recursive:true})
    await writeFile(file,text)
  }
}
console.log(check?'Verified':'Installed',files.size,'text files, UI',stamp)
