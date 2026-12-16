import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {loadCompatibility} from '../../browser/compatibility.mjs'
import {dot} from '../../browser/network.mjs'
const base=(process.env.WIREVM_DATA??'../external-data/wirevm')+'/e16/adjacent'
const n=Number(process.argv[2])
const model=await loadCompatibility(await readFile(base+'/score-'+n+'.bin.gz'))
const {inputs,scores}=JSON.parse(await readFile(base+'/check-'+n+'.json'))
const channels=rows=>rows.filter(r=>r.some(x=>x!==0))
const q=inputs.map(([x])=>model.query(channels(x))),r=inputs.map(([,y])=>model.reply(channels(y)))
const error=Math.max(...q.flatMap((x,i)=>r.map((y,j)=>Math.abs(dot(x,y)-scores[i][j]))))
assert.ok(error<1e-5)
console.log(JSON.stringify({sources:n,pairs:q.length*r.length,maxError:error}))
