import assert from 'node:assert/strict'
import {get} from '../../browser/editor-wires.mjs'
import {activeMemory} from '../../browser/editor-state.mjs'
import {evidence} from '../compare/inference.mjs'
import {committedReplies} from '../compare/ui/committed-replies.mjs'

function drawing(before,after,edit){
  const left=before.scene,right=after.scene
  assert.equal(after.back.length,before.back.length+Number(Boolean(edit)))
  if(!edit)return assert.deepEqual(right,left)
  const {label,action,value}=edit
  assert.equal(right.revision,left.revision+1)
  const added=Number(action==='node'||action==='arrow')
  assert.equal(right.objects.length,left.objects.length+added)
  assert.equal(right.serial,left.serial+added)
  assert.deepEqual(right.bars,left.bars)
  const old=left.objects.find(o=>o.label===label)
  for(const [i,o] of left.objects.entries()){
    const item=right.objects[i]
    if(o===old&&action==='set')assert.deepEqual(item,{...o,colour:value})
    else if(o===old&&action==='rename')assert.deepEqual(item,{...o,label:value})
    else if(o===old&&action==='shift')assert.deepEqual(item,{...o,x:o.x-Number(value)})
    else assert.deepEqual(item,o)
  }
  if(action==='node'){
    assert(!old)
    const node=right.objects.at(-1)
    assert.equal(node.kind,'node')
    assert.equal(node.label,label)
  }else if(action==='arrow'){
    const edge=right.objects.at(-1)
    assert.equal(edge.kind,'edge')
    assert.equal(edge.start,old.id)
    assert.equal(edge.end,left.objects.find(o=>o.label===value).id)
  }else assert(old)
}

export function verify(host,before,after,result,goal,v){
  const {write=[],read=[],edit,greet=false}=goal
  assert.equal(after.index,before.index+2)
  assert.deepEqual(after.pending,before.pending)
  assert.deepEqual(after.associations,before.associations)
  assert.deepEqual(after.world.waiting,before.world.waiting)
  assert.deepEqual(after.world.clarification,before.world.clarification)
  drawing(before,after,edit)
  // A reference to a relative is resolved independently from the plan's
  // transient $dN IDs. There is at most one such relative in these episodes.
  const relative=write.concat(read).find(f=>f.subject==='relative')
  const entities=after.world.entities
  if(relative){
    assert.equal(entities.length,1)
    assert.deepEqual(entities[0].slice(1),['user',goal.role??v.role])
  }
  if(!relative||before.world.entities.length)assert.deepEqual(entities,before.world.entities)
  const subject=f=>f.subject==='relative'?entities[0][0]:f.subject
  const active=activeMemory(after)
  const claim=f=>{
    const rows=active.filter(w=>w.type==='dialog.claim'&&get(w,'field')===f.field&&
      get(after.current.get(get(w,'subject')),'key')===subject(f))
    assert.equal(rows.length,1,'Expected a single active fact')
    const w=rows[0]
    assert.equal(get(w,'value'),f.value)
    assert.equal(get(w,'polarity'),'positive')
    assert.equal(get(after.current.get(get(w,'speaker')),'key'),'user')
    return Number(get(w,'turn'))
  }
  const fresh=write.map(f=>({subject:subject(f),speaker:'user',field:f.field,value:f.value,positive:true,
    category:f.subject==='relative'?goal.donor?.kind??'person':'person',turn:before.index}))
  assert.deepEqual(after.world.journal,[...before.world.journal,...fresh])
  for(const f of write)assert.equal(claim(f),before.index)
  const sourceTurns=read.map(claim)
  for(const t of sourceTurns)assert(Number.isInteger(t)&&t>=0&&t<before.index,'Expected recall of a prior claim')
  // Verify the actual UI output on the reopened state, including all response
  // lines, report links and evidence turns rather than just terminal response.
  const visible=committedReplies({...result,session:after},{get,activeMemory,evidence,catalog:host.public})
  const lines=visible.text.split('\n'),rows=result.observations
  const expectedParts=write.length+read.length+Number(greet)+Number(Boolean(edit))
  assert.equal(lines.length,expectedParts,'Wrong visible line count')
  assert.equal(visible.sources.length,expectedParts,'Wrong source count')
  assert.deepEqual(visible.dialogue,edit?lines.slice(0,-1):lines)
  const receipts=rows.filter(w=>w.type==='vm.result')
  assert.equal(receipts.length,visible.dialogue.length)
  let index=0
  const byID=id=>rows.find(w=>w.id===id)
  function line(){
    const i=index++,receipt=receipts[i],call=byID(get(receipt,'by'))
    assert.equal(get(receipt,'text'),lines[i])
    assert(visible.sources[i].includes('@'+call.id+' '+call.type+' · @'+receipt.id))
    return {text:lines[i],source:visible.sources[i],call,receipt}
  }
  if(greet){
    const {text,call,receipt}=line()
    assert.equal(call.type,'tool.dialog-reply')
    assert.equal(get(call,'choice'),'speech.greet')
    assert.equal(byID(get(receipt,'utterance')).type,'channel.turn')
    assert(host.replies.greet.some(r=>r.text===text))
    assert.equal(visible.speech,text)
  }
  for(const f of write){
    const {text,source,call}=line()
    assert.equal(call.type,'tool.frame-set')
    assert.equal(get(call,'act'),'act.'+f.act)
    assert(source.includes(' · '+subject(f)+' · '+f.field+' · '))
    assert(source.endsWith('stored turn '+before.index))
    assert(text.includes(f.value),'Unconfirmed write')
  }
  for(const [i,f] of read.entries()){
    const {text,source,call}=line()
    const proof=byID(get(call,'finding'))
    assert.equal(call.type,'tool.dialog-report')
    assert.equal(proof.type,'dialog.finding')
    assert.equal(get(proof,'status'),'known')
    assert.equal(get(proof,'subject'),subject(f))
    assert.equal(get(proof,'field'),f.field)
    assert.equal(get(proof,'content'),f.value)
    assert.equal(Number(get(proof,'turn')),sourceTurns[i])
    assert(source.includes('@'+proof.id+' · '+subject(f)+' · '+f.field+' · known · stored turn '+sourceTurns[i]))
    assert.equal(text,f.value+'.','Missing or incorrect delivered value')
  }
  if(edit){
    const row=rows.findLast(w=>w.type==='draw.result')
    assert.equal(get(row,'status'),'changed')
    assert.equal(byID(get(row,'by')).type,'tool.draw-'+edit.action)
    assert.equal(get(row,'text'),lines.at(-1))
    if(edit.action!=='arrow')assert(lines.at(-1).includes(edit.action==='rename'?edit.value:edit.label))
  }
  return {visible,sourceTurns}
}
