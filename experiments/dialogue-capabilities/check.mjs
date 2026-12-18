// Contract capabilities with supplied choices. This never runs a learned policy.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {resolve} from 'node:path'
import {cases} from './cases.mjs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {program} from '../schema_tools/translate.mjs'
import {library} from '../schema_tools/library.mjs'
import {request,evidence} from '../compare/inference.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {serialize,get,all} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'

const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex')
const texts=[...new Set(Object.values(cases).flat().map(([text])=>text))]
const {syntax,reader}=JSON.parse(execFileSync('python3',[resolve(import.meta.dirname,'reader.py')],{
  input:JSON.stringify(texts),env:{...process.env,OMP_NUM_THREADS:'1',OPENBLAS_NUM_THREADS:'1',CUDA_VISIBLE_DEVICES:''}
}))
const {host,lib}=combined(catalog,{library:await library()})
const runtime={host,lib,parse:decode},cfg=lib.config
assert.equal(cfg.ops.length,67)
function consumers(type){
  const k=Math.max(0,cfg.classes.indexOf(type))
  return cfg.ops.flatMap((op,i)=>cfg.slots[i].filter((_,j)=>cfg.domain[i][j][k]).map(field=>op+'.'+field))
}
async function execute(state,[text,...plan]){
  const tx=request(runtime,state,sentences(syntax[text]),text)
  const pointers=hash([tx.enc.features,tx.enc.handles,tx.enc.types]),board=hash(tx.board)
  const sop=program(plan),calls=parseProgram(sop)
  assert.equal(program(calls),sop)
  const before=dump(host,state)
  let session=state,response='',error='',sources=[],phase='target'
  try{
    for(const call of calls){
      phase='target'
      wireTarget(cfg,tx.enc,call)
      phase='step'
      await tx.step(call)
    }
    phase='finish'
    wireTarget(cfg,tx.enc,null)
    const result=tx.finish()
    session=result.session
    response=result.response
    sources=evidence({...result,calls,observations:tx.observations})
    phase='committed'
  }catch(e){error=e.message}
  assert.equal(dump(host,state),before,'The parent of a transaction was mutated')
  const after=dump(host,session)
  if(error)assert.equal(after,before)
  return {session,after,pointers,board,outputs:tx.observations,
    entry:{text,sop,phase,...(error?{error}:{response}),sources,
      results:tx.observations.filter(w=>!w.type.startsWith('tool.')).map(serialize)}}
}

