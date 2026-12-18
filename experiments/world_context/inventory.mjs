// Try one independent train-only inventory per session. The hash sees only
// the source and session id. A failed pairing leaves the original untouched.
import {createReadStream,readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {createGunzip} from 'node:zlib'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {restore} from '../../browser/editor-state.mjs'
import {hash,replay} from './pair.mjs'

const root=join(process.env.WORKDIR,'inventory')
const ctx=await initRuntime(),histories=[]
for(const suffix of [0,128,256,384]){
  const text=readFileSync(join(root,'histories-'+suffix+'.jsonl'),'utf8')
  for(const line of text.trim().split('\n')){
    const h=JSON.parse(line)
    assert.ok(h.k===histories.length&&hash(h.snapshot)===h.sha256&&h.wires>100)
    histories.push(h)
  }
}
assert.equal(histories.length,512)
const stream=createReadStream(join(root,'sessions-'+Number(process.argv[2])+'.gz')).pipe(createGunzip())
try{
  for await(const line of createInterface({input:stream})){
    const g=JSON.parse(line),r=g[0]
    assert.ok(g.every(v=>v.split==='train'&&v.session===r.session&&v.source===r.source))
    const i=parseInt(hash(JSON.stringify(['inventory-v1',r.source,r.session])).slice(0,12),16)%histories.length
    const h=histories[i]
    h.state??=restore(ctx.runtime.host,h.snapshot)
    let steps=[],reason=''
    try{
      steps=await replay(ctx,g,h.state)
    }catch(error){
      if(error.constructor!==Error)throw error
      reason=error.message
    }
    console.log(JSON.stringify([hash(line),i,steps,reason]))
  }
}finally{await ctx.runtime.lib.close()}
