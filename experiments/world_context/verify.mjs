import {createReadStream,readFileSync,writeFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {createGunzip} from 'node:zlib'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {restore} from '../../browser/editor-state.mjs'
import {assign,hash,replay} from './pair.mjs'
const dir=process.env.WORKDIR
const {runtime,...ctx}=await initRuntime()
const histories=[]
for(const suffix of [0,512,1024,1536]){
  for(const line of readFileSync(join(dir,'histories-'+suffix+'.jsonl'),'utf8').trim().split('\n')){
    const {k,ids,sha256,snapshot}=JSON.parse(line)
    assert.equal(hash(snapshot),sha256)
    assert.equal(k,histories.length)
    histories.push({ids,snapshot})
  }
}
assert.equal(histories.length,2048)
const [input,out]=process.argv.slice(2)
const stream=createInterface({input:createReadStream(join(dir,input)).pipe(createGunzip())})
let i=0,good=0,total=0,assigned=0
const reasons=new Map()
try{
  for await(const line of stream){
    const g=JSON.parse(line),r=g[0]
    assert.ok(g.every(x=>x.split==='train'&&x.source===r.source&&x.session===r.session))
    const k=assign(r,histories.length)
    const n=g.filter(x=>x.example!=='context').length
    total+=n
    let status='short',steps=[]
    if(k>=0){
      assigned+=n
      const entry=histories[k]
      entry.state??=restore(runtime.host,entry.snapshot)
      try{
        // First pass preserves literal answer equality. pack.mjs subsequently
        // admits only the clock-specific realisation of the same catalogue group.
        steps=await replay({runtime,...ctx},g,entry.state,undefined,
          (_,a,b)=>a.svg===b.svg&&a.response===b.response)
        status='long'
      }catch(e){
        if(e instanceof TypeError||e instanceof ReferenceError||e instanceof assert.AssertionError)throw e
        status=e.message
        if(!reasons.has(status))console.error(r.source,r.session,e.stack.split('\n').slice(0,2))
        reasons.set(status,(reasons.get(status)??0)+n)
      }
      if(status==='long'){
        assert.equal(steps.length,n)
        good+=n
      }
    }
    process.stdout.write(JSON.stringify([r.source,r.session,hash(line),n,k,status,steps])+'\n')
    if(++i%5000===0)console.error({i,total,assigned,good})
  }
  const result={i,total,assigned,good,reasons:Object.fromEntries(reasons)}
  writeFileSync(join(dir,out),JSON.stringify(result)+'\n')
  console.error(result)
}finally{await runtime.lib.close()}
