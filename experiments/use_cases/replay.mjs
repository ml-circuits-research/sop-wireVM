// Reconstruct the state available at the first choice. No predictor or API.
import {createInterface} from 'node:readline'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {program} from '../schema_tools/translate.mjs'
import {open,modelInputs} from '../schema_tools/frames.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'

const {runtime,begin,gold}=await initRuntime()
const {host,lib,parse}=runtime
const {config}=lib
const streams=createInterface({input:process.stdin})
for await(const line of streams){
  const groups=JSON.parse(line),result=[]
  for(const group of groups){
    let state=begin(group[0]),prior=[]
    for(const row of group){
      const before=state
      const reference=await gold(before,row)
      const tx=open(host,lib,parse,before,sentences(row.syntax))
      const {enc}=modelInputs(lib,before,row.text,tx)
      const keep=tx.state.concat(tx.inputs,tx.markers)
      const memory=enc.features.filter((_,i)=>i<tx.state.length||keep[i]?.type==='frames.role')
      const fingerprint=createHash('sha256')
      for(const f of memory){
        const buf=Buffer.allocUnsafe(4+12*f.length)
        buf.writeUInt32LE(f.length,0)
        let n=4
        for(const triple of f)for(const v of triple){buf.writeUInt32LE(v,n);n+=4}
        fingerprint.update(buf)
      }
      const targets=[]
      for(const call of reference.translated){
        targets.push(wireTarget(config,enc,call))
        const offset=tx.published.length
        await tx.step(call)
        enc.add(tx.published.slice(offset))
      }
      wireTarget(config,enc,null)
      const final=tx.finish()
      assert.equal(final.response,reference.response)
      assert.equal(final.svg,reference.svg)
      assert.equal(final.session.current.toSOP(),reference.session.current.toSOP())
      assert.ok(enc.features.length<=config.positions)
      if(row.example!=='context')result.push([row.source,row.session,row.turn,before.index/2,
        memory.length,fingerprint.digest('hex'),targets,program(reference.translated),row.split,row.text,
        row.syntax.split('form=interrogative').length-1,null,memoryCount('dialog.claim'),memoryCount('draw.node'),prior])
      function memoryCount(type){return tx.state.filter(w=>w.type===type).length}
      if(row.example==='context')prior.push(row.calls)
      else prior=[]
      state=final.session
    }
  }
  console.log(JSON.stringify(result))
}
await lib.close?.()
