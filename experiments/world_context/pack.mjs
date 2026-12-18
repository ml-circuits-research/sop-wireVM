// Emit pointers recorded immediately before each decision. The Python side only
// packs and binds the exact triples returned by the browser encoder.
import {writeFileSync,readFileSync,createReadStream} from 'node:fs'
import {createGunzip} from 'node:zlib'
import {createInterface} from 'node:readline'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {restore} from '../../browser/editor-state.mjs'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {hash,assign,replay} from './pair.mjs'

const dir=process.env.WORKDIR
const partition=+process.argv[2]
assert.ok(Number.isInteger(partition)&&partition>=0&&partition<10)
const {runtime,...ctx}=await initRuntime(),{host,lib}=runtime
const histories=[]
for(const suffix of [0,512,1024,1536]){
  for(const line of readFileSync(join(dir,'histories-'+suffix+'.jsonl'),'utf8').trim().split('\n')){
    const entry=JSON.parse(line)
    assert.equal(hash(entry.snapshot),entry.sha256)
    assert.equal(entry.k,histories.length)
    histories.push(entry)
  }
}
assert.equal(histories.length,2048)
function packed(enc,decisions,row){
  const bank=enc.features.map((triples,i)=>{
    const wire=Buffer.allocUnsafe(1+12*triples.length)
    const type=enc.types[lib.config.public.length+i]
    assert.ok(type>=0&&type<256)
    wire[0]=type
    let offset=1
    for(const triple of triples)for(const v of triple){wire.writeUInt32LE(v,offset);offset+=4}
    assert.equal(offset,wire.length)
    return wire.toString('base64')
  })
  return [bank,decisions]
}
async function* lines(path){
  yield* createInterface({input:createReadStream(join(dir,path)).pipe(createGunzip())})
}
const audit=lines('verified-'+partition+'.gz')
const previous=process.argv[3]==='alternates'?lines('pack-'+partition+'.gz'):null
// Each option was independently executed before the current session existed.
// Keep failed pairings in the audit. A shorter original remains valid when none fit.
async function retry(chain,k,index,count,sample,firstFailure){
  const causes=[firstFailure]
  for(let other=1;other<4;other++){
    const candidate=(k+512*other)%histories.length
    const entry=histories[candidate]
    entry.state??=restore(host,entry.snapshot)
    const targets=[]
    try{
      const steps=await replay({runtime,...ctx},chain,entry.state,(...args)=>{
        if(sample)targets.push(packed(...args))
      })
      assert.equal(steps.length,count)
      return [index,count,sample,candidate,'alternate',steps,targets,causes]
    }catch(e){
      if(e instanceof assert.AssertionError||e instanceof TypeError||e instanceof ReferenceError)throw e
      causes.push(e.message)
    }
  }
  return [index,count,sample,k,firstFailure,[],[],causes]
}
let i=0,n=0,retried=0,accepted=0,sampled=0
try{
  for await(const line of lines('train-'+partition+'.gz')){
    const row=await audit.next()
    assert.ok(!row.done)
    const [source,id,digest,count,k,status,steps]=JSON.parse(row.value)
    assert.equal(hash(line),digest)
    const index=partition+10*i++
    // Cluster by source session so that scene variants cannot be split across samples.
    const sample=parseInt(hash(JSON.stringify(['probe-v1',source,id])).slice(0,12),16)%10===0
    n+=count
    if(sample)sampled+=count
    const targets=[]
    let record=[index,count,sample,k,status,steps]
    if(previous){
      const prev=await previous.next()
      assert.ok(!prev.done)
      record=JSON.parse(prev.value)
      assert.deepEqual(record.slice(0,4),[index,count,sample,k])
      if(k>=0&&!['long','catalogue'].includes(record[4])){
        retried+=count
        record=await retry(JSON.parse(line),k,index,count,sample,record[4])
        if(record[4]==='alternate')accepted+=count
      }
    }else if(status==='answer change'||(status==='long'&&sample)){
      const group=JSON.parse(line),entry=histories[k]
      assert.equal(assign(group[0],histories.length),k)
      entry.state??=restore(host,entry.snapshot)
      if(status==='answer change')retried+=count
      try{
        const rows=await replay({runtime,...ctx},group,entry.state,(...args)=>{
          if(sample)targets.push(packed(...args))
        })
        assert.equal(rows.length,count)
        if(status==='long')assert.deepEqual(rows,steps)
        record=[index,count,sample,k,status==='long'?status:'catalogue',rows,targets]
        if(status==='answer change')accepted+=count
      }catch(e){
        if(status!=='answer change'||e instanceof assert.AssertionError||e instanceof TypeError||e instanceof ReferenceError)throw e
        record[4]=e.message
      }
    }
    if(!process.stdout.write(JSON.stringify(record)+'\n'))await new Promise(r=>process.stdout.once('drain',r))
    if(i%10000===0)console.error({partition,i,n,sampled,retried,accepted})
  }
  assert.ok((await audit.next()).done)
  if(previous)assert.ok((await previous.next()).done)
  console.error({partition,i,n,sampled,retried,accepted,done:true})
}finally{await lib.close()}
