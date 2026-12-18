import test from 'node:test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {apiRequest} from './engine.mjs'
import {currentProtocol,publicPrefixProtocol,publicPrefix,nextInput,wirePolicy} from './single.mjs'

const runtime={...combined(catalog,{library:await library()}),parse:decode}
test.after(()=>runtime.lib.close())
const reading=JSON.parse(readFileSync(new URL('../../tests/js/capability-readings.json',import.meta.url)))
const config=runtime.lib.config
const policy=wirePolicy(runtime,publicPrefixProtocol)
const original=wirePolicy(runtime)

test('archived policy digests and default stay fixed and the public prefix is opt-in',()=>{
  const digest=s=>createHash('sha256').update(s).digest('hex')
  assert.equal(currentProtocol,'sop-result')
  assert.equal(digest(original),'c527544f6903eff701eae1159c26eda8d72a368112ccc4225130b49db9ee1cf1')
  assert.equal(digest(wirePolicy(runtime,'single-sop-wire')),'18cbdc0360730b127228f159e1346ae0e03a163546cf93194fcc321c2b3b5936')
  assert(policy.startsWith(original+'\n'))
  assert.equal(policy.split('\n').filter(line=>line.startsWith('tool.')).length,66)
  assert.doesNotMatch(policy,/literal\.Ion|\$obj1|@d1 |Rejected |Request |\$batch\.t1/)
})

function references(lines){
  const table=new Map()
  for(const line of lines){
    const [type,...ids]=line.split(' ')
    assert(!table.has(type))
    assert(ids.length&&ids.every(id=>id.startsWith('$')))
    table.set(type,ids)
  }
  return table
}
function split(input){
  const divider='\nAvailable references by argument type\n'
  const index=input.lastIndexOf(divider)
  assert(index>0)
  const lines=input.slice(index+divider.length).split('\n')
  const tail=[lines.pop()]
  if(lines.at(-1)?.startsWith('Rejected '))tail.unshift(lines.pop())
  return {visible:input.slice(0,index),pointers:references(lines),tail}
}

// Reconstruct the old view from the actual two messages submitted by the
// transport. This checks all values and the order of every candidate list,
// including types with both catalogue pointers and dynamic results.
function sameView(oldInput,newInput){
  assert.equal(oldInput.system,original)
  assert.equal(newInput.system,policy)
  const [declarations,ids]=policy.slice((original+'\nPublic board declarations\n').length)
    .split('\nPublic references by argument type. Add the visible references of the same type from this turn.\n')
  const before=split(oldInput.text),after=split(newInput.text)
  assert.equal(before.visible,'Board\n'+declarations+'\n'+after.visible.slice('Board\n'.length))
  assert.deepEqual(before.tail,after.tail)
  const all=references(ids.split('\n'))
  for(const [type,local] of after.pointers)all.set(type,[...(all.get(type)??[]),...local])
  assert.deepEqual(before.pointers,all)
}
async function run(text,lines,protocol){
  const inputs=[]
  const client={provider:'mock',model:'fixture',async wire(input){
    inputs.push(input)
    assert(inputs.length<=lines.length)
    return {raw:lines[inputs.length-1],usage:{requests:1}}
  }}
  const result=await apiRequest(runtime,start(initial([])),sentences(reading[text]),text,
    {client,protocol,capture:true})
  assert.equal(inputs.length,lines.length)
  return {inputs,result}
}
async function check(text,lines){
  const a=await run(text,lines,currentProtocol)
  const b=await run(text,lines,publicPrefixProtocol)
  a.inputs.forEach((input,i)=>sameView(input,b.inputs[i]))
  assert.deepEqual(a.result.trace,b.result.trace)
  assert.equal(a.result.error,b.result.error)
  assert.equal(a.result.response,b.result.response)
  assert.equal(dump(runtime.host,a.result.session),dump(runtime.host,b.result.session))
  return b
}

test('drawing keeps public and dynamic IDs, rejected step, repaired result, explicit STOP and rollback',async()=>{
  const add='@t1 tool.draw-node name=$literal.Ion'
  const attempt='@t2 tool.draw-arrow from=$obj1 to=$obj1'
  const b=await check('Ion',[add,attempt,'@t2 tool.draw-copy target=$obj1','STOP'])
  assert.equal(b.result.repaired,true)
  assert.equal(b.result.session.scene.objects.length,2)
  assert.doesNotMatch(b.inputs[0].text,/\$obj1/)
  assert.match(b.inputs[2].text,/Rejected /)
  const failed=await check('Ion',[add,attempt,'STOP'])
  assert(failed.result.error)
  assert.equal(failed.result.session.scene.objects.length,0)
})

test('dialogue subject and SQLite facts are available only after the corresponding call',async()=>{
  const d=await check('friend Ion',[
    '@t1 tool.frame-link parent=$party.user relation=$relation.role role=$literal.friend kind=$kind.person',
    '@t2 tool.frame-set subject=$d1 field=$field.name act=$act.write value=$literal.Ion','STOP'])
  assert.match(d.result.response,/Ion/)
  assert.doesNotMatch(d.inputs[0].text,/\$d1/)
  assert.match(d.inputs[1].text,/dialog.subject \$d1/)
  const k=await check('How many legs do cats have?',[
    '@t1 tool.knowledge-find query=$literal.cats source=$knowledge.general','STOP',
    '@t2 tool.knowledge-get batch=$batch.t1 field=$kb.legs direction=$direction.value','STOP'])
  assert.doesNotMatch(k.inputs[0].text,/\$batch\.t1/)
  assert.match(k.inputs[1].text,/knowledge.fact/)
  assert.match(k.result.response,/^4 \[hand-core 1\]/)
  assert.equal(k.result.repaired,true)
})

test('misaligned declarations and masks fail before a provider could see them',()=>{
  const fixed=publicPrefix(config),start='<start_of_turn>user\nBoard\n'
  const end='\n<end_of_turn>\n<start_of_turn>model\n'
  const render=(table,ids)=>nextInput(start+table+end,[],[],[],12,ids,fixed)
  assert.throws(()=>render('wrong',fixed.references),/declarations/)
  assert.throws(()=>render(fixed.table,{}),/domains/)
  assert.throws(()=>render(fixed.table,{...fixed.references,'vm.value':[]}),/references/)
})
