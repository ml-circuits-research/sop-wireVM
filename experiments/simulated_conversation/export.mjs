// No transport in this entry point. Recreate policy inputs and run each recorded
// selection, including refusals, on the original JS machine before publication.
import assert from 'node:assert/strict'
import {existsSync,openSync,closeSync,unlinkSync,writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {randomUUID} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import {join,resolve} from 'node:path'
import {parseArgs} from 'node:util'
import {directory,resources,scenarios,digest,lines} from './world.mjs'
import {read,folder,session,sumUsage} from './run.mjs'

function python(name,data){
  return JSON.parse(execFileSync('python3',[join(directory,name+'.py')],{
    input:JSON.stringify(data),encoding:'utf8',maxBuffer:32*1024*1024
  }))
}
function stats(rows){
  const total=key=>rows.reduce((n,r)=>n+r[key],0)
  return {sessions:rows.length,lengths:rows.map(s=>s.turns),turns:total('turns'),
    decisions:total('decisions'),refusals:total('refusals'),
    readerErrors:total('readerErrors'),repaired:total('repaired'),rejected:total('rejected'),
    assistant:sumUsage(rows.map(s=>s.assistant)),human:sumUsage(rows.map(s=>s.human)),
    total:sumUsage(rows.map(s=>s.total)),unique:sumUsage(rows.map(s=>s.unique))}
}
function goals(id,g){
  const data=[]
  const emit=(item,kind,field,value,update='',recall=false,record='',source='')=>
    data.push({session:id,item,kind,field,value,update,recall,record,source})
  if(g.source){
    for(const {turn,text} of g.messages)emit(g.source.item,'source',String(turn),digest(text),'',false,g.source.module,g.source.role)
    return data
  }
  if(g.changes)emit('board','transitions','changes',JSON.stringify(g.changes))
  if(g.style)emit('human','brief','style',g.style)
  for(const [field,value] of Object.entries(g.board??{}))emit('board','objective',field,value)
  for(const node of g.nodes)for(const [field,value] of Object.entries(node))emit(node.label,'node',field,value)
  for(const [a,b] of g.arrows)emit(a,'arrow','to',b)
  for(const e of g.entities)for(const [field,value] of Object.entries(e.initial)){
    emit(e.role??'user',e.category,field,value,e.correction[field],e.recall.includes(field))
  }
  for(const q of g.questions)emit(q.term,'library',q.field,q.value,'',true,q.record,q.citation)
  return data
}
// Keep a separate review pool for sessions which missed a private objective.
// No change to the published successful editions, transfer set or pilot.
export function eligible(config,summary,unfinished){
  if(!unfinished)return summary.retained
  assert(['observed','board','extended'].includes(config.design)&&config.seed!=='pilot',
    'Only new training objectives permit unfinished sessions')
  return !summary.retained&&summary.turns>summary.rejected+summary.readerErrors
}
export function tables(config,rows,unfinished=false){
  const prompts=Object.entries(config.prompts).map(([role,text])=>({
    role,...config[role],text,sha256:config.promptDigest[role]}))
  const sessions=[],objectives=[],turns=[],steps=[],contexts=[]
  for(const {summary,turns:history,goal} of rows){
    if(!eligible(config,summary,unfinished))continue
    const {id,family,created,unique}=summary
    sessions.push({session:id,family,created,turns:history.length,usd:unique.usd,
      ...(unfinished?{missing:JSON.stringify(summary.missing),termination:summary.reason}:{}),
      history:config.history,assistant:config.assistant.model,human:config.human.model})
    objectives.push(...goals(id,goal))
    for(const [turn,t] of history.entries()){
      const ref={session:id,turn}
      turns.push({...ref,date:t.date,before:t.before,text:t.text,syntax:t.syntax,reader_error:t.readerError,
        public_context:t.publicContext,program:t.program,response:t.response,error:t.error,repaired:t.repaired,
        after:t.after,positions:t.positions,human_prompt:t.humanPrompt,human_usd:t.humanUsage.usd,
        assistant_usd:sumUsage(t.events.map(e=>e.usage)).usd})
      for(const [step,e] of t.events.entries()){
        const status=e.error?'rejected':t.error?'rolled-back':e.stop?'commit':'accepted'
        steps.push({...ref,step,prefix:e.prefix,raw:e.raw,action:e.action,stop:e.stop,
          error:e.error,result:e.result,status,after_rejection:e.afterRejection,
          transaction:e.transaction,prompt:e.prompt,usd:e.usage.usd})
        // The immutable parent is the saved world until a successful STOP.
        // Public snapshots include current inputs and tentative observations.
        contexts.push({...ref,step,public_before:e.before,public_after:e.after,
          world_before:t.before,world_after:e.transaction==='commit'?t.after:t.before})
      }
    }
  }
  return {prompts,sessions,objectives,turns,steps,contexts}
}

export async function collect(ctx,root,unfinished=false,checkpoint=false){
  const {config,goals,date,revision}=read(join(root,'run.json'))
  assert.deepEqual(scenarios(config.seed,goals.length,config.design),goals,'Goal generation changed')
  const rows=[]
  if(checkpoint)assert(!unfinished&&config.design==='open'&&config.seed.startsWith('continue-'))
  for(const [i,goal] of goals.entries()){
    if(checkpoint&&!existsSync(join(folder(root,i),'session.json')))continue
    rows.push(await session(ctx,config,goal,folder(root,i),null,checkpoint))
  }
  if(checkpoint)assert(rows.length,'No saved turns')
  const verified=rows.filter(r=>eligible(config,r.summary,unfinished))
  const data=tables(config,verified,unfinished)
  const declarations=lines(ctx.runtime.lib.config.public)
  assert.equal(digest(declarations),config.stamps.catalog)
  data.catalog=declarations.split('\n').map((sop,position)=>({position,sop}))
  const attempted=stats(rows.map(r=>r.summary))
  const retained=stats(verified.map(r=>r.summary))
  assert.equal(data.contexts.length,retained.decisions)
  const families={}
  for(const {summary:s} of rows){
    const family=families[s.family]??={attempted:0,retained:0,misses:{}}
    family.attempted++
    if(s.retained)family.retained++
    for(const k of s.missing)family.misses[k]=(family.misses[k]??0)+1
  }
  const costPerRetainedUSD=retained.sessions&&attempted.unique.usd!=null?attempted.unique.usd/retained.sessions:null
  const purpose=config.design==='transfer'?'evaluation':config.seed==='pilot'||config.design==='recheck'?'calibration':'training'
  const report={format:config.format,...(['open','soda'].includes(config.design)?{criterion:'any-commit'}:{}),protocol:config.protocol,...(['observed','board','extended','soda','open','transfer'].includes(config.design)?{purpose}:{}),status:'unreviewed-pilot',...(config.design?{design:config.design}:{}),
    ...(config.stopOnRepeatedRefusal?{stopOnRepeatedRefusal:true}:{}),date,revision,seed:config.seed,
    ...(config.memory?{memory:true}:{}),limit:config.limit,history:config.history,human:config.human,assistant:config.assistant,
    promptDigest:config.promptDigest,stamps:config.stamps,
    ...(unfinished?{partition:'unfinished',completedGoals:rows.filter(r=>r.summary.retained).length}:{}),
    attempted,retained,costPerRetainedUSD:unfinished?null:costPerRetainedUSD,families,positions:ctx.runtime.lib.config.positions,
    overPositions:data.turns.filter(r=>r.positions>ctx.runtime.lib.config.positions).length}
  if(checkpoint)report.checkpoint={planned:goals.length,notStarted:goals.length-rows.length,
    sessions:rows.map(({summary:{id,reason,turns}})=>({id,reason,turns}))}
  return {report,data}
}
export function pack(out,report,data){
  // Repeated snapshots in a long session can exceed the V8 string limit.
  // Two independent offsets on the same anonymous file avoid a giant JSON string.
  const path=join(tmpdir(),'wirevm-'+randomUUID())
  const sink=openSync(path,'wx',0o600)
  let source
  try{
    source=openSync(path,'r')
    unlinkSync(path)
    writeFileSync(sink,JSON.stringify({out,report,blocks:Object.keys(data)})+'\n')
    for(const [key,rows] of Object.entries(data)){
      for(const row of rows)writeFileSync(sink,JSON.stringify([key,row])+'\n')
    }
    return JSON.parse(execFileSync('python3',[join(directory,'archive.py'),'--rows'],{
      stdio:[source,'pipe','pipe'],encoding:'utf8'
    }))
  }finally{
    closeSync(sink)
    if(source!==undefined)closeSync(source)
  }
}

async function main(){
  const {values}=parseArgs({options:{root:{type:'string'},out:{type:'string'},unfinished:{type:'boolean'},checkpoint:{type:'boolean'}}})
  assert(values.root&&values.out,'Specify --root EXTERNAL_PATH --out DATASET_MODULE')
  const ctx=await resources()
  let source
  try{source=await collect(ctx,resolve(values.root),values.unfinished,values.checkpoint)}
  finally{await ctx.close()}
  const {report,data}=source
  report.comparison=python('compare',{seed:report.seed,stamps:[report.stamps.schema,report.stamps.menu],
    rows:data.turns.map(({syntax,program})=>({syntax,program}))})
  const manifest=pack(resolve(values.out),report,data)
  console.log(JSON.stringify({report,manifest},null,2))
}
if(process.argv[1]===import.meta.filename)await main()
