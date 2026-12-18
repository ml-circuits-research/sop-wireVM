// Rebind evidence on the reader's own wires. Use the unchanged 66-tool
// executor to verify both the original public effect and the delivered answer.
import assert from 'node:assert/strict'
import {existsSync,mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {gunzipSync} from 'node:zlib'
import {resources,restored} from '../simulated_conversation/world.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {serialize,perception,get} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {hash} from './pair.mjs'

const root=process.env.WORKDIR,dir=join(root,'return-language')
const reader=await resources(),runtime=reader.runtime,{host,lib}=runtime
const read=p=>JSON.parse(readFileSync(p))
const exposure=s=>hash(context(host,s).map(serialize).join('\n'))
const cfg=lib.config
const profile=host.book['talk-reference']
const rows=readFileSync(join(root,'detours/sources.jsonl'),'utf8').trimEnd().split('\n').map(JSON.parse)
const [first,last]=process.argv.slice(2).map(Number)
const out=join(dir,'replay')
mkdirSync(out,{recursive:true})
const plain=s=>s.toLowerCase().trim().replace(/\s+/g,' ')

async function replay(t,s,proof){
  const syntax=sentences(t.syntax)
  const literals=perception(host,syntax,s.index).filter(w=>w.type==='vm.value')
  const choices=literals.map(w=>({id:w.id,value:get(w,'text')}))
  const source=proof.translated
  const old=source[0],resolve=old.type==='tool.dialog-resolve'
  assert.ok(resolve||old.type==='tool.dialog-pick')
  const slot=resolve?'mention':'choice',id=old.args[slot]
  assert.ok(id.startsWith('literal.'))
  const original=plain(id.slice('literal.'.length))
  const party=profile[original]
  if(resolve)assert.ok(party)
  const possible=choices.filter(({value})=>{
    const ref=plain(value)
    if(!resolve||t.family==='speaker')return ref===original
    return profile[ref]?.split(' ').includes('person')&&profile[ref].split(' ').includes('group')
  })
  if(!possible.length)return {status:'no-reference'}
  const problems=new Set()
  for(const choice of possible){
    const program=structuredClone(source)
    program[0].args[slot]=choice.id
    const tx=request(runtime,s,syntax,t.text)
    const calls=[]
    try{
      for(const step of program){
        wireTarget(cfg,tx.enc,step)
        const at=tx.observations.length
        await tx.step(step)
        const wire=tx.observations[at]
        assert.equal(wire.type,step.type)
        calls.push(serialize(wire))
      }
      wireTarget(cfg,tx.enc,null)
      const {session,response}=tx.finish()
      if(exposure(session)!==proof.after||hash(response)!==proof.response){
        problems.add('effect mismatch')
        continue
      }
      const positions=tx.enc.features.length
      return {status:positions>cfg.positions?'window':'verified',calls:calls.join(' '),response,positions}
    }catch(error){
      if(error.code==='ERR_ASSERTION')throw error
      problems.add(error.message)
    }
  }
  return {status:'replay-failed',reason:[...problems].join(' / ')}
}

try{
  for(let batch=first;batch<last;batch++){
    const target=join(out,batch+'.json')
    const actor=batch%2?'agy':'devin-swe2',checker=batch%2?'devin-swe2':'agy'
    const author=join(dir,'write-'+actor,batch+'.json'),peer=join(dir,'check-'+checker,batch+'.json')
    if(!existsSync(author)||!existsSync(peer))continue
    const a=read(author),b=read(peer)
    assert.deepEqual(a.keys,b.keys)
    const signature=hash(JSON.stringify([a,b,reader.stamps]))
    if(existsSync(target)){assert.equal(read(target).signature,signature);continue}
    if(!a.keys.every(k=>existsSync(join(dir,'prefix',k+'.gz'))))continue
    const results=[]
    for(const [i,key] of a.keys.entries()){
      const {point,group,family,key:expected}=rows[batch*32+i]
      assert.equal(key,expected)
      assert(group.every(r=>r.split==='train'))
      const proof=JSON.parse(gunzipSync(readFileSync(join(dir,'prefix',key+'.gz'))))
      const state=restored(runtime,proof.snapshot)
      assert.equal(proof.key,key)
      assert.equal(proof.before,exposure(state))
      const original=group[point].text,text=a.answer[i]
      const record={key,family,prior:proof.prior,wires:proof.wires,before:proof.before,after:proof.after,
        expected:proof.response,original,text,vote:b.answer[i],duplicate:plain(text)===plain(original)}
      const reading=await reader.read(text)
      Object.assign(record,reading)
      const result=reading.syntax?await replay(record,state,proof):{status:'reader'}
      results.push({...record,...result})
    }
    writeFileSync(target,JSON.stringify({signature,stamps:reader.stamps,results}),{flag:'wx'})
    console.log(batch,results.filter(t=>t.status==='verified').length,results.length)
  }
}finally{await reader.close()}
