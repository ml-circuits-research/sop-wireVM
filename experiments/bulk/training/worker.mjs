// A single local CPU reader and one 95-operation JS executor for the run.
import assert from 'node:assert/strict'
import {createInterface} from 'node:readline'
import {resources,digest,hash} from '../../simulated_conversation/world.mjs'
import {expanded} from '../../expanded/load.mjs'
import {expandedRequest} from '../../expanded/request.mjs'
import {sentences} from '../../schema_tools/load.mjs'
import {dump,restore} from '../../../browser/editor-state.mjs'
import {parseProgram} from '../../../browser/editor-vm.mjs'
import {confirmModelReset} from '../../compare/ui/reset-consent.mjs'
import {scene} from './scenes.mjs'
import {verify} from './verify.mjs'

const ctx=await resources()
const runtime=expanded(ctx.runtime)
const {host,lib}=runtime,c=lib.config
assert.equal(c.ops.length,96)
const stamps={...ctx.stamps,schema:hash([lib.profile,lib.effects,host.sessionProfile]),
  catalog:hash(c.public),menu:hash([c.ops,c.slots,c.types,c.public]),operations:c.ops.length-1}
const flat=s=>s.replaceAll('\n',' ')
const snapshot=s=>flat(dump(host,s))
const send=data=>console.log(JSON.stringify(data))
send(stamps)

async function review({sample,saved}){
  const {initial,plan}=scene(host,sample)
  assert.equal(sample.texts.length,plan.length)
  const rows=[],origin=snapshot(initial)
  if(saved){
    assert.equal(saved.length,plan.length)
    assert.equal(saved[0].initial_world,origin)
  }
  let s=restore(host,origin)
  for(const [turn,{calls,goal}] of plan.entries()){
    const text=sample.texts[turn]
    const before=snapshot(s)
    let phase='reader',syntax='',response=''
    try{
      const reading=saved?saved[turn]:await ctx.read(text)
      syntax=flat(reading.syntax??'')
      if(!syntax)throw Error(reading.readerError||'No syntax')
      // soplang-nlu validates one SOP wire per physical line. Verify that
      // the CSV representation recovers the exact reader circuit.
      const circuit=syntax.replace(/ (?=@[A-Za-z0-9_.-]+ syntax\.)/gu,'\n')
      if(!saved)assert.equal(circuit,reading.syntax.trim())
      assert(ctx.validate(text,circuit),'Syntax validation failed')
      phase='execution'
      const tx=expandedRequest(runtime,s,sentences(syntax),text)
      for(const call of parseProgram(calls))await tx.step(call)
      const proposed=tx.finish()
      phase='consent'
      // Simulated consent is fixed by the private fixture before execution.
      const approved=goal.remove??[]
      const r=await confirmModelReset(s,proposed,async(n,action,names)=>
        n===approved.length&&action==='tool.draw-many-delete'&&approved.every(id=>names.some(name=>name.endsWith('['+id+']'))))
      if(r.error)throw Error(r.error)
      response=r.response
      phase='roundtrip'
      const bytes=snapshot(r.session),after=restore(host,bytes)
      assert.equal(snapshot(after),bytes)
      assert.equal(snapshot(s),before)
      phase='effect'
      verify(s,after,r,goal)
      const row={turn:String(turn),initial_world:turn===0?origin:'',text,syntax,calls,
        expected:r.response,before_sha256:digest(before),after_sha256:digest(bytes),
        positions:String(tx.enc.features.length),approved_ids:approved.join(' ')}
      if(saved)for(const [k,v] of Object.entries(row))assert.equal(saved[turn][k],v,k+' changed at replay')
      rows.push(row)
      s=after
    }catch(error){
      if(saved)throw error
      return {fault:{turn,text,syntax,calls,phase,error:flat(error.message).slice(0,600),
        starting_world:before,response:flat(response)}}
    }
  }
  return {rows}
}
try{
  for await(const line of createInterface({input:process.stdin}))send(await review(JSON.parse(line)))
}finally{await ctx.close()}
