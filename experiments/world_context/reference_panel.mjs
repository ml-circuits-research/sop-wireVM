// A paired development probe. Each history is built before loading a predictor.
// Keep original ids and all original objects, even in the selection detours.
import assert from 'node:assert/strict'
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {hash} from './pair.mjs'
import {initRuntime,home} from '../api-diagnostic/runtime.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {success} from '../compare/scoring.mjs'
import {referenceNetwork} from '../references/network.mjs'
import {verified} from '../../browser/knowledge-context.mjs'

const dir=process.env.WORKDIR
const [phase,part,parts,...models]=process.argv.slice(2)
const raw=readFileSync(join(dir,'dev.jsonl'),'utf8'),digest=hash(raw)
const {begin,gold,runtime,files}=await initRuntime()
const {host,lib}=runtime
const groups=[],edits=[]
for(const line of raw.trim().split('\n')){
  const g=JSON.parse(line)
  assert(g.every(r=>r.split==='dev'))
  if(g[0].source.startsWith('talk-reference-')){
    groups.push(g)
    continue
  }
  for(const row of g){
    const calls=parseProgram(row.calls)
    if(calls.length===1&&['tool.draw-shape','tool.draw-node'].includes(calls[0].type))edits.push(row)
  }
}
assert.equal(groups.length,540)
const key=s=>hash(context(host,s).map(serialize).join('\n'))
const file=join(dir,'referents','dev-'+part+'-'+parts+'.json')
async function execute(s,r,calls){
  const tx=request(runtime,s,sentences(r.syntax),r.text)
  for(const a of calls)await tx.step(a)
  assert.ok(tx.enc.features.length<=lib.config.positions)
  return {...tx.finish(),calls,actions:calls,observations:tx.observations}
}
async function build(group){
  const r=group[0],ids=[],errors={}
  let s=begin(r)
  const order=edits.map((v,i)=>[hash(JSON.stringify([r.source,r.session,i])),i]).sort()
  for(const [,i] of order){
    const edit=edits[i]
    try{
      const out=await execute(s,edit,parseProgram(edit.calls))
      assert.equal(out.session.scene.objects.length,s.scene.objects.length+1)
      assert.deepEqual(out.session.scene.objects.slice(0,-1),s.scene.objects)
      assert.equal(out.session.index,s.index+2)
      s=out.session
      ids.push(i)
    }catch(e){
      if(e.message!=='Duplicate name'&&!e.message.endsWith(' would overlap.'))throw e
      errors[e.message]=(errors[e.message]??0)+1
    }
  }
  assert.ok(s.index/2>=10)
  const depth=context(host,s).length
  const hashes=[key(s)]
  let plain=begin(r)
  for(const t of group){
    const original=await gold(plain,t)
    const allowed=original.actions.every(a=>a.type.startsWith('tool.dialog-')||a.type==='tool.draw-select')
    assert.ok(allowed)
    const out=await execute(s,t,original.translated)
    assert.equal(out.response,original.response)
    assert.deepEqual(out.session.scene,s.scene)
    const world=structuredClone(original.session.world)
    for(const c of world.journal)c.turn+=2*ids.length
    for(const m of world.mentions)m[2]+=2*ids.length
    assert.deepEqual(out.session.world,world)
    if(original.actions.some(a=>a.type==='tool.draw-select'))assert.equal(out.session.focus,original.session.focus)
    plain=original.session
    s=out.session
    hashes.push(key(s))
  }
  return {ids,depth,hashes,errors}
}

