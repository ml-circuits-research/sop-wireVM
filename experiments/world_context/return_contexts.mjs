// Rebuild verified public preconditions from the training edition. The private
// local cache only accelerates subsequent JS replay and never goes to a model.
import assert from 'node:assert/strict'
import {join} from 'node:path'
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs'
import {gzipSync} from 'node:zlib'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {parseProgram,context} from '../../browser/editor-vm.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {hash} from './pair.mjs'
const [part,count,limit]=process.argv.slice(2).map(Number)
const root=process.env.WORKDIR,folder=join(root,'return-language/prefix')
mkdirSync(folder,{recursive:true})
const lines=p=>readFileSync(join(root,p),'utf8').trimEnd().split('\n')
const records=lines('detours/sources.jsonl').slice(0,limit).map(JSON.parse)
const edits=lines('boards-v1/edits.jsonl')
const plans=JSON.parse(readFileSync(join(root,'detours/boards.json')))
const {runtime,begin,gold}=await initRuntime(),{lib,host}=runtime
const fingerprint=s=>hash(context(host,s).map(serialize).join('\n'))
async function apply(s,r,calls){
  assert.equal(r.split,'train')
  const tx=request(runtime,s,sentences(r.syntax),r.text)
  for(const a of calls)await tx.step(a)
  return tx.finish()
}
async function edit(state,step){
  const line=edits[step.donor]
  assert.equal(hash(line),step.row_sha256)
  return (await apply(state,JSON.parse(line),parseProgram(step.call))).session
}
let written=0
try{
  for(const [board,plan] of Object.entries(plans)){
    if(Number(board)%count!==part)continue
    const items=records.filter(r=>r.board===Number(board))
    if(!items.length)continue
    const states=[start(initial([]))]
    for(const el of plan.slice(0,-1)){
      states.push(await edit(states.at(-1),el))
      assert.equal(fingerprint(states.at(-1)),el.public_after_sha256)
    }
    for(const {group,key,point,gap} of items){
      const cut=plan.length-gap
      let s=states[cut],plain=begin(group[0])
      for(let j=0;j<point;j++){
        const old=await gold(plain,group[j])
        plain=old.session
        s=(await apply(s,group[j],old.translated)).session
      }
      for(const step of plan.slice(cut))s=await edit(s,step)
      const {translated}=await gold(plain,group[point])
      const {session,response}=await apply(s,group[point],translated)
      const prior=s.index/2,wires=context(host,s).length
      assert.ok(prior>=10&&wires>100)
      const record={key,prior,wires,translated,snapshot:dump(host,s),before:fingerprint(s),
        after:fingerprint(session),response:hash(response)}
      writeFileSync(join(folder,key+'.gz'),gzipSync(JSON.stringify(record),{level:1}),{flag:'wx'})
      written++
    }
  }
}finally{await lib.close()}
console.log(part,written)
