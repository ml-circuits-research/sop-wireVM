import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {loadSelector} from '../../browser/selector.mjs'
const base=process.argv[2]??(process.env.WIREVM_DATA??'../external-data/wirevm')+'/e17/rank'
const model=await loadSelector(await readFile(base+'/selector.bin.gz'))
const {x,y,signals,scores}=JSON.parse(await readFile(base+'/selector-check.json'))
const lhs=x.map(model.query),rhs=y.map(model.reply)
const errors=lhs.flatMap((q,i)=>rhs.map((r,j)=>Math.abs(model.score(q,r,...signals[j])-scores[i][j])))
const maxError=Math.max(...errors)
assert.ok(maxError<1e-4)
console.log(JSON.stringify({pairs:errors.length,maxError}))
