// Build a self-contained static release from tracked files and soplang-nlu/portableLib.
import {copyFile, mkdir, readFile, readdir, writeFile, cp, mkdtemp, rename, rm} from 'node:fs/promises'
import {createHash} from 'node:crypto'
import {resolve, join} from 'node:path'

const here=import.meta.dirname, vm=resolve(here,'..')
const nlu=resolve(process.env.SOPLANG_NLU_ROOT||resolve(vm,'../soplang-nlu'))
const editor=join(vm,'models/editor/references')
const hash=data=>createHash('sha256').update(data).digest('hex')
const json=async path=>JSON.parse(await readFile(path))
const info=await json(join(editor,'typed/release.json'))
const gemma=await json(join(editor,'toolLLM/model.json'))
if(!info.dataset||gemma.dataset!==info.dataset)throw Error('Incompatible model editions')
const dest=join(here,'dist'),temp=await mkdtemp(join(here,'.staging-'))
const files={}
async function store(dir,folder,name,expected){
  if(!/^[\w.-]+$/.test(name))throw Error('Invalid release name')
  const target=join(temp,'build',dir)
  await mkdir(target,{recursive:true})
  const data=await readFile(join(folder,name))
  const sha256=hash(data)
  if(expected && (sha256!==expected.sha256||data.length!==expected.bytes))throw Error('Invalid archive '+name)
  await copyFile(join(folder,name),join(target,name))
  files[dir+'/'+name]={bytes:data.length,sha256}
}
try{
  await cp(join(here,'ui'),temp,{recursive:true})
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
  const manifest={gemma,dataset:info.dataset,drawing:'Chat + diagram',versions,files}
  await writeFile(join(temp,'build/manifest.mjs'),'export default '+JSON.stringify(manifest,null,2)+'\n')
  await rm(dest,{recursive:true,force:true})
  await rename(temp,dest)
  console.log('Packaged',Object.keys(files).length,'files in',dest)
}finally{await rm(temp,{recursive:true,force:true})}
