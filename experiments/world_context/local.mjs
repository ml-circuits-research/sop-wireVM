// Score each new claim by its public role, independently of earlier divergence.
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {isDeepStrictEqual as same} from 'node:util'
import {hash} from './pair.mjs'
import {home,initRuntime} from '../api-diagnostic/runtime.mjs'
import {referenceNetwork} from '../references/network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {view,emptyWorld} from '../../browser/editor-dialogue.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {success} from '../compare/scoring.mjs'

const root=process.env.WORKDIR
const [model,arm]=process.argv.slice(2)
const k=Number(process.env.SHARD),n=Number(process.env.SHARDS)
const read=path=>readFileSync(join(root,path),'utf8')
const stamp=JSON.parse(readFileSync(new URL('./results/long-inputs.json',import.meta.url)))
const sessions=new Map()
for(const [name,r] of Object.entries(stamp.panels)){
  const raw=read(name+'-development.json')
  assert.equal(hash(raw),r.digest)
  const {donors,episodes}=JSON.parse(raw)
  episodes.forEach((e,i)=>{
    if(!e.ids.length)return
    assert(!sessions.has(i))
    sessions.set(i,{...e,turns:e.ids.map(id=>donors[id])})
  })
}
assert.equal(sessions.size,53)
assert.ok(Number.isInteger(k)&&k>=0&&k<n)
const dir=arm==='released'?join('..','seed-731',model==='toolVSS'?'linked-toolVSS/7':'twice-wireVSS/4'):join('runs',model,arm,'5')
const trial=JSON.parse(read(join(dir,'training.json')))
assert.equal(model,trial.model)
if(arm!=='released')assert.equal(trial.spec.arm,arm)
const {runtime,files}=await initRuntime()
const {host,lib}=runtime
const bytes=(path,digest)=>verified(new Uint8Array(readFileSync(path)).buffer,digest)
const network=await referenceNetwork(await bytes(join(root,dir,'model.zip'),trial.archive),
  await bytes(join(home,'preview/build/kernels.wasm'),files['kernels.wasm']),lib.config)
function divergence(target,calls){
  for(const [i,t] of target.entries()){
    const a=calls[i]
    if(!a||a.type!==t.type)return 'operation.'+i
    for(const key of Object.keys(t.args))if(a.args[key]!==t.args[key])return t.type+'.'+key
  }
  return calls.length===target.length?'none':'extra'
}
function claim(state,key,f){
  const entities=(state.world??emptyWorld()).entities.filter(([,parent,role])=>parent+'/'+role===key)
  if(entities.length!==1)return entities.length?'ambiguous':'missing'
  const v=view(state.world??emptyWorld()).facts.get(JSON.stringify([entities[0][0],f.field]))
  if(!v)return 'field'
  if(!v.positive||v.value!==f.value||v.speaker!==f.speaker)return 'value'
  return v.category!==f.category?'kind':'correct'
}
const rows=[]
try{
  for(const [i,e] of sessions){
    if(i%n!==k)continue
    let state=start(initial([])),expected=start(initial([]))
    const log=[]
    for(const [t,r] of e.turns.entries()){
      const syntax=sentences(r.syntax)
      const depth=context(host,state).length
      const got=await request(runtime,state,syntax,r.text).predict(network)
      const tx=request(runtime,expected,syntax,r.text)
      for(const call of r.actions)await tx.step(call)
      const ref={...tx.finish(),actions:r.actions,observations:tx.observations}
      const f=ref.session.world.journal.at(-1)
      assert.equal(ref.session.world.journal.length,t+1)
      assert.equal(claim(ref.session,r.key,f),'correct')
      const result=claim(got.session,r.key,f)
      const before=view(state.world??emptyWorld()).facts,after=view(got.session.world??emptyWorld()).facts
      const lost=[...before].filter(([name,x])=>x.positive&&!same(x,after.get(name))).length
      const slot=claim(state,r.key,f)
      const record={t,depth,clock:state.index/2,global:success(expected,ref,got),result,slot,lost,
        matched:result==='correct',reply:got.response===ref.response,error:got.error??null,
        mismatch:divergence(r.actions,got.calls),field:f.field,category:f.category,
        changes:(got.session.world??emptyWorld()).journal.length-(state.world??emptyWorld()).journal.length}
      record.clean=record.matched&&slot!=='correct'&&lost===0&&record.changes===1&&
        same(state.scene,got.session.scene)&&state.focus===got.session.focus
      if(!record.clean)record.actions=got.calls
      log.push(record)
      state=got.session
      expected=ref.session
    }
    assert.equal(context(host,expected).length,e.depth)
    for(const [t,r] of e.turns.entries())log[t].preserved=claim(state,r.key,expected.world.journal[t])==='correct'
    rows.push({i,id:e.id,log})
  }
  writeFileSync(join(root,'local-'+model+'-'+arm+'-'+k+'.json'),
    JSON.stringify({model,arm,k,n,archive:trial.archive,stamp,rows})+'\n',{flag:'wx'})
}finally{await lib.close?.()}
