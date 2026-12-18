// Compare entry states one request at a time. Both policies choose all calls
// within a request autonomously. Logged dev calls reconstruct own sessions.
import assert from 'node:assert/strict'
import {readFileSync,writeFileSync,appendFileSync} from 'node:fs'
import {gunzipSync} from 'node:zlib'
import {isDeepStrictEqual as equal} from 'node:util'
import {initRuntime,root,read,hash} from '../api-diagnostic/runtime.mjs'
import {request} from '../compare/inference.mjs'
import {success,effect,reference} from '../compare/scoring.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {get,all} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'

const mode=process.argv[2],reuse=process.argv.includes('--reuse-first')
const chosenSplit=process.argv.slice(3).find(s=>!s.startsWith('--'))
const resume=process.argv.find(s=>s.startsWith('--resume='))?.slice('--resume='.length)
if(resume)assert.equal(chosenSplit,'dev')
assert(['toolVSS','wireVSS'].includes(mode))
const base=root+'/turn-audit'
const reports=import.meta.dirname+'/../references/results'
const ownStats=read(reports+'/typed-'+mode+'-own.json')
const {runtime,begin,gold,released,files}=await initRuntime()
const model=await released(mode)
assert.equal(files['typed-'+mode+'.zip'],ownStats.sha256)
const config=runtime.lib.config
const lines=buf=>buf.toString().trimEnd().split('\n').map(row=>JSON.parse(row))
const raw=readFileSync(root+'/'+mode+'-own.jsonl')
const logs=lines(raw)
assert.equal(logs.length,20604)
assert.equal(logs.filter(x=>x.ok).length,ownStats.groups.all.success)
const identity=r=>[r.source,r.session,r.turn,r.text]
const fields=['drawing','focus','pending','names','facts','topic','waiting','clarification','entities','roles']
function differs(a,b){
  // Supplements start from the very same pristine object. Its conversation
  // projection is materialized only by the first successful transaction.
  if(a===b)return []
  const first=effect(a),second=effect(b)
  assert.equal(first.length,fields.length)
  return fields.filter((k,i)=>!equal(first[i],second[i]))
}
async function replay(s,syntax,text,calls){
  if(!calls.length)return {session:s,error:'No proposed call'}
  try{return {...await reference(runtime,s,syntax,text,calls),calls}}
  catch(e){return {session:s,error:e.message}}
}
function details(gold,actual,before){
  return {ok:success(before,gold,actual),error:actual.error??null,
    sameProgram:equal(structuredClone(gold.translated),structuredClone(actual.calls)),answer:actual.response??'',
    first:actual.calls?.[0],stateEqual:!!actual.session.world&&equal(effect(gold.session),effect(actual.session))}
}
function choice(input,state,call){
  // Three separate observations: a type-correct pointer to the spoken
  // choice, a public open question, and all entity targets visible now.
  const before=state.world.clarification
  const wire=[...state.current].find(w=>w.type==='dialog.clarify')
  const candidates=wire?all(wire,'candidate'):[]
  const keys=[...state.current].filter(w=>candidates.includes(w.id)).map(w=>get(w,'key')).sort()
  assert.deepEqual(keys,[...(before?.[1]??[])].sort())
  let pointer=true
  try{wireTarget(config,input.enc,call)}catch{pointer=false}
  const open=!!wire&&input.enc.handles.includes(wire.id)
  return {pointer,open,visible:open&&candidates.length>0&&candidates.every(id=>input.enc.handles.includes(id)),
    size:candidates.length,field:before?.[0]??null,keys}
}
async function inspectPick(state,syntax,text,call){
  const tx=request(runtime,state,syntax,text)
  const q=choice(tx,state,call)
  try{
    await tx.step(call)
    const subject=tx.observations.find(w=>w.type==='dialog.subject')
    return {...q,resolved:get(subject,'key')}
  }catch(e){return {...q,error:e.message}}
}

