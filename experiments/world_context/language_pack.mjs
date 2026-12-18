// Consume *only* the CSV rows released for training via language_bank.py.
// One restoration for all verified alternatives to the same request.
import assert from 'node:assert/strict'
import {readFileSync,createReadStream} from 'node:fs'
import {createInterface} from 'node:readline'
import {join} from 'node:path'
import {gunzipSync} from 'node:zlib'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {restore,activeMemory} from '../../browser/editor-state.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request,evidence} from '../compare/inference.mjs'
import {committedReplies} from '../compare/ui/committed-replies.mjs'
import {get,serialize} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {hash} from './pair.mjs'

const root=process.env.WORKDIR,dir=join(root,'language')
const [part,count]=process.argv.slice(2).map(Number)
const {runtime}=await initRuntime(),{host,lib}=runtime
const visible=s=>hash(context(host,s).map(serialize).join('\n'))
const width=lib.config.public.length
async function encode(s,t){
  assert.equal(t.split,'train')
  const tx=request(runtime,s,sentences(t.syntax),t.text)
  const targets=[]
  for(const call of parseProgram(t.calls)){
    targets.push(wireTarget(lib.config,tx.enc,call))
    await tx.step(call)
  }
  targets.push(wireTarget(lib.config,tx.enc,null))
  const result={...tx.finish(),calls:tx.calls,observations:tx.observations}
  const {enc}=tx
  assert.equal(visible(result.session),t.public_after_sha256)
  if(t.shown){
    const presentation=committedReplies(result,{get,activeMemory,evidence,catalog:lib.config.public})
    assert.equal(presentation.text,t.shown)
    assert.equal(presentation.dialogue.length,2)
  }else assert.equal(hash(result.response),t.expected_response_sha256)
  assert.equal(enc.features.length,Number(t.positions))
  assert.ok(enc.features.length<=lib.config.positions)
  // Same type byte / little-endian triples as detour_bank.Pack.
  const wires=enc.features.map((triples,i)=>{
    const type=enc.types[width+i]
    assert.ok(Number.isInteger(type)&&type>=0&&type<256)
    const buf=Buffer.alloc(1+12*triples.length)
    buf[0]=type
    let at=1
    for(const triple of triples)for(const val of triple){buf.writeUInt32LE(val,at);at+=4}
    assert.equal(at,buf.length)
    return buf.toString('base64')
  })
  return {wires,targets,metrics:[s.index/2,context(host,s).length,wires.length]}
}

try{
  let k=0
  for await(const line of createInterface({input:createReadStream(join(dir,'train.jsonl'))})){
    if(k++%count!==part)continue
    const {key,items}=JSON.parse(line)
    const proof=JSON.parse(gunzipSync(readFileSync(join(root,'return-language','prefix',key+'.gz'))))
    assert.equal(key,proof.key)
    const s=restore(host,proof.snapshot)
    const encoded={}
    for(const [name,r] of Object.entries(items)){
      assert.equal(r.recipe_sha256,key)
      assert.equal(visible(s),r.public_before_sha256)
      assert.equal(r.disposition,'candidate')
      encoded[name]=await encode(s,r)
    }
    console.log(JSON.stringify({key,input:hash(line),encoded}))
  }
}finally{await lib.close()}
