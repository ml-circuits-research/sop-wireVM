// Gold and predicted states always advance independently. Evaluation only.
import {isDeepStrictEqual as same} from 'node:util'
import assert from 'node:assert/strict'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {view} from '../../browser/editor-dialogue.mjs'
import {handle} from '../../browser/editor-wires.mjs'
import {restore} from '../../browser/editor-state.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from './inference.mjs'

const drawing=s=>[s.scene.objects,s.scene.bars]
function effect(s){
  const w=s.world
  const facts=new Map(Array.from(view(w).facts,([key,f])=>[key,[f.value,f.positive,f.category]]))
  return [drawing(s),s.focus,s.pending,Object.fromEntries(s.names.map(([k,v])=>[k,v])),
          facts,w.topic,w.waiting,w.clarification,w.entities,[...s.current].filter(w=>w.type==='frames.role')]
}
const choice=calls=>calls.filter(c=>c.type==='tool.dialog-reply').map(c=>c.args.choice)
function success(before,gold,actual){
  if(actual.error||!actual.response.trim()||!same(effect(actual.session),effect(gold.session)))return false
  const expected=choice(gold.actions),got=choice(actual.calls)
  if(expected.length)return same(expected,got)
  if(!same(drawing(before),drawing(gold.session))||gold.session.pending)return !got.length
  return gold.response===actual.response
}
async function reference(runtime,state,syntax,text,calls){
  const tx=request(runtime,state,syntax,text)
  for(const item of calls)await tx.step(item)
  return {...tx.finish(),actions:calls}
}
export async function ordinary(runtime,model,group){
  const external=!!group[0].module
  const control=external?runtime:{host:runtime.host,parse:runtime.parse}
  let gold=external?start(initial([])):restore(control.host,group[0].initial_world)
  let state=gold
  const result=[]
  for(const row of group){
    const syntax=sentences(row.syntax)
    const actual=await request(runtime,state,syntax,row.text).predict(model)
    const expected=await reference(control,gold,syntax,row.text,parseProgram(row.calls))
    if(external)assert.equal(expected.response,row.expected)
    const ok=success(gold,expected,actual)
    result.push(ok)
    state=actual.session
    gold=expected.session
  }
  return result
}
// This is the original paired panel. Resolve the fixture choices through the
// current executor, without giving a session its expected state or next call.
function steps(d,s,i){
  const action=(op,args)=>({type:'tool.'+op,args})
  const id=label=>s.scene.objects.find(o=>o.label===label).id
  const subject=i===1||i===8?'party.user':'party.assistant'
  if(i===0)return [action('draw-select',{target:id(d.target)})]
  if(i===3)return [action('draw-set',{target:id(d.target),property:'p.colour',value:'literal.'+handle(d.colour)})]
  if(i===6)return [action('draw-arrow',{from:id(d.a),to:id(d.b)})]
  if(i===7)return [action('draw-delete',{target:id(d.b)})]
  if([4,5,9,10].includes(i))return [action(i===4||i===9?'draw-undo':'draw-redo',{revision:'rev'})]
  const address=action('dialog-field',{subject,field:'field.name'})
  if(i===1||i===2)return [address,action('dialog-write',{address:'d1',value:'literal.'+handle(i===1?d.user:d.assistant)})]
  return [address,action('dialog-read',{address:'d1'}),action('dialog-report',{finding:'d2'})]
}
const norm=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()
export async function paired(runtime,model,d){
  const control={host:runtime.host,parse:runtime.parse}
  let gold=restore(control.host,d.initial_world),state=gold
  const results=[]
  for(const [i,text] of d.texts.entries()){
    const syntax=sentences(d.syntax[i])
    const answer=model?await request(runtime,state,syntax,text).predict(model):null
    const expected=await reference(control,gold,syntax,text,steps(d,gold,i))
    const actual=answer??expected
    gold=expected.session
    const s=actual.session
    let ok=!!(actual.response.trim()&&!actual.error&&!s.pending&&same(drawing(s),drawing(gold)))
    if(i<3)ok&&=s.focus===gold.scene.objects.find(o=>o.label===d.target).id
    if(i===1||i===2){
      const role=i===1?'user':'assistant'
      ok&&=s.names.some(([k,v])=>k===role&&norm(v)===norm(d[role]))
    }
    if(i===3)ok&&=state.scene.objects.some(o=>o.label===d.target&&o.colour!==d.colour)
    if(i===8||i===11)ok&&=norm(actual.response)===norm(i===8?d.user:d.assistant)
    if(!model)assert(ok,d.key+' turn '+i)
    results.push(ok)
    state=s
  }
  return results
}
