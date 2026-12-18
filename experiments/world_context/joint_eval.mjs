// Frozen input diagnostic for compound requests in busy development sessions.
// Score the two visible, grounded replies separately as well as the entire effect.
import assert from 'node:assert/strict'
import {existsSync,readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {gunzipSync} from 'node:zlib'
import {join} from 'node:path'
import {initRuntime,home} from '../api-diagnostic/runtime.mjs'
import {evidence} from '../compare/inference.mjs'
import {get,serialize} from '../../browser/editor-wires.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {restore,activeMemory} from '../../browser/editor-state.mjs'
import {committedReplies} from '../compare/ui/committed-replies.mjs'
import {referencePolicy} from '../role-observations/reference-policy.mjs'
import {editionOptions} from '../role-observations/replay.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {hash} from './pair.mjs'
import {verified} from '../../browser/knowledge-context.mjs'

const dir=join(process.env.WORKDIR,'joint-language')
const read=p=>JSON.parse(readFileSync(p))
const rows=readFileSync(join(dir,'input.jsonl'),'utf8').trimEnd().split('\n').map(JSON.parse)
const root='../nlu-demo/docs/model-comparison/build'
const {runtime,files}=await initRuntime()
const arm=process.argv[4]??''
assert.ok(['','single-language','joint-language'].includes(arm))
const manifest=arm?null:(await import('../../../nlu-demo/docs/build/manifest.mjs')).default
if(!arm)assert.equal(manifest.release,'ce85e76758bfaa5d')
const exposure=s=>hash(context(runtime.host,s).map(serialize).join('\n'))
const bytes=async (p,h)=>verified(new Uint8Array(readFileSync(p)).buffer,h)
const kernels=await bytes(home+'/preview/build/kernels.wasm',files['kernels.wasm'])

async function load(mode){
  let entry,path
  if(arm){
    const folder=join(process.env.WORKDIR,'runs',mode,arm,'5')
    const r=read(join(folder,'training.json'))
    assert.equal(r.spec.arm,arm)
    assert.equal(r.variant,'twice')
    assert.equal(r.model,mode)
    assert.equal(r.epoch,5)
    entry={sha256:r.archive,dataset:editionOptions('control').sourceMenu}
    path=join(folder,'model.zip')
  }else{
    entry=manifest.active[mode]
    path=join(root,entry.name+'.zip')
  }
  const p=await referencePolicy(runtime,editionOptions(entry.roleOptions?'roles':'control'))
  assert.equal(p.version.dataset,entry.dataset)
  const model=await p.load(await bytes(path,entry.sha256),kernels)
  return async(s,input)=>{
    const tx=p.open(s,sentences(input.syntax),input.text)
    const actual=await tx.predict(model)
    const shown=committedReplies(actual,{get,activeMemory,evidence,catalog:p.runtime.lib.config.public})
    let findings=[]
    if(!actual.error){
      const byID=new Map(actual.observations.map(x=>[x.id,x]))
      const byCall=new Map()
      let call
      for(const w of actual.observations){
        if(w.type.startsWith('tool.'))call=w.id
        if(w.type==='dialog.finding')byCall.set(call,w)
        if(w.type!=='vm.result')continue
        const by=byID.get(get(w,'by'))
        const f=by&&(byID.get(get(by,'finding'))??byCall.get(by.id))
        if(f&&get(f,'content')&&shown.dialogue.includes(get(w,'text'))&&get(w,'text').includes(get(f,'content')))
          findings.push([get(f,'subject'),get(f,'field'),get(f,'content')])
      }
    }
    const checks=input.checks.map(w=>findings.some(u=>u.every((x,i)=>w[i]===x)))
    const world=exposure(actual.session)===input.after
    assert.equal(exposure(s),input.before)
    return {archive:entry.sha256,world,checks,shown:shown.text,findings,refused:actual.error??'',
      calls:actual.calls,strict:!actual.error&&world&&shown.text===input.shown&&checks.every(Boolean)}
  }
}
try{
  const policies={toolVSS:await load('toolVSS'),wireVSS:await load('wireVSS')}
  const out=join(dir,arm||'development')
  mkdirSync(out,{recursive:true})
  for(let i=40+Number(process.argv[2]);i<52;i+=Number(process.argv[3])){
    const path=join(dir,'replay',i+'.json')
    if(!existsSync(path))continue
    const packet=read(path),results=[]
    for(const [j,r] of packet.results.entries()){
      const src=rows[i*20+j]
      assert.equal(src.split,'dev')
      assert.equal(src.key,r.key)
      if(r.status!=='verified')continue
      const proof=JSON.parse(gunzipSync(readFileSync(join(dir,'prefix',src.key+'.gz'))))
      const state=restore(runtime.host,proof.snapshot)
      assert.equal(exposure(state),r.before)
      const row={key:r.key}
      for(const [mode,run] of Object.entries(policies))row[mode]=await run(state,r)
      results.push(row)
    }
    writeFileSync(join(out,i+'.json'),JSON.stringify({signature:packet.signature,results}),{flag:'wx'})
    console.log(i,results.length)
  }
}finally{await runtime.lib.close()}
