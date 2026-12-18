// The pilot imports the 66-operation runtime and the same syntax reader as
// tools/read-problems.mjs. It does not define any transition or inference rule.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {program} from '../schema_tools/translate.mjs'
import {request} from '../compare/inference.mjs'
import {apiRequest} from '../api/engine.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {serialize} from '../../browser/editor-wires.mjs'

export const digest=value=>createHash('sha256').update(value).digest('hex')
export const hash=value=>digest(JSON.stringify(value))
export const lines=ws=>ws.map(serialize).join('\n')
export const directory=import.meta.dirname

export function scenarios(seed,count,design){
  if(design==='open'&&seed.startsWith('continue-'))
    return JSON.parse(execFileSync('python3',[resolve(directory,'continuation.py'),seed,String(count)],{maxBuffer:32*1024*1024}))
  return JSON.parse(execFileSync('python3',[resolve(directory,'goals.py'),seed,String(count),...(design&&design!=='recheck'?[design]:[])]))
}

export async function resources(){
  const nlu=resolve(process.env.SOPLANG_NLU_ROOT??'../soplang-nlu')
  process.env.SOP_NLU_ROOT=nlu
  const {createReader}=await import(resolve(nlu,'lib/reader.mjs'))
  const {rvss,installedModel}=await import(resolve(nlu,'strategies/rvss/index.mjs'))
  const {validateSyntax}=await import(resolve(nlu,'lib/syntax.mjs'))
  const {host,lib}=combined(catalog,{library:await library()})
  const config=lib.config
  assert.equal(config.ops.length,67)
  assert.equal(config.limit,12)
  const reader=await createReader({strategy:rvss,device:'cpu'})
  const runtime={host,lib,parse:decode}
  const stamps={
    schema:hash(lib.profile),catalog:digest(lines(config.public)),
    menu:hash([config.ops,config.slots,config.types,config.public]),
    library:digest(readFileSync('worlds/knowledge/build.json')),
    reader:'rvss', readerModel:hash(['model.pt','reading.json'].map(f=>digest(readFileSync(resolve(process.env.SOP_NLU_RVSS_MODEL??installedModel,f))))),
    nlu:execFileSync('git',['-C',nlu,'rev-parse','HEAD'],{encoding:'utf8'}).trim()
  }
  return {
    runtime,stamps,
    read:async text=>{
      const row=await reader.propose(text)
      const circuit=row.candidates?.[0]?.sop
      if(!circuit)return {syntax:'',readerError:row.error??'No valid circuit'}
      assert(validateSyntax(text,circuit).valid)
      return {syntax:circuit,readerError:''}
    },
    validate:(text,sop)=>validateSyntax(text,sop).valid,
    async close(){
      await reader.close()
      await lib.close?.()
    }
  }
}

export function initialWorld(runtime){
  return dump(runtime.host,start(initial([])))
}

export function restored(runtime,snapshot){
  const session=restore(runtime.host,snapshot)
  assert.equal(dump(runtime.host,session),snapshot)
  return session
}

export function signature({system,text}){
  return hash([system,text])
}

// Replay through the exact same policy boundary using a tape of selections.
// Rejected calls have to be rejected again with the same reason. We compare
// request hashes at each choice, including visible handles and error feedback.
export async function replay(ctx,before,turn,protocol,stopOnRepeatedRefusal=false){
  const {runtime}=ctx
  const state=restored(runtime,before)
  if(!turn.syntax){
    assert(turn.readerError && turn.trace.length===0 && turn.tape.length===0 && turn.error)
    return {after:before,events:[],publicContext:'',program:'',observations:[],positions:0}
  }
  assert(ctx.validate(turn.text,turn.syntax),'Syntax did not pass soplang-nlu validation')
  const reading=sentences(turn.syntax)
  let index=0
  const client={async wire(prompt){
    const decision=turn.tape[index++]
    assert.equal(signature(prompt),decision.hash,'Policy input changed')
    return {raw:decision.raw,usage:decision.usage}
  }}
  const result=await apiRequest(runtime,state,reading,turn.text,{client,capture:true,protocol,stopOnRepeatedRefusal})
  assert.equal(index,turn.tape.length)
  assert.deepEqual(structuredClone(result.trace),turn.trace)
  assert.equal(result.response,turn.response)
  assert.equal(result.error??'',turn.error)
  assert.equal(result.repaired,turn.repaired)
  assert.equal(dump(runtime.host,state),before)
  const after=dump(runtime.host,result.session)
  if(result.error)assert.equal(after,before)
  restored(runtime,after)
  const tx=request(runtime,state,reading,turn.text)
  const prefix=[],events=[]
  const publicContext=result.trace[0].before
  assert(publicContext)
  // Do not project a tentative transaction back into a fabricated saved state.
  // Each public context comes directly from the common executor's capture hook.
  let previous=publicContext
  for(const [j,step] of result.trace.entries()){
    const [action='',...out]=step.result
    const decision=turn.tape[j]
    const last=j===result.trace.length-1
    const stop=step.raw.trim()==='STOP'
    assert.equal(step.raw,decision.raw)
    assert.equal(step.before,previous)
    assert.equal(step.after,[step.before,...step.result].join('\n'))
    if(step.error||stop)assert.equal(step.after,step.before)
    if(stop&&!step.error)assert(last&&!result.error)
    if(last&&!result.error)assert(stop&&!step.error)
    const transaction=last?(result.error?'rollback':'commit'):'open'
    events.push({before:step.before,after:step.after,prefix:prefix.join('\n'),raw:step.raw,
      action,error:step.error??'',result:out.join('\n'),stop,prompt:decision.hash,usage:step.usage,
      afterRejection:j>0&&!!result.trace[j-1].error,transaction})
    if(action){
      prefix.push(...step.result)
      await tx.step(step.call)
      assert.deepEqual(tx.observations.map(serialize),prefix)
    }
    previous=step.after
  }
  return {after,events,publicContext,
    program:result.error?'':program(result.calls),
    observations:result.error?[]:result.observations,
    positions:tx.enc.features.length}
}
