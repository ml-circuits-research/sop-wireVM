// Use the exact typed 66-operation policy boundary, including the spelling
// table and pointer checks. Only the current text and public world go to wire().
import assert from 'node:assert/strict'
import {apiRequest} from '../api/engine.mjs'
import {currentProtocol} from '../api/single.mjs'
import {initialWorld,replay,restored,signature} from '../simulated_conversation/world.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {sop} from './panel.mjs'

export function fixtureClient(steps) {
  const tape=[...sop(steps),'STOP']
  return {async wire({text}){
    const next=text.match(/Next (@t[0-9]+) or STOP$/)?.[1]
    const raw=tape.shift()??'STOP'
    return {raw:next?raw.replace(/^@t[0-9]+/,next):raw,usage:{}}
  }}
}

// Record a local decision tape and independently execute it again from SOP.
// All accepted prefixes must match, including prefixes later rolled back.
export async function execute(ctx,before,text,client) {
  const {runtime}=ctx
  const {syntax,readerError}=await ctx.read(text)
  assert(!readerError&&syntax,'soplang-nlu did not read '+text)
  const state=restored(runtime,before)
  const tape=[]
  const policy={async wire(prompt) {
    const {raw,usage}=await client.wire(prompt)
    tape.push({hash:signature(prompt),raw,usage})
    return {raw,usage}
  }}
  const answer=await apiRequest(runtime,state,sentences(syntax),text,
    {client:policy,capture:true,stopOnRepeatedRefusal:true,protocol:currentProtocol})
  const after=dump(runtime.host,answer.session)
  const turn={text,syntax,readerError,tape,trace:structuredClone(answer.trace),error:answer.error??'',repaired:answer.repaired,
    response:answer.response,before,after,usage:answer.usage}
  const check=await replay(ctx,before,turn,currentProtocol,true)
  assert.equal(check.after,after)
  return {turn,state:restored(runtime,after),observations:check.observations}
}

export async function prepare(ctx,collection) {
  const before=initialWorld(ctx.runtime)
  const memo=new Map()
  const controls=[]
  for(const probe of collection){
    let parent=before
    for(const item of probe.setup){
      const key=JSON.stringify([parent,item])
      if(!memo.has(key)){
        const {turn}=await execute(ctx,parent,item.text,fixtureClient(item.steps))
        assert.equal(turn.error,'','Invalid setup '+item.text+': '+turn.error)
        assert(!turn.repaired,'A setup needed repair')
        memo.set(key,turn.after)
      }
      parent=memo.get(key)
    }
    const witness=await execute(ctx,parent,probe.query.text,fixtureClient(probe.query.steps))
    controls.push({probe,before:restored(ctx.runtime,parent),witness})
  }
  return controls
}
