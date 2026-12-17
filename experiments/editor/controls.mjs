// Public UI inputs are separately sourced from the user. Check the real SOP traces in a fresh World.
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {catalog as c} from './current-catalog.mjs'
import {initial,start,layouts} from '../../browser/editor-scene.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {direct} from '../../browser/editor-controls.mjs'
import {guide,shortcut} from '../../browser/editor-guide.mjs'
import {begin} from '../../browser/editor-vm.mjs'
const rows=[c.public]
let s=start(initial([['Client','blue'],['Server','orange'],['Cache','green']]))
function apply(kind,args={}){
  const {steps,provided}=direct(s,{kind,...args})
  const vm=begin(c,null,s,[],provided)
  for(const step of steps)vm.step(step)
  const result=vm.finish()
  s=result.session
  rows.push([...vm.state,...vm.inputs,...vm.events])
  return result
}
const target='obj1'
apply('select',{target})
apply('properties',{target,fields:{font:'25',label:'Big Client',colour:'purple',width:'420',height:'120'}})
apply('arrow',{target,to:'obj3'})
apply('arrow',{target,to:'obj2'})
apply('properties',{target:'obj4',fields:{label:'A',style:'dashed'}})
assert.equal(s.scene.objects[3].label,'A')
assert.equal(s.scene.objects[4].label,'')
apply('reverse',{target:'obj4'})
apply('properties',{target:'obj4',fields:{start:'obj1',end:'obj3'}})
apply('node',{label:'Spark',shape:'star'})
apply('arrow',{target:'obj2',to:'obj1'})
for(const preset of layouts){
  const before=s.scene.objects
  apply('layout',{preset,first:'obj3'})
  const arranged=s.scene.objects
  assert.deepEqual(arranged.filter(o=>o.kind==='edge'),before.filter(o=>o.kind==='edge'))
  assert.equal(arranged[0].font,25)
  apply('undo')
  assert.deepEqual(s.scene.objects,before)
  apply('redo')
  assert.deepEqual(s.scene.objects,arranged)
}
const parent=s
assert.throws(()=>apply('properties',{target,fields:{width:'3',height:'8',colour:'red'}}),/would not fit/)
assert.strictEqual(s,parent)
assert.throws(()=>apply('properties',{target:'obj4',fields:{end:'obj1'}}),/Self link/)
assert.strictEqual(s,parent)
assert.equal(shortcut('helpp arraw').topic,'arrows')
assert.equal(shortcut('help editing').topic,'editing')
assert.equal(shortcut('Help chat!').topic,'chat')
assert.equal(shortcut('Layout ring').preset,'ring')
for(const text of ['Hello','Do not layout hub.','I need help with my job','Arrange all nodes in a circle.',
  'Tell me about the Link node','How do I feel?','How can I help you?','Give me an example of a diagram.'])
  assert.equal(shortcut(text),null)
for(const key of guide(s.scene,'Help').topics){
  const lesson=guide(s.scene,'',key)
  assert.ok(lesson.parts.some(p=>p.example))
  assert.ok(lesson.parts.some(p=>!p.example))
}
const routed='obj4'
apply('properties',{target:routed,fields:{route:'-400,-500 170,-510',tail:270,tip:90}})
assert.equal(s.scene.objects[3].tail,270)
assert.equal(s.scene.objects[3].tip,90)
apply('reverse',{target:routed})
assert.equal(s.scene.objects[3].route,'170,-510 -400,-500')
assert.equal(s.scene.objects[3].tail,90)
apply('properties',{target:routed,fields:{route:'auto',tail:'auto',tip:'auto'}})
assert.equal(s.scene.objects[3].route,'')
assert.throws(()=>apply('properties',{target:routed,fields:{route:'oops'}}),/pairs/)
assert.throws(()=>apply('properties',{target:routed,fields:{tip:360}}),/range/)
for(const shape of Object.keys(c.book.primitives)){
  s=start(initial([]))
  apply('node',{label:'Item',shape})
  assert.equal(s.scene.objects[0].shape,shape)
}
// Empty and single-node boards can select a preset before adding the rest.
const centres=()=>s.scene.objects.filter(o=>o.kind==='node').map(o=>[o.x,o.y])
s=start(initial([]))
apply('layout',{preset:'column'})
apply('node',{label:'Left'})
apply('node',{label:'Right'})
apply('copy',{target:'obj2'})
assert.deepEqual(centres(),[[0,0],[0,320],[0,640]])
apply('layout',{preset:'grid'})
const grid=centres()
apply('node',{label:'Bottom'})
assert.deepEqual(centres()[3],[grid[1][0],grid[2][1]])
apply('undo')
assert.deepEqual(centres(),grid)
apply('undo')
assert.equal(s.scene.layout.axis,'column')
apply('redo')
assert.equal(s.scene.layout.axis,'grid')
apply('properties',{target:'obj2',fields:{x:750,y:140}})
const dragged=centres()
apply('node',{label:'Fourth'})
assert.deepEqual(centres().slice(0,3),dragged)
apply('layout',{preset:'hub',first:'obj2'})
const centre=centres()[1]
apply('node',{label:'Fifth'})
assert.deepEqual(centres()[1],centre)
assert.equal(s.scene.layout.order[0],'obj2')
for(const preset of layouts){
  s=start(initial([['Start','blue']]))
  apply('layout',{preset})
  apply('node',{label:'One',shape:'star'})
  apply('node',{label:'Two'})
  apply('arrow',{target:'obj1',to:'obj2'})
  apply('arrow',{target:'obj1',to:'obj3'})
  const expected=centres()
  assert.equal(s.scene.layout.axis,preset)
  apply('layout',{preset,first:'obj1'})
  assert.deepEqual(centres(),expected)
}
const input=rows.map(row=>row.map(serialize).join(' ')).join('\n')+'\n'
const validator=spawnSync(process.execPath,['experiments/editor/validate.mjs'],{input,encoding:'utf8',env:{...process.env,WIREVM_EDITOR_VERSION:'2',WIREVM_EDITOR_DIALOGUE:'1',WIREVM_EDITOR_REFERENCES:'1',WIREVM_EDITOR_STATE:'1'}})
assert.equal(validator.status,0,validator.stderr)
console.log(validator.stdout.trim())
