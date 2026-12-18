// A release is one explicitly selected browser archive. The source checkout is
// read-only. Never copy a run directory, API logs or training credentials.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {cp,mkdir,mkdtemp,readFile,realpath,writeFile} from 'node:fs/promises'
import {join,resolve,sep} from 'node:path'
import {decide} from './release-select.mjs'
import {unpack} from '../../browser/editor-network.mjs'

const [name,seed='731']=process.argv.slice(2)
assert(/^(linked|twice)-(toolVSS|wireVSS)$/.test(name)&&/^\d+$/.test(seed),
  'Expected an explicit linked or twice policy name and optional seed')
const [variant,mode]=name.split('-')
const here=import.meta.dirname
const demo=resolve(here,'../../../nlu-demo'),source=join(demo,'docs')
const root=await realpath(process.env.R)
assert(root.startsWith(await realpath(resolve(here,'../../../external-data'))+sep))
const json=async file=>JSON.parse(await readFile(file,'utf8'))
const digest=bytes=>createHash('sha256').update(bytes).digest('hex')
const format=data=>JSON.stringify(data,null,2)+'\n'
const record=await json(join(here,'results/round',name+'-'+seed+'-selection.json'))
const catalog=await json(join(source,'model-comparison/manifest.json'))
const {default:main}=await import(join(source,'build/manifest.mjs'))
const previous=main.active[mode]
assert.equal(catalog.main[mode],previous.name)
assert.equal(catalog.files[previous.name+'.zip'],previous.sha256)
const baseline=async()=>{
  if(previous.variant)return previous.development
  if(previous.arm==='typed'){
    const {inputs,outcomes}=await json(join(here,'../turn-audit/results',mode+'-dev.json'))
    assert.equal(inputs.model,previous.sha256)
    assert.equal(inputs.split,'dev')
    return Object.fromEntries(['draw','dialog','supplement','all'].map(k=>[k,[outcomes[k].own,outcomes[k].n]]))
  }
  const base=await json(join(here,'release-plain-dev.json'))
  assert.equal(base.name,previous.name)
  assert.equal(base.sha256,previous.sha256)
  assert.equal(base.split,'dev')
  return base.scores
}
const decision=decide(await baseline(),record)
assert(decision.promotion,'No epoch improved overall without a domain regression')
const best=record.curve.find(x=>x.epoch===decision.promotion)
assert(best&&best.all[1]===20604&&String(record.seed)===seed)
const dir=join(root,'seed-'+seed,name,String(best.epoch))
const {spec}=await json(join(dir,'training.json'))
assert.equal(spec.native.arm,'typed')
assert.equal(spec.native.dataset,record.dataset)
assert.equal(spec.variant,variant)
assert.equal(spec.seed,record.seed)
const file=name+'.zip',zip=await readFile(join(dir,'model.zip'))
assert.equal(digest(zip),best.archive)
const payload=await unpack(new Uint8Array(zip).buffer)
assert.deepEqual([...payload.keys()].sort(),['manifest.json','weights'])
const info=payload.get('manifest.json')
assert.equal(info.variant,variant)
assert.equal(info.mode,mode)
assert.equal(info.tensors['op.weight'].shape[0],67)
assert(info.roles.length&&info.tensors['messages.weight'].shape[0]===2*(info.roles.length+1))
const evaluation=await json(join(dir,'development.json'))
assert.equal(evaluation.archive,best.archive)
assert.equal(evaluation.epoch,best.epoch)
const development={}
for(const key of ['draw','dialog','supplement','all']){
  const {success,total}=evaluation.groups[key]
  development[key]=[success,total]
  if(best[key])assert.deepEqual(development[key],best[key])
}
const trace=digest(await readFile(join(dir,'development.jsonl')))
if(best.epoch===record.selected)assert.equal(trace,record.vs_control_dev.trace_sha256[1])
const peer=catalog.items.find(x=>x.arm==='typed'&&x.mode===mode&&!x.variant)
assert.equal(info.dataset,peer.dataset)
const native=await json(join(here,'../compare/results/continued',peer.name,'selection.json'))
assert.equal(record.dataset,native.implementation.dataset)
const display=mode+' · 66 with types · '+(variant==='linked'?'one link pass':'two link passes')
const item={name,arm:'typed',mode,dataset:info.dataset,epoch:best.epoch,variant,label:display,seed:record.seed,development}
const existing=catalog.items.find(x=>x.name===name)
if(existing){
  assert.deepEqual(existing,item)
  assert.equal(catalog.files[file],best.archive,'Never overwrite a different published release')
}else{
  assert(!Object.hasOwn(catalog.files,file))
  catalog.items.push(item)
  catalog.files[file]=best.archive
}
catalog.main[mode]=name
main.active[mode]={...item,bytes:zip.length,sha256:best.archive}

