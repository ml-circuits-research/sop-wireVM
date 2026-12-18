// The first fact on a populated board is a distinct decision from returning
// to that fact. Keep one instance per identical visible input.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {hash} from './pair.mjs'
import {emit} from './detour_pack.mjs'

const [k,count]=process.argv.slice(2).map(Number)
const root=process.env.WORKDIR,folder=join(root,'detours')
const plans=JSON.parse(readFileSync(join(folder,'boards.json')))
const edits=readFileSync(join(root,'boards-v1/edits.jsonl'),'utf8').trimEnd().split('\n')
const groups=new Map()
for(const line of readFileSync(join(folder,'sources.jsonl'),'utf8').trimEnd().split('\n')){
  const r=JSON.parse(line)
  if(r.board%count!==k)continue
  if(!groups.has(r.board))groups.set(r.board,[])
  groups.get(r.board).push(r)
}
const {runtime,gold,begin}=await initRuntime(),{host,lib}=runtime
const visible=s=>hash(context(host,s).map(serialize).join('\n'))
const seen=new Map()
async function snapshot(s,r,calls){
  assert.equal(r.split,'train')
  const tx=request(runtime,s,sentences(r.syntax),r.text)
  const targets=[]
  for(const a of calls){
    targets.push(wireTarget(lib.config,tx.enc,a))
    await tx.step(a)
  }
  targets.push(wireTarget(lib.config,tx.enc,null))
  const out=tx.finish()
  return {targets,enc:tx.enc,metrics:[s.index/2,context(host,s).length,tx.enc.features.length,
          visible(s),visible(out.session),hash(out.response)]}
}
try{
  for(const [board,items] of groups){
    const plan=plans[board],states=[start(initial([]))]
    for(const step of plan.slice(0,-1)){
      const line=edits[step.donor]
      assert.equal(hash(line),step.row_sha256)
      const r=JSON.parse(line)
      assert.equal(r.split,'train')
      const tx=request(runtime,states.at(-1),sentences(r.syntax),r.text)
      for(const op of parseProgram(step.call))await tx.step(op)
      const out=tx.finish()
      assert.equal(visible(out.session),step.public_after_sha256)
      states.push(out.session)
    }
    for(const item of items){
      const s=states[plan.length-item.gap],r=item.group[0],plain=begin(r)
      const {translated,response}=await gold(plain,r)
      const old=await snapshot(plain,r,translated)
      const mixed=await snapshot(s,r,translated)
      assert.equal(mixed.metrics[5],hash(response))
      assert.equal(mixed.metrics[5],old.metrics[5])
      const key=hash(JSON.stringify([mixed.metrics[3],r.text,r.syntax]))
      const effect=JSON.stringify([translated,mixed.metrics[4],mixed.metrics[5]])
      if(seen.has(key)){
        assert.equal(seen.get(key),effect)
        continue
      }
      seen.set(key,effect)
      emit(lib.config,['open',item.key],r,plain,s,old,mixed)
    }
  }
}finally{await lib.close()}
