// Offline actors, real reader and transactions. No provider or training step.
import assert from 'node:assert/strict'
import test from 'node:test'
import {mkdtempSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {resources,lines,replay} from './world.mjs'
import {session,specification,privatePrompt} from './run.mjs'
import {publicPrefixProtocol,teacherStopProtocol as protocol,memoryTeacherProtocol,wirePolicy} from '../api/single.mjs'
import {tables,pack} from './export.mjs'
import {verify} from './curate.mjs'

const ctx=await resources()
test.after(()=>ctx.close())
const options={design:'open',seed:'open-0',limit:1,protocol,assistant:'openai:openai-terra:gpt-6.1-terra'}
const config=specification(ctx,options)
const goal={family:'open-mixed',style:JSON.stringify({topic:'private topic',interests:'mixed'}),
  nodes:[],entities:[],arrows:[],questions:[]}
const add='@t1 tool.draw-node name=$literal.Ion'
const stop='\nSTOP'
const usage={requests:1,inputTokens:7,outputTokens:3,usd:0.001}
const scratch=()=>mkdtempSync(join(tmpdir(),'wirevm-teacher-stop-'))
async function run(replies,text='Add Ion.',cfg=config){
  const dir=scratch(),prompts=[]
  const human={message:async()=>({text,usage})}
  const assistant={async wire(prompt){
    assert(!prompt.suppliedStop,'Local STOP reached the provider')
    assert.equal(prompt.system,wirePolicy(ctx.runtime,cfg.protocol))
    assert(!prompt.text.includes('private topic'))
    prompts.push(prompt.text)
    assert(replies.length,'Unexpected provider request')
    return {raw:replies.shift(),usage}
  }}
  const row=await session(ctx,cfg,goal,dir,{human,assistant})
  assert.equal(replies.length,0)
  assert.deepEqual(await session(ctx,cfg,goal,dir),row)
  return {row,turn:row.turns[0],prompts}
}

test('conditional stop is restricted to explicit open training',async()=>{
  for(const bad of [{seed:'pilot'},{design:'transfer'},{design:'soda'},{design:undefined}])
    assert.throws(()=>specification(ctx,{...options,...bad}),/open training/)
  const cfg=specification(ctx,{...options,protocol:publicPrefixProtocol})
  const {turn}=await run([add+stop,add,'STOP'],'Add Ion.',cfg)
  assert.match(turn.events[0].error,/Expected one SOP wire/)
  assert(turn.repaired)
  assert.equal(turn.events[2].usage.requests,1)
})

test('separate action and STOP on tape keep provenance through archive and curation',async()=>{
  const raw=add+stop
  const {row,turn,prompts}=await run([raw])
  assert.equal(prompts.length,1)
  assert.equal(row.summary.decisions,2)
  assert.deepEqual([row.summary.assistant.requests,row.summary.assistant.usd],[1,usage.usd])
  assert.equal(row.summary.unique.usd,usage.usd*2) // one human and one teacher
  const [first,last]=turn.events
  assert.equal(first.raw,raw)
  assert.equal(first.transaction,'open')
  assert.match(first.result,/draw.node/)
  assert.equal(last.before,first.after)
  assert.equal(last.before,last.after)
  assert.match(last.before,/draw.node/)
  assert.equal(last.raw,'STOP')
  assert.equal(last.transaction,'commit')
  assert.equal(last.usage.requests,0)
  assert.equal(last.usage.usd,0)
  assert.notEqual(first.prompt,last.prompt)
  assert.notEqual(turn.before,turn.after)
  const edition={...config,purpose:'training',criterion:'any-commit',retained:{sessions:1,turns:1,decisions:2}}
  const data=tables(config,[row])
  data.catalog=lines(ctx.runtime.lib.config.public).split('\n').map((sop,position)=>({position,sop}))
  assert.equal(pack(scratch(),edition,data).parts,7)
  const string=r=>Object.fromEntries(Object.entries(r).map(([k,v])=>[k,String(v)]))
  const attempts=data.steps.map((s,i)=>string({...s,...data.contexts[i]}))
  const [checked]=await verify(ctx,{edition,objectives:data.objectives.map(string),
    turns:[{row:string(data.turns[0]),attempts}]})
  assert.equal(checked.decisions.length,2)
  for(const patch of [{raw:add},{usage:{...last.usage,requests:1}}]){
    const changed=structuredClone(turn)
    Object.assign(changed.tape[1],patch)
    await assert.rejects(replay(ctx,turn.before,changed,protocol,true),/supplied STOP/)
  }
})

test('a refused offer discards its STOP, and an ordinary wire still requires another decision',async()=>{
  const refused='@t1 tool.draw-copy target=$obj1'+stop
  const {turn,prompts}=await run([refused,add,'STOP'])
  assert.equal(prompts.length,3)
  assert.equal(turn.events[0].raw,refused)
  assert.match(prompts[1],/Unreachable pointer/)
  assert.match(prompts[2],/draw.node/)
  assert.equal(turn.events[1].afterRejection,true)
  assert.equal(turn.events[2].usage.requests,1)
  assert(turn.repaired)
})

test('multiple wires cannot execute and a premature supplied STOP goes through normal refusal and repair',async()=>{
  const invalid=add+'\n@t2 tool.draw-copy target=$obj1'+stop
  const {turn}=await run([invalid,add+stop])
  assert.equal(turn.events[0].before,turn.events[0].after)
  assert.equal(turn.events[0].action,'')
  assert.equal(turn.program,add)
  const {turn:k,prompts}=await run([
    '@t1 tool.knowledge-find query=$literal.cats source=$knowledge.general'+stop,
    '@t2 tool.knowledge-get batch=$batch.t1 field=$kb.legs direction=$direction.value'+stop
  ],'How many legs do cats have?')
  assert(k.events[1].stop&&k.events[1].error)
  assert.match(prompts[1],/Rejected "STOP"/)
  assert.match(prompts[1],/knowledge.fact/)
  assert(k.repaired)
  assert.match(k.response,/^4 \[hand-core 1\]/)
  assert.deepEqual(k.events.map(e=>e.usage.requests),[1,0,1,0])
})

test('memory exchanges change only the simulated human and replay from the same public request',async()=>{
  const memory=specification(ctx,{...options,memory:true})
  assert.equal(memory.promptDigest.assistant,config.promptDigest.assistant)
  assert.notEqual(memory.promptDigest.human,config.promptDigest.human)
  assert.equal(memory.prompts.human,privatePrompt(goal,[],1,'open',{},true).system)
  assert.equal(config.prompts.human,privatePrompt(goal,[],1,'open',{}).system)
  assert.throws(()=>specification(ctx,{...options,design:'transfer',protocol:publicPrefixProtocol,memory:true}),/open training/)
  const base=await run([add+stop])
  const extra=await run([add+stop],'Add Ion.',memory)
  assert.deepEqual(extra.prompts,base.prompts)
  assert.equal(extra.turn.after,base.turn.after)
})

test('a simulation teacher can preserve a fact and draw within one request',async()=>{
  const memory=specification(ctx,{...options,protocol:memoryTeacherProtocol,memory:true})
  const control=specification(ctx,{...options,memory:true})
  assert.equal(memory.promptDigest.human,control.promptDigest.human)
  assert.notEqual(memory.promptDigest.assistant,control.promptDigest.assistant)
  assert(!wirePolicy(ctx.runtime).includes('notebook'))
  assert(!wirePolicy(ctx.runtime,protocol).includes('notebook'))
  assert.throws(()=>specification(ctx,{...options,design:'transfer',protocol:memoryTeacherProtocol}),/open training/)
  const {turn,prompts}=await run([
    '@t1 tool.frame-set subject=$party.user field=$field.city act=$act.write value=$literal.London',
    '@t2 tool.draw-shape shape=$literal.circle'+stop
  ],'I live in London. Draw a circle.',memory)
  assert.equal(prompts.length,2)
  assert.match(prompts[1],/dialog.finding/)
  assert.match(turn.after,/dialog.claim .*value="London"/)
  assert.match(turn.after,/draw.node /)
  assert.doesNotMatch(turn.before,/dialog.claim |draw.node /)
  await assert.rejects(replay(ctx,turn.before,turn,protocol,true),/Policy input changed/)
})
