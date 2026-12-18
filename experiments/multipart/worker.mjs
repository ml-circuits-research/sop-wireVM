// One CPU reader and the two real executor entry points. The frozen program
// must use the same public pointers on both menus at the same prefix.
import assert from 'node:assert/strict'
import {createInterface} from 'node:readline'
import {resources,digest,hash} from '../simulated_conversation/world.mjs'
import {request} from '../compare/inference.mjs'
import {expanded} from '../expanded/load.mjs'
import {expandedRequest} from '../expanded/request.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {program} from '../schema_tools/translate.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {context,parseProgram} from '../../browser/editor-vm.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {episode,propose} from './episodes.mjs'
import {verify} from './verify.mjs'

const ctx=await resources(),base=ctx.runtime,extra=expanded(base),cfg=extra.lib.config
assert.equal(base.lib.config.ops.length,67)
assert.equal(cfg.ops.length,96)
const flat=text=>text.replaceAll('\n',' ')
const cell=text=>text.replaceAll('%','%25').replaceAll('\n','%0A').replaceAll('\r','%0D')
const snapshot=(rt,s)=>flat(dump(rt.host,s))
const stamps={...ctx.stamps,operations:66,expanded:{operations:95,
  menu:hash([cfg.ops,cfg.slots,cfg.types,cfg.public]),
  schema:hash([extra.lib.profile,extra.lib.effects,extra.host.sessionProfile])}}
const origin=snapshot(base,start(initial([])))
const send=x=>console.log(JSON.stringify(x))
send(stamps)
const reads=new Map()
async function read(text){
  if(!reads.has(text))reads.set(text,await ctx.read(text))
  return reads.get(text)
}

function turn(rt,state,syntax,text){
  const config=rt.lib.config
  const tx=(rt===base?request:expandedRequest)(rt,state,sentences(syntax),text)
  const steps=[]
  return {
    steps,
    async run(type,args){
      const call={type:'tool.'+type,args}
      wireTarget(config,tx.enc,call)
      const at=tx.observations.length
      await tx.step(call)
      steps.push(call)
      return tx.observations.slice(at)
    },
    async replay(code){
      for(const c of parseProgram(code))await this.run(c.type.slice(5),c.args)
    },
    finish(){
      wireTarget(config,tx.enc,null)
      assert(tx.enc.features.length<=config.positions)
      return {...tx.finish(),calls:steps,observations:tx.observations,positions:tx.enc.features.length}
    }
  }
}

async function replay({sample,saved}){
  const rows=[],goals=episode(sample)
  let state=restore(base.host,origin),other=restore(extra.host,origin)
  if(saved)assert.equal(saved.length,goals.length)
  for(const [i,goal] of goals.entries()){
    const {text}=goal,before=snapshot(base,state)
    const memory=context(base.host,state)
    const publicCount=memory.length+state.current.select('frames.role').length
    const activeBoth=memory.some(w=>w.type==='dialog.claim')&&state.scene.objects.length>0
    const target=i===goals.length-1,donor=goal.donor
    let phase='reader',syntax='',calls=''
    try{
      const reading=saved?saved[i]:await read(text)
      syntax=flat(reading.syntax??'')
      if(!syntax)throw Error(reading.readerError||'No syntax')
      const circuit=syntax.replace(/ (?=@[A-Za-z0-9_.-]+ syntax\.)/gu,'\n')
      assert(ctx.validate(text,circuit))
      if(!saved)assert.equal(circuit,reading.syntax.trim())
      if(donor){
        assert.equal(donor.syntax,syntax)
        assert.equal(donor.before,before)
      }
      phase='native'
      const tx=turn(base,state,syntax,text)
      if(saved)await tx.replay(saved[i].calls)
      else if(donor)await tx.replay(donor.calls)
      else await propose(goal,sample.v,state,tx.run)
      calls=program(tx.steps)
      const result=tx.finish(),bytes=snapshot(base,result.session),after=restore(base.host,bytes)
      assert.equal(snapshot(base,state),before)
      assert.equal(snapshot(base,after),bytes)
      if(donor){
        assert.equal(calls,donor.calls)
        assert.equal(donor.after,bytes)
      }
      phase='semantics'
      const {visible,sourceTurns}=verify(base.host,state,after,result,goal,sample.v)
      phase='expanded'
      const alt=turn(extra,other,syntax,text)
      await alt.replay(calls)
      const rerun=alt.finish(),nextBytes=snapshot(extra,rerun.session),next=restore(extra.host,nextBytes)
      assert.equal(snapshot(extra,next),nextBytes)
      const second=verify(extra.host,other,next,rerun,goal,sample.v)
      // The 95-operation menu alone persists recent-topic metadata. Keep
      // these wires for its next turn and compare all shared wires by ID.
      const shared=s=>[...s.current].filter(w=>!['questions.topic','questions.argument'].includes(w.type))
        .map(serialize).sort()
      assert.deepEqual(shared(next),shared(after))
      assert.deepEqual(second.visible,visible)
      assert.equal(rerun.response,result.response)
      const row={example:target?'target':'context',turn:String(i),initial_world:i===0?origin:'',
        inherited:donor?.session??'',text,syntax,calls,expected:result.response,
        delivered:cell(visible.text),sources:cell(visible.sources.join('\n')),source_turns:sourceTurns.join(' '),
        before_sha256:digest(before),after_sha256:digest(bytes),positions:String(result.positions),
        expanded_positions:String(rerun.positions),expanded_after_sha256:digest(nextBytes),world_wires:String(publicCount),
        active_both:activeBoth?'1':'0',parts:String(visible.sources.length),facts:String(goal.write?.length??0),answers:String(sourceTurns.length),
        drawing:goal.edit?.action??'',greeting:goal.greet?'1':'0'}
      if(saved)for(const [k,v] of Object.entries(row))assert.equal(saved[i][k],v,k+' mismatch at replay')
      rows.push(row)
      state=after
      other=next
    }catch(e){
      if(saved)throw e
      return {fault:{turn:String(i),phase,text,syntax,calls,error:flat(e.message).slice(0,400),starting_world:before}}
    }
  }
  return {rows}
}
try{
  for await(const line of createInterface({input:process.stdin}))send(await replay(JSON.parse(line)))
}finally{await ctx.close()}
