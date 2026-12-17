import test from 'node:test'
import assert from 'node:assert/strict'
import {projection,held} from './symbols.mjs'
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
test('session views move references and keep spellings, fresh variants, cues and executor data intact',()=>{
  const before=structuredClone([tx,c.public])
  const ref0=projection(c,null,true)
  const changed=w=>w.slots.some(([key,kind,v])=>key==='category'||kind==='ref'&&ref0.handle.has(v))
  const seen=new Set()
  for(let n=0;n<24;n++){
    const p=projection(c,n,true),q=projection(c,n,true)
    assert.deepEqual(p.handle,q.handle)
    const aliases=p.config.public
    assert.equal(aliases.length,c.public.length-5)
    assert(aliases.every(w=>!held.has(w.id)&&!w.slots.some(([,k,v])=>k==='ref'&&held.has(v))))
    for(const [i,w] of aliases.entries())if(!changed(w))assert.deepEqual(p.constants[i],ref0.constants[i])
    const cue=aliases.find(w=>w.id==='cue.name')
    assert.equal(get(cue,'cue'),'name')
    assert.equal(get(cue,'field'),p.handle.get('field.name'))
    const field=p.handle.get('field.name').slice(6)
    const category=p.handle.get('kind.person').slice(5)
    assert.equal(p.handle.get('fresh.person'),'fresh.'+category)
    const actual=p.encode(tx)
    const wanted=represent(p.config,[wire('claim','dialog.claim',str('field',field),str('category',category),str('value','name'))],
      [...tx.inputs,wire('hint','frames.match',ref('field','field.'+field),ref('value','v'),atom('basis','declared'))])
    const ix=actual.handles.indexOf('field.name')
    assert.equal(ix,wanted.handles.indexOf('field.'+field))
    seen.add(ix)
    actual.add([wire('t1','tool.frame-lookup',ref('field','field.name'))])
    wanted.add([wire('t1','tool.frame-lookup',ref('field','field.'+field))])
    assert.deepEqual(actual.features,wanted.features)
  }
  assert(seen.size>1)
  assert.deepEqual(before,[tx,c.public])
})
test('name-only evaluation changes all names and keeps addresses and typed observations',()=>{
  const p=projection(c,'unseen-display-names-0',false)
  assert.equal(p.handle.size,31)
  assert([...p.handle].every(([a,b])=>a!==b))
  assert.deepEqual(p.encode(tx).handles,represent(c,tx.state,[...tx.inputs,...tx.markers]).handles)
  assert.deepEqual(p.constants,constantFeatures(p.config))
  const marker=wire('kind.1','frames.value-kind',ref('value','v'),atom('kind','type'),ref('field','field.hobby'))
  const typed={...tx,markers:[marker]}
  assert.deepEqual(p.encode(typed).features.slice(1),represent(c,typed.state,[...typed.inputs,...typed.markers]).features.slice(1))
})
test.after(()=>lib.close?.())
