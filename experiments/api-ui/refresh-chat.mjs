// Refresh the chat shell and consent prompt of an installed release. Preserve
// all model files, the selected reader, local policy branches and unrelated import versions.
import {createHash} from 'node:crypto'
import {mkdirSync,existsSync,readFileSync,writeFileSync} from 'node:fs'
import {join,posix,resolve} from 'node:path'
import {browserAssets} from './assets.mjs'
import {fileURLToPath} from 'node:url'

const source=fileURLToPath(new URL('../../',import.meta.url))
if(!process.argv[2])throw Error('Specify the installed docs directory')
const root=resolve(process.argv[2])
const ui='model-comparison/'
const files=new Map()
const load=f=>readFileSync(join(root,f),'utf8')
const links=/(\.\.?\/[\w./-]+\.(?:mjs|css))(?:\?v=[\w.-]+)?/g
const key=(f,url)=>posix.join(posix.dirname(f),url)
for(const f of ['index.html','chat.css','chat.mjs','settings.html','settings.mjs','chat-preferences.mjs',
    ui+'api-policy.mjs',ui+'api-settings.mjs',ui+'index.html',ui+'app.mjs',ui+'worker.mjs',ui+'studio.mjs',ui+'compare.css']){
  const versions=new Map(Array.from(load(f).matchAll(links),m=>[m[1],m[0]]))
  const shell=readFileSync(f.startsWith(ui)?join(source,'experiments/compare/ui',f.slice(ui.length)):join(source,'demo/ui',f),'utf8')
  files.set(f,shell.replace(links,(url,path)=>versions.get(path)??url))
}
for(const module of ['reset-consent.mjs','committed-replies.mjs'])
  files.set(ui+module,readFileSync(join(source,'experiments/compare/ui',module),'utf8'))
for(const f of ['session.mjs','worker.mjs'])files.set(f,load(f))
// Patch only the external branch. Published linked models import their own
// versioned kernels and must keep the exact installed paths and checks.
const loader=load(ui+'loader.mjs')
const upgraded=loader.replace(/const \{apiPolicy\}=await import\(([^)]*)\)\s+model=apiPolicy\(api,stage\)/,
  'const {loadApiPolicy}=await import($1)\n    return loadApiPolicy(runtime,api,stage)')
if(!upgraded.includes('return loadApiPolicy(runtime,api,stage)'))throw Error('Unexpected API loader. Check the installed release.')
files.set(ui+'loader.mjs',upgraded)
browserAssets(files)
const normalized=(file,body,version)=>body.replace(links,(url,path)=>
  files.has(key(file,path))?path+version:url)
const h=createHash('sha256')
for(const [file,body] of files)h.update(file).update(normalized(file,body,''))
const version='?v='+h.digest('hex').slice(0,16)
for(const [file,body] of files){
  const text=normalized(file,body,version)
  mkdirSync(join(root,posix.dirname(file)),{recursive:true})
  if(!existsSync(join(root,file))||load(file)!==text)writeFileSync(join(root,file),text)
}
console.log('Chat release',version)
