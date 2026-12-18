// One CPU reader, current JavaScript executor, no inference or network.
import assert from 'node:assert/strict'
import {createInterface} from 'node:readline'
import {resources,digest,hash} from '../../simulated_conversation/world.mjs'
import {expanded} from '../../expanded/load.mjs'
import {expandedRequest} from '../../expanded/request.mjs'
import {sentences} from '../../schema_tools/load.mjs'
import {dump,restore} from '../../../browser/editor-state.mjs'
import {parseProgram,context} from '../../../browser/editor-vm.mjs'
import {confirmModelReset} from '../../compare/ui/reset-consent.mjs'
import {openQuestions,questionState} from '../provider.mjs'
import {cases} from '../cases.mjs'
import {plan} from './plans.mjs'
import {verify,removals} from './effects.mjs'

const fold=x=>x.toLowerCase().replace(/[^a-z0-9]/gu,'')
const held=new Set(cases.flatMap(c=>c.turns.map(t=>fold(t.text))))
const ctx=await resources(),runtime=expanded(ctx.runtime)
const {host,lib}=runtime,c=lib.config
assert.equal(c.ops.length,96)
const stamps={...ctx.stamps,schema:hash([lib.profile,lib.effects,host.sessionProfile]),
  catalog:hash(c.public),menu:hash([c.ops,c.slots,c.types,c.public]),operations:c.ops.length-1}
const flat=s=>s.replaceAll('\n',' ')
const snapshot=s=>flat(dump(host,s))
const reopen=bytes=>questionState(runtime,restore(host,bytes))
const send=data=>console.log(JSON.stringify(data))
const cache=new Map()
send(stamps)

async function review({sample,saved}){
  const {initial,programs}=plan(sample)
  const rows=[],effects=[],origin=snapshot(initial)
  if(saved){
    assert.equal(saved.length,programs.length)
    assert.equal(saved[0].initial_world,origin)
  }
  let s=reopen(origin)
  for(const [turn,calls] of programs.entries()){
    const text=sample.texts[turn],key=sample.steps[turn]
    assert(!held.has(fold(text)),'Evaluation probe in generated data')
    const before=snapshot(s)
    let phase='reader',syntax='',response=''
    try{
      if(!saved&&!cache.has(text))cache.set(text,await ctx.read(text))
      const reading=saved?saved[turn]:cache.get(text)
      syntax=flat(reading.syntax??'')
      if(!syntax)throw Error(reading.readerError||'No syntax')
      const circuit=syntax.replace(/ (?=@[A-Za-z0-9_.-]+ syntax\.)/gu,'\n')
      if(!saved)assert.equal(circuit,reading.syntax.trim())
      assert(ctx.validate(text,circuit),'Syntax validation failed')
      phase='execution'
      const approved=removals(s,key,sample.values)
      const tx=expandedRequest({...runtime,approvedDelete:approved.length>0},s,sentences(syntax),text)
      const previous=[...context(host,s),...openQuestions(runtime,s),...s.current.select('frames.role')]
      assert(previous.every(w=>tx.enc.handles.includes(w.id)))
      assert.equal(previous.length,new Set(previous.map(w=>w.id)).size)
      for(const call of parseProgram(calls))await tx.step(call)
      const proposed=tx.finish()
      // Deliberately invalid actions stay in private rejection checks only.
      if(key==='confirm'){
        const unapproved=expandedRequest(runtime,s,sentences(syntax),text)
        await assert.rejects(unapproved.step(proposed.calls[0]),/approval/i)
        assert.throws(()=>unapproved.finish())
      }
      phase='consent'
      let checked=false
      if(approved.length){
        const refused=await confirmModelReset(s,proposed,async()=>false)
        assert(refused.cancelled && !refused.changed && refused.session===s)
      }
      const r=await confirmModelReset(s,proposed,async(n,action,names)=>{
        checked=true
        const targets=approved.map(id=>s.scene.objects.find(o=>o.id===id).label+' ['+id+']')
        return n===approved.length&&n>0&&JSON.stringify(names)===JSON.stringify(targets)&&
          action===(key==='confirm'?'tool.question-confirm':'tool.draw-delete')
      })
      if(r.error)throw Error(r.error)
      assert.equal(checked,approved.length>0)
      response=r.response
      phase='roundtrip'
      const bytes=snapshot(r.session),after=reopen(bytes)
      assert.equal(snapshot(after),bytes)
      assert.equal(snapshot(s),before)
      phase='effect'
      const audit=verify(runtime,s,after,r,key,sample.values)
      if(key==='erase'||key==='rename'){
        const stale=after.current.select('questions.issue',{status:'stale'})[0]
        const retry=expandedRequest(runtime,after,sentences(syntax),text)
        assert(!retry.enc.handles.includes(stale.id))
        await assert.rejects(retry.step({type:'tool.question-pick',
          args:{question:stale.id,choice:stale.id+'.c0'}}))
        assert.throws(()=>retry.finish())
        assert.equal(snapshot(after),bytes)
      }
      effects.push({...audit,prior:previous.length,mixed:previous.some(w=>w.type==='dialog.claim')&&s.scene.objects.length>0})
      const row={turn:String(turn),initial_world:turn===0?origin:'',text,syntax,calls,
        expected:r.response,before_sha256:digest(before),after_sha256:digest(bytes),
        positions:String(tx.enc.features.length),approved_ids:approved.join(' ')}
      if(saved)assert.deepEqual(row,Object.fromEntries(Object.keys(row).map(k=>[k,saved[turn][k]])))
      rows.push(row)
      s=after
    }catch(error){
      if(saved)throw error
      return {fault:{turn,text,syntax,calls,phase,error:flat(error.message).slice(0,600),
        starting_world:before,response:flat(response)}}
    }
  }
  assert.equal(effects.at(-1).open,0,'Unfinished reference session')
  return {rows,effects}
}
try{
  for await(const line of createInterface({input:process.stdin}))send(await review(JSON.parse(line)))
}finally{await ctx.close()}
