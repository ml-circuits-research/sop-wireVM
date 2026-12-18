// Independent postconditions. No program inspection and no second replay as
// an oracle. The checks use the values named by the requested scenario step.
import assert from 'node:assert/strict'
import {get,all} from '../../../browser/editor-wires.mjs'
import {activeMemory} from '../../../browser/editor-state.mjs'
import {committedReplies} from '../../compare/ui/committed-replies.mjs'
import {openQuestions} from '../provider.mjs'

const field=(k,v)=>[k,v]
const open=graph=>graph.select('questions.issue',{status:'open'})
const params=(graph,q,slot)=>all(q,slot).map(id=>{
  const a=graph.get(id,'questions.argument')
  return [get(a,'slot'),get(a,'key')]
})

export function removals(before,key,v){
  return ['erase','confirm'].includes(key)?[before.scene.objects.find(o=>o.label===v.b).id]:[]
}

export function verify(runtime,before,after,result,key,v){
  assert.equal(after.index,before.index+2)
  assert.equal(after.pending,null)
  const old=before.scene,now=after.scene
  const id=label=>old.objects.find(o=>o.label===label).id
  const isPair=key==='pair',pause=key.startsWith('pause')
  const paint=isPair?[v.a,v.b]:pause?[v['efg'[Number(key.at(-1))-1]]]:[]
  const removed=removals(before,key,v)
  const rename=key==='rename'
  const edge=({pickTo:[v.a,v.b],pickFrom:[v.b,v.a],pickBack:[v.d,v.c],join:[v.a,v.b]})[key]
  const changed=Boolean(paint.length||removed.length||rename||edge)
  assert.equal(now.revision,old.revision+Number(changed))
  assert.equal(after.back.length,before.back.length+Number(changed))
  assert.equal(now.serial,old.serial+Number(Boolean(edge)))
  assert.deepEqual(now.bars,old.bars)
  const expected=old.objects.filter(o=>!removed.includes(o.id)).map(o=>
    paint.includes(o.label)?{...o,colour:v.paint}:rename&&o.label===v.b?{...o,label:v.fresh}:o)
  assert.deepEqual(now.objects.slice(0,expected.length),expected)
  assert.equal(now.objects.length,expected.length+Number(Boolean(edge)))
  if(edge){
    const line=now.objects.at(-1)
    assert.equal(line.kind,'edge')
    assert.equal(line.label,'')
    assert.deepEqual([line.start,line.end],edge.map(id))
  }
  if(key==='confirm')assert.deepEqual(result.consent,{type:'bulk-delete',targets:[{id:id(v.b),label:v.b}]})

  const g=after.current,prior=before.current
  const world=after.world,base=before.world
  const writer=({friend:['e1','name',v.p],other:['e2','name',v.q],resumeCity:['user','city',v.city],
    resumeName:['user','name',v.name]})[key]
  const changes=writer?[{subject:writer[0],speaker:'user',value:writer[2],field:writer[1],
    category:'person',positive:true,turn:before.index}]:[]
  assert.deepEqual(world.journal,[...base.journal,...changes])
  const extra=key==='friend'||key==='other'?[[writer[0],'user','friend']]:[]
  assert.deepEqual(world.entities,[...base.entities,...extra])
  assert.deepEqual(world.waiting,[])
  assert.deepEqual(world.clarification,[])
  assert.deepEqual(after.associations,before.associations)
  if(isPair||key==='join'||key==='recall'){
    const selected=(key==='join'?prior:g).one('questions.selection')
    assert.equal(get(selected,'ordered'),'true')
    const members=params(key==='join'?prior:g,selected,'member')
    assert.deepEqual(members,[['member',id(v.a)],['member',id(v.b)]])
    if(key==='recall')assert.deepEqual(selected,prior.one('questions.selection'))
    if(key==='join'){
      const edgeSelection=g.one('questions.selection')
      assert.equal(get(edgeSelection,'ordered'),'false')
      assert.deepEqual(params(g,edgeSelection,'member'),[['member',now.objects.at(-1).id]])
    }
  }

  // Explicitly identify which previous question can close. Candidate order
  // comes from the live board or the two people, never from the selected ID.
  const expectedClose=({pickTo:'to',pickFrom:'from',pickBack:'from',erase:'to',rename:'to',
    resumeCity:'city',resumeName:'name',cancelCity:'city',confirm:'approval',cancelOffer:'approval',
    first:'subject',second:'subject'})[key]
  const oldIssues=prior.select('questions.issue')
  let closed=0
  for(const q of oldIssues){
    const updated=g.get(q.id,'questions.issue')
    const target=get(q,'missing')==='value'?params(prior,q,'argument').find(([k])=>k==='field')[1].slice(6):get(q,'missing')
    for(const slot of ['candidate','argument'])for(const a of all(q,slot))
      assert.deepEqual(g.get(a),prior.get(a))
    if(target!==expectedClose||get(q,'status')!=='open'){assert.deepEqual(updated,q);continue}
    const stale=key==='erase'||rename
    assert.equal(get(updated,'status'),stale?'stale':key.startsWith('cancel')?'cancelled':'resolved')
    assert.equal(+get(updated,'closed'),before.index+Number(stale))
    const fixed=q=>q.slots.filter(([k])=>k!=='closed'&&k!=='status')
    assert.deepEqual(fixed(updated),fixed(q))
    closed++
  }
  assert.equal(closed,Number(Boolean(expectedClose)))
  const introduced=g.select('questions.issue').filter(q=>!oldIssues.some(o=>o.id===q.id))
  let count=0
  function offer(author,reason,operation,missing,args,options=[]){
    const q=introduced[count++]
    assert(q,'Missing offer for '+key)
    assert.equal(get(q,'status'),'open')
    assert.equal(get(q,'author'),author)
    assert.equal(+get(q,'turn'),before.index+Number(author==='assistant'))
    assert.equal(get(q,'reason'),reason)
    assert.equal(get(q,'operation'),'tool.'+operation)
    assert.equal(get(q,'missing'),missing)
    assert.deepEqual(params(g,q,'argument'),args)
    assert.deepEqual(params(g,q,'candidate'),options)
    for(const slot of ['candidate','argument'])for(const ref of all(q,slot)){
      const a=g.get(ref),item=old.objects.find(o=>o.id===get(a,'key'))
      assert.equal(+get(a,'turn'),before.index)
      if(item)assert.equal(get(a,'label'),item.label)
    }
  }
  if(['askTo','askFrom','askBack'].includes(key)){
    const anchor=id(key==='askBack'?v.c:v.a),to=key==='askTo'
    const missing=to?'to':'from'
    offer('assistant','missing','draw-arrow',missing,[field(to?'from':'to',anchor)],
      old.objects.filter(o=>o.kind==='node'&&o.id!==anchor).map(o=>field(missing,o.id)))
  }
  if(key==='offer')offer('assistant','confirm','draw-delete','approval',[field('target',id(v.b))])
  if(key==='clarify')offer('user','clarify','frame-lookup','subject',[field('field','field.name')],
    [field('subject','e1'),field('subject','e2')])
  for(const k of key==='askBoth'?['askCity','askName']:[key]){
    if(['askCity','askName','queryCity'].includes(k))offer(k==='queryCity'?'user':'assistant',
      'missing','frame-set','value',[field('subject','user'),field('field',k==='askName'?'field.name':'field.city')])
  }
  assert.equal(introduced.length,count)
  const exposed=openQuestions(runtime,after).filter(w=>w.type==='questions.issue')
  assert.deepEqual(exposed,open(g))

  const rows=result.observations
  const delivered=committedReplies(result,{get,activeMemory,catalog:runtime.lib.config.public,evidence:()=>[]})
  assert.ok(delivered.text.trim())
  const answers=delivered.text.split('\n')
  assert.equal(answers.length,key==='askBoth'||key==='readBoth'||key==='join'?2:1)
  const receipts=rows.filter(w=>w.type==='vm.result'||w.type==='draw.result')
  if(key==='askBoth'||key==='readBoth')assert.deepEqual(answers,receipts.map(w=>get(w,'text')))
  if(key==='askBoth')assert.equal(new Set(answers).size,2)
  if(count&&key!=='queryCity'){
    assert.equal(receipts.filter(w=>get(w,'status')==='question').length,count)
    assert(answers.every(text=>text.endsWith('?')))
  }
  if(key==='queryCity')assert.equal(get(rows.find(w=>w.type==='dialog.finding'),'status'),'unknown')
  const expectedAnswers=({first:[v.p],second:[v.q],readCity:[v.city],readBoth:[v.city,v.name]})[key]
  if(expectedAnswers){
    assert.deepEqual(rows.filter(w=>w.type==='dialog.finding').map(w=>get(w,'content')),expectedAnswers)
    expectedAnswers.forEach((value,i)=>assert(answers[i].includes(value)))
  }
  if(writer)assert(answers[0].includes(writer[2]))
  if(key==='offer')assert(answers[0].includes(v.b))
  if(key==='recall')assert(answers[0].includes(v.a+', '+v.b))
  return {delivered:answers.length,open:open(g).length,detour:closed>0&&key!=='erase'&&!rename&&
    oldIssues.some(q=>get(q,'status')==='open'&&get(g.get(q.id),'status')==='resolved'&&+get(q,'turn')<before.index-2)}
}
