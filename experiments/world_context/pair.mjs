import {delivered} from './catalogue.mjs'
// Extra history is a pre-existing state. No syntax, output or target from the
// current session participates in assigning a history.
import assert from 'node:assert/strict'
import {isDeepStrictEqual as equal} from 'node:util'
import {createHash} from 'node:crypto'
import {changeState,readState,clock,openState,restore,dump} from '../../browser/editor-state.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'

export const hash=text=>createHash('sha256').update(text).digest('hex')
export function assign(row,size){
  const n=parseInt(hash(JSON.stringify(['world-v1',row.source,row.session])).slice(0,12),16)
  return n%5===0?-1:Math.floor(n/5)%size
}
export function combine(host,base,prior){
  assert.equal(base.index,0)
  assert.ok(!base.associations?.length&&!prior.associations?.length)
  const memory=readState(host,openState(host,base)).world
  assert.ok(!memory.journal.length&&!memory.entities.length&&!memory.topic&&!memory.waiting.length&&!memory.clarification.length)
  assert.ok(!prior.scene.objects.length&&!prior.pending&&!prior.back.length)
  const index=prior.index
  const current=changeState(host,openState(host,base),'memory',prior).replace('clock',[clock({...base,index})])
  return {...base,...readState(host,current),index,current}
}

const fail=reason=>{throw Error(reason)}
export function checkState(plain,joined,prior){
  const a=plain.world,b=joined.world,p=prior.world
  const n=p.entities.length,offset=prior.index
  const move=id=>/^e[1-9]\d*$/.test(id)?'e'+(Number(id.slice(1))+n):id
  if(plain.index+offset!==joined.index)fail('clock')
  for(const slot of ['scene','pending','focus','back','forward','initial','last','associations']){
    if(!equal(plain[slot],joined[slot]))fail('board or association')
  }
  if(!equal([...p.entities,...a.entities.map(([id,parent,role])=>[move(id),move(parent),role])],b.entities))
    fail('entity collision')
  if(!equal([...p.journal,...a.journal.map(f=>({...f,subject:move(f.subject),speaker:move(f.speaker),turn:f.turn+offset}))],b.journal))
    fail('claim change')
  if(!equal([...p.mentions,...a.mentions.map(([key,field,t])=>[move(key),field,t+offset])],b.mentions))
    fail('mention change')
  if((a.topic?move(a.topic):p.topic)!==b.topic)fail('topic change')
  if(!equal(a.waiting.map((k,i)=>i?k:move(k)),b.waiting))fail('pending change')
  const [field,options]=a.clarification
  if(!equal(options?[field,options.map(move)]:[],b.clarification))fail('ambiguity change')
}

export async function replay(ctx,session,prior,inspect=()=>{},accept=delivered){
  const {runtime,gold,begin}=ctx,{host,lib}=runtime
  let plain=begin(session[0]),state=combine(host,plain,prior)
  const steps=[]
  for(const row of session){
    const origin=await gold(plain,row)
    const tx=request(runtime,state,sentences(row.syntax),row.text)
    const wires=context(host,state).length
    const decisions=[]
    for(const call of origin.translated){
      decisions.push(wireTarget(lib.config,tx.enc,call))
      await tx.step(call)
    }
    decisions.push(wireTarget(lib.config,tx.enc,null))
    const length=tx.enc.features.length
    if(length>lib.config.positions)fail('position limit')
    const result=tx.finish()
    if(!accept(runtime,origin,result,plain,state))fail('answer change')
    checkState(origin.session,result.session,prior)
    if(row.example!=='context'){
      inspect(tx.enc,decisions,row)
      steps.push([state.index/2,wires,length,decisions.length])
    }
    state=result.session
    plain=origin.session
  }
  return steps
}
