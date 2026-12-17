// Positive control only. Replay verified programs through the same prediction
// and scoring path as a released model, with no supplied intermediate state.
import {createInterface} from 'node:readline'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import init from 'sql.js'
import {parse} from '../../sopworld/src/parser.mjs'
import {pair,translator} from '../schema_tools/translate.mjs'
import {restoreMenu} from './restore-menu.mjs'
import {ordinary} from './scoring.mjs'

const [home]=process.argv.slice(2)
const {lemmatiseWord}=await import(resolve(process.env.SOPLANG_NLU_ROOT,'strategies/z3/src/lattice/morph.mjs'))
const menu=readFileSync(home+'/packed.json','utf8')
const runtime=await restoreMenu(menu,'typed',text=>parse(text,{ordered:true}),lemmatiseWord,
  await init(),file=>readFileSync(home+'/preview/build/knowledge/'+file))
const convert=translator(runtime.lib)
const totals={ordinary:0,supplements:0}
for await(const line of createInterface({input:process.stdin})){
  for(const g of JSON.parse(line)){
    const extra=!!g[0].module
    const programs=extra?{kept:g.map(r=>r.calls)}:pair(runtime.host,runtime.lib,convert,g)
    assert(!programs.failed,JSON.stringify(programs.failed))
    let t=0
    const results=await ordinary(runtime,{generate:async()=>programs.kept[t++]},g,'test')
    assert.equal(t,g.length)
    for(const [i,[hit,,meaning]] of results.entries()){
      assert(hit&&meaning,g[i].session+' turn '+g[i].turn)
      if(g[i].example!=='context')totals[extra?'supplements':'ordinary']++
    }
  }
}
await runtime.lib.close()
assert.deepEqual(totals,{ordinary:28972,supplements:1392})
console.log(JSON.stringify({control:'verified programs, separate states',accepted:totals},null,2))
