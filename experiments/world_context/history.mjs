// Build reproducible histories using only approved train programs and the actual executor.
import {readFileSync,writeFileSync,appendFileSync} from 'node:fs'
import {join} from 'node:path'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {request} from '../compare/inference.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {program} from '../schema_tools/translate.mjs'

export const sha=x=>createHash('sha256').update(x).digest('hex')
const dir=process.env.WORKDIR
const data=readFileSync(join(dir,'donors.jsonl'),'utf8')
const rows=data.trim().split('\n').map(s=>JSON.parse(s))
const {runtime,gold}=await initRuntime(),{host}=runtime
const n=Number(process.argv[2]),offset=Number(process.argv[3]??0)
const path=join(dir,'histories-'+offset+'.jsonl')
assert.ok(Number.isSafeInteger(n)&&n>0)
const translated=new Map(), empty=start(initial([]))
async function donor(i){
  if(!translated.has(i)){
    const row=rows[i]
    assert.equal(row.split,'train')
    const original=await gold(empty,row)
    const [link,set]=original.translated
    assert.deepEqual(original.translated.map(a=>a.type),['tool.frame-link','tool.frame-set'])
    assert.equal(set.args.act,'act.write')
    const fact=original.session.world.journal[0]
    const [,parent,role]=original.session.world.entities[0]
    translated.set(i,{parent,role,fact,syntax:sentences(row.syntax),actions:original.translated,reply:original.response})
  }
  return translated.get(i)
}
async function world(k){
  let seq=0
  const random=m=>parseInt(sha('prior-v1/'+k+'/'+seq++).slice(0,12),16)%m
  const length=34+random(15)
  let s=empty
  const ids=[],roles=new Set(),names=new Set()
  while(ids.length<length){
    assert(seq<rows.length)
    const i=random(rows.length)
    const {parent,role,fact,syntax,actions,reply}=await donor(i)
    const key=parent+'/'+role.toLowerCase(),v=fact.value.toLowerCase()
    if(roles.has(key)||names.has(v))continue
    const tx=request(runtime,s,syntax,rows[i].text)
    for(const a of actions)await tx.step(a)
    const result=tx.finish()
    const after=result.session
    assert.equal(result.response,reply)
    assert.deepEqual(after.world.entities.at(-1),['e'+(ids.length+1),parent,role])
    assert.deepEqual(after.world.journal.at(-1),{...fact,turn:s.index,subject:'e'+(ids.length+1)})
    assert.equal(after.index,s.index+2)
    roles.add(key);names.add(v);ids.push(i);s=after
  }
  const snapshot=dump(host,s),restored=restore(host,snapshot)
  assert.equal(dump(host,restored),snapshot)
  assert.equal(restored.world.journal.length,length)
  const wires=context(host,restored).length
  assert.ok(wires>100)
  return {k,ids,wires,sha256:sha(snapshot),snapshot}
}
try{
  writeFileSync(path,'',{flag:'wx'})
  console.log('Source',sha(data))
  for(let k=offset;k<offset+n;k++){
    const row=await world(k)
    appendFileSync(path,JSON.stringify(row)+'\n')
    if((k-offset)%64===0)console.log(k,row.ids.length,row.wires,translated.size)
  }
}finally{await runtime.lib.close()}
