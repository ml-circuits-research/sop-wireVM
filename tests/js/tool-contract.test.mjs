import test from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {begin} from '../../browser/editor-vm.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {openState} from '../../browser/editor-state.mjs'
import {checkEffect,checkMenu} from '../../browser/tool-contract.mjs'
import {wire,ref,str,atom,get} from '../../browser/editor-wires.mjs'

import {catalog as c} from '../../experiments/editor/current-catalog.mjs'
test('every selected tool has a current schema and return contract',()=>{
  execFileSync(process.execPath,['tools/effect-profile.mjs','--check'])
  checkMenu(c)
  assert.throws(()=>checkMenu({...c,ops:c.ops.slice(0,-1)}),/catalog/)
  assert.throws(()=>checkMenu({...c,dialogue:[]}),/dispatch/)
  const wrong=structuredClone(c)
  wrong.types[wrong.ops.indexOf('tool.dialog-field')].subject='draw.node'
  assert.throws(()=>checkMenu(wrong),/conflicts with schema/)
})

test('reject dangling arguments and references to the wrong type, even when the ID exists',()=>{
  const entity=wire('p','dialog.subject',str('key','a'),str('category','person'))
  const field=wire('f','dialog.predicate')
  const call=wire('t1','tool.dialog-field',ref('subject','p'),ref('field','f'))
  const run=(output,scopes=[])=>checkEffect([call,output],new Map([entity,field,call,output].map(w=>[w.id,w])),scopes)
  const address=(id,...extra)=>wire('a','dialog.address',ref('subject',id),ref('field','f'),...extra)
  assert.throws(()=>run(address('absent')),/tool.dialog-field.*Bad reference/)
  assert.throws(()=>run(address('f')),/Bad reference/)
  assert.throws(()=>run(address('p',ref('field','f'))),/Invalid field/)
  assert.throws(()=>run(wire('a','dialog.address',ref('field','f'))),/Missing field subject/)
  assert.throws(()=>run(wire('a','dialog.subject',...entity.slots)),/Unexpected result/)
  assert.throws(()=>run(address('p'),['document']),/Cannot write/)
  const valid=address('p')
  run(valid)
  assert.throws(()=>{valid.slots[0][2]='f'},TypeError)
})

test('a malformed provider result rolls back an earlier valid edit and ends the transaction',()=>{
  const s=start(initial([['North','blue'],['South','red']]))
  const graph=openState(c,s)
  const badParse=()=>[{id:'x',type:'syntax.clause',slots:[['form','unknown']]}]
  const vm=begin(c,badParse,s,[])
  const choice=c.public.find(w=>w.type==='dialog.choice'&&c.replies[get(w,'group')])
  vm.step({type:'tool.draw-select',args:{target:'obj2'}})
  assert.notEqual(vm.circuit.toSOP(),graph.toSOP())
  assert.throws(()=>vm.step({type:'tool.dialog-reply',args:{choice:choice.id,source:'user'}}),/tool.dialog-reply.*syntax.clause/)
  assert.equal(vm.circuit.toSOP(),graph.toSOP())
  assert.throws(()=>vm.finish(),/ended/)
  assert.throws(()=>vm.step({type:'tool.draw-select',args:{target:'obj1'}}),/ended/)
  assert.equal(openState(c,s).toSOP(),graph.toSOP())
})

test('writes to a shared scope preserve identity and the original graph on failure',()=>{
  const original=openState(c,start(initial([['North','blue']])))
  const board=original.select('draw.node')[0]
  const bad=[...original].filter(w=>!w.type.startsWith('host.clock')).map(w=>w===board?{...w,type:'draw.group'}:w)
  assert.throws(()=>original.replace('document',bad),/Changed type/)
  assert.throws(()=>original.patch('document',{put:[wire('bad','draw.focus',ref('object','rev'))]}),/Bad reference/)
  assert.throws(()=>original.patch('clock',{put:[wire('clock','host.clock',atom('turn',-1),atom('version','one'),str('last',''))]}),/Invalid number/)
  assert.equal(original.get(board.id).type,'draw.node')
})

test('a tool must publish the whole changed object and its current revision',async()=>{
  const {verifyEdits,context}=await import('../../browser/editor-vm.mjs')
  const {prompt}=await import('../../browser/editor.mjs')
  const {serialize}=await import('../../browser/editor-wires.mjs')
  const {view,handle}=await import('../../browser/editor-state.mjs')
  const s=start(initial([['NoncatalogueText','blue']]))
  const item=s.scene.objects[0]
  const full=view(c,'v',item,'rev')
  const verify=rows=>verifyEdits(c,{objects:[]},s.scene,rows,'rev')
  verify([handle(item),full])
  assert.throws(()=>verify([handle(item)]),/Incomplete/)
  assert.throws(()=>verify([full]),/Missing object handle/)
  assert.throws(()=>verify([handle(item),view(c,'v',{...item,colour:'red'},'rev')]),/differs/)
  assert.throws(()=>verify([handle(item),view(c,'v',item,'old')]),/differs/)
  const visible=context(c,s)
  assert.ok(visible.some(w=>w.type==='draw.layout'))
  assert.ok(visible.some(w=>w.type==='draw.view'&&get(w,'object')===item.id&&get(w,'colour')==='blue'))
  assert.equal(prompt(c,s,'test').split('Board\n')[1].split('\nRequest ')[0],visible.map(serialize).join('\n'))
})
