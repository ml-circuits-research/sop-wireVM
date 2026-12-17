// Build the full studio around a verified comparison release. Both pages
// open the same files and the same runtime, including its SQLite providers.
import {readFile,readdir,writeFile,cp,mkdir} from 'node:fs/promises'
import {join,resolve} from 'node:path'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'

const site=resolve(process.argv[2]),src=import.meta.dirname
const compare=join(site,'model-comparison'),build=join(site,'build')
const read=async p=>JSON.parse(await readFile(p,'utf8'))
const hash=b=>createHash('sha256').update(b).digest('hex')
const spec=await read(join(compare,'manifest.json'))
const nlu=resolve(process.env.SOPLANG_NLU_ROOT||join(src,'../../soplang-nlu'))
const versions=await read(join(nlu,'models/release/versions.json'))
const files={},active={}
let gemma=null
for(const [mode,name] of Object.entries(spec.main)){
  const entry=spec.items.find(item=>item.name===name)
  assert.equal(entry.mode,mode)
  const file=mode==='toolLLM'?'gemma/model.json':name+'.zip'
  const bytes=await readFile(join(compare,'build',file))
  const sha256=hash(bytes)
  assert.equal(sha256,spec.files[file])
  const label=mode+' · '+({typed:'66 with types',plain:'66 without types',baseline:'60 operations'})[entry.arm]
  active[mode]={...entry,label,bytes:bytes.length,sha256}
  if(mode==='toolLLM')gemma=JSON.parse(bytes)
}
assert(active.toolVSS&&active.wireVSS)
for(const [folder,source] of [['nlu',join(nlu,'portableLib/dist')],['spell',join(src,'vendor/spell')]]){
  await mkdir(join(build,folder),{recursive:true})
  const names=folder==='nlu'?['rvss.zip','brainvss.zip','soplang-nlu-assets.zip','soplang-nlu.mjs']:await readdir(source)
  for(const name of names){
    const bytes=await readFile(join(source,name))
    const sha256=hash(bytes)
    const key=folder+'/'+name
    if(spec.files[key])assert.equal(sha256,spec.files[key])
    files[key]={bytes:bytes.length,sha256}
    await writeFile(join(build,key),bytes)
  }
}
const entries=(await readdir(join(src,'ui'))).sort()
const stamp=createHash('sha256').update(JSON.stringify([spec,files])).update(await readFile(import.meta.filename))
for(const file of entries)stamp.update(await readFile(join(src,'ui',file)))
const release=stamp.digest('hex').slice(0,16)
const manifest={release,versions,files,active,gemma,drawing:'Chat + diagram'}
await writeFile(join(build,'manifest.mjs'),'export default '+JSON.stringify(manifest,null,2)+'\n')
for(const f of entries){
  const file=join(src,'ui',f)
  if(!/\.(html|mjs)$/.test(f)){await cp(file,join(site,f));continue}
  const body=(await readFile(file,'utf8')).replaceAll('./build/wire/','./model-comparison/browser/')
    .replace(/(['"])(\.\.?\/[\w./-]+\.(?:mjs|css))(?:\?v=[\w.-]+)?\1/g,(_,q,p)=>q+p+'?v='+release+q)
  await writeFile(join(site,f),body)
}
console.log(release,spec.main)
