// Build a self-contained static release from tracked files and soplang-nlu/portableLib.
import {mkdir, readFile, readdir, writeFile, cp, mkdtemp, rename, rm} from 'node:fs/promises'
import {createHash} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import {resolve, join} from 'node:path'

const here=import.meta.dirname, vm=resolve(here,'..')
const nlu=resolve(process.env.SOPLANG_NLU_ROOT||resolve(vm,'../soplang-nlu'))
for(const generator of ['state-profile','effect-profile','gesture-profile'])
  execFileSync(process.execPath,['tools/'+generator+'.mjs','--check'],{cwd:vm,env:{...process.env,SOPLANG_NLU_ROOT:nlu}})
const editor=join(vm,'models/editor/references')
const hash=data=>createHash('sha256').update(data).digest('hex')
const json=async path=>JSON.parse(await readFile(path))
const info=await json(join(editor,'typed/release.json'))
const gemma=await json(join(editor,'toolLLM/model.json'))
if(!info.dataset||gemma.dataset!==info.dataset)throw Error('Incompatible model editions')
const edition=await readFile(join(vm,'experiments/editor/circuits/dataset.json'))
if(info.dataset!==hash(edition))throw Error('The packaged models were trained on another circuit edition.')
for(const [name,expected] of Object.entries(JSON.parse(edition).files)){
  if(hash(await readFile(join(vm,name)))!==expected)throw Error('Changed training input or executor '+name)
}
const limits=await json(join(vm,'worlds/editor/limits.json'))
for(const bundle of [info,gemma])
  if(Object.keys(limits).some(k=>bundle.limits?.[k]!==limits[k]))
    throw Error('This release predates the active circuit contracts or has different context limits.')
const dest=join(here,'dist'),temp=await mkdtemp(join(here,'.staging-'))
// One cache key across the page, worker and all transitive runtime imports.
// Include the weight hashes even when the training set version is unchanged.
const stamp=createHash('sha256').update(JSON.stringify([info,gemma])).update(await readFile(import.meta.filename))
for(const dir of [join(here,'ui'),join(vm,'browser'),join(vm,'sopworld/src'),join(nlu,'portableLib/dist')]){
  for(const name of (await readdir(dir)).sort())if(/\.(mjs|html|css|wasm|zip)$/.test(name))
    stamp.update(name).update(await readFile(join(dir,name)))
}
const release=stamp.digest('hex').slice(0,16)
function version(data){
  return Buffer.from(data.toString().replace(/(['"])(\.\.?\/[\w./-]+\.(?:mjs|css))(?:\?v=[\w.-]+)?\1/g,
    (_,quote,path)=>quote+path+'?v='+release+quote))
}
const files={}
async function store(dir,folder,name,expected){
  if(!/^[\w.-]+$/.test(name))throw Error('Invalid release name')
  const target=join(temp,'build',dir)
  await mkdir(target,{recursive:true})
  const raw=await readFile(join(folder,name))
  const data=dir==='wire'&&name.endsWith('.mjs')?version(raw):raw
  const sha256=hash(data)
  if(expected && (sha256!==expected.sha256||data.length!==expected.bytes))throw Error('Invalid archive '+name)
  await writeFile(join(target,name),data)
  files[dir+'/'+name]={bytes:data.length,sha256}
}
try{
  await cp(join(here,'ui'),temp,{recursive:true})
  for(const name of await readdir(temp))if(/\.(html|mjs)$/.test(name)){
    const path=join(temp,name)
    await writeFile(path,version(await readFile(path)))
  }
  for(const dir of ['gemma','spell']){
    const source=join(here,'vendor',dir)
    for(const name of await readdir(source))await store(dir,source,name)
  }
  for(const file of gemma.parts)await store('gemma',join(editor,'toolLLM'),file.name,file)
  for(const name of ['model.json','Notice.txt','Terms.txt','Prohibited-Use.txt'])
    await store('gemma',join(editor,'toolLLM'),name)
  for(const name of ['rvss.zip','brainvss.zip','soplang-nlu-assets.zip','soplang-nlu.mjs'])
    await store('nlu',join(nlu,'portableLib/dist'),name)
  for(const mode of ['toolVSS','wireVSS','catalog']){
    const file=info.archives[mode]
    if(file.name!==mode+'.zip')throw Error('Invalid archive name')
    await store('wire',join(editor,'typed'),file.name,file)
  }
  await store('sopworld/src',join(vm,'sopworld/src'),'parser.mjs')
  for(const name of await readdir(join(vm,'browser')))
    if(/\.(mjs|wasm|LICENSE)$/.test(name))await store('wire',join(vm,'browser'),name)
  const versions=await json(join(nlu,'models/release/versions.json'))
  const manifest={release,gemma,dataset:info.dataset,drawing:'Chat + diagram',versions,files}
  await writeFile(join(temp,'build/manifest.mjs'),'export default '+JSON.stringify(manifest,null,2)+'\n')
  await rm(dest,{recursive:true,force:true})
  await rename(temp,dest)
  console.log('Packaged',Object.keys(files).length,'files in',dest)
}finally{await rm(temp,{recursive:true,force:true})}
