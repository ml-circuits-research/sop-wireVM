import test,{after} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resources} from '../simulated_conversation/world.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {expanded} from '../expanded/load.mjs'
import {expandedRequest} from '../expanded/request.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {get,all} from '../../browser/editor-wires.mjs'
import {restore,dump} from '../../browser/editor-state.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {openQuestions,questionState} from './provider.mjs'
import {cases,verifyTurn} from './cases.mjs'

const context=await resources()
after(()=>context.close())
const selected=expanded(context.runtime,['questions']),full=expanded(context.runtime)
const source=process.env.QUESTIONS_READINGS
const recorded=source?JSON.parse(readFileSync(source,'utf8')).rows:[]
const syntax=new Map()
for(const text of new Set(cases.flatMap(c=>c.turns.map(t=>t.text)))){
  const row=source?recorded.find(r=>r.text===text):await context.read(text)
  assert.ok(row?.syntax&&context.validate(text,row.syntax),'Need soplang-nlu reading for '+text)
  syntax.set(text,sentences(row.syntax))
}

const getCase=name=>cases.find(c=>c.name===name)
const blank=()=>start(initial(cases[0].seed))
function request(profile,state,t){
  return expandedRequest({...profile,approvedDelete:t.approvedDelete===true},state,syntax.get(t.text),t.text)
}
async function turn(profile,state,t,calls=t.calls){
  const tx=request(profile,state,t)
  for(const action of parseProgram(calls.join(' '))){
    wireTarget(profile.lib.config,tx.enc,action)
    await tx.step(action)
  }
  wireTarget(profile.lib.config,tx.enc,null)
  const result=tx.finish()
  assert.equal(result.session.index,state.index+2)
  const bytes=dump(profile.host,result.session)
  const session=questionState(profile,restore(profile.host,bytes))
  assert.equal(dump(profile.host,session),bytes)
  assert.ok(!session.pending&&!session.world.waiting.length&&!session.world.clarification.length)
  return {...result,session}
}
test('replay with both menus, represent every call and STOP, round-trip after every turn',async()=>{
  for(const profile of [selected,full])for(const c of cases){
    let s=start(initial(c.seed))
    for(const t of c.turns){
      const r=await turn(profile,s,t)
      assert.ok(verifyTurn(r,t.expected),c.name+' '+t.text+' '+r.response)
      s=r.session
    }
  }
})
const [wait,connect]=getCase('link-after-0').turns
const [,edit]=getCase('link-after-1').turns
const [askCity,askName,answerCity,answerName]=getCase('two-facts-older-first').turns
test('a board edit does not answer a question or hide its provenance',async()=>{
  let s=(await turn(selected,blank(),wait)).session
  const [id]=s.current.select('questions.issue').map(w=>w.id)
  const next=(await turn(selected,s,edit)).session
  const w=next.current.get(id)
  assert.deepEqual(w,s.current.get(id))
  assert.equal(get(w,'author'),'assistant')
  assert.equal(get(w,'turn'),'1')
  for(const key of [...all(w,'argument'),...all(w,'candidate')])assert.equal(get(next.current.get(key),'turn'),'0')
  assert.equal(next.current.one('questions.topic').type,'questions.topic')
  const completed=(await turn(selected,next,connect)).session
  assert.equal(get(completed.current.get(id),'status'),'resolved')
  assert.equal(completed.scene.objects.find(o=>o.id==='obj3').colour,'blue')
  assert.equal(openQuestions(selected,completed).some(w=>w.id===id),false)
})
test('two missing fields in one request have distinct IDs, separate source turns and explicit targets',async()=>{
  const both=[...askCity.calls,'@t3 tool.frame-address subject=$party.user field=$field.name','@t4 tool.question-ask address=$d3']
  const s=(await turn(selected,blank(),askCity,both)).session
  assert.deepEqual(s.current.select('questions.issue').map(w=>w.id),['q0.2','q0.4'])
  const city=(await turn(selected,s,answerCity)).session
  const name=(await turn(selected,city,answerName,['@t1 tool.question-resume question=$q0.4 value=$literal.Eva'])).session
  assert.deepEqual(name.current.select('dialog.claim').map(w=>[get(w,'field'),get(w,'value'),get(w,'turn')]),
    [['city','Oslo','2'],['name','Eva','4']])
})
test('catalog values and previous literals cannot fill a slot, and failure cancels provisional changes',async()=>{
  const [ask]=getCase('two-facts-older-first').turns
  const s=(await turn(selected,blank(),ask)).session,before=dump(selected.host,s)
  for(const key of ['p.colour','literal.Eva']){
    const tx=request(selected,s,edit)
    await tx.step(parseProgram(edit.calls[0])[0])
    await assert.rejects(tx.step({type:'tool.question-resume',args:{question:'q0.2',value:key}}))
    assert.throws(()=>tx.finish())
    assert.equal(dump(selected.host,s),before)
  }
})
test('a candidate belongs to exactly one question, even if the same node is eligible in both',async()=>{
  const s=(await turn(selected,blank(),wait)).session
  const second=(await turn(selected,s,wait,['@t1 tool.question-link problem=$issue.from anchor=$obj3'])).session
  await assert.rejects(turn(selected,second,connect,['@t1 tool.question-pick question=$q0.1 choice=$q2.1.c1']),/Not a candidate/)
  assert.equal(second.current.select('questions.issue',{status:'open'}).length,2)
  const paired=(await turn(selected,second,connect)).session
  assert.equal(paired.current.select('questions.issue',{status:'open'}).length,1)
})
test('a deletion or rename invalidates the entire old offer, including after undo',async()=>{
  for(const c of [getCase('stale-after-delete'),getCase('stale-after-rename')]){
    const s=(await turn(selected,blank(),wait)).session
    const changed=(await turn(selected,s,c.turns[1])).session
    const restored=(await turn(selected,changed,edit,['@t1 tool.draw-undo revision=$rev'])).session
    assert.equal(restored.scene.objects.find(o=>o.id==='obj2').label,'Oak')
    assert.equal(get(restored.current.one('questions.issue'),'status'),'stale')
    assert.equal(openQuestions(selected,restored).some(w=>w.type==='questions.issue'),false)
    const tx=request(selected,restored,connect)
    await assert.rejects(tx.step(parseProgram(connect.calls[0])[0]))
  }
})
test('an affirmative utterance cannot grant destructive authority. No same-request assent',async()=>{
  const [ask,agree]=getCase('confirm-delete').turns
  const s=(await turn(selected,blank(),ask)).session
  await assert.rejects(turn(selected,s,{...agree,approvedDelete:false}),/approval/i)
  await assert.rejects(turn(selected,blank(),agree,[...ask.calls,'@t2 tool.question-confirm question=$q0.1']),/prior open/)
  assert.equal(s.scene.objects.length,3)
  const cancelled=(await turn(selected,s,agree,['@t1 tool.question-cancel question=$q0.1'])).session
  assert.equal(get(cancelled.current.one('questions.issue'),'status'),'cancelled')
  assert.equal(cancelled.scene.objects.length,3)
})
test('a role is resolved to its own identity even after another topic intervenes',async()=>{
  const [eva,mara]=getCase('clarify-person').turns
  const existing=(await turn(selected,blank(),eva)).session
  const held=(await turn(selected,existing,eva,[
    '@t1 tool.frame-find field=$field.name value=$literal.Eva',
    '@t2 tool.frame-address subject=$d1 field=$field.city',
    '@t3 tool.question-ask address=$d2'])).session
  const distracted=(await turn(selected,held,mara)).session
  const answered=(await turn(selected,distracted,answerCity,['@t1 tool.question-resume question=$q2.3 value=$literal.Oslo'])).session
  const claim=answered.current.select('dialog.claim',{field:'city'})[0]
  assert.equal(get(answered.current.get(get(claim,'subject')),'key'),'e1')
  assert.equal(answered.world.topic,'e1')
  assert.equal(answered.world.entities.length,2)
})
test('saved continuations reject impossible turns, owner sharing and invalid suspended operations',async()=>{
  const s=(await turn(selected,blank(),wait)).session
  const saved=dump(selected.host,s)
  for(const tamper of [
    saved.replace('author=assistant turn=1','author=assistant turn=99'),
    saved.replace('candidate=$q0.1.c0','candidate=$q0.1.c1'),
    saved.replace('operation="tool.draw-arrow"','operation="tool.draw-delete"')]){
    assert.notEqual(tamper,saved)
    assert.throws(()=>questionState(selected,restore(selected.host,tamper)))
  }
})
test('the released menu remains closed, and open questions are in the model inputs',async()=>{
  assert.equal(context.runtime.lib.config.ops.length-1,66)
  assert.equal(selected.lib.config.ops.length-1,75)
  assert.ok(!context.runtime.lib.config.ops.some(k=>k?.startsWith('tool.question-')))
  assert.ok(!Object.hasOwn(context.runtime.host.sessionProfile.scopes,'questions'))
  const s=(await turn(selected,blank(),wait)).session
  const q=request(selected,s,edit)
  for(const row of openQuestions(selected,s)){
    assert.ok(q.board.includes('@'+row.id+' '))
    assert.ok(q.enc.handles.includes(row.id))
  }
  assert.ok(!q.board.includes(wait.text))
})
test('a bulk edit leaves the pending link and remembered members usable after reload',async()=>{
  const s=(await turn(full,blank(),wait)).session
  const edited=(await turn(full,s,edit,[
    '@t1 tool.draw-kind kind=$draw.kind.node',
    '@t2 tool.draw-many-set members=$bulk.1.selection property=$p.colour value=$literal.blue'])).session
  assert.ok(edited.scene.objects.every(o=>o.colour==='blue'))
  assert.equal(get(edited.current.one('questions.issue'),'status'),'open')
  assert.equal(get(edited.current.one('questions.selection'),'ordered'),'false')
  const linked=(await turn(full,edited,connect)).session
  assert.equal(get(linked.current.one('questions.issue'),'status'),'resolved')
  const pick='@t1 tool.session-selection selection=$last.selection'
  await assert.rejects(turn(full,linked,edit,[pick,'@t2 tool.draw-chain members=$q6.1.selection']),/order/i)
  const remembered=await turn(full,linked,edit,[pick,'@t2 tool.draw-many-set members=$q6.1.selection property=$p.colour value=$literal.blue'])
  const sel=remembered.observations.find(w=>w.type==='draw.selection')
  assert.equal(get(sel,'source'),'t1')
  assert.deepEqual(all(sel,'member'),['obj1','obj2','obj3'])
  const renamed=(await turn(full,linked,getCase('stale-after-rename').turns[1])).session
  assert.equal(renamed.current.select('questions.selection').length,0)
})
test('an explicit prior order survives a topic change and feeds a bulk chain',async()=>{
  const chosen=(await turn(full,blank(),edit,[
    '@t1 tool.draw-pair first=$obj3 second=$obj1',
    '@t2 tool.draw-many-set members=$d1 property=$p.colour value=$literal.blue'])).session
  assert.equal(get(chosen.current.one('questions.selection'),'ordered'),'true')
  const paused=(await turn(full,chosen,askCity)).session
  const chained=(await turn(full,paused,edit,[
    '@t1 tool.session-selection selection=$last.selection',
    '@t2 tool.draw-chain members=$q4.1.selection'])).session
  const edge=chained.scene.objects.find(o=>o.kind==='edge')
  assert.deepEqual([edge.start,edge.end],['obj3','obj1'])
  assert.equal(get(chained.current.one('questions.issue'),'status'),'open')
})
test('bulk deletion invalidates open offers and preserves the host consent targets',async()=>{
  const waiting=(await turn(full,blank(),wait)).session
  const removed=await turn(full,waiting,{...edit,approvedDelete:true},[
    '@t1 tool.draw-pair first=$obj2 second=$obj3',
    '@t2 tool.draw-many-delete members=$d1'])
  assert.equal(get(removed.session.current.one('questions.issue'),'status'),'stale')
  assert.deepEqual(removed.consent.targets.map(t=>t.id),['obj2','obj3'])
})
test('standalone recall publishes the real selection without fabricating a new source turn',async()=>{
  const chosen=(await turn(full,blank(),edit,['@t1 tool.draw-kind kind=$draw.kind.node'])).session
  const receipt=await turn(full,chosen,edit,['@t1 tool.session-selection selection=$last.selection'])
  assert.deepEqual(receipt.session.current.one('questions.selection'),chosen.current.one('questions.selection'))
  assert.match(receipt.response,/Elm, Oak, Ash/)
  assert.equal(get(receipt.observations.at(-1),'by'),'t1')
  assert.equal(receipt.changed,false)
})
test('host approval covers the actual target and dependent edges in a private transaction',async()=>{
  const [ask,agree]=getCase('confirm-delete').turns
  const baseline=(await turn(full,blank(),wait,['@t1 tool.draw-arrow from=$obj3 to=$obj1'])).session
  const held=(await turn(full,baseline,ask)).session
  const proposed=await turn(full,held,agree,['@t1 tool.question-confirm question=$q2.1'])
  assert.equal(proposed.consent.type,'bulk-delete')
  assert.deepEqual(proposed.consent.targets.map(t=>t.id),['obj3','obj4'])
  assert.equal(held.scene.objects.length,4)
  assert.equal(proposed.session.scene.objects.length,2)
})
