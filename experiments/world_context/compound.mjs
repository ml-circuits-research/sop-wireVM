// A repeated sentence can acquire a different answer in a changed world.
// Validate every delivered part and the complete state after every edit.
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {hash,checkState,combine} from './pair.mjs'
import {restore,activeMemory} from '../../browser/editor-state.mjs'
import {get} from '../../browser/editor-wires.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request,evidence} from '../compare/inference.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {committedReplies} from '../compare/ui/committed-replies.mjs'
const dir=process.env.WORKDIR
const ctx=await initRuntime(),{runtime,begin,gold}=ctx,{host,lib}=runtime
const read=name=>readFileSync(join(dir,name),'utf8')
const histories=[0,512,1024,1536].flatMap(i=>read('histories-'+i+'.jsonl').trim().split('\n').map(s=>JSON.parse(s)))
assert.equal(histories.length,2048)
for(const [i,p] of histories.entries())assert.ok(i===p.k&&p.sha256===hash(p.snapshot))
const plans=JSON.parse(read('multi-train.json'))
assert.equal(plans.length,436)
const [part,parts]=process.argv.slice(2).map(Number)
const shown=result=>committedReplies(result,{get,activeMemory,evidence,catalog:lib.config.public}).text
async function check(seq,prior){
  let state=begin(seq[0][0])
  if(prior)state=combine(host,state,prior)
  for(const [r,base] of seq){
    const tx=request(runtime,state,sentences(r.syntax),r.text)
    const before=context(host,state).length,labels=[]
    for(const call of base.actions){
      labels.push(wireTarget(lib.config,tx.enc,call))
      await tx.step(call)
    }
    labels.push(wireTarget(lib.config,tx.enc,null))
    const result={...tx.finish(),observations:tx.observations,calls:base.actions}
    if(prior)checkState(base.session,result.session,prior)
    assert.equal(result.svg,base.svg)
    if(result.response!==base.response||shown(result)!==shown(base))throw Error('Changed response')
    if(r.example==='target'){
      const enc=tx.enc
      assert.ok(enc.features.length<=lib.config.positions)
      return {before,clock:state.index/2,labels,types:enc.types.slice(lib.config.public.length),features:enc.features}
    }
    state=result.session
  }
  throw Error('Missing target')
}
const cache=new Map(),seen=new Set(),skips={}
let covered=0
try{
  // The first 4,554 slots replace the open cohort. The last 436 are unchanged.
  for(let i=0;i<4990;i++){
    const index=i<4554?i%plans.length:i-4554
    if(index%parts!==part)continue
    const rows=plans[index],target=rows.at(-1)
    if(!cache.has(index)){
      const group=[]
      let s=begin(rows[0])
      for(const r of rows){
        assert.ok(r.split==='train'&&r.module==='multipart'&&r.session===target.session)
        const result=await gold(s,r)
        assert.equal(result.response,r.expected)
        group.push([r,{...result,calls:result.actions}])
        s=result.session
      }
      assert.equal(shown(group.at(-1)[1]),target.delivered.replaceAll('%0A','\n').replaceAll('%0D','\r').replaceAll('%25','%'))
      cache.set(index,group)
    }
    const seq=cache.get(index)
    let data,key=-1
    if(i<4554){
      const start=parseInt(hash(target.session+'/'+i).slice(0,8),16)
      for(let offset=0;offset<8;offset++){
        const at=(start+offset*251)%histories.length
        const pair=target.session+'/'+at
        if(seen.has(pair))continue
        const p=histories[at]
        p.state??=restore(host,p.snapshot)
        try{
          data=await check(seq,p.state)
          assert.ok(data.before>100&&data.clock>=10)
          seen.add(pair);key=at;covered++
          break
        }catch(e){
          if(e instanceof TypeError||e instanceof assert.AssertionError||e instanceof ReferenceError)throw e
          skips[e.message]=(skips[e.message]??0)+1
        }
      }
    }
    data??=await check(seq,null)
    const row={i,index,session:target.session,key,...data}
    if(!process.stdout.write(JSON.stringify(row)+'\n'))await new Promise(r=>process.stdout.once('drain',r))
  }
  console.error({part,covered,skips})
}finally{await lib.close()}
