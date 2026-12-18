// Replay the two saved development traces. No prediction or provider calls.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {resolve} from 'node:path'
import {root,hash,initRuntime} from '../api-diagnostic/runtime.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {scoreV2} from './score.mjs'

const {runtime,begin,gold,files}=await initRuntime()
const tables=['toolVSS','wireVSS'].map(model=>{
  const raw=readFileSync(resolve(root,model+'-own.jsonl'),'utf8')
  const rows=raw.trimEnd().split('\n').map(s=>JSON.parse(s))
  assert.equal(rows.length,20604)
  return {rows,result:{model,sha256:files['typed-'+model+'.zip'],traceSha256:hash(raw),rows:0,
    attempts:{reports:0,multiReport:0,nonterminalReport:0,nonterminalCatalogue:0,nonterminalLibrary:0},
    rejected:0,policyAborts:[],original:{strict:0,content:0},current:{strict:0,content:0},lost:{strict:0,content:0},gained:{strict:0,content:0},
    continuation:{strict:{},content:{}},diffExamples:[]}}
})
function tally(c,k){c[k]=(c[k]??0)+1}
let total=0
try{
  for await(const line of createInterface({input:process.stdin})){
    const group=JSON.parse(line)
    let before=begin(group[0])
    for(const t of tables)t.state=before
    for(const row of group){
      const expected=await gold(before,row)
      for(const t of tables){
        const {rows,result,state}=t
        const saved=rows[total]
        for(const k of ['source','session','turn','text'])assert.equal(row[k],saved[k])
        assert.deepEqual(JSON.parse(JSON.stringify(expected.translated)),saved.gold_calls)
        assert.equal(expected.response,saved.gold_response)
        let i=0
        const tx=request(runtime,state,sentences(row.syntax),row.text)
        const out=await tx.predict({begin:()=>()=>saved.calls[i++]})
        assert.deepEqual(out.calls,saved.calls)
        assert.equal(out.response,saved.response)
        if(saved.error?.startsWith('Missing argument for ')){
          // The policy threw before making the next call. A replay containing
          // only preceding calls must still abort without mutating the session.
          assert(out.error)
          assert.equal(out.session,state)
          result.policyAborts.push([row.source,row.session,row.turn,saved.error,out.error])
        }else assert.equal(out.error??null,saved.error)
        const v=scoreV2(before,expected,out)
        assert.equal(v.original.strict,saved.ok)
        assert.equal(v.original.content,saved.content)
        const acts=saved.calls.map(c=>c.type)
        const reports=acts.filter(c=>c==='tool.dialog-report').length
        if(reports)result.attempts.reports++
        if(reports>1)result.attempts.multiReport++
        const prior=acts.slice(0,-1)
        if(prior.includes('tool.dialog-report'))result.attempts.nonterminalReport++
        if(prior.includes('tool.dialog-reply'))result.attempts.nonterminalCatalogue++
        if(prior.includes('tool.knowledge-get'))result.attempts.nonterminalLibrary++
        if(out.error)result.rejected++
        for(const k of ['strict','content']){
          if(v.original[k])result.original[k]++
          if(v[k])result.current[k]++
          if(v.original[k]&&!v[k])result.lost[k]++
          if(!v.original[k]&&v[k])result.gained[k]++
          if(!v[k])continue
          const c=result.continuation[k]
          const diff=Object.keys(v.difference).filter(f=>v.difference[f])
          for(const f of diff)tally(c,f)
          if(diff.length)tally(c,'any')
          if(diff.some(k=>['source','mentions','undo','redo'].includes(k)))tally(c,'source_mentions_or_stacks')
          if(k==='strict'&&diff.length&&result.diffExamples.length<4)result.diffExamples.push([row.source,row.session,row.turn,diff])
        }
        result.rows++
        t.state=out.session
      }
      before=expected.session
      total++
    }
  }
  assert.equal(total,20604)
  console.log(JSON.stringify(tables.map(t=>t.result),null,2))
}finally{await runtime.lib.close()}
