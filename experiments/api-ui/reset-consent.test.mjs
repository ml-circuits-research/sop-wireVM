import {test} from 'node:test'
import assert from 'node:assert/strict'
import {confirmModelReset,answerReset} from '../compare/ui/reset-consent.mjs'

const before={scene:{objects:[{label:'Test'}],bars:[]}}
const reset={type:'tool.draw-reset',args:{revision:'rev'}}
const proposal={session:{scene:{objects:[],bars:[]}},changed:true,
  calls:[reset],observations:['private candidate'],response:'reset.',apiLines:['proposal','Committed after a correction']}

test('only a successful reset with existing work needs consent',async()=>{
  const ask=()=>{throw Error('unexpected prompt')}
  for(const p of [{...proposal,error:'bad call'},{...proposal,calls:[{type:'tool.draw-set'}]}])
    assert.equal(await confirmModelReset(before,p,ask),p)
  assert.equal(await confirmModelReset(proposal.session,proposal,ask),proposal)
  assert.equal(await confirmModelReset(before,proposal,async n=>n===1),proposal)
})
test('cancel, malformed approval and UI failures leave the original session intact',async()=>{
  const chart={scene:{objects:[],bars:[['count',2]]}}
  for(const ask of [()=>false,()=>1,()=>{throw Error('failed')}]) {
    const result=await confirmModelReset(chart,proposal,ask)
    assert.equal(result.session,chart)
    assert.equal(result.changed,false)
    assert.equal(result.cancelled,true)
    assert.equal(result.calls[0],reset)
    assert.deepEqual(result.observations,[])
    assert.doesNotMatch(result.apiLines.join(' '),/Committed/)
    assert.match(result.apiLines.at(-1),/cancelled/)
  }
})
test('each worker request receives only its own answer',async t=>{
  const sent=[]
  const original=Object.getOwnPropertyDescriptors(globalThis)
  t.after(()=>{for(const key of ['confirm','postMessage']){
    if(original[key])Object.defineProperty(globalThis,key,original[key])
    else Reflect.deleteProperty(globalThis,key)
  }})
  globalThis.postMessage=(data,transfer)=>sent.push(structuredClone(data,{transfer}))
  globalThis.confirm=question=>question.startsWith('A ')
  const one=confirmModelReset(before,proposal)
  const two=confirmModelReset(before,proposal)
  answerReset(sent[1],'B')
  answerReset(sent[0],'A')
  assert.equal(await one,proposal)
  assert.equal((await two).session,before)
})

test('clear and clear-chart require consent whenever they could discard data',async()=>{
  for(const type of ['tool.draw-clear','tool.draw-clear-chart']){
    const result={...proposal,calls:[{type}]}
    const state={scene:{objects:[],bars:[['X',2]]}}
    const marked=[]
    const confirm=(n,op)=>{marked.push([n,op]);return false}
    assert.equal((await confirmModelReset(state,result,confirm)).session,state)
    if(type==='tool.draw-clear-chart')assert.equal(await confirmModelReset(before,result,confirm),result)
    assert.deepEqual(marked,[[1,type]])
  }
})

test('model removal discloses incident edges and discards the full request on refusal',async()=>{
  const scene={objects:[{id:1,label:'Dot'},{id:2,label:'Box'},{id:3,kind:'edge',start:1,end:2}],bars:[]}
  const original={scene}
  for(const type of ['tool.draw-delete','tool.draw-remove']){
    const result={...proposal,session:{scene:{...scene,objects:[scene.objects[1]]}},calls:[{type}]}
    const asks=[]
    const declined=await confirmModelReset(original,result,(...input)=>{asks.push(input);return false})
    assert.equal(declined.session,original)
    assert.match(declined.error,/Removal cancelled/)
    assert.deepEqual(asks,[[2,type,['Dot [1]','edge [3]']]])
    assert.equal(await confirmModelReset(original,result,()=>true),result)
    const kept={...result,session:original}
    assert.equal(await confirmModelReset(original,kept,()=>false),kept)
  }
})

test('expanded controls require exact IDs and all collateral and transient losses',async()=>{
  const objects=Array.from({length:8},(_,i)=>({id:'obj'+i,label:'Unit '+i}))
  const prior={scene:{objects,bars:[]}}
  for(const type of ['tool.draw-many-delete','tool.question-confirm']){
    const consent={type:'bulk-delete',targets:[objects[1],{id:'obj8',label:'Extra'}]}
    const action={...proposal,consent,calls:[{type}]}
    const asked=[]
    const declined=await confirmModelReset(prior,action,(...args)=>{asked.push(args);return false})
    const [count,op,names]=asked[0]
    assert.equal(op,type)
    assert.equal(count,9)
    assert.equal(new Set(names).size,9)
    assert.ok(names.includes('Unit 7 [obj7]')&&names.includes('Extra [obj8]'))
    assert.equal(declined.session,prior)
    assert.equal(declined.cancelled,true)
    assert.deepEqual(declined.observations,[])
    assert.equal(await confirmModelReset(prior,action,()=>true),action)
  }
})

test('approval of the first page cannot commit when the last page was declined',()=>{
  const original=globalThis.confirm,seen=[],responses=[]
  globalThis.confirm=text=>{seen.push(text);return seen.length===1}
  try{
    const names=Array.from({length:10},(_,i)=>'Block [obj'+i+']')
    answerReset({action:'tool.draw-many-delete',count:names.length,names,
      port:{postMessage:answer=>responses.push(answer),close(){}}},'API')
    assert.equal(seen.length,2)
    assert.ok(names.every(name=>seen.some(text=>text.includes(name))))
    assert.deepEqual(responses,[false])
  }finally{globalThis.confirm=original}
})
