// Exercise the shared VM with deterministic test proposals. Readings are
// checked-in soplang-nlu fixtures. No model, credentials or API calls needed.
import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {activeMemory,dump} from '../../browser/editor-state.mjs'
import {get} from '../../browser/editor-wires.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {request,evidence} from '../compare/inference.mjs'
import {apiRequest} from '../api/engine.mjs'
import {committedReplies} from '../compare/ui/committed-replies.mjs'
import {confirmModelReset} from '../compare/ui/reset-consent.mjs'

const fixtures=JSON.parse(readFileSync(new URL('../../tests/js/capability-readings.json',import.meta.url)))
const runtime={...combined(catalog,{library:await library()}),parse:decode}
test.after(()=>runtime.lib.close())
const startState=()=>start(initial([['Box','blue']]))
const present=result=>committedReplies(result,{get,activeMemory,evidence,catalog:catalog.public})
const plan=actions=>actions.map((line,i)=>'@t'+(i+1)+' tool.'+line)
async function execute(actions,{state=startState(),text=['Ion'],rt=runtime}={}){
  const calls=parseProgram(plan(actions).join('\n'))
  const readings=text.flatMap(q=>sentences(fixtures[q]))
  return request(rt,state,readings,text.join(' ')).predict({begin:()=>()=>calls.shift()})
}
const setName='frame-set subject=$party.user field=$field.name act=$act.write value=$literal.Ion'
const setCity='frame-set subject=$party.user field=$field.city act=$act.write value=$literal.Oslo'
const revise='frame-set subject=$party.user field=$field.name act=$act.correct value=$literal.Eva'
const lookupName='frame-lookup subject=$party.user field=$field.name'
const lookupCity='frame-lookup subject=$party.user field=$field.city'
const report=id=>'dialog-report finding=$'+id
const readBoth=[lookupName,lookupCity,report('d4'),report('d2')]
const seed=async()=>{
  const one=await execute([setName])
  const two=await execute([setCity],{state:one.session,text:['My club is based in Oslo.']})
  assert.ifError(one.error)
  assert.ifError(two.error)
  return two.session
}

test('two successive reports appear in call order, not lookup order, with the corresponding proof',async()=>{
  const result=await execute(readBoth,{state:await seed()})
  assert.ifError(result.error)
  const before=dump(runtime.host,result.session)
  const out=present(result)
  assert.equal(out.text,'Oslo.\nIon.')
  assert.match(out.sources[0],/Answer 1 .*@t3 .*@d4 .*user .*city .*stored turn 2/)
  assert.match(out.sources[1],/Answer 2 .*@t4 .*@d2 .*user .*name .*stored turn 0/)
  assert.equal(result.response,'Ion.')
  assert.equal(dump(runtime.host,result.session),before)
  const single=present(await execute(readBoth.slice(0,-1),{state:result.session}))
  assert.equal(single.text,'Oslo.')
  assert.equal(single.sources.length,1)
  assert.doesNotMatch(single.sources[0],/name/)
})

test('the original menu and the schema menu can each return two writes',async()=>{
  const text=['Ion','My club is based in Oslo.']
  const legacy={host:catalog,parse:decode}
  const before=await execute([
    'dialog-field subject=$party.user field=$field.name','dialog-write address=$d1 value=$literal.Ion',
    'dialog-field subject=$party.user field=$field.city','dialog-write address=$d4 value=$literal.Oslo'
  ],{rt:legacy,text})
  const after=await execute([setName,setCity],{text})
  assert.ifError(before.error)
  assert.ifError(after.error)
  assert.equal(present(before).text,'Your name is Ion.\nYou live in Oslo.')
  assert.equal(present(before).text,present(after).text)
  assert.match(present(before).sources[1],/@t4 tool.dialog-write/)
  assert.match(present(after).sources[1],/@t2 tool.frame-set/)
})

test('stale reports and overwritten writes stay out even if reported last',async()=>{
  const result=await execute([setName,lookupName,setCity,revise,report('d5')],
    {text:['Ion','Eva','My club is based in Oslo.']})
  assert.ifError(result.error)
  assert.equal(result.response,'Ion.')
  const view=present(result)
  assert.equal(view.text,'You live in Oslo.\nThanks for the correction. Your name is Eva.')
  assert.equal(view.sources.length,2)
  assert.doesNotMatch(view.sources.join('\n'),/@t1 |@t5 /)
  const denied=await execute([lookupName,report('d2'),
    'frame-set subject=$party.user field=$field.name act=$act.deny value=$literal.Ion'],{state:await seed()})
  assert.ifError(denied.error)
  assert.equal(present(denied).text,denied.response)
  assert.doesNotMatch(present(denied).text,/Ion/)
})

