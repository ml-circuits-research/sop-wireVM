import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtempSync} from 'node:fs'
import {join} from 'node:path'
import {tmpdir} from 'node:os'
import {resources,scenarios,restored,lines} from './world.mjs'
import {session,specification} from './run.mjs'
import {verify} from './curate.mjs'
import {tables,pack} from './export.mjs'
import {memoryTeacherProtocol} from '../api/single.mjs'
import {context} from '../../browser/editor-vm.mjs'

test('inherit a real training session, replay from scratch, hide transcript and reject damaged lineage',async()=>{
  const ctx=await resources()
  try{
    const args={design:'open',seed:'continue-2-0',limit:1,protocol:memoryTeacherProtocol}
    const cfg=specification(ctx,args), [goal]=scenarios(args.seed,1,args.design)
    const dir=mkdtempSync(join(tmpdir(),'wirevm-continue-'))
    const usage={requests:1,inputTokens:2,outputTokens:1,usd:0}
    const human={async message(prompt){
      assert.equal(prompt.system,cfg.prompts.human)
      const h=JSON.parse(prompt.text).conversation
      assert(h.length===goal.prior.length&&h.length>=10)
      assert.equal(h[0].you,goal.prior[0].text)
      return {text:'What is on the board?',usage}
    }}
    const assistant={async wire(prompt){
      assert(!prompt.text.includes(goal.prior[0].text))
      assert(!prompt.text.includes('Previous turns'))
      return {raw:'@t1 tool.draw-inventory revision=$rev\nSTOP',usage}
    }}
    const row=await session(ctx,cfg,goal,dir,{human,assistant})
    assert.equal(row.turns[0].error,'')
    const state=restored(ctx.runtime,row.turns[0].before)
    assert.equal(state.index,goal.prior.length*2)
    assert(context(ctx.runtime.host,state).length>2)
    assert.deepEqual(await session(ctx,cfg,goal,dir),row)
    const stopped=mkdtempSync(join(tmpdir(),'wirevm-stopped-'))
    const interrupted={...cfg,limit:2}
    let replies=0
    const player={message(prompt){
      if(replies++)throw Error('offline')
      return human.message(prompt)
    }}
    await assert.rejects(session(ctx,interrupted,goal,stopped,{human:player,assistant}),/offline/)
    await assert.rejects(session(ctx,interrupted,goal,stopped),/Incomplete session/)
    const partial=await session(ctx,interrupted,goal,stopped,null,true)
    assert.equal(partial.summary.reason,'budget-checkpoint')
    assert.equal(partial.turns.length,1)
    assert.equal(partial.turns[0].after,row.turns[0].after)
    await assert.rejects(session(ctx,{...cfg,design:'transfer'},goal,stopped,null,true))
    await assert.rejects(session(ctx,cfg,goal,stopped,{human,assistant},true))
    const data=tables(cfg,[row])
    data.catalog=lines(ctx.runtime.lib.config.public).split('\n').map((sop,position)=>({position,sop}))
    const edition={...cfg,purpose:'training',criterion:'any-commit',retained:{sessions:1,turns:1,decisions:2}}
    assert.equal(pack(join(dir,'export'),edition,data).parts,7)
    const string=r=>Object.fromEntries(Object.entries(r).map(([k,v])=>[k,String(v)]))
    const attempts=data.steps.map((s,i)=>string({...s,...data.contexts[i]}))
    const batch={edition:{...cfg,criterion:'any-commit',purpose:'training'},objectives:data.objectives.map(string),
      turns:[{row:string(data.turns[0]),attempts}],prior:structuredClone(goal.prior)}
    const [checked]=await verify(ctx,batch)
    assert.equal(checked.turn,goal.prior.length)
    batch.prior[0].after='different'
    await assert.rejects(verify(ctx,batch),/Inherited world changed/)
    await assert.rejects(verify(ctx,{...batch,prior:[]}),/prefix/)
  }finally{await ctx.close()}
})
