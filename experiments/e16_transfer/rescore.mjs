import {execFileSync} from 'node:child_process'
import {readFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {evidence,readAssociations} from '../../browser/associations.mjs'
const graph=await readAssociations(await readFile(resolve(process.env.WIREVM_DATA??'../external-data/wirevm','e16/associations.json.gz')))
const data=JSON.parse(execFileSync('python3',[import.meta.dirname+'/ratings.py']))
const groups={}
const turns=[]
for(const row of data) {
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
    available:best(o=>({wrong:0,awkward:1,natural:2})[o.rating])
  }
  const summary=groups[row.group]??={}
  for(const [kind,choice] of Object.entries(choices)){
    const counts=summary[kind]??={natural:0,awkward:0,wrong:0}
    counts[choice.rating]++
  }
}
console.log(JSON.stringify(groups,null,2))
