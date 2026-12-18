// Integration checks consume only training circuits produced by soplang-nlu.
import assert from 'node:assert/strict'
import {after,test} from 'node:test'
import {execFileSync} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {initRuntime,hash} from '../api-diagnostic/runtime.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {open,modelInputs} from '../schema_tools/frames.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode} from '../schema_tools/load.mjs'
import {catalog} from '../editor/current-catalog.mjs'
import {request} from '../compare/inference.mjs'
import {get,serialize,perception} from '../../browser/editor-wires.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {validateWire} from '../../browser/sop-world-instance.mjs'
import {attachRoleObservations} from '../../browser/experimental/role-observations/provider.mjs'

const dir=process.env.ROLE_BUILD??resolve(process.env.R,'role-observations')
const read=path=>readFileSync(resolve(dir,path))
const {digest}=JSON.parse(read('manifest.json')),bytes=read('role-observations.json')
const {runtime,begin}=await initRuntime()
const augmented=await attachRoleObservations(runtime,bytes,digest)
const {host,lib}=augmented
after(async()=>lib.close())
const [group,items]=JSON.parse(execFileSync('python',['-B','-c',`
import json,itertools
from recipes import DEST,supplements
cfg=json.loads((DEST/'typed/menu.json').read_text())
rows=supplements(cfg['stamps'],('train',))
first=next(rows)
circuits=list(dict.fromkeys(r['syntax'] for g in itertools.islice(rows,1200) for r in g))
print(json.dumps([first,circuits]))
`],{encoding:'utf8',maxBuffer:8*1024*1024}))
const original=runtime.lib.config
const roles=w=>w.type==='frames.role-match'||w.type==='frames.role-source'
const frame=(r,row,state)=>open(r.host,r.lib,r.parse,state,sentences(row.syntax))
const match=w=>w.type==='frames.role-match'
const snapshot=begin(group[0])

test('same actions, unchanged original host, observations excluded from every argument domain',async()=>{
  assert.equal(original.ops.length,67)
  assert.deepEqual(lib.config.ops,original.ops)
  assert.deepEqual(lib.config.slots,original.slots)
  assert.deepEqual(lib.config.public,original.public)
  assert.equal(lib.config.classes.length,original.classes.length+2)
  assert.equal(lib.config.domain.length,original.domain.length)
  for(const [i,row] of lib.config.domain.entries())for(const [k,d] of row.entries())
    assert.deepEqual(d,[...original.domain[i][k],false,false])
  assert(!runtime.lib.config.classes.includes('frames.role-match'))
  assert(!runtime.lib.profile.fields['frames.role-source'])
  await assert.rejects(()=>attachRoleObservations(augmented,bytes,digest))
})

test('verified source bytes, consensus and records required',async()=>{
  await assert.rejects(()=>attachRoleObservations(runtime,bytes.slice(1),digest),/digest mismatch/)
  const wrong={...runtime,host:{...host,book:{...host.book,'talk-role-types':{}}}}
  await assert.rejects(()=>attachRoleObservations(wrong,bytes,digest),/digest mismatch/)
  const pack=JSON.parse(bytes)
  pack.additions[0][1][0][1]=''
  const body=JSON.stringify(pack)
  await assert.rejects(()=>attachRoleObservations(runtime,body,hash(body)),/lexical witness/)
})

