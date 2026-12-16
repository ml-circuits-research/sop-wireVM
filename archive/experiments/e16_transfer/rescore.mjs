import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {readFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {evidence,readAssociations} from '../../browser/associations.mjs'
const graph=await readAssociations(await readFile(resolve(process.env.WIREVM_DATA??'../external-data/wirevm','e16/associations.json.gz')))
const data=JSON.parse(execFileSync('python3',[import.meta.dirname+'/ratings.py']))
const shadow=JSON.parse(await readFile(import.meta.dirname+'/polarity/shadow.json'))
assert.equal(shadow.length,data.length)
const groups={}
const turns=[]
for(const [i,row] of data.entries()) {
  const check=shadow[i]
  assert.deepEqual(check.output,row.output)
  assert.equal(check.search.selected,row.search.selected)
  assert.equal(check.search.options.length,row.search.options.length)
  for(const [j,option] of row.search.options.entries()){
    const candidate=check.search.options[j]
    assert.equal(candidate.text,option.text)
    assert.equal(candidate.score,option.score)
    option.relevance=candidate.relevance
  }
  if(!row.historyTurns)turns.length=0
  const values=row.input.flatMap(s=>Array.from(s.matchAll(/"(?:[^"\\]|\\.)*"/g),m=>JSON.parse(m[0])))
  turns.unshift(values)
  turns.length=Math.min(turns.length,row.historyTurns+1)
  const options=row.search.options
  for(const o of options)Object.assign(o,evidence(graph,turns,[o.text]))
  const best=fn=>options.reduce((a,b)=>fn(a)>=fn(b)?a:b)
  const choices={
    first:options[0],search:options[row.search.selected],
    overlap:best(o=>o.score+.35*o.overlap),
    associations:best(o=>o.score+.35*o.overlap+.6*o.related),
    learned:best(o=>o.score+4*o.relevance),
    available:best(o=>({wrong:0,awkward:1,natural:2})[o.rating])
  }
  const summary=groups[row.group]??={}
  for(const [kind,choice] of Object.entries(choices)){
    const counts=summary[kind]??={natural:0,awkward:0,wrong:0}
    counts[choice.rating]++
  }
}
console.log(JSON.stringify(groups,null,2))