async function run(sequence){
  let state=start(initial([]))
  const turns=[]
  for(const sample of sequence){
    const live=await execute(state,sample)
    const reloaded=restore(host,dump(host,state))
    const reopened=await execute(reloaded,sample)
    for(const k of ['pointers','board','after','entry'])assert.deepEqual(reopened[k],live[k],k)
    assert.equal(dump(host,restore(host,live.after)),live.after)
    turns.push(live)
    state=live.session
  }
  return turns
}
const trace={}
try{
  for(const [name,samples] of Object.entries(cases))trace[name]=await run(samples)
  const readers=Object.fromEntries(['frames.set','dialog.mention','dialog.question','dialog.claim','dialog.finding'].map(t=>[t,consumers(t)]))
  assert.deepEqual(readers['frames.set'],[])
  assert.deepEqual(readers['dialog.finding'],['tool.dialog-report.finding'])
  const visible=(t,type)=>context(host,t.session).filter(w=>w.type===type)
  const count=(t,type)=>visible(t,type).length
  const messages=(t,type)=>visible(t,type).map(serialize)
  const {ambiguousName:n,ambiguousRole:r,nameThenAge:a,cityThenAge:b,inverse:i,lastCity:c,lastAge:y,provenance:p}=trace
  const expectedErrors=new Map([
    [n[4],['step','Choice does not identify one candidate']],
    [a[3],['step','There is no open question']],
    [b[3],['step','There is no open question']],
    ...[3,5,6,8].map(k=>[i[k],['finish','Use the query result before committing']]),
    [i[7],['target','Unreachable pointer tool.dialog-report.finding']]
  ])
  for(const turn of Object.values(trace).flat()){
    const expected=expectedErrors.get(turn)
    if(expected)assert.deepEqual([turn.entry.phase,turn.entry.error],expected)
    else assert.equal(turn.entry.phase,'committed',JSON.stringify(turn.entry))
  }
  // One clarification survives a board edit and refusal of the shared name.
  const clarification=visible(n[2],'dialog.clarify')[0]
  assert.equal(get(clarification,'field'),'city')
  assert.equal(new Set(all(clarification,'candidate')).size,2)
  for(const j of [3,4])assert.deepEqual(visible(n[j],'dialog.clarify'),[clarification])
  assert.equal(n[5].entry.response,'Paris.')
  assert.equal(count(n[5],'dialog.clarify'),0)
  assert.equal(count(n[5],'draw.node'),1)
  // A clarification and a request for a fact do occupy separate slots.
  assert.deepEqual(r.slice(2).map(t=>[count(t,'dialog.clarify'),count(t,'dialog.question')]),
    [[1,0],[1,1],[0,1],[0,0]])
  assert.equal(r[4].entry.response,'Paris.')
  assert.equal(get(visible(r[5],'dialog.claim').find(w=>get(w,'field')==='age'),'value'),'29')
  // Two requests for facts lose information before the answer to the second.
  assert.notEqual(a[0].after,b[0].after)
  assert.equal(a[1].after,b[1].after)
  assert.equal(a[2].after,b[2].after)
  assert.equal(a[3].pointers,b[3].pointers)
  assert.equal(a[3].board,b[3].board)
  assert.equal(a[4].pointers,b[4].pointers)
  assert.equal(a[4].board,b[4].board)
  assert.notEqual(a[4].after,b[4].after)
  assert.equal(get(visible(a[4],'dialog.claim').find(w=>get(w,'value')==='Paris'),'field'),'name')
  assert.equal(get(visible(b[4],'dialog.claim').find(w=>get(w,'value')==='Paris'),'field'),'city')

  // Check identities, count and proof membership, including removal of the old fact.
  function members(t){
    const set=t.outputs.find(w=>w.type==='frames.set')
    const live=new Map(context(host,t.session).map(w=>[w.id,w]))
    const ids=all(set,'item')
    assert.equal(+get(set,'count'),new Set(ids).size)
    if(t.entry.sop.includes('tool.frame-inverse')){
      const proof=all(set,'proof').map(id=>live.get(id))
      assert.deepEqual(proof.map(w=>get(w,'subject')).sort(),[...ids].sort())
      assert(proof.every(w=>get(w,'field')==='city'&&get(w,'polarity')==='positive'))
    }
    return ids.map(id=>get(live.get(id),'role')).sort()
  }
  assert.deepEqual(members(i[3]),['colleague','friend'])
  assert.deepEqual(members(i[5]),['colleague'])
  assert.deepEqual(members(i[6]),['friend','sister'])
  assert.deepEqual(members(i[8]),['colleague','friend','sister'])
  assert.deepEqual(members(i[9]),members(i[6]))
  assert.equal(i[9].entry.response,'I see.')
  assert(!i[9].outputs.some(w=>w.type==='dialog.finding'))

  // Only the previous field differs before the identical follow-up.
  const diff=(l,r)=>l.filter(k=>!r.includes(k))
  const wires=t=>context(host,t.session).map(serialize)
  const city=diff(wires(c[4]),wires(y[4])),age=diff(wires(y[4]),wires(c[4]))
  assert.equal(city.length,1)
  assert.equal(age.length,1)
  assert.match(city[0],/dialog.mention.*field="city"/)
  assert.match(age[0],/dialog.mention.*field="age"/)
  assert.notEqual(c[5].pointers,y[5].pointers)
  assert.notEqual(c[5].board,y[5].board)
  assert.equal(c[5].entry.response,'Paris.')
  assert.equal(y[5].entry.response,'27.')

  // Unknown fields are different. An unanswered question need not leave
  // evidence that the field was asked about. Either follow-up is executable.
  const {unknownCity:u,unknownAge:v}=trace
  for(const rows of [u,v]){
    const finding=rows[3].outputs.find(w=>w.type==='dialog.finding')
    assert.equal(get(finding,'status'),'unknown')
    assert.deepEqual(wires(rows[2]),wires(rows[3]))
  }
  assert.equal(u[3].after,v[3].after)
  assert.equal(u[4].pointers,v[4].pointers)
  assert.equal(u[4].board,v[4].board)
  assert.equal(u[4].entry.response,'Paris.')
  assert.equal(v[4].entry.response,'27.')

  // Provenance in saved history, public context, finding and display.
  const ledger=p[1].session.current.select('dialog.claim')
  assert.deepEqual(ledger.map(w=>get(w,'value')),['Rome','Oslo'])
  assert.deepEqual(visible(p[1],'dialog.claim').map(w=>get(w,'value')),['Oslo'])
  const receipt=p[3].outputs.find(w=>w.type==='dialog.finding')
  assert.equal(get(receipt,'turn'),get(ledger[1],'turn'))
  assert.equal(get(receipt,'content'),'Oslo')
  assert.equal(p[3].entry.response,'Oslo.')
  assert.match(p[3].entry.sources[0],/known · stored turn 2$/)
  assert.equal(p[4].entry.response,'Oslo.')
  assert.match(p[5].entry.response,/Rome \[natural-earth/)
  const report={
    reader,
    schema:hash(lib.profile),menu:hash([cfg.ops,cfg.slots,cfg.types,cfg.public]),
    operations:cfg.ops.length-1,distinctRequests:texts.length,programs:Object.values(cases).flat().length,
    checkedRefusals:expectedErrors.size,
    pointerSlots:readers,
    findings:{
      clarificationAfterEdit:messages(n[3],'dialog.clarify'),
      coexistingTypes:messages(r[3],'dialog.clarify').concat(messages(r[3],'dialog.question')),
      openQuestions:[a,b].map(rows=>rows.slice(0,3).map(t=>messages(t,'dialog.question'))),
      sameStateAfterAnswer:hash(a[2].after),sameTextInput: a[3].board,sameWireInput:a[3].pointers,
      onlyDifferencesBeforeEllipsis:{city,age},
      whenUnknown:{sameState:hash(u[3].after),sameWireInput:u[4].pointers,sameTextInput:u[4].board,
        survivingMentions:messages(u[3],'dialog.mention')},
      savedClaims:ledger.map(serialize),publicClaims:messages(p[1],'dialog.claim')
    },
    entries:Object.fromEntries(Object.entries(trace).map(([k,rows])=>[k,rows.map(r=>r.entry)])),
    syntax
  }
  console.log(JSON.stringify(report,null,2))
}finally{lib.close()}
