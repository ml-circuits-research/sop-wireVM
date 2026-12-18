// Verify a labelled two-part turn, including the actual visible answers.
// This offline compiler cannot be called by a prediction policy.
import assert from 'node:assert/strict'
import {existsSync,mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {gunzipSync} from 'node:zlib'
import {resources,restored} from '../simulated_conversation/world.mjs'
import {request,evidence} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {serialize,perception,get} from '../../browser/editor-wires.mjs'
import {activeMemory} from '../../browser/editor-state.mjs'
import {committedReplies} from '../compare/ui/committed-replies.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {hash} from './pair.mjs'

const root=process.env.WORKDIR,folder=join(root,'joint-language')
const rows=readFileSync(join(folder,'input.jsonl'),'utf8').trimEnd().split('\n').map(JSON.parse)
const [first,last,step='1']=process.argv.slice(2)
const reader=await resources(),{runtime}=reader,{host,lib}=runtime,cfg=lib.config
const profile=host.book['talk-reference']
const exposure=s=>hash(context(host,s).map(serialize).join('\n'))
const out=join(folder,'replay')
mkdirSync(out,{recursive:true})
function facts(s){
  const result={}
  for(const f of activeMemory(s))if(f.type==='dialog.claim'&&get(f,'polarity')==='positive'){
    const subject=get(s.current.get(get(f,'subject')),'key')
    result[subject+'.'+get(f,'field')]=get(f,'value')
  }
  return result
}
function need(condition,message){
  if(!condition)throw Error(message)
}

async function answer(rec,t,s,proof){
  const before=facts(s),expected={...before}
  const syntax=sentences(t.syntax)
  const vals=perception(host,syntax,s.index).filter(w=>w.type==='vm.value')
  const tx=request(runtime,s,syntax,t.text)
  const calls=[],checks=[]
  async function call(type,args){
    const a={type:'tool.'+type,args}
    wireTarget(cfg,tx.enc,a)
    const i=tx.observations.length
    await tx.step(a)
    const ws=tx.observations.slice(i)
    assert.equal(ws[0].type,a.type)
    calls.push(serialize(ws[0]))
    return ws
  }
  async function lookup(subject,who,field){
    const value=before[who+'.'+field]
    need(value,'unknown prior value')
    const ws=await call('frame-lookup',{subject,field:'field.'+field})
    const f=ws.find(w=>w.type==='dialog.finding')
    need(f&&get(f,'status')==='known'&&get(f,'subject')===who&&
      get(f,'field')===field&&get(f,'content')===value,'unexpected lookup')
    await call('dialog-report',{finding:f.id})
    checks.push([who,field,value])
  }
  if(rec.family==='speaker'){
    const subjects=['user','assistant']
    if(rec.reverse)subjects.reverse()
    for(const who of subjects)await lookup('party.'+who,who,'name')
  }else{
    const match=vals.find(w=>{
      const roles=profile[get(w,'text').toLowerCase()]?.split(' ')
      return roles?.includes('person')&&roles.includes('group')
    })
    need(match,'missing neutral reference')
    const ws=await call('dialog-resolve',{mention:match.id})
    const resolved=ws.find(w=>w.type==='dialog.subject')
    need(resolved,'no subject')
    const who=get(resolved,'key'),subject=resolved.id
    // Resolve the original reference in a separate, uncommitted transaction
    // to check that the new mention selected the intended original person.
    const old=rec.group[rec.point]
    const original=request(runtime,s,sentences(old.syntax),old.text)
    assert.equal(proof.translated[0].type,'tool.dialog-resolve')
    await original.step(proof.translated[0])
    const oldSubject=original.observations.find(w=>w.type==='dialog.subject')
    need(oldSubject&&get(oldSubject,'key')===who&&who!==''&&before[who+'.name'],'different subject')
    if(rec.family==='revisit'){
      const fields=['name','city']
      if(rec.reverse)fields.reverse()
      for(const field of fields)await lookup(subject,who,field)
    }else{
      const item=proof.translated[1]
      assert.equal(item.type,'tool.frame-set')
      assert.equal(item.args.field,'field.city')
      const v=vals.find(w=>w.id===item.args.value)
      need(v,'missing new city')
      const value=get(v,'text')
      need(value!==before[who+'.city'],'same city')
      const result=await call('frame-set',{...item.args,subject})
      const f=result.find(w=>w.type==='dialog.finding')
      need(f&&get(f,'subject')===who&&get(f,'field')==='city'&&get(f,'content')===value,'city not stored')
      expected[who+'.city']=value
      checks.push([who,'city',value])
      await lookup(subject,who,'name')
    }
  }
  wireTarget(cfg,tx.enc,null)
  const result={...tx.finish(),calls:tx.calls,observations:tx.observations}
  const shown=committedReplies(result,{get,activeMemory,evidence,catalog:cfg.public})
  assert.deepEqual(result.session.scene,s.scene)
  assert.deepEqual(facts(result.session),expected)
  assert.equal(result.session.index,s.index+2)
  need(shown.dialogue.length===2&&shown.sources.length===2&&checks.every((c,i)=>shown.dialogue[i].includes(c[2])),
    'incomplete visible reply')
  const positions=tx.enc.features.length
  return {status:positions<=cfg.positions?'verified':'window',positions,calls:calls.join(' '),checks,
    shown:shown.text,sources:shown.sources,after:exposure(result.session)}
}

try{
  for(let b=Number(first);b<Number(last);b+=Number(step)){
    const actor=b%2?'agy':'devin-swe2'
    const src=join(folder,'write-'+actor,b+'.json')
    if(!existsSync(src))continue
    const a=JSON.parse(readFileSync(src))
    const signature=hash(JSON.stringify([a,reader.stamps]))
    const file=join(out,b+'.json')
    if(existsSync(file)){
      assert.equal(JSON.parse(readFileSync(file)).signature,signature)
      continue
    }
    const results=[]
    for(const [j,key] of a.keys.entries()){
      const r=rows[b*20+j]
      assert.equal(key,r.key)
      const dir=r.split==='train'?'return-language':'joint-language'
      const cached=join(root,dir,'prefix',key+'.gz')
      if(!existsSync(cached))break
      const proof=JSON.parse(gunzipSync(readFileSync(cached)))
      const s=restored(runtime,proof.snapshot)
      assert.equal(exposure(s),proof.before)
      const text=a.answer[j],{syntax,readerError}=await reader.read(text)
      let result
      try{
        result=syntax?await answer(r,{text,syntax},s,proof):{status:'reader'}
      }catch(e){
        if(e.code==='ERR_ASSERTION'||e instanceof TypeError||e instanceof ReferenceError)throw e
        result={status:'ineligible',reason:e.message}
      }
      results.push({key,text,syntax,readerError,prior:proof.prior,wires:proof.wires,before:proof.before,...result})
    }
    if(results.length!==20)continue
    writeFileSync(file,JSON.stringify({signature,results,stamps:reader.stamps}),{flag:'wx'})
    console.log(b,results.filter(x=>x.status==='verified').length,[...new Set(results.map(x=>x.reason))])
  }
}finally{await reader.close()}