test('an answered question is no longer pending and an unreported finding stays silent',async()=>{
  const ask=['frame-address subject=$party.user field=$field.name','dialog-ask address=$d1']
  const open=await execute(ask)
  const closed=await execute([...ask,setName])
  assert.ifError(open.error)
  assert.ifError(closed.error)
  assert.equal(present(open).text,open.response)
  assert.equal(present(closed).text,'Your name is Ion.')
})

test('accepted corrections supersede earlier conflict prompts for the same field only',async()=>{
  const result=await execute([revise.replace('act.correct','act.write'),revise],
    {state:await seed(),text:['Eva']})
  assert.ifError(result.error)
  assert.equal(result.observations.filter(w=>w.type==='vm.result').length,2)
  assert.equal(present(result).text,'Thanks for the correction. Your name is Eva.')
})

test('same text from different sources is not merged, and final board, catalogue or library output survives',async()=>{
  const two=await execute([lookupName,lookupCity,report('d2'),report('d4')])
  assert.ifError(two.error)
  const multiple=present(two)
  assert.deepEqual(multiple.dialogue,[two.response,two.response])
  assert.match(multiple.sources[0],/name/)
  assert.match(multiple.sources[1],/city/)
  const social=await execute(['dialog-reply choice=$speech.greet source=$user',setName,'draw-node name=$literal.Ion'])
  assert.ifError(social.error)
  const view=present(social)
  assert.equal(view.text,view.speech+'\nYour name is Ion.\n'+social.response)
  assert.match(view.sources[0],/Reply catalogue .*speech.greet/)
  assert.match(view.sources[2],/Drawing .*draw-node/)
  const query=await execute(['knowledge-find query=$literal.cats source=$knowledge.general',
    'knowledge-get batch=$batch.t1 field=$kb.legs direction=$direction.value'],{text:['How many legs do cats have?']})
  assert.ifError(query.error)
  assert.equal(present(query).text,query.response)
  assert.deepEqual(present(query).sources,evidence(query))
  assert.match(present(query).sources[0],/hand-core/)
})

test('rejection and cancelled reset never publish tentative answers',async()=>{
  const rejected=await execute([setName,'draw-node name=$literal.Missing'])
  assert.ok(rejected.error)
  assert.ok(rejected.observations.some(w=>w.type==='vm.result'))
  assert.equal(present(rejected).text,'')
  const before=startState()
  const candidate=await execute([setName,'draw-reset revision=$rev'],{state:before})
  assert.ifError(candidate.error)
  const cancel=await confirmModelReset(before,candidate,()=>false)
  assert.ok(cancel.cancelled)
  assert.equal(present(cancel).text,'')
  assert.deepEqual(present(cancel).sources,[])
})

test('API repair replays a private prefix without presenting the first answer twice',async()=>{
  const steps=plan(readBoth)
  steps.splice(3,0,'@t4 tool.dialog-report finding=$bad')
  steps.push('STOP')
  const client={async wire(){return {raw:steps.shift(),usage:{requests:1}}}}
  const out=await apiRequest(runtime,await seed(),sentences(fixtures.Ion),'Ion',{client})
  assert.ifError(out.error)
  assert.equal(out.repaired,true)
  assert.equal(present(out).text,'Oslo.\nIon.')
  assert.equal(present(out).sources.length,2)
})

test('open questions from different domains remain visible in the same transaction',async()=>{
  const {expanded}=await import('../expanded/load.mjs')
  const {expandedRequest}=await import('../expanded/request.mjs')
  const active=expanded(runtime),s=start(initial([['Pine','blue'],['Fir','red']]))
  const proposals=plan(['question-link problem=$issue.to anchor=$obj1',
    'frame-address subject=$party.user field=$field.city','question-ask address=$d3'])
  const tx=expandedRequest(active,s,sentences(fixtures.Ion),'Ion')
  for(const item of parseProgram(proposals.join(' ')))await tx.step(item)
  const r=tx.finish(),out=present(r)
  const receipts=r.observations.filter(w=>w.type==='draw.result'||w.type==='vm.result')
  assert.equal(receipts.length,2)
  assert.deepEqual(out.dialogue,receipts.map(w=>get(w,'text')))
  assert.match(out.sources[0],/tool.question-link .*@q0.1 open/)
  assert.match(out.sources[1],/tool.question-ask .*@q0.3 open/)
})
