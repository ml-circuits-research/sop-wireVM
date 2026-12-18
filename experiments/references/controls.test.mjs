import test from 'node:test'
import assert from 'node:assert/strict'
import {renamed} from './symbols.mjs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {constantFeatures} from '../../browser/editor-encoder.mjs'
import {wire,ref,str,atom,get,represent} from '../../browser/editor-wires.mjs'
const {lib}=combined(catalog,{library:await library()})
const c=lib.config
const tx={state:[wire('claim','dialog.claim',str('field','name'),str('category','person'),str('value','name'))],
  inputs:[wire('v','vm.value',str('text','name'))],
  markers:[wire('hint','frames.match',ref('field','field.name'),ref('value','v'),atom('basis','declared'))]}
test('name-only evaluation changes all names and keeps addresses and typed observations',()=>{
  const p=renamed(c)
  assert.equal(p.handle.size,31)
  assert([...p.handle].every(([a,b])=>a!==b))
  assert.deepEqual(p.encode(tx).handles,represent(c,tx.state,[...tx.inputs,...tx.markers]).handles)
  assert.deepEqual(p.constants,constantFeatures(p.config))
  const marker=wire('kind.1','frames.value-kind',ref('value','v'),atom('kind','type'),ref('field','field.hobby'))
  const typed={...tx,markers:[marker]}
  assert.deepEqual(p.encode(typed).features.slice(1),represent(c,typed.state,[...typed.inputs,...typed.markers]).features.slice(1))
})
test.after(()=>lib.close?.())
import {offset} from './positions.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
test('moving local keys preserves domains, candidate identities and choose positions',()=>{
  const a=represent(c,tx.state,[...tx.inputs,...tx.markers])
  const call={type:'tool.frame-find',args:{field:'field.name',value:'v'}}
  for(const space of ['catalog','session']){
    const p=offset(c,space),b=p.encode(tx),s=c.public.length
    assert.deepEqual(b.handles.slice(s+5),a.handles.slice(s))
    assert.deepEqual(b.types.slice(s+5),a.types.slice(s))
    assert(b.types.slice(s,s+5).every(t=>t===0))
    assert.equal(a.features.length,b.features.length)
    assert.notDeepEqual(a.features[0],b.features[0])
    assert.deepEqual(wireTarget(c,a,null),wireTarget(p.config,b,null))
    const x=wireTarget(c,a,call),y=wireTarget(p.config,b,call)
    assert.deepEqual(y,x.map((v,i)=>i===3?v+5:v))
  }
})
