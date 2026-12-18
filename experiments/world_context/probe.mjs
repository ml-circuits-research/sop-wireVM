// Independent of selection. The reference is evaluated only after prediction.
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {isDeepStrictEqual as same} from 'node:util'
import {initRuntime,home} from '../api-diagnostic/runtime.mjs'
import {referenceNetwork} from '../references/network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {restore,activeMemory} from '../../browser/editor-state.mjs'
import {get} from '../../browser/editor-wires.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request,evidence} from '../compare/inference.mjs'
import {reference,success} from '../compare/scoring.mjs'
import {committedReplies} from '../compare/ui/committed-replies.mjs'
import {hash} from './pair.mjs'

const base=process.env.WORKDIR
const [model,arm]=process.argv.slice(2)
const released=arm==='released'
const path=released?join(base,'..','seed-731',model==='toolVSS'?'linked-toolVSS/7':'twice-wireVSS/4'):join(base,'runs',model,arm,'5')
const {runtime,files}=await initRuntime()
const {host,lib}=runtime
const trial=JSON.parse(readFileSync(join(path,'training.json')))
assert.equal(trial.model,model)
if(!released)assert.equal(trial.spec.arm,arm)
else assert.equal(trial.archive,model==='toolVSS'?'a8997e1ef1d39951978aa5ac8a90f9f41c4fb89b64769d3c30b5b6afb275ed08':'03acabca9d664801afaac7ef229f7a89699e734836f5eece6d58926d9e68819e')
const bytes=(p,digest)=>verified(new Uint8Array(readFileSync(p)).buffer,digest)
const policy=await referenceNetwork(await bytes(join(path,'model.zip'),trial.archive),
  await bytes(home+'/preview/build/kernels.wasm',files['kernels.wasm']),lib.config)
const test=process.argv.includes('--test')
const pairedRun=test||process.argv.includes('--context')
const split=test?'test':'dev'
const multi=readFileSync(join(base,'multi-'+split+'.json'),'utf8')
const panel=readFileSync(join(base,'panel.json'),'utf8')
const rows=[],parts=[]
const shard=Number(process.env.SHARD??0),size=Number(process.env.SHARDS??1)
assert.ok(Number.isSafeInteger(shard)&&Number.isSafeInteger(size)&&shard>=0&&shard<size)
const partsOnly=pairedRun||process.argv.includes('--parts')
function shown(result){
  return committedReplies(result,{get,activeMemory,evidence,catalog:lib.config.public}).text
}
try{
  for(const [area,pairs] of Object.entries(partsOnly?{}:JSON.parse(panel))){
    for(const [id,pair] of pairs.entries()){
      if(id%size!==shard)continue
      for(const row of pair){
        assert.equal(row.split,'dev')
        const state=restore(host,row.initial_world)
        const syntax=sentences(row.syntax)
        const got=await request(runtime,state,syntax,row.text).predict(policy)
        const expected=await reference({host,parse:runtime.parse},state,syntax,row.text,parseProgram(row.calls))
        const ok=success(state,expected,got)
        rows.push({area,id,slice:row.slice,ok,answer:got.response===expected.response,issue:got.error??null})
      }
    }
  }
  for(const [id,group] of JSON.parse(multi).entries()){
    if(id%size!==shard)continue
    let state=start(initial([])),own=start(initial([]))
    const paired=[]
    for(const row of group){
      assert.equal(row.split,split)
      const syntax=sentences(row.syntax)
      const target=row.example==='target'
      const got=target?await request(runtime,state,syntax,row.text).predict(policy):null
      const free=pairedRun?await request(runtime,own,syntax,row.text).predict(policy):null
      const expected=await reference(runtime,state,syntax,row.text,parseProgram(row.calls))
      if(pairedRun){
        paired.push(success(state,expected,free))
        own=free.session
      }
      if(target){
        // Compare every visible part. The old strict score alone may only
        // check the last answer or the changed scene.
        const wanted=shown({...expected,calls:expected.actions})
        assert.equal(wanted,row.delivered.replaceAll('%0A','\n').replaceAll('%0D','\r').replaceAll('%25','%'))
        const answer=!got.error&&shown(got)===wanted
        const strict=success(state,expected,got)
        assert.ok(success(state,expected,{...expected,calls:expected.actions}))
        const kinds=calls=>calls.map(c=>c.type)
        const gold=kinds(expected.actions),actual=kinds(got.calls)
        parts.push({id,expectedArgs:expected.actions.map(c=>c.args),actualArgs:got.calls.map(c=>c.args),session:row.session,category:row.category,query:row.text,gold,actual,
          boundPrefix:!got.error&&actual.length>0&&actual.length<gold.length&&got.calls.every((c,i)=>
            same({...c.args},{...expected.actions[i].args})&&c.type===expected.actions[i].type),
          prefix:!got.error&&actual.length>0&&actual.length<gold.length&&actual.every((op,i)=>op===gold[i]),
          strict,answer,expected:wanted,visible:shown(got),error:got.error??null})
        if(pairedRun)Object.assign(parts.at(-1),{autonomous:paired.at(-1)&&!free.error&&shown(free)===wanted,
          contextOK:paired.slice(0,-1).every(Boolean),steps:paired.length})
        rows.push({area:'multipart',id,slice:row.category,strict,answer,ok:strict&&answer,issue:got.error??null})
      }
      state=expected.session
    }
  }
  if(pairedRun){
    assert.equal(size,1)
    const total=test?54:53
    assert.equal(parts.length,total)
    assert.equal(new Set(parts.map(p=>p.session)).size,total)
    const scores={}
    for(const p of parts){
      for(const key of ['all',p.category]){
        const s=scores[key]??={total:0,contextOK:0,restored:0,own:0,both:0,complete:0}
        s.total++
        const ok=p.strict&&p.answer
        s.contextOK+=+p.contextOK
        s.restored+=+ok
        s.own+=+p.autonomous
        s.both+=+(ok&&p.autonomous)
        s.complete+=+(p.contextOK&&p.autonomous)
      }
    }
    writeFileSync(join(base,'multipart-'+split+'-'+model+'-'+arm+'.json'),
      JSON.stringify({model,arm,archive:trial.archive,inputs:hash(multi),scores},null,2)+'\n',{flag:'wx'})
    console.log(model,arm,scores.all)
  }else if(size>1){
    assert(!released&&!partsOnly)
    writeFileSync(join(path,'shard-'+shard+'.json'),JSON.stringify({model,arm,archive:trial.archive,
      inputs:[hash(panel),hash(multi)],shard,size,rows,parts})+'\n',{flag:'wx'})
  }else if(partsOnly){
    assert.equal(parts.length,53)
    writeFileSync(join(base,'parts-'+model+'-'+arm+'.json'),JSON.stringify(parts)+'\n')
    console.log(model,arm,parts.length,'gold reflexive',parts.filter(p=>p.prefix).length,'short prefix')
  }else{
    const summary={}
    for(const r of rows){
      const key=r.area+'/'+r.slice
      const slot=summary[key]??={total:0,ok:0,exactReply:0,refused:0}
      slot.total++;slot.ok+=+r.ok;slot.exactReply+=+r.answer;slot.refused+=+Boolean(r.issue)
    }
    const info={model,arm,archive:trial.archive,inputs:[hash(panel),hash(multi)],summary,rows}
    writeFileSync(released?join(base,'release-'+model+'.json'):join(path,'probes.json'),JSON.stringify(info)+'\n',{flag:'wx'})
    console.log(model,arm,summary)
  }
}finally{await lib.close()}