const seen=new Set()
let dev=0
for(const split of (chosenSplit?[chosenSplit]:['dev','test'])){
  assert(['test','dev'].includes(split))
  const panel=readFileSync(base+'/'+split+'.jsonl.gz')
  const dest=base+'/'+mode+'-'+split+'.jsonl'
  let done=[]
  if(resume){
    const prior=readFileSync(dest)
    assert.equal(hash(prior),resume)
    done=lines(prior)
  }else writeFileSync(dest,'')
  let count=0,picks=0,sessions=0
  for(const group of lines(gunzipSync(panel))){
    if(sessions<done.length){
      // Resume only whole sessions, with an explicit journal digest. Match
      // every prior ID, text, target, outcome and effect to the same release.
      const prior=done[sessions++]
      assert.equal(group.length,prior.length)
      for(const [i,r] of prior.entries()){
        const log=logs[dev++]
        assert.deepEqual(identity(r),identity(group[i]))
        assert.deepEqual(identity(r),identity(log))
        const uid=JSON.stringify(identity(r).slice(0,3))
        assert(!seen.has(uid))
        seen.add(uid)
        assert.deepEqual(r.target,log.gold_calls[0])
        assert.equal(r.expected,log.gold_response)
        assert.equal(!!r.delta.length,log.altered)
        assert.equal(r.observed.ok,log.ok)
        assert.equal(r.observed.stateEqual,log.stateEqual)
        assert.equal(r.observed.answer,log.response)
        assert.equal(r.observed.error,log.error)
        if(i===0)assert.deepEqual(r.observed,r.corrected)
        if(r.pick)picks++
        count++
      }
      continue
    }
    let expectedState=begin(group[0]),ownState=expectedState
    const turns=[]
    sessions++
    for(const row of group){
      assert.equal(row.split,split)
      const syntax=sentences(row.syntax)
      const expected=await gold(expectedState,row)
      const want=expected.translated
      const pick=want.findIndex(c=>c.type==='tool.dialog-pick')
      assert(pick<=0)
      const delta=differs(expectedState,ownState)
      let own,log
      if(split==='dev'){
        log=logs[dev++]
        assert.deepEqual(identity(row),identity(log))
        const uid=JSON.stringify(identity(row).slice(0,3))
        assert(!seen.has(uid))
        seen.add(uid)
        assert.deepEqual(log.gold_calls,structuredClone(want))
        assert.equal(log.gold_response,expected.response)
        assert.equal(log.altered,delta.length>0)
        // Failed logged transactions never commit. Accepted programs always
        // run again in the JS executor and must reproduce the journal entry.
        own=log.error?{session:ownState,error:log.error,calls:log.calls}:await replay(ownState,syntax,row.text,log.calls)
      }else own=await request(runtime,ownState,syntax,row.text).predict(model)
      const observed=details(expected,own,expectedState)
      if(log){
        assert.equal(observed.ok,log.ok)
        assert.equal(observed.stateEqual,log.stateEqual)
        assert.equal(observed.answer,log.response)
        assert.equal(observed.error,log.error)
      }
      // Both arms start literally from one state object. Reuse only
      // independently verified first turns. All continuations are free runs.
      const shared=split==='dev'&&turns.length===0
      if(shared)assert.strictEqual(expectedState,ownState)
      const actual=shared&&reuse?own:await request(runtime,expectedState,syntax,row.text).predict(model)
      const corrected=details(expected,actual,expectedState)
      if(shared)assert.deepEqual(structuredClone(corrected),structuredClone(observed))
      const r={source:row.source,session:row.session,turn:row.turn,text:row.text,
        domain:log?.domain,expected:expected.response,target:want[0],delta,corrected,observed}
      if(delta.length){
        const oracle=await replay(ownState,syntax,row.text,want)
        r.referenceOnOwn={ok:success(expectedState,expected,oracle),error:oracle.error??null,
          responseEqual:oracle.response===expected.response}
      }
      if(pick===0){
        picks++
        const correct=await inspectPick(expectedState,syntax,row.text,want[0])
        const self=await inspectPick(ownState,syntax,row.text,want[0])
        assert(correct.resolved)
        r.pick={correct,self}
      }
      turns.push(r)
      ownState=own.session
      expectedState=expected.session
      count++
    }
    appendFileSync(dest,JSON.stringify(turns)+'\n')
    if(count%2000<turns.length)console.log(mode,split,count)
  }
  if(split==='dev')assert.equal(count,logs.length)
  assert.equal(picks,split==='dev'?96:120)
  const meta={mode,split,model:ownStats.sha256,menu:files['runtime.zip'],sessions,count,picks,
    input:hash(panel),log:split==='dev'?hash(raw):null,output:hash(readFileSync(dest))}
  writeFileSync(dest+'.meta',JSON.stringify(meta)+'\n')
  console.log(meta)
}
await runtime.lib.close?.()
