// Test only. Compare the committed facts with a single, consistent renaming
// of local entity handles. Participants and diagram handles stay fixed.
import {isDeepStrictEqual as same} from 'node:util'
import {view} from '../../browser/editor-dialogue.mjs'
import {get} from '../../browser/editor-wires.mjs'

function people(s,report){
  const w=s.world
  const edges=w.entities.slice()
  const ids=new Map([...s.current].filter(r=>r.type==='dialog.entity').map(r=>[r.id,get(r,'key')]))
  for(const r of s.current)if(r.type==='frames.role')
    edges.push([ids.get(get(r,'subject')),ids.get(get(r,'parent')),get(r,'role')])
  const facts=[...view(w).facts.values()]
  const subjects=['user','assistant',...w.entities.map(([id])=>id)]
  const labels=new Map()
  for(const id of subjects){
    const values=facts.filter(f=>f.subject===id).map(f=>
      JSON.stringify([f.field,f.value,f.positive,f.category,f.speaker])).sort()
    const roles=edges.filter(([k])=>k===id).map(r=>r[2]).sort()
    const owned=edges.filter(([,k])=>k===id).map(r=>r[2]).sort()
    labels.set(id,JSON.stringify([id==='user'||id==='assistant'?id:null,values,roles,owned,
      w.topic===id,w.waiting[0]===id,w.clarification[1]?.includes(id)??false,
      report===id,s.names.find(([key])=>key===id)?.[1]]))
  }
  const fixed=[w.waiting.slice(1),w.clarification[0],labels.has(report)?null:report]
  return {edges,labels,fixed}
}

export function samePeople(a,b,subjectA,subjectB){
  const left=people(a,subjectA),right=people(b,subjectB)
  if(left.labels.size!==right.labels.size||left.edges.length!==right.edges.length||
     !same(left.fixed,right.fixed))return false
  const choices=[...left.labels].map(([id,value])=>[id,[...right.labels].filter(([,v])=>v===value).map(([k])=>k)])
    .sort((a,b)=>a[1].length-b[1].length)
  const assigned=new Map(),used=new Set()
  const links=new Set(right.edges.map(row=>JSON.stringify(row)))
  function match(i){
    if(i===choices.length)return true
    const [id,possible]=choices[i]
    for(const candidate of possible){
      if(used.has(candidate))continue
      assigned.set(id,candidate)
      used.add(candidate)
      const compatible=left.edges.every(([child,parent,role])=>!assigned.has(child)||!assigned.has(parent)||
        links.has(JSON.stringify([assigned.get(child),assigned.get(parent),role])))
      if(compatible&&match(i+1))return true
      assigned.delete(id)
      used.delete(candidate)
    }
    return false
  }
  return match(0)
}

// These keys come only from facts cited by the executor. Extra sources are
// accepted solely for an expected claim. Never accept an extra answer value.
function pairs(key){
  const values=new Set(),citations=new Set()
  for(const row of key[2]){
    const [subject,field,entries,sources]=JSON.parse(row)
    for(const value of entries){
      const claim=JSON.stringify([subject,field,value])
      values.add(claim)
      for(const source of sources)citations.add(JSON.stringify([claim,source]))
    }
  }
  return {values,citations}
}
export function supported(expected,got){
  if(got?.[0]!=='library'||expected[1]!==got[1])return false
  const a=pairs(expected),b=pairs(got)
  return a.citations.size>0&&same(a.values,b.values)&&[...a.citations].every(c=>b.citations.has(c))
}
