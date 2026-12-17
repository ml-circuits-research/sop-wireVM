import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import state from '../../browser/state-profile.mjs'
import contract from '../../browser/effect-profile.mjs'
import {checkModules,modules,checkLocations} from '../../tools/editor-modules.mjs'
import {checkLinks,checkEffect} from '../../browser/tool-contract.mjs'
import {wire,ref,atom,str} from '../../browser/editor-wires.mjs'

const source=file=>readFileSync(file,'utf8')
const audit=(patch={})=>checkModules({...structuredClone(contract),state,source,...patch})

test('every live type has one owner and no domain imports its peer',()=>{
  assert.ok(audit().types>0)
  assert.throws(()=>modules('@a core.module name=a exports=x imports=b\n@b core.module name=b exports=y'),/Disallowed module import/)
  assert.throws(()=>modules('@a core.module name=a exports=x imports=b'),/Missing import/)
  assert.throws(()=>modules('@a core.module name=a exports=x imports=a'),/Circular import/)
  assert.throws(()=>modules('@a core.module name=a exports=x\n@b core.module name=b exports=x'),/Multiple owners/)
  const profile=structuredClone(contract.profile)
  profile.fields['new.type']={}
  assert.throws(()=>audit({profile}),/Unowned wire/)
})

test('no transitive imports, untyped references or broad exemptions for new calls',()=>{
  const profile=structuredClone(contract.profile)
  const field=profile.fields['tool.dialog-field']
  field.subject.to=['draw.node']
  assert.throws(()=>audit({profile}),/cannot depend on drawing/)
  field.subject.to=['draw.view']
  assert.throws(()=>audit({profile}),/tool.dialog-field\/subject\/draw.view/)
  delete field.subject.to
  assert.throws(()=>audit({profile}),/Unrestricted reference/)
  const noDirect=file=>file.endsWith('modules.sop')
    ? source(file).replace('name=dialogue imports=vm imports=syntax','name=dialogue imports=vm')
    : source(file)
  assert.throws(()=>audit({source:noDirect}),/dialogue cannot depend on syntax/)
  const effects=structuredClone(contract.effects)
  effects['tool.dialog-read'].may.push('draw.node')
  assert.throws(()=>audit({effects}),/tool.dialog-read\/return\/draw.node/)
  effects['tool.dialog-read'].writes.push('document')
  assert.throws(()=>audit({effects}),/Foreign write/)
})

test('tool files cannot introduce data and new families require review',()=>{
  checkLocations(source)
  const bad=file=>source(file)+(file.endsWith('tools/editor.sop')?
    '\n@x core.type of=another.claim closed=true':'')
  assert.throws(()=>checkLocations(bad),/Misplaced declaration/)
  const obsolete=file=>file.endsWith('modules.sop')?
    source(file).replace('exports=dialog.claim','exports=second.claim'):source(file)
  assert.throws(()=>audit({source:obsolete}),/Unreviewed family/)
  assert.equal(Object.hasOwn(contract.profile.fields,'talk.fact'),false)
  assert.deepEqual(contract.profile.fields['dialog.claim'],state.fields['dialog.claim'])
})

test('a board ID cannot masquerade as a syntax member or the source of a pronoun',()=>{
  const source=JSON.parse(readFileSync(new URL('./observations.fixture.json',import.meta.url)))[2]
  const name=source.sentences[0].find(w=>w.slots.some(([,t,v])=>t==='str'&&v==='their'))
  const node=wire('n','draw.node',str('id','n'),str('label','their'))
  const call=wire('t','tool.dialog-resolve',ref('mention','n'))
  const turn=wire('u','channel.turn',atom('speaker','user'),ref('member','n'))
  const forged=wire('v','vm.value',str('text','their'),ref('source','n'))
  const good=wire('g','vm.value',str('text','their'),ref('source',name.id))
  const mem=new Map([name,node,call,turn,forged,good].map(w=>[w.id,w]))
  checkLinks([name,good],mem)
  for(const w of [turn,forged])assert.throws(()=>checkLinks([w],mem),/Bad reference/)
  assert.throws(()=>checkEffect([call],mem),/Bad reference/)
})