test('all candidate categories survive, each with a public pointer to its own evidence',()=>{
  const active=host.book['talk-role-types']
  const map=new Map(JSON.parse(bytes).additions)
  let ambiguous=0,partial=0,values=0
  for(const sop of items){
    const inputs=perception(host,sentences(sop),0)
    const mem=new Map([...lib.mem,...inputs.map(v=>[v.id,v])])
    const rows=lib.observeTypes(inputs,mem).filter(roles)
    for(const w of rows){validateWire(lib.profile,w,mem);mem.set(w.id,w)}
    for(const v of inputs.filter(v=>v.type==='vm.value')){
      const term=get(v,'text').toLowerCase().trim()
      const want=(map.get(term)??[]).map(t=>t[0])
      if(Object.hasOwn(active,term))want.push(active[term])
      if(want.length>1)ambiguous++
      values++
      const selected=rows.filter(w=>match(w)&&get(w,'value')===v.id)
      const got=selected.map(w=>{
        const declaration=mem.get(get(w,'category')),source=mem.get(get(w,'source'))
        assert.equal(declaration.type,'dialog.category')
        assert.notEqual(get(declaration,'fresh'),'true')
        assert.equal(source.type,'frames.role-source')
        assert.equal(get(source,'value'),v.id)
        assert.equal(get(source,'basis'),'literal')
        partial+=Number(get(source,'partial')==='true')
        return get(declaration,'name')
      })
      assert.deepEqual(got.sort(),want.sort())
    }
  }
  assert(values>0&&ambiguous>0&&partial>0,'Fixture must contain ambiguous and incomplete evidence')
})

test('missing, forged, cross-linked or stale observations fail closed',()=>{
  const tx=frame(augmented,group[0],snapshot)
  const rows=tx.markers.filter(roles)
  assert(rows.length>=2)
  const mem=new Map([...lib.mem,...tx.inputs.map(w=>[w.id,w])])
  const verify=list=>lib.validateRoleObservations(tx.inputs,mem,list)
  verify(rows)
  assert.throws(()=>verify(rows.slice(2)))
  assert.throws(()=>verify([...rows,...rows]))
  const fresh=lib.config.public.find(w=>w.type==='dialog.category'&&get(w,'fresh')==='true').id
  function forged(i,k,value){
    const list=structuredClone(rows)
    list[i].slots.find(([name])=>name===k)[2]=value
    assert.throws(()=>verify(list))
  }
  forged(0,'record','invalid')
  forged(0,'basis','lemma')
  forged(1,'category',fresh)
  forged(1,'source',get(rows[1],'category'))
  forged(1,'source','absent')
  forged(1,'value',get(rows[1],'source'))
  forged(1,'value',tx.inputs.find(w=>w.type==='vm.value'&&w.id!==get(rows[1],'value')).id)
  const literal=mem.get(get(rows[1],'value'))
  mem.delete(get(literal,'source'))
  assert.throws(()=>verify(rows))
})

test('training observation and browser request agree, program effects and committed worlds stay unchanged',async()=>{
  const built=await attachRoleObservations({...combined(catalog,{library:await library()}),parse:decode},bytes,digest)
  after(async()=>built.lib.close())
  assert.deepEqual(built.lib.config.ops,lib.config.ops)
  assert.deepEqual(built.lib.config.classes,lib.config.classes)
  assert.deepEqual(built.lib.config.domain,lib.config.domain)
  let state=snapshot
  for(const row of group){
    const base=frame(runtime,row,state)
    const trial=frame(built,row,state)
    const train=modelInputs(built.lib,state,row.text,trial)
    const browser=request(augmented,state,sentences(row.syntax),row.text)
    assert.deepEqual(trial.markers.filter(w=>!roles(w)),base.markers)
    assert.deepEqual(browser.markers,trial.markers)
    assert.deepEqual(browser.enc.features,train.enc.features)
    assert.equal(browser.board,train.board)
    for(const marker of trial.markers.filter(roles)){
      assert(browser.board.includes(serialize(marker)))
      assert(browser.enc.handles.includes(marker.id))
    }
    const actions=parseProgram(row.calls)
    for(const call of actions){
      assert.deepEqual(wireTarget(lib.config,train.enc,call),wireTarget(lib.config,browser.enc,call))
      const before=trial.published.length
      assert.deepEqual(await trial.step(call),await base.step(call))
      train.enc.add(trial.published.slice(before))
      await browser.step(call)
      assert.deepEqual(browser.enc.features,train.enc.features)
    }
    assert(train.enc.features.length<=lib.config.positions)
    const ref=base.finish(),actual=trial.finish(),inferred=browser.finish()
    for(const result of [actual,inferred]){
      assert.equal(result.response,row.expected)
      assert.equal(result.response,ref.response)
      assert.equal(dump(host,result.session),dump(host,ref.session))
    }
    state=restore(host,dump(host,actual.session))
  }
})
