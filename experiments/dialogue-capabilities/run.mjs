// Default is a real executor test with no paid transport. External artifacts
// stay under the explicitly provided directory, outside this repository.
import assert from 'node:assert/strict'
import {existsSync,realpathSync} from 'node:fs'
import {join,sep} from 'node:path'
import {parseArgs} from 'node:util'
import {resources,replay,restored,hash} from '../simulated_conversation/world.mjs'
import {sumUsage,save,read} from '../simulated_conversation/run.mjs'
import {singleWireClient,wirePolicy,currentProtocol} from '../api/single.mjs'
import {pworkerClient} from '../api/engine.mjs'
import {exchange} from '../api-diagnostic/store.mjs'
import {panel} from './panel.mjs'
import {prepare,execute} from './executor.mjs'
import {controls} from './checks.mjs'
import {assess} from './assess.mjs'

const {values:args}=parseArgs({options:{paid:{type:'boolean'},job:{type:'string'},
  replay:{type:'boolean'},root:{type:'string'},assistant:{type:'string',default:'openai:openai-terra:gpt-6.1-terra'}}})
const [provider,upstream,model,...extra]=args.assistant.split(':')
assert((provider==='anthropic'||provider==='openai')&&upstream&&model&&!extra.length,
  'Expected --assistant provider:upstream:model')
const purpose='review:wirevm-simulation'

async function run(ctx){
  const rows=await prepare(ctx,panel)
  const checks=await controls(ctx,rows)
  const passed=checks.filter(x=>x.ok).length
  console.log('Offline assertions passed. Successful controls',passed,'of',rows.length)
  if(!args.paid&&!args.replay)return
  assert(!args.paid||!args.replay)
  assert(args.root)
  const dir=realpathSync(args.root)
  assert(!(dir+sep).startsWith(realpathSync('.')+sep),'External storage required')
  const config={model,upstream,protocol:currentProtocol,stamps:ctx.stamps,
    policy:hash(wirePolicy(ctx.runtime,currentProtocol)),panel:hash(panel)}
  const manifest=join(dir,'manifest.json')
  if(existsSync(manifest))assert.deepEqual(read(manifest),config)
  else{
    assert(args.paid&&args.job)
    save(manifest,config)
  }
  const client=args.paid?singleWireClient(pworkerClient({provider,upstream,model,
    job:args.job,purpose,exchange:exchange(join(dir,'cache'),upstream,model)})):null
  const results=[],usages=[]
  for(const [i,row] of rows.entries()){
    const {probe,witness}=row
    const path=join(dir,probe.id+'.json')
    let actual
    if(existsSync(path)){
      const turn=read(path)
      assert.equal(turn.text,probe.query.text)
      assert.equal(turn.before,witness.turn.before)
      assert.equal(turn.syntax,witness.turn.syntax)
      const {after,observations}=await replay(ctx,turn.before,turn,currentProtocol,true)
      assert.equal(after,turn.after)
      actual={turn,state:restored(ctx.runtime,after),observations}
    }else{
      assert(client,'Missing cached decision tape for '+probe.id)
      actual=await execute(ctx,witness.turn.before,probe.query.text,client)
      save(path,actual.turn)
    }
    assert.equal(actual.turn.tape[0].hash,witness.turn.tape[0].hash)
    const score=assess(row,actual)
    const {turn}=actual
    usages.push(turn.usage)
    results.push({id:probe.id,group:probe.group,witness:checks[i].ok,...score,
      repaired:turn.repaired,attempts:turn.trace.length})
    console.log(i+1,probe.id,score.ok?'pass':'fail',turn.error||JSON.stringify(turn.response))
  }
  const totals={checks:rows.length,solved:results.filter(r=>r.ok).length,
    rollbacks:results.filter(r=>!r.committed).length,repaired:results.filter(r=>r.repaired).length}
  const report={config,totals,usage:sumUsage(usages),results}
  const summary=join(dir,'results.json')
  if(args.paid)save(summary,report)
  else assert.deepEqual(read(summary),report)
  console.log(totals,report.usage)
}

const ctx=await resources()
try{await run(ctx)}
catch(e){
  process.exitCode=1
  console.error(e.stack?.slice(0,500))
}
finally{await ctx.close()}
