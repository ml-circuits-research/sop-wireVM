import test from 'node:test'
import assert from 'node:assert/strict'
import {confirmModelReset} from '../../experiments/compare/ui/reset-consent.mjs'

test('a proposed single-node deletion followed by a successful dialogue answer requires consent',async()=>{
  const objects=Array.from({length:53},(_,i)=>({id:'obj'+(i+1),kind:'node',label:'Item '+(i+1)}))
  const before={scene:{objects,bars:[]},world:{journal:[]}}
  const result={session:{scene:{objects:objects.slice(1),bars:[]},world:{journal:['proposed']}},
    calls:[{type:'tool.draw-delete',args:{target:'obj1'}},{type:'tool.frame-set'},
           {type:'tool.frame-lookup'},{type:'tool.dialog-report'}],
    response:'Answer',observations:[{type:'dialog.finding'}]}
  const prompts=[]
  const cancelled=await confirmModelReset(before,result,(count,op,names)=>{
    prompts.push({count,op,names})
    return false
  })
  assert.deepEqual(prompts,[{count:1,op:'tool.draw-delete',names:['Item 1 [obj1]']}])
  assert.equal(cancelled.cancelled,true)
  assert.equal(cancelled.session,before)
  assert.deepEqual(cancelled.observations,[])
  assert.equal(cancelled.response,'')
  assert.equal(cancelled.session.scene.objects.length,53)
  assert.equal(cancelled.session.world.journal.length,0)
  const approved=await confirmModelReset(before,result,()=>true)
  assert.equal(approved,result)
})
