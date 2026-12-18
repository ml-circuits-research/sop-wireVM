// Dev-only paired distractor and delayed-reference checks. No policy sees the
// construction rule, donor identity, expected response, or original program.
import {writeFileSync,readFileSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {hash,replay,combine} from './pair.mjs'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'

const dir=process.env.WORKDIR
const groups=readFileSync(join(dir,'dev.jsonl'),'utf8').trim().split('\n').map(row=>JSON.parse(row))
const rows=groups.flat(),pool=[],reads=new Map()
const ctx=await initRuntime(),{runtime,begin,gold}=ctx,{host,lib}=runtime
const empty=start(initial([]))
const order=g=>hash(JSON.stringify([g[0].source,g[0].session,g[0].initial_world]))
const ops=actions=>actions.map(a=>a.type.replace('tool.dialog-','')).join('/')
const field=([link,address])=>JSON.stringify([link.args,address.args.field])
const set=new Set()
const limit=240
const panel={edit:[],recall:[]}
const stats={attempts:{edit:0,recall:0},failures:{}}
function save(name,state,row){
  const initial_world=dump(host,state)
  assert.equal(dump(host,restore(host,initial_world)),initial_world)
  return {...row,initial_world,slice:name,wire_count:context(host,state).length}
}
try{
  assert.ok(rows.every(r=>r.split==='dev'))
  for(const r of rows){
    if(r.example==='context')continue
    const a=parseProgram(r.calls)
    if(ops(a)==='relate/field/read/report')reads.set(field(a),r)
    if(r.turn!=='0'||!r.source.startsWith('talk-')||ops(a)!=='relate/field/write'||set.has(r.text))continue
    const output=await gold(empty,r)
    const [,parent,role]=output.session.world.entities[0],fact=output.session.world.journal[0]
    set.add(r.text)
    pool.push({row:r,label:field(a),key:parent+'/'+role,name:fact.value.toLowerCase(),fact,output})
  }
  async function prior(seed,blocked){
    const n=34+parseInt(seed.slice(0,2),16)%15
    const keys=new Set([blocked?.key]),values=new Set([blocked?.name])
    let s=empty
    const candidates=pool.map((r,i)=>[hash(seed+'/'+i),r]).sort(([a],[b])=>a.localeCompare(b))
    for(const [,v] of candidates){
      if(keys.has(v.key)||values.has(v.name))continue
      const tx=request(runtime,s,sentences(v.row.syntax),v.row.text)
      for(const call of v.output.translated)await tx.step(call)
      const actual=tx.finish()
      assert.equal(v.output.response,actual.response)
      assert.equal(actual.session.world.entities.length,s.index/2+1)
      keys.add(v.key);values.add(v.name);s=actual.session
      if(s.index===2*n)return s
    }
    throw Error('Insufficient dev interactions')
  }
  const edits=new Set()
  for(const g of groups.map(g=>[order(g),g]).sort(([a],[b])=>a.localeCompare(b)).map(([,g])=>g)){
    const r=g[0]
    if(panel.edit.length===limit)break
    if(r.example==='context'||!parseProgram(r.calls)[0].type.startsWith('tool.draw-')||edits.has(r.text))continue
    stats.attempts.edit++
    const p=await prior(order(g)),s=begin(r)
    try{await replay(ctx,[r],p)}catch(e){
      if(e instanceof assert.AssertionError||e instanceof TypeError||e instanceof ReferenceError)throw e
      stats.failures[e.message]=(stats.failures[e.message]??0)+1
      continue
    }
    edits.add(r.text)
    panel.edit.push([save('short',s,r),save('long',combine(host,s,p),r)])
  }
  for(const v of pool.map(v=>[hash(v.row.text),v]).sort(([a],[b])=>a.localeCompare(b)).map(([,v])=>v)){
    if(panel.recall.length===limit)break
    const r=reads.get(v.label)
    if(!r)continue
    stats.attempts.recall++
    const p=await prior(hash(v.row.text),v)
    const seed=begin(v.row)
    const first=await gold(seed,v.row)
    const a=first.session
    let b=a
    // Replay the distractors after the relevant claim, preserving its source turn.
    for(const f of p.world.journal){
      const [,parent,role]=p.world.entities.find(([key])=>key===f.subject)
      const donor=pool.find(x=>x.key===parent+'/'+role&&x.fact.value===f.value&&x.fact.field===f.field)
      assert.ok(donor)
      const tx=request(runtime,b,sentences(donor.row.syntax),donor.row.text)
      for(const call of donor.output.translated)await tx.step(call)
      b=tx.finish().session
    }
    const items=[]
    for(const [k,s] of [['short',a],['long',b]]){
      const origin=await gold(s,r)
      assert.equal(origin.response,v.fact.value+'.')
      const tx=request(runtime,s,sentences(r.syntax),r.text)
      for(const call of origin.translated){
        wireTarget(lib.config,tx.enc,call)
        await tx.step(call)
      }
      assert.ok(tx.enc.features.length<=lib.config.positions)
      assert.equal(tx.finish().response,origin.response)
      items.push(save(k,s,r))
    }
    panel.recall.push(items)
  }
  for(const [type,sets] of Object.entries(panel)){
    assert.ok(sets.length)
    assert.ok(sets.every(([a,b])=>a.text===b.text&&a.wire_count<100&&b.wire_count>100))
    stats[type]={pairs:sets.length,texts:new Set(sets.map(([a])=>a.text)).size}
  }
  const raw=JSON.stringify(panel)
  writeFileSync(join(dir,'panel.json'),raw)
  console.log(JSON.stringify({...stats,sha256:hash(raw)}))
}finally{await lib.close()}
