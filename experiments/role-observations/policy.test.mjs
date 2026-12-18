import assert from 'node:assert/strict'
import {after,test} from 'node:test'
import {execFileSync} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {referencePolicy} from './reference-policy.mjs'
import {nativeRuntime,editionOptions,description,encodeBatch} from './replay.mjs'
import {initRuntime,home,hash} from '../api-diagnostic/runtime.mjs'
import {constantFeatures} from '../../browser/editor-encoder.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {get,serialize} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {space} from '../references/space.mjs'
import {messages} from '../references/propagation.mjs'

const here=import.meta.dirname
const options={maxBuffer:32*1024*1024,encoding:'utf8'}
const sample=execFileSync('python3',['-B',resolve(here,'sample.py')],options)
const groups=JSON.parse(sample)
const native=await nativeRuntime()
const {runtime:staged,begin,files}=await initRuntime()
after(async()=>{await native.lib.close();await staged.lib.close()})
const control=await referencePolicy(native,editionOptions('control'))
const opts=editionOptions('roles')
const train=await referencePolicy(native,opts)
const browser=await referencePolicy(staged,opts)
const config=browser.runtime.lib.config
const marker=w=>['frames.role-source','frames.role-match'].includes(w.type)
const digest=x=>hash(JSON.stringify(x))
const position=space(config)
const constants=constantFeatures(config)
const size=constants.length

test('unchanged stamps and actions, isolated layout and reference weights',async()=>{
  assert.deepEqual(train.version,browser.version)
  assert.deepEqual(train.stamps,control.stamps)
  assert.deepEqual(description(train),description(browser))
  assert.notEqual(train.version.dataset,control.version.dataset)
  assert.notEqual(train.version.profile,train.stamps[0])
  assert.equal(config.ops.length,67)
  assert.equal(staged.lib.config.dataset,control.version.dataset)
  assert(!native.lib.roleDigest&&!staged.lib.roleDigest)
  const old=control.runtime.lib.config
  assert.deepEqual(config.ops,old.ops)
  assert.deepEqual(config.types,old.types)
  assert.deepEqual(config.slots,old.slots)
  assert.deepEqual(config.public,old.public)
  for(const [i,op] of config.domain.entries())for(const [k,d] of op.entries())
    assert.deepEqual(d,[...old.domain[i][k],false,false])
  const file=name=>{
    const b=readFileSync(resolve(home,'preview/build',name))
    assert.equal(hash(b),files[name])
    return Uint8Array.from(b).buffer
  }
  const kernel=file('kernels.wasm')
  for(const family of ['toolVSS','wireVSS']){
    const archive=file('typed-'+family+'.zip')
    await assert.rejects(()=>browser.load(archive,kernel),/Incompatible editor catalog/)
    assert.equal((await control.load(archive,kernel)).mode,family)
  }
  await assert.rejects(()=>referencePolicy(staged,{...opts,packDigest:'0'.repeat(64)}),/digest mismatch/)
  await assert.rejects(()=>referencePolicy(staged,{...opts,sourceMenu:'0'.repeat(64)}),/source menu/)
})

function effect(host,tx,outcome){
  return digest([dump(host,outcome.session),outcome.response,outcome.svg,
    tx.observations.map(serialize),tx.markers.filter(w=>!marker(w)).map(serialize)])
}
function decode(label){
  const b=Buffer.from(label,'base64')
  const feature=[]
  for(let i=1;i<b.length;i+=12)feature.push([0,4,8].map(offset=>b.readUInt32LE(i+offset)))
  return {type:b[0],feature}
}
function graph(prefix,markers){
  const rows=[...constants,...prefix.features].map(position)
  for(const [i,row] of rows.entries()){
    if(row.self!=null)assert.equal(row.self,i)
    for(const [to] of row.edges)assert(to<rows.length&&prefix.handles[to])
  }
  if(!markers)return
  const match=markers.find(w=>w.type==='frames.role-match')
  if(!match)return false
  const at=id=>prefix.handles.indexOf(id)
  const literal=at(get(match,'value')),category=at(get(match,'category')),source=at(get(match,'source'))
  assert(literal>=size&&source>=size&&category>=0&&category<size)
  assert.deepEqual(rows[at(match.id)].edges.map(e=>e[0]),[literal,category,source])
  // Single scalar at a declared category. One hop reaches the observation,
  // two reach its literal via the actual role graph. No learned values here.
  const inputs=rows.map(({edges},i)=>({edges,x:Float32Array.of(Number(i===category))}))
  const roles=new Map(inputs.flatMap(w=>w.edges.map(([,k])=>[k,k])))
  const unit=Float32Array.of(1)
  const weights=k=>{assert(k>=2);return unit}
  const first=messages(inputs,roles,weights,1),second=messages(inputs,roles,weights,2)
  assert(first.get(at(match.id))[0]>0)
  assert.equal(first.get(literal)[0],0)
  assert(second.get(literal)[0]>0)
  return true
}

