// Keep the public replay path. Return wire arrays only, plus the insertion
// span to check each pointer against the native bank on the Python side.
import {createInterface} from 'node:readline'
import assert from 'node:assert/strict'
import {referencePolicy} from './reference-policy.mjs'
import {nativeRuntime,editionOptions,description,encodeBatch} from './replay.mjs'

const base=await nativeRuntime()
try{
  const policy=await referencePolicy(base,editionOptions('roles'))
  const {config}=policy.runtime.lib
  console.log(JSON.stringify(description(policy)))
  for await(const line of createInterface({input:process.stdin})){
    const span=[]
    const {language,...data}=await encodeBatch(policy,JSON.parse(line),({row,tx})=>{
      if(row.example==='context')return
      const extra=tx.markers.filter(w=>w.type==='frames.role-source'||w.type==='frames.role-match')
      const at=extra.length?tx.enc.handles.indexOf(extra[0].id)-config.public.length:0
      assert(at>=0&&extra.length%2===0)
      assert(at+extra.length<=tx.enc.handles.indexOf(null)-config.public.length)
      for(const [i,w] of extra.entries()){
        assert.equal(tx.enc.handles[config.public.length+at+i],w.id)
        assert.equal(w.type,i%2?'frames.role-match':'frames.role-source')
      }
      span.push([at,extra.length])
    })
    assert.equal(language.length,span.length)
    console.log(JSON.stringify({...data,span}))
  }
}finally{await base.lib.close?.()}
