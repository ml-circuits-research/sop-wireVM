// Assessment only. These private predicates never run inside a provider or model.
import {boardCheck} from './board-goals.mjs'
import {view} from '../../browser/editor-dialogue.mjs'
import {get,all} from '../../browser/editor-wires.mjs'

const lower=text=>text.trim().toLowerCase()

export function forHuman(goal){
  return {
    nodes:goal.nodes, arrowsFromTo:goal.arrows,
    facts:goal.entities.map(({role,initial,correction,recall})=>({
      about:role===null?'yourself':'your '+role, initial, correction, recall
    })),
    questions:goal.questions.map(({term,field})=>({term,field}))
  }
}

function diagram(goal,scene){
  const actual=new Map(scene.objects.map(o=>[o.id,o]))
  if(actual.size!==goal.nodes.length+goal.arrows.length||scene.bars.length)return false
  const nodes=new Map(scene.objects.filter(o=>o.kind==='node').map(o=>[o.label,o]))
  if(nodes.size!==goal.nodes.length)return false
  for(const target of goal.nodes){
    const node=nodes.get(target.label)
    if(!node||Object.entries(target).some(([k,v])=>node[k]!==v))return false
  }
  const arrows=scene.objects.filter(o=>o.kind==='edge')
  return arrows.length===goal.arrows.length&&goal.arrows.every(([a,b])=>
    arrows.some(e=>actual.get(e.start)?.label===a&&actual.get(e.end)?.label===b))
}

// Temporal goals require proof from different committed board revisions.
// A matching final board alone cannot certify a rename or a removal.
export function boardResult(board,{scene,back,focus}){
  if(!board)return true
  const find=(s,name)=>s.objects.find(o=>o.kind==='node'&&o.label===name)
  if(board.layout&&(scene.layout?.axis!==board.layout||scene.layout.manual))return false
  if(board.finalSelection&&find(scene,board.finalSelection)?.id!==focus)return false
  if(board.original){
    const current=find(scene,board.renameTo)
    if(!current||!back.some(([s])=>find(s,board.original)?.id===current.id))return false
  }
  if(board.temporary&&(find(scene,board.temporary)||!back.some(([s])=>find(s,board.temporary))))return false
  if(board.below){
    const from=find(scene,board.anchor),to=find(scene,board.below)
    if(!from||!to||from.x!==to.x||from.y>=to.y)return false
  }
  return true
}

function known(records,fact){
  return records.some(({observations,response,clock})=>{
    const report=observations.at(-1)
    if(!report||report.type!=='vm.result'||get(report,'text')!==response||clock<=fact.turn)return false
    const call=observations.find(v=>v.id===get(report,'by'))
    if(call?.type!=='tool.dialog-report')return false
    const finding=observations.find(v=>v.id===get(call,'finding'))
    return finding?.type==='dialog.finding'&&get(finding,'status')==='known'&&
      get(finding,'subject')===fact.subject&&get(finding,'field')===fact.field&&
      get(finding,'content')===fact.value&&get(finding,'turn')===String(fact.turn)
  })
}

function sourced(rows,q){
  return rows.some(({observations:ws,response})=>{
    const answer=ws.at(-1)
    if(answer?.type!=='knowledge.answer'||get(answer,'text')!==response||
       !response.includes(q.value)||!response.includes(q.citation))return false
    const proof=new Set(all(answer,'proof'))
    return ws.some(w=>proof.has(w.id)&&w.type==='knowledge.fact'&&get(w,'record')===q.record&&
      get(w,'field')==='kb.'+q.field&&all(w,'value').includes(q.value)&&
      all(w,'source').includes(q.citation)&&lower(get(w,'subject'))===lower(q.term))
  })
}

export function outstanding(goal,session,records){
  const errors=[]
  const {world,scene,pending}=session
  if(goal.changes?!boardCheck(goal,session,records):!diagram(goal,scene)||!boardResult(goal.board,session))errors.push('diagram')
  if(pending||world.waiting.length||world.clarification.length)errors.push('unresolved')
  const {facts}=view(world)
  const expected=goal.entities.reduce((n,e)=>n+Object.keys(e.initial).length,0)
  const active=[...facts.values()].filter(x=>x.positive)
  if(active.length!==expected||facts.size!==expected||world.entities.length!==goal.entities.filter(e=>e.role).length||
      session.associations?.length)errors.push('fact-count-or-roles')
  for(const e of goal.entities){
    const matching=e.role===null?['user']:world.entities.filter(([,parent,role])=>
      parent==='user'&&lower(role)===lower(e.role)).map(([key])=>key)
    if(matching.length!==1){errors.push('identity');continue}
    const key=matching[0]
    for(const [field,first] of Object.entries(e.initial)){
      const fact=active.find(f=>f.subject===key&&f.field===field)
      if(!fact||fact.speaker!=='user'||fact.category!==e.category||
         lower(fact.value)!==lower(e.correction[field]??first)){
        errors.push('fact')
        continue
      }
      if(field in e.correction&&!world.journal.some(f=>f.subject===key&&f.speaker==='user'&&
         f.category===e.category&&f.field===field&&lower(f.value)===lower(first)&&f.positive&&
         f.turn<fact.turn))errors.push('correction')
      if(e.recall.includes(field)&&!known(records,fact))errors.push('recall')
    }
  }
  for(const q of goal.questions)if(!sourced(records,q))errors.push('library-proof')
  return [...new Set(errors)]
}
