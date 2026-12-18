// Real questions and reader output, replayed on a common state with two different answers.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import init from 'sql.js'
import {parse} from '../../sopworld/src/parser.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {get,represent} from '../../browser/editor-wires.mjs'
import {referenceNetwork} from './network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {restoreMenu} from '../compare/restore-menu.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {success,reference,effect} from '../compare/scoring.mjs'

const [home,trialString,fixture]=process.argv.slice(2)
const trial=JSON.parse(trialString)
const {lemmatiseWord}=await import(resolve(process.env.SOPLANG_NLU_ROOT,'strategies/z3/src/lattice/morph.mjs'))
const raw=path=>new Uint8Array(readFileSync(path)).buffer
const {files}=JSON.parse(readFileSync(home+'/preview/manifest.json'))
const load=p=>verified(raw(home+'/preview/build/'+p),files[p])
const runtime=await restoreMenu(readFileSync(home+'/packed.json','utf8'),'typed',
  text=>parse(text,{ordered:true}),lemmatiseWord,await init(),f=>load('knowledge/'+f))
const c=runtime.lib.config
c.dataset=trial.dataset
const model=await referenceNetwork(await verified(raw(trial.path),trial.sha256),await load('kernels.wasm'),c)
const blank=start(initial([]))
const replay=(state,row)=>reference(runtime,state,sentences(row.syntax),row.text,row.calls)
const without={...runtime,projection:{encode:tx=>represent(c,tx.state,[...tx.inputs,...tx.markers.filter(w=>w.type!=='frames.match')])}}
const pairs=[]
for(const {a,b} of JSON.parse(readFileSync(fixture))){
  const results=[]
  for(const order of [[a,b],[b,a]]){
    let state=blank
    for(const row of order)state=(await replay(state,row.write)).session
    const expected=await Promise.all([a,b].map(x=>replay(state,x.query)))
    assert.notEqual(expected[0].response,expected[1].response)
    const before=effect(state)
    const checks=[]
    for(const [i,row] of [a,b].entries()){
      const {query}=row
      const answers=[]
      for(const service of [runtime,without]){
        const tx=request(service,state,sentences(query.syntax),query.text)
        const hits=tx.markers.filter(w=>w.type==='frames.match'&&get(w,'field')===row.field)
        assert(hits.length)
        const prediction=await tx.predict(model)
        const call=prediction.calls[0]
        const same=call?.type===query.calls[0].type&&call.args.field===row.field
        answers.push({field:same,ok:success(state,expected[i],prediction)})
        assert.deepEqual(effect(state),before)
      }
      checks.push(answers)
    }
    results.push(checks)
  }
  pairs.push({queries:[a.query.text,b.query.text],fields:[a.field,b.field],subject:a.subject,results})
}
console.log(JSON.stringify(pairs))
await runtime.lib.close()
