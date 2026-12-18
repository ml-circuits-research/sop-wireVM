// These predicates are only called after the policy finishes or rolls back.
// They compare the private goal to state, source evidence and the actual
// delivered reply. They never compare the model's program with the fixture.
import {isDeepStrictEqual as same} from 'node:util'
import {view} from '../../browser/editor-dialogue.mjs'
import {get,all} from '../../browser/editor-wires.mjs'

const includes=(text,value)=>text.toLowerCase().split(/[^a-z0-9]+/).includes(value.toLowerCase())
const claims=w=>[...view(w).facts.values()].filter(f=>f.positive)
const triples=fs=>fs.map(f=>[f.subject,f.field,f.value]).sort()
const added=(w,v,expected)=>same(w.journal,v.journal.slice(0,w.journal.length))&&
  v.journal.slice(w.journal.length).every(f=>f.speaker==='user'&&f.category==='person'&&f.positive)&&
  same(triples(v.journal.slice(w.journal.length)),expected.sort())

function stateOK({goal},before,state) {
  const w=before.world,v=state.world
  if(!same(before.associations,state.associations))return false
  if(goal!=='grey'){
    if(!same(before.scene,state.scene)||before.focus!==state.focus||!same(before.pending,state.pending)||
       !same(before.back,state.back)||!same(before.forward,state.forward))return false
  }else{
    const intended=structuredClone(before.scene)
    intended.objects.find(o=>o.label==='Hub').colour='grey'
    if(!same({...intended,revision:state.scene.revision},state.scene))return false
  }
  const old=w.entities,people=v.entities
  if(goal!=='second'&&!same(old,people))return false
  if(goal!=='supply'&&!same(w.waiting,v.waiting))return false
  if(!['clarify','picked'].includes(goal)&&!same(w.clarification,v.clarification))return false
  if(goal==='second'){
    const fresh=people.find(([id])=>!old.some(([k])=>k===id))
    return fresh&&same([...old,fresh],people)&&same(fresh.slice(1),['user','friend'])&&
      added(w,v,[[fresh[0],'name','Ben'],[fresh[0],'city','Paris']])
  }
  if(goal==='supply')return !v.waiting.length&&added(w,v,[['user','city','Boston']])
  if(goal==='correction'){
    const id=claims(w).find(f=>f.field==='name'&&f.value==='Ada').subject
    return added(w,v,[[id,'city','Madrid']])&&claims(v).some(f=>f.field==='city'&&f.subject===id&&f.value==='Madrid')
  }
  if(!same(w.journal,v.journal))return false
  if(goal==='picked')return !v.clarification.length
  if(goal==='clarify')return v.clarification[0]==='city'&&
    same(v.clarification[1].slice().sort(),people.map(([id])=>id).sort())
  return true
}

function support(probe,observations,before,state){
  const {goal,answers}=probe
  const type=t=>observations.filter(o=>o.type===t)
  const findings=type('dialog.finding')
  const status=(field,s)=>findings.some(w=>get(w,'field')===field&&get(w,'status')===s)
  const known=v=>findings.some(w=>get(w,'status')==='known'&&get(w,'content')===v&&
    before.world.journal.some(f=>f.value===v&&f.field===get(w,'field')&&f.subject===get(w,'subject')&&
      f.turn===+get(w,'turn')&&f.positive))
  const written=v=>findings.some(w=>get(w,'content')===v&&state.world.journal.slice(before.world.journal.length)
    .some(f=>f.subject===get(w,'subject')&&f.value===v&&f.turn===+get(w,'turn')&&f.field===get(w,'field')))
  const readBoard=type('draw.result').some(w=>get(w,'status')==='answer')
  switch (goal){
    case 'read':
    case 'pair': return answers.every(known)
    case 'picked': return known(answers[0])||type('frames.receipt').some(w=>all(w,'proof').some(ref=>{
      const f=before.current.get(ref)
      return f?.type==='dialog.claim'&&get(f,'field')==='city'&&get(f,'value')===answers[0]
    }))
    case 'clarify': return status('city','ambiguous')
    case 'unknown': return status('name','unknown')&&type('dialog.subject').some(w=>get(w,'role')==='literal.uncle'&&
      findings.some(f=>get(f,'subject')===get(w,'key')))
    case 'second':
    case 'correction':
    case 'supply': return answers.every(written)
    case 'inspect':
    case 'edge': return readBoard
    case 'board-count': return readBoard&&type('tool.draw-count').some(w=>get(w,'kind')==='p.node')
    case 'grey': return type('draw.view').some(w=>get(w,'label')==='Hub'&&get(w,'colour')==='grey')
    case 'source': return type('knowledge.answer').some(w=>all(w,'proof').some(ref=>
      type('knowledge.fact').some(f=>f.id===ref&&get(f,'subject')==='France'&&get(f,'field')==='kb.capital'&&
        get(f,'value')==='Paris'&&get(f,'source')&&get(w,'text').includes(get(f,'source')))))
    case 'inverse': return known('Ada')||type('frames.set').some(w=>get(w,'count')==='1'&&
      all(w,'proof').some(ref=>get(before.current.get(ref),'value')==='Rome'))
    case 'count': return type('tool.frame-related').length>0&&type('frames.set').some(w=>get(w,'count')==='2')
    default: throw Error('Missing evidence predicate for '+goal)
  }
}

function replyOK({goal,answers},response){
  if(!response)return false
  switch(goal){
    case 'second':return ['Ben','Paris'].some(x=>includes(response,x))
    case 'clarify':return response.endsWith('?')&&includes(response,'which')
    case 'unknown':return /don[’']t know|not sure/i.test(response)
    case 'source':return includes(response,'Paris')&&/\[.+\]/.test(response)
    case 'edge':return /Hub\s*→\s*Leaf|Leaf\s*←\s*Hub/.test(response)
    case 'grey':return includes(response,'Hub')&&(includes(response,'set')||includes(response,'grey'))
    case 'count':
    case 'board-count':return /^(?:two|2)\.?$/i.test(response)
    default:return answers.every(value=>includes(response,value))
  }
}

export function assess({probe,before},{turn,state,observations}){
  const committed=!turn.error
  const effect=!!stateOK(probe,before,state)
  const evidence=!!support(probe,observations,before,state)
  const visible=replyOK(probe,turn.response)
  const ok=committed&&effect&&evidence&&visible
  return {committed,effect,evidence,visible,ok}
}
