import test from 'node:test'
import assert from 'node:assert/strict'
import {combined} from '../../experiments/schema_tools/combined.mjs'
import {catalog} from '../../experiments/editor/current-catalog.mjs'
import {open,modelInputs} from '../../experiments/schema_tools/frames.mjs'
import {decode,sentences} from '../../experiments/schema_tools/load.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {get} from '../../browser/editor-wires.mjs'

const {host:c,lib}=combined(catalog,{synonyms:()=>new Map()})
import {readFileSync} from 'node:fs'
const readings=JSON.parse(readFileSync(new URL('./capability-readings.json',import.meta.url)))
const ask=(s,...words)=>open(c,lib,decode,s,sentences(readings[words.join(' ')]))
const op=(q,type,args)=>q.step({type:'tool.'+type,args})[0].id
const link=(q,role,fresh=false)=>op(q,'frame-link',{parent:'party.user',kind:fresh?'fresh.person':'kind.person',role:'literal.'+role,relation:'relation.role'})
const report=(q,subject)=>op(q,'dialog-report',{finding:op(q,'frame-lookup',{subject,field:'field.name'})})
function newPerson(s,name){
  const q=ask(s,'friend',name)
  op(q,'frame-set',{subject:link(q,'friend',true),field:'field.name',act:'act.write',value:'literal.'+name})
  return q.finish().session
}
const also=(s,name,role)=>{
  const q=ask(s,name,role)
  op(q,'identity-also',{subject:op(q,'frame-find',{value:'literal.'+name,field:'field.name'}),role:'literal.'+role,parent:'party.user'})
  return q.finish().session
}
test('a second role preserves the same person after reload and is visible to both representations',()=>{
  let s=also(newPerson(start(initial([])),'Ion'),'Ion','coach')
  s=restore(c,dump(c,s))
  const q=ask(s,'coach'),{enc,board}=modelInputs(lib,s,'coach',q)
  const role=s.current.one('frames.role')
  assert.ok(enc.handles.includes(role.id)&&board.includes('@'+role.id+' frames.role'))
  report(q,link(q,'coach'))
  assert.equal(q.finish().response,'Ion.')
  assert.equal(s.world.entities.length,1)
  assert.throws(()=>also(s,'Ion','coach'),/secondary role/)
  assert.throws(()=>also(s,'Ion','friend'),/secondary role/)
  assert.throws(()=>also(s,'Mara','coach'))
  assert.equal(s.current.select('frames.role').length,1)
  assert.throws(()=>restore(c,dump(c,s).replace(/(frames.role .*turn=)\d+/,'$1999')))
})
test('a role alone is ambiguous, exclusion narrows only the pending alternatives',()=>{
  let s=['Ion','Mara','Eva'].reduce(newPerson,start(initial([])))
  const q=ask(s,'friend')
  report(q,link(q,'friend'))
  s=q.finish().session
  assert.equal(s.world.clarification[1].length,3)
  const exclude=name=>{
    const t=ask(s,name)
    op(t,'identity-except',{choice:'literal.'+name})
    const r=t.finish()
    s=restore(c,dump(c,r.session))
    return r.response
  }
  assert.throws(()=>exclude('Peter'))
  assert.match(exclude('Ion'),/\?$/)
  assert.equal(s.world.clarification[1].length,2)
  assert.equal(exclude('Eva'),'Mara.')
  assert.deepEqual(s.world.clarification,[])
  assert.equal(s.current.select('dialog.claim').length,3)
  assert.equal(get(s.current.one('dialog.topic'),'subject'),s.current.select('dialog.entity',{key:'e2'})[0].id)
  assert.throws(()=>exclude('Mara'))
})
test('homonyms are not merged and a fabricated role has no evidence',()=>{
  const s=['Ion','Ion'].reduce(newPerson,start(initial([])))
  assert.throws(()=>also(s,'Ion','coach'))
  const t=ask(s,'friend')
  assert.throws(()=>op(t,'identity-also',{subject:link(t,'friend'),parent:'party.user',role:'literal.teacher'}))
  assert.throws(()=>t.finish())
})