test('frozen encoder parity, fresh staged inference from each visible prefix and identical outcomes',async()=>{
  const nativeRows=execFileSync(process.execPath,['--v8-pool-size=1',resolve(here,'../compare/encode.mjs'),'typed'],
    {...options,input:'null\n'+sample}).trim().split('\n')
  assert.equal(nativeRows.length,2)
  const baseline=[]
  const original=await encodeBatch(control,groups,({tx,outcome,calls})=>{
    baseline.push([effect(native.host,tx,outcome),calls])
  })
  assert.equal(digest(description(control)),hash(nativeRows[0]))
  assert.equal(digest(original),hash(nativeRows[1]))
  const encoded=await encodeBatch(train,groups)
  assert.equal(encoded.digest,original.digest)
  assert.deepEqual(encoded.parts,original.parts)
  assert.deepEqual(encoded.language.map(x=>x[1]),original.language.map(x=>x[1]))
  assert.equal(encoded.gold.length,original.gold.length)
  const bank=encoded.bank.map(decode)
  const counts={sessions:groups.length,context:0,targets:0,decisions:0,marked:0,matches:0,
    sourced:0,ambiguous:0,twoHopChecks:0,maxPositions:0}
  let item=0,step=0,flat=0,turn=0
  for(const group of groups){
    let state=begin(group[0])
    for(const row of group){
      const [expected,calls]=baseline[turn++]
      const session=browser.open(state,sentences(row.syntax),row.text)
      const {enc,markers}=session
      const extra=markers.filter(marker)
      if(extra.length)counts.marked++
      const values=extra.filter(w=>w.type==='frames.role-match').map(w=>get(w,'value'))
      counts.matches+=values.length
      counts.sourced+=extra.length-values.length
      if(new Set(values).size<values.length)counts.ambiguous++
      if(graph(enc,markers))counts.twoHopChecks++
      const emit=row.example!=='context'
      let cursor=0
      // Forced replay stub, no prediction or accuracy claim. Verify the exact
      // bank prefix and legal pointers before allowing the next choice.
      const model={begin:()=>prefix=>{
        const call=calls[cursor++]??null
        if(emit){
          const target=encoded.gold[step]
          assert.deepEqual(target,[item,...wireTarget(config,prefix,call)])
          const [,end,op,...args]=target
          assert.equal(end,prefix.features.length-1)
          const ids=encoded.wires.slice(flat,flat+end+1).map(id=>bank[id])
          assert.deepEqual(ids.map(x=>x.feature),prefix.features)
          assert.deepEqual(ids.map(x=>x.type),prefix.types.slice(size))
          for(const [k,id] of args.entries()){
            if(id===-1)continue
            assert(id>=0&&id<size+end&&config.domain[op][k][prefix.types[id]])
            assert.equal(prefix.handles[id],call.args[config.slots[op][k]])
          }
          assert.equal(end,original.gold[step][1]+extra.length)
          assert.equal(op,original.gold[step][2])
          step++
        }
        graph(prefix)
        return call
      }}
      const actual=await session.predict(model)
      assert(!actual.error,actual.error)
      assert.equal(cursor,calls.length+1)
      assert.equal(effect(staged.host,session,actual),expected)
      if(emit){
        assert.equal(session.board,encoded.language[item][0])
        assert.equal(encoded.lens[item],enc.features.length)
        assert.equal(encoded.lens[item],original.lens[item]+extra.length)
        counts.maxPositions=Math.max(counts.maxPositions,encoded.lens[item])
        flat+=encoded.lens[item++]
      }else counts.context++
      state=restore(staged.host,dump(staged.host,actual.session))
    }
  }
  assert.equal(flat,encoded.wires.length)
  assert.equal(item,encoded.lens.length)
  assert.equal(step,encoded.gold.length)
  counts.targets=item
  counts.decisions=step
  assert.equal(counts.matches,counts.sourced)
  assert.equal(counts.twoHopChecks,counts.marked)
  assert(counts.marked&&counts.context&&counts.ambiguous)
  console.log(JSON.stringify({counts,version:browser.version,controlDigest:digest(original),
    replayDigest:digest(encoded),programDigest:encoded.digest}))
})

test('a different legal choice changes only the next prefix',async()=>{
  const row=groups.find(g=>g[0].module==='identity')[0]
  const readings=sentences(row.syntax)
  const tx=()=>browser.open(begin(row),readings,row.text)
  const a=tx(),b=tx()
  const {parseProgram}=await import('../../browser/editor-vm.mjs')
  const [action]=parseProgram(row.calls)
  const alternate=structuredClone(action)
  alternate.args.kind=config.public.find(w=>w.type==='dialog.category'&&get(w,'fresh')==='true'&&
    get(w,'name')===get(config.public.find(u=>u.id===action.args.kind),'name')).id
  assert.notEqual(action.args.kind,alternate.args.kind)
  assert.deepEqual(a.markers,b.markers)
  assert.deepEqual(a.enc.features,b.enc.features)
  const n=a.enc.features.length
  const digestBefore=digest(a.enc.features)
  for(const [request,call] of [[a,action],[b,alternate]]){
    wireTarget(config,request.enc,call)
    await request.step(call)
    assert.equal(digest(request.enc.features.slice(0,n)),digestBefore)
    graph(request.enc)
  }
  assert.notDeepEqual(a.enc.features,b.enc.features)
})
