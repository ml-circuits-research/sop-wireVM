import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {loadRelevance} from '../../browser/relevance.mjs'
import {dot} from '../../browser/network.mjs'
const base=(process.env.WIREVM_DATA??'../external-data/wirevm')+'/e16/relevance'
const model=await loadRelevance(await readFile(base+'/score.bin.gz'))
const {q,r,scores}=JSON.parse(await readFile(base+'/check.json'))
const prompts=q.map(model.query),replies=r.map(model.reply)
const error=Math.max(...prompts.flatMap((x,i)=>replies.map((y,j)=>Math.abs(dot(x,y)-scores[i][j]))))
assert.ok(error<1e-5)
console.log(JSON.stringify({pairs:q.length*r.length,maxError:error}))