// Keep the kernel's relative imports and all three files byte-identical to
// evaluation. A content-addressed path also versions the nested imports.
const modules={}
for(const file of ['network.mjs','propagation.mjs','space.mjs'])
  modules[file]=await readFile(join(here,file))
const hashes=Object.fromEntries(Object.entries(modules).map(([f,b])=>[f,digest(b)]))
const folder='experiments/references-'+digest(format(hashes)).slice(0,16)
const release=digest(format({catalog,active:main.active,hashes,installer:digest(await readFile(import.meta.filename))})).slice(0,16)
main.release=release
const out=join(root,'demo-stage')
await mkdir(out,{recursive:true})
assert.equal(await realpath(out),out)
const stage=await mkdtemp(join(out,release+'-'))
const site=join(stage,'docs'),compare=join(site,'model-comparison')
await cp(source,site,{recursive:true})
await mkdir(join(stage,'scripts'))
await cp(join(demo,'scripts/build.mjs'),join(stage,'scripts/build.mjs'))
await mkdir(join(compare,folder),{recursive:true})
for(const [f,b] of Object.entries(modules))await writeFile(join(compare,folder,f),b)
await writeFile(join(compare,'build',file),zip)
await writeFile(join(compare,'manifest.json'),format(catalog))
await writeFile(join(site,'build/manifest.mjs'),'export default '+format(main))

// Only the selected archives use the reference-aware kernel. Preserve native
// selection and the separate opt-in provider branch. Check the model metadata
// before dispatch to avoid silently running new weights with the old encoder.
const dispatch=`  }else if(item.variant){
    if(!['linked','twice'].includes(item.variant)||item.arm!=='typed'||
       item.name!==item.variant+'-'+item.mode||!runtime.lib?.observeTypes||config.ops.length!==67)
      throw Error('Incompatible linked policy or menu')
    const [{referenceNetwork},zip,wasm]=await Promise.all([
      import('./${folder}/network.mjs'),load(key+'.zip'),load('kernels.wasm')])
    const info=(await unpack(zip)).get('manifest.json')
    if(info.variant!==item.variant||info.mode!==item.mode||!info.roles?.length)
      throw Error('Incorrect linked archive')
    model=await referenceNetwork(zip,wasm,config)
`
const anchor="  }else{\n    model=await network(await load(key+'.zip'),await load('kernels.wasm'),config)"
const label="m.mode+' · '+describe[m.arm]"
const targets=['index.html','settings.html','settings.mjs','chat.mjs','session.mjs','worker.mjs',
  'model-comparison/index.html','model-comparison/app.mjs','model-comparison/loader.mjs',
  'model-comparison/worker.mjs','model-comparison/studio.mjs']
for(const file of targets){
  let text=await readFile(join(site,file),'utf8')
  if(file==='model-comparison/app.mjs'){
    if(!text.includes('m.label??'+label)){
      assert.equal(text.split(label).length,2)
      text=text.replace(label,'m.label??'+label)
    }
  }
  if(file==='model-comparison/loader.mjs'){
    assert.equal(text.split(anchor).length,2)
    const at=text.indexOf('  }else if(item.variant){')
    if(at>=0)text=text.slice(0,at)+text.slice(text.indexOf(anchor))
    text=text.replace(anchor,dispatch+anchor)
  }
  text=text.replace(/(\.\/(?:build\/manifest|(?:model-comparison\/)?studio|chat|settings|worker|session|app|loader)\.mjs\?v=)[\da-f]{16}/g,(_,prefix)=>prefix+release)
  await writeFile(join(site,file),text)
}
const receipt={release,previous:previous.name,name,seed:record.seed,epoch:best.epoch,sha256:best.archive,
  bytes:zip.length,menu:peer.dataset,dataset:record.dataset,development:best.all,folder,hashes,trace,decision,previous_sha256:previous.sha256}
await writeFile(join(stage,'receipt.json'),format(receipt))
console.log(stage)
