// Read only final observations and a world reopened from SOP. Never replay
// edit() to compute the expected answer, and never accept on syntax alone.
import assert from 'node:assert/strict'
import {all,get} from '../../../browser/editor-wires.mjs'

export function verify(before,after,result,goal){
  const old=before.scene,now=after.scene
  const {selection,update=[],remove=[],add=[],bars=[],revisions=selection?0:1}=goal
  assert.equal(after.index,before.index+2)
  assert.equal(after.back.length,before.back.length+Number(!selection))
  assert.deepEqual(after.world,before.world)
  assert.deepEqual(after.associations,before.associations)
  assert.deepEqual(after.pending,before.pending)
  assert.equal(now.revision,old.revision+revisions)
  assert.equal(now.serial,old.serial+add.length)
  assert.deepEqual(now.bars,bars)
  const lost=old.objects.filter(o=>remove.includes(o.id))
  const retained=old.objects.filter(o=>!remove.includes(o.id))
  const patch=new Map(update)
  assert.equal(lost.length,remove.length)
  assert.deepEqual(now.objects.slice(0,retained.length),retained.map(o=>({...o,...patch.get(o.id)})))
  assert.deepEqual(result.consent?.targets??[],lost.map(({id,label})=>({id,label})))
  if(remove.length)assert.equal(result.consent.type,'bulk-delete')
  const made=now.objects.slice(retained.length)
  assert.equal(made.length,add.length)
  for(const [i,goal] of add.entries()){
    const o=made[i]
    assert.equal(o.kind,goal.kind)
    if(goal.kind==='edge'){
      assert.deepEqual([o.start,o.end],[goal.start,goal.end])
      assert.equal(o.label,'')
    }else if(goal.copy){
      const source=old.objects.find(row=>row.id===goal.copy)
      assert.equal(o.label,source.label+' copy')
      for(const key of ['shape','size','colour','background','font','width','height'])assert.equal(o[key],source[key])
    }else assert.equal(o.label,goal.label)
  }
  const rows=result.observations
  const receipt=rows.at(-1)
  assert.equal(receipt.type,'draw.result')
  assert.equal(get(receipt,'status'),selection?'answer':'changed')
  assert(result.response&&result.response===get(receipt,'text'))
  assert.equal(rows.filter(w=>w.type==='draw.revision').length,revisions)
  const changes=rows.filter(w=>w.type==='draw.changes')
  const ids=key=>changes.flatMap(w=>all(w,key)).sort()
  assert.deepEqual(ids('updated'),update.map(([k])=>k).sort())
  assert.deepEqual(ids('removed'),[...remove].sort())
  assert.deepEqual(ids('created'),made.map(o=>o.id).sort())
  const wires=new Map(rows.map(w=>[w.id,w]))
  assert.deepEqual(changes.flatMap(w=>all(w,'bar')).map(id=>[get(wires.get(id),'label'),+get(wires.get(id),'amount')]),bars)
  if(selection){
    const last=after.current.one('questions.selection')
    assert.deepEqual(all(last,'member').map(k=>get(after.current.get(k),'key')),selection)
    assert.deepEqual(all(receipt,'object'),selection)
  }
  for(const o of [...lost,...made,...retained.filter(o=>patch.has(o.id))]){
    const name=id=>now.objects.concat(old.objects).find(row=>row.id===id).label
    assert(result.response.includes(o.kind==='edge'?name(o.start)+' → '+name(o.end):o.label),'Missing effect in delivered answer')
  }
  for(const [label,amount] of bars)assert(result.response.includes(label+' = '+amount))
}