async function network(name){
  const [mode,arm]=name.split('/')
  let path=join(dir,'runs',mode,arm,'5'),active=runtime
  if(arm==='roles'){
    const {referencePolicy}=await import('../role-observations/reference-policy.mjs')
    const {editionOptions}=await import('../role-observations/replay.mjs')
    const base=join(dir,'../role-observations/twice-731/roles-twice-'+mode)
    const chosen=JSON.parse(readFileSync(join(base,'selected.json')))
    path=join(base,String(chosen.selected))
    assert.equal(chosen.archive,hash(readFileSync(join(path,'model.zip'))))
    active=(await referencePolicy(runtime,editionOptions(arm))).runtime
  }
  const trial=JSON.parse(readFileSync(join(path,'training.json')))
  const bytes=async(p,sha)=>verified(new Uint8Array(readFileSync(p)).buffer,sha)
  const net=await referenceNetwork(await bytes(join(path,'model.zip'),trial.archive),
    await bytes(join(home,'preview/build/kernels.wasm'),files['kernels.wasm']),active.lib.config)
  return {net,active,mode,arm,archive:trial.archive}
}
async function test(group,entry,net,active,long,diagnose=false){
  let ref=begin(group[0])
  if(long){
    for(const i of entry.ids){
      const edit=edits[i]
      ref=(await execute(ref,edit,parseProgram(edit.calls))).session
    }
    assert.equal(key(ref),entry.hashes[0])
  }
  // The supplied drawing is part of the task. Own from here includes all
  // dialogue turns, all detours, all calls and any persistent mistakes.
  let own=ref
  const rows=[]
  for(const [t,r] of group.entries()){
    const expected=await gold(ref,r)
    const answer=await execute(ref,r,expected.translated)
    if(long)assert.equal(key(answer.session),entry.hashes[t+1])
    const run=s=>request(active,s,sentences(r.syntax),r.text).predict(net)
    const actual=await run(own)
    if(diagnose){
      const objects=x=>x.scene.objects.length
      return {reference:expected.translated[0].type,first:actual.calls[0]?.type??'stop',
        calls:actual.calls.map(a=>a.type),before:objects(ref),after:objects(actual.session),
        changed:JSON.stringify(ref.scene)!==JSON.stringify(actual.session.scene),
        refused:!!actual.error,ok:success(ref,answer,actual)&&answer.response===actual.response}
    }
    const restored=t===0?actual:await run(ref)
    const valid=y=>success(ref,answer,y)&&answer.response===y.response
    rows.push({turn:r.turn,setup:r.example==='context',operation:expected.translated[0].type,
      prior:own.index/2,wires:context(host,own).length,own:valid(actual),restored:valid(restored),
      refused:!!actual.error,expectedWires:context(host,ref).length})
    own=actual.session
    ref=answer.session
  }
  return rows
}
try{
  const idx=groups.map((g,i)=>i).filter(i=>i%Number(parts)===Number(part))
  if(phase==='freeze'){
    const rows=[]
    for(const i of idx)rows.push({i,...await build(groups[i])})
    writeFileSync(file,JSON.stringify({digest,rows}),{flag:'wx'})
    console.log(part,rows.length,Math.min(...rows.map(x=>x.depth)))
  }else{
    assert(['first','score'].includes(phase))
    const spec=JSON.parse(readFileSync(file))
    assert.equal(spec.digest,digest)
    assert.deepEqual(idx,spec.rows.map(t=>t.i))
    for(const model of models){
      const {net,active,...identity}=await network(model)
      const rows=[]
      for(const entry of spec.rows){
        const group=groups[entry.i],{source,session}=group[0]
        if(phase==='first'){
          const long=await test(group,entry,net,active,true,true)
          assert(!long.reference.startsWith('tool.draw-'))
          rows.push({source,session,i:entry.i,...long})
          if(rows.length===1)console.log(JSON.stringify(rows[0]))
          continue
        }
        rows.push({source,session,i:entry.i,short:await test(group,entry,net,active,false),
          long:await test(group,entry,net,active,true)})
      }
      writeFileSync(file+(phase==='first'?'.initial.':'.')+model.replace('/','-'),JSON.stringify({digest,...identity,rows}),{flag:'wx'})
      console.log(part,model,rows.length)
    }
  }
}finally{await lib.close()}
