// Dev only. Freeze valid histories before loading any predictor.
import assert from 'node:assert/strict'
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {hash,checkState} from './pair.mjs'
import {home,initRuntime} from '../api-diagnostic/runtime.mjs'
import {referenceNetwork} from '../references/network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request,evidence} from '../compare/inference.mjs'
import {success} from '../compare/scoring.mjs'
import {committedReplies} from '../compare/ui/committed-replies.mjs'
import {activeMemory} from '../../browser/editor-state.mjs'
import {get} from '../../browser/editor-wires.mjs'

const root=process.env.WORKDIR
const read=name=>readFileSync(join(root,name),'utf8')
const write=(name,data)=>writeFileSync(join(root,name),JSON.stringify(data)+'\n',{flag:'wx'})
const [mode,arm]=process.argv.slice(2)
const {runtime,files,gold}=await initRuntime()
const {host,lib}=runtime
const blank=()=>start(initial([]))
const delivered=result=>committedReplies(result,{get,activeMemory,evidence,catalog:lib.config.public}).text
const groups=JSON.parse(read('multi-dev.json'))
assert.equal(groups.length,53)
const inputs=[hash(read('dev.jsonl')),hash(read('multi-dev.json'))]
const extra=process.argv.includes('--remaining')
const prefix=extra?'remaining':'long'
const bank=prefix+'-development.json'
async function freeze(){
  const donors=[],used=new Set()
  const first=extra?JSON.parse(read('long-development.json')):null
  for(const group of read('dev.jsonl').trim().split('\n').map(line=>JSON.parse(line))){
    const r=group[0]
    assert.equal(r.split,'dev')
    if(r.example==='context'||r.turn!=='0'||!r.source.startsWith('talk-')||used.has(r.text))continue
    if(parseProgram(r.calls).map(a=>a.type).join('/')!=='tool.dialog-relate/tool.dialog-field/tool.dialog-write')continue
    const original=await gold(blank(),r)
    const [,parent,role]=original.session.world.entities[0]
    const name=original.session.world.journal[0].value.toLowerCase()
    used.add(r.text)
    donors.push({text:r.text,syntax:r.syntax,actions:original.translated,key:parent+'/'+role,name})
  }
  if(first){
    assert.deepEqual(first.inputs,inputs)
    assert.deepEqual(first.donors,donors)
  }
  const episodes=[],skips={}
  for(const [j,group] of groups.entries()){
    const id=group[0].session
    if(first?.episodes[j].ids.length){
      episodes.push({id,ids:[]})
      continue
    }
    const plain=[]
    let base=blank()
    for(const row of group){
      assert.equal(row.split,'dev')
      assert.equal(row.session,id)
      const g=await gold(base,row)
      assert.equal(g.response,row.expected)
      plain.push(g)
      base=g.session
    }
    const offset=parseInt(hash(id).slice(0,6),16)%15
    let admitted=false
    for(let attempt=0;attempt<(extra?14:8)&&!admitted;attempt++){
      // Clock-dependent greetings may require another length. Never relax equality.
      const n=34+(offset+(extra?attempt+1:0))%15
      const order=donors.map((d,i)=>[hash(id+'/'+attempt+'/'+i),i]).sort()
      const keys=new Set(),names=new Set(),ids=[]
      for(const [,i] of order){
        const d=donors[i]
        if(keys.has(d.key)||names.has(d.name))continue
        ids.push(i);keys.add(d.key);names.add(d.name)
        if(ids.length===n)break
      }
      assert.equal(ids.length,n)
      try{
        let prior=blank()
        for(const i of ids){
          const d=donors[i]
          const result=await execute(prior,d,d.actions)
          prior=result.session
          assert.equal(prior.world.journal.length,prior.index/2)
        }
        let state=prior
        const depth=context(host,state).length
        assert.ok(depth>100)
        for(const [i,row] of group.entries()){
          const out=await execute(state,row,plain[i].actions)
          checkState(plain[i].session,out.session,prior)
          if(delivered(out)!==delivered({...plain[i],calls:plain[i].actions}))throw Error('visible response')
          state=out.session
        }
        episodes.push({id,ids,depth})
        admitted=true
      }catch(err){
        if(err instanceof assert.AssertionError||err instanceof TypeError||err instanceof ReferenceError)throw err
        skips[err.message]=(skips[err.message]??0)+1
      }
    }
    if(!admitted)episodes.push({id,ids:[]})
  }
  write(bank,{inputs,donors,episodes,skips})
  console.log(episodes.filter(e=>e.ids.length).length,skips)
}
async function execute(state,row,actions){
  const tx=request(runtime,state,sentences(row.syntax),row.text)
  for(const call of actions)await tx.step(call)
  assert.ok(tx.enc.features.length<=lib.config.positions)
  return {...tx.finish(),calls:actions,actions,observations:tx.observations}
}

async function run(){
  assert.ok(['wireVSS','toolVSS'].includes(mode)&&['released','steps','growth'].includes(arm))
  const {episodes,donors,inputs:stamp}=JSON.parse(read(bank))
  assert.deepEqual(stamp,inputs)
  const dir=arm==='released'?join('..','seed-731',mode==='toolVSS'?'linked-toolVSS/7':'twice-wireVSS/4'):join('runs',mode,arm,'5')
  const trial=JSON.parse(read(join(dir,'training.json')))
  const bytes=async(path,sha)=>verified(new Uint8Array(readFileSync(path)).buffer,sha)
  const policy=await referenceNetwork(await bytes(join(root,dir,'model.zip'),trial.archive),
    await bytes(join(home,'preview/build/kernels.wasm'),files['kernels.wasm']),lib.config)
  const shard=Number(process.env.SHARD),size=Number(process.env.SHARDS)
  const rows=[]
  for(const [i,e] of episodes.entries()){
    assert.equal(groups[i][0].session,e.id)
    if(i%size!==shard||!e.ids.length)continue
    const seq=[...e.ids.map(k=>donors[k]),...groups[i]]
    let own=blank(),expected=blank(),first=-1,correct=0,refused=0
    for(const [t,r] of seq.entries()){
      const depth=context(host,own).length,clock=own.index/2
      const actual=await request(runtime,own,sentences(r.syntax),r.text).predict(policy)
      const ref=await execute(expected,r,r.actions??parseProgram(r.calls))
      const ok=success(expected,ref,actual)
      if(!ok&&first===-1)first=t
      if(t+1===seq.length){
        const restored=await request(runtime,expected,sentences(r.syntax),r.text).predict(policy)
        const answer=delivered(ref)
        assert.equal(answer,r.delivered.replaceAll('%0A','\n').replaceAll('%0D','\r').replaceAll('%25','%'))
        const visible=!actual.error&&delivered(actual)===answer
        rows.push({i,category:r.category,prior:t,depth,clock,correct,refused,first,visible,
          global:ok,own:ok&&visible,complete:first===-1&&visible,
          restored:success(expected,ref,restored)&&delivered(restored)===answer})
      }else{
        correct+=+ok;refused+=+Boolean(actual.error)
      }
      own=actual.session;expected=ref.session
    }
  }
  write(prefix+'-'+mode+'-'+arm+'-'+shard+'.json',{mode,arm,inputs,archive:trial.archive,
    bank:hash(read(bank)),shard,size,rows})
}
try{if(mode==='prepare')await freeze();else await run()}finally{await lib.close?.()}
