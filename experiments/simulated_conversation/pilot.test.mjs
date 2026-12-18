// No providers, authentication, network or paid inference. Reads and execution are real.
import assert from 'node:assert/strict'
import test from 'node:test'
import {join} from 'node:path'
import {tmpdir} from 'node:os'
import {mkdtempSync,readFileSync,writeFileSync} from 'node:fs'
import {resources,scenarios} from './world.mjs'
import {session,specification,providers,save,folder} from './run.mjs'
import {forHuman} from './outcome.mjs'
import {singleWireClient,wirePolicy} from '../api/single.mjs'
import {wire,ref,serialize} from '../../browser/editor-wires.mjs'
import {tables,pack,collect} from "./export.mjs"
import {gunzipSync} from "node:zlib"

const ctx=await resources()
test.after(()=>ctx.close())
const config=specification(ctx,{history:false,seed:'offline',limit:12})
test('Terra plays the human by default and older manifests can specify a different human',()=>{
  assert.deepEqual(config.human,{provider:'openai',upstream:'openai-terra',model:'gpt-6.1-terra'})
  const old=specification(ctx,{seed:'offline',limit:12,human:'anthropic:anthropic-haiku:claude-haiku-5-5'})
  assert.equal(old.human.model,'claude-haiku-5-5')
  assert.deepEqual({...old,human:config.human},config)
})
const usage={requests:1,inputTokens:5,outputTokens:2,usd:0.025}
const action=(type,args)=>index=>serialize(wire('t'+index,'tool.'+type,
  ...Object.entries(args).map(([key,value])=>ref(key,value))))
const stop='STOP'
const empty=family=>({family,entities:[],nodes:[],arrows:[],questions:[]})
const scratch=()=>mkdtempSync(join(tmpdir(),'simulated-conversation-'))
function fake(messages,decisions,inspect=()=>{}){
  let number=0
  return {
    human:{async message(input){
      number=0
      inspect('human',input)
      assert(messages.length,'Extra human turn')
      return {text:messages.shift(),usage}
    }},
    assistant:singleWireClient({async completeWire(input){
      assert(!Object.hasOwn(input,'tools'))
      assert.equal(input.system,wirePolicy(ctx.runtime))
      inspect('assistant',input)
      assert(decisions.length,'Extra tool call')
      const choice=decisions.shift()
      return {raw:typeof choice==='string'?choice:choice(++number),usage}
    }})
  }
}

test('two roles remain isolated and a failed call can be repaired without leaking the goal',async()=>{
  const root=scratch()
  const goal={...empty('diagram'),nodes:[{label:'Ion'},{label:'Zane'}],arrows:[['Ion','Zane']]}
  let n=0
  const clients=fake(['Ion','Zane','Link them please'],[
    action('draw-node',{name:'literal.Ion'}),stop,
    action('draw-node',{name:'literal.Zane'}),stop,
    action('draw-arrow',{from:'obj1',to:'obj1'})(1),action('draw-arrow',{from:'obj1',to:'obj2'}),stop
  ],(role,prompt)=>{
    if(role==='human'){
      assert.match(prompt.text,/Zane/)
      assert.doesNotMatch(prompt.text,/draw_arrow|literal\.|tool\.|vm\.result/)
    }else if(n++===0)assert.doesNotMatch(prompt.text,/Zane/)
  })
  const result=await session(ctx,config,goal,root,clients)
  assert.equal(result.summary.retained,true,result.summary.missing.join(','))
  assert.equal(result.summary.repaired,1)
  assert.equal(result.summary.total.requests,10)
  const events=result.turns.at(-1).events
  assert(events[0].error)
  assert.equal(events[0].before,events[0].after)
  assert.equal(events[0].raw,'@t1 tool.draw-arrow from=$obj1 to=$obj1')
  assert(events[1].afterRejection)
  assert.equal(events[1].after,events[2].before)
  assert.equal(events[2].transaction,'commit')
  assert.equal(events[2].raw,stop)
  assert.equal(events[0].before,events[1].before)
  assert.match(events[1].action,/tool.draw-arrow/)
  assert.match(events.at(-1).before,/draw.edge/)
  // Resume never invokes either simulated actor on already saved turns.
  assert.deepEqual(await session(ctx,config,goal,root,fake([],[])),result)
  assert.deepEqual(await session(ctx,config,goal,root),result)
  const path=join(root,'session.json'),changed=JSON.parse(readFileSync(path))
  changed.turns[2].trace[0].error='incorrect rejection reason'
  writeFileSync(path,JSON.stringify(changed))
  await assert.rejects(session(ctx,config,goal,root))
})

test('an aborted multi-step transaction cannot satisfy an outcome',async()=>{
  const goal={...empty('diagram'),nodes:[{label:'Ion'}]}
  const clients=fake(['Ion','DONE'],[
    action('draw-node',{name:'literal.Ion'}),action('draw-node',{name:'literal.NeverSeen'}),stop])
  const {summary,turns}=await session(ctx,config,goal,scratch(),clients)
  assert(!summary.retained)
  assert.equal(summary.rejected,1)
  assert.equal(summary.total.requests,5)
  assert.equal(turns[0].before,turns[0].after)
  assert.equal(turns[0].program,'')
  assert.equal(turns[0].events.at(-1).transaction,'rollback')
})

test('correction and delayed recall have to be published in separate turns',async()=>{
  const goal={...empty('people'),entities:[
    {role:null,category:'person',initial:{city:'Paris',name:'Julia'},correction:{city:'Oslo'},recall:['city','name']}]}
  const set=(field,value,act='write')=>action('frame-set',{subject:'party.user',field:'field.'+field,act:'act.'+act,value:'literal.'+value})
  const lookup=field=>action('frame-lookup',{subject:'party.user',field:'field.'+field})
  const report=action('dialog-report',{finding:'d2'})
  const texts=['I live in Paris.','My name is Julia.','Actually, Oslo.','What is my name?','Where do I live?']
  const steps=[set('city','Paris'),stop,set('name','Julia'),stop,set('city','Oslo','correct'),stop,
    lookup('name'),report,stop,lookup('city'),report,stop]
  const {summary,turns}=await session(ctx,config,goal,scratch(),fake([...texts,'DONE'],[...steps]))
  assert.equal(summary.retained,true,JSON.stringify([summary,turns.map(t=>[t.response,t.error])]))
  assert.equal(turns.at(-1).response,'Oslo.')
  const missing=await session(ctx,config,goal,scratch(),fake([...texts.slice(0,-1),'DONE'],steps.slice(0,-3)))
  assert.deepEqual(missing.summary.missing,['recall'])
})

test('known answer must be backed by the referenced SQLite fact and source',async()=>{
  const fixture=scenarios('pilot',4)[3].questions[0]
  const goal={...empty('knowledge'),questions:[fixture]}
  assert(!JSON.stringify(forHuman(goal)).includes(fixture.value))
  const sample=()=>fake(['What is the capital of '+fixture.term+'?','DONE'],[
    action('knowledge-find',{query:'literal.'+fixture.term,source:'knowledge.'+fixture.source}),
    action('knowledge-get',{batch:'batch.t1',field:'kb.'+fixture.field,direction:'direction.out'}),stop])
  const result=await session(ctx,config,goal,scratch(),sample())
  assert(result.summary.retained,JSON.stringify([result.summary,result.turns.map(t=>[t.response,t.error])]))
  const tampered=await session(ctx,config,{...goal,questions:[{...fixture,citation:'unknown'}]},scratch(),sample())
  assert.deepEqual(tampered.summary.missing,['library-proof'])
})

test('missed syntax is charged and recorded without modifying the world',async()=>{
  const failed={...ctx,read:async()=>({syntax:'',readerError:'Unreadable input'})}
  const {summary,turns}=await session(failed,config,{...empty('diagram'),nodes:[{label:'Ion'}]},
    scratch(),fake(['Ion','DONE'],[]))
  assert.equal(summary.readerErrors,1)
  assert.equal(summary.total.requests,2)
  assert.equal(summary.retained,false)
  assert.equal(turns[0].before,turns[0].after)
})

test('the five seeded outcomes are attainable, including the two different people',async()=>{
  // These hard-coded decisions are test fixtures only. The generator cannot access them.
  const stopAfter=(...steps)=>[...steps,stop]
  const node=name=>action('draw-node',{name:'literal.'+name})
  const edge=(from,to)=>action('draw-arrow',{from,to})
  const colour=(target,value)=>action('draw-set',{target,property:'p.colour',value:'literal.'+value})
  const set=(subject,field,value,act)=>action('frame-set',{subject,field:'field.'+field,act:'act.'+act,value:'literal.'+value})
  const rows=[],root=scratch(),out=scratch()
  const plan={...config,seed:'pilot'}
  const goals=scenarios(plan.seed,5)
  save(join(root,'run.json'),{config:plan,goals,date:'offline',revision:'offline'})
  for(const [index,goal] of goals.entries()){
    const questions=[],selections=[]
    function issue(text,...choices){
      questions.push(text)
      selections.push(...stopAfter(...choices))
    }
    for(const {label} of goal.nodes)issue('Add '+label+'.',node(label))
    for(const [a,b] of goal.arrows)issue('Connect '+a+' to '+b+'.',
      edge('obj'+(goal.nodes.findIndex(x=>x.label===a)+1),'obj'+(goal.nodes.findIndex(x=>x.label===b)+1)))
    for(const [i,v] of goal.nodes.entries()){
      if(v.colour)issue('Make '+v.label+' '+v.colour+'.',colour('obj'+(i+1),v.colour))
      if(v.shape)issue('Make '+v.label+' a '+v.shape+'.',action('draw-set',{target:'obj'+(i+1),property:'p.shape',value:'literal.'+v.shape}))
    }
    for(const e of goal.entities){
      const link=e.role?[action('frame-link',{parent:'party.user',relation:'relation.role',role:'literal.'+e.role,kind:'kind.'+e.category})]:[]
      const subject=e.role?'d1':'party.user'
      for(const [action,entries] of [['write',e.initial],['correct',e.correction]]){
        for(const [k,v] of Object.entries(entries))issue('My '+(e.role??'own')+' '+k+' is '+v+'.',...link,set(subject,k,v,action))
      }
      for(const field of e.recall)issue('What is my '+(e.role??'own')+' '+field+'?',...link,
        action('frame-lookup',{subject,field:'field.'+field}),action('dialog-report',{finding:e.role?'d3':'d2'}))
    }
    for(const q of goal.questions)issue('What is the capital of '+q.term+'?',
      action('knowledge-find',{query:'literal.'+q.term,source:'knowledge.'+q.source}),
      action('knowledge-get',{batch:'batch.t1',field:'kb.'+q.field,direction:'direction.out'}))
    const result=await session(ctx,plan,goal,folder(root,index),fake([...questions,'DONE'],selections))
    rows.push([result.summary.family,result.summary.missing,result.turns.map(t=>t.error||t.response)])
  }
  assert.deepEqual(rows.filter(r=>r[1].length),[])
  const {report,data}=await collect(ctx,root)
  assert.equal(report.retained.sessions,5)
  assert.equal(report.attempted.sessions,5)
  const saved=pack(out,report,data)
  assert.equal(saved.parts,7)
  assert.equal(data.contexts.length,data.steps.length)
  assert.equal(data.steps.length,report.retained.decisions)
  assert.equal(data.catalog.length,ctx.runtime.lib.config.public.length)
  assert.match(gunzipSync(readFileSync(join(out,'contexts/0000.csv.gz'))).toString(),/public_before,public_after,world_before,world_after/)
  assert.match(gunzipSync(readFileSync(join(out,'catalog/0000.csv.gz'))).toString(),/dialog.predicate/)
  const archive=gunzipSync(readFileSync(join(out,"turns/0000.csv.gz"))).toString()
  assert.equal(archive.trim().split("\n").length,report.retained.turns+1)
  assert.match(archive,/syntax.nominal/)
  assert.match(archive,/tool.frame-set/)
  assert.match(archive,/knowledge-get/)
  assert.doesNotMatch(archive,/private brief|api_key|x-pworker-job/)
  assert.deepEqual(tables(plan,[{summary:{retained:false}}]).turns,[])
})

for(const selected of [config,specification(ctx,{seed:'offline',limit:12,human:'anthropic:anthropic-haiku:claude-haiku-5-5'})]){
test('a transport interruption resumes at the missing decision for '+selected.human.model,async t=>{
  const config=selected
  const root=scratch()
  const goal={...empty('diagram'),nodes:[{label:'Ion'}]}
  const trace=[]
  const post=t.mock.method(globalThis,'fetch',async(url,options)=>{
    assert(new URL(url).origin==='http://127.0.0.1:18080')
    assert.equal(options.headers['x-pworker-purpose'],'review:wirevm-simulation')
    const body=JSON.parse(options.body)
    assert(!Object.hasOwn(body,'tools')&&!Object.hasOwn(body,'tool_choice'))
    const {model}=body
    trace.push(model)
    const usage={cost:0.001}
    if(trace.length===1){
      assert.equal(model,config.human.model)
      assert(new URL(url).pathname.startsWith('/u/'+config.human.upstream+'/'))
      if(config.human.provider==='openai')return Response.json({usage,choices:[{finish_reason:'stop',message:{content:'Ion'}}]})
      return Response.json({usage,content:[{type:'text',text:'Ion'}]})
    }
    assert.equal(model,config.assistant.model)
    if(trace.length===3)return new Response('',{status:503})
    const content=trace.length===2?action('draw-node',{name:'literal.Ion'})(1):stop
    return Response.json({usage,choices:[{finish_reason:'stop',message:{content}}]})
  })
  try{
    const run=()=>session(ctx,config,goal,root,providers(root,'job-offline',config))
    await assert.rejects(run(),/HTTP 503/)
    assert.equal(trace.length,3)
    const result=await run()
    assert(result.summary.retained)
    assert.equal(trace.length,4)
    assert.equal(result.summary.total.requests,3)
    assert.equal(result.summary.total.usd,0.003)
    assert.deepEqual(await run(),result)
    assert.equal(trace.length,4)
  }finally{post.mock.restore()}
})
}

test('a retained session preserves aborted turns, malformed wires, retries and exact world boundaries',async()=>{
  assert.throws(()=>specification(ctx,{history:true}),/transcript/)
  const goal={...empty('diagram'),nodes:[{label:'Ion'}]}
  const first='@t1 tool.draw-node name=$literal.Ion'
  const doubled=first+'\n@t2 tool.draw-node name=$literal.Other'
  const clients=fake(['Add Ion.','Add Ion, please.'],[
    first,'@t2 tool.draw-node name=$literal.Other',stop,
    doubled,'  '+first+'  ',' STOP\n'
  ])
  const result=await session(ctx,config,goal,scratch(),clients)
  assert(result.summary.retained)
  const {turns,contexts,steps}=tables(config,[result])
  assert.equal(turns.length,2)
  assert.deepEqual(steps.map(e=>e.transaction),['open','open','rollback','open','open','commit'])
  assert.deepEqual(steps.map(e=>e.status),['rolled-back','rejected','rejected','rejected','accepted','commit'])
  assert.equal(steps[3].raw,doubled)
  assert.equal(steps[3].action,'')
  assert.equal(steps[4].raw,'  '+first+'  ')
  assert.equal(steps[4].action,first)
  assert.equal(steps[5].raw,' STOP\n')
  assert.equal(steps[5].prefix,[steps[4].action,steps[4].result].join('\n'))
  assert.equal(contexts.length,6)
  for(const [index,row] of contexts.entries()){
    assert.equal(row.world_before,turns[0].before)
    assert.equal(row.world_after,index===5?turns[1].after:turns[0].before)
  }
  assert.notEqual(turns[1].after,turns[0].before)
  assert.match(contexts[0].public_after,/draw.node/)
  assert.equal(contexts[2].public_after,contexts[0].public_after)
  assert.doesNotMatch(contexts[3].public_before,/draw.node/)
  assert.equal(contexts[3].public_before,contexts[3].public_after)
  assert.match(contexts[4].public_after,/draw.node/)
})

test('observed human sees the committed board and plain failure, repeated refusal rolls back exactly once',async()=>{
  const config=specification(ctx,{seed:'pilot',limit:3,design:'recheck'})
  const goal={...empty('diagram'),nodes:[{label:'Ion'},{label:'Zane'}]}
  const root=scratch(),human=[]
  const duplicate=action('draw-arrow',{from:'obj1',to:'obj1'})(2)
  const bad=action('draw-arrow',{from:'obj2',to:'obj2'})(2)
  const clients=fake(['Ion','Zane','Zane'],[
    action('draw-node',{name:'literal.Ion'}),stop,
    action('draw-node',{name:'literal.Zane'}),duplicate,bad,duplicate,
    action('draw-node',{name:'literal.Zane'}),stop
  ],(role,prompt)=>{if(role==='human')human.push(JSON.parse(prompt.text))})
  const result=await session(ctx,config,goal,root,clients)
  assert.equal(result.summary.retained,true)
  const failed=result.turns[1]
  assert.equal(failed.error,'Repeated refused action')
  assert.equal(failed.before,failed.after)
  assert.equal(failed.events.length,4)
  assert.deepEqual(human[0].board.objects,[])
  assert.deepEqual(human[2].board.objects.map(x=>x.label),['Ion'])
  assert.equal(human[2].conversation[1].you,'Zane')
  assert.match(human[2].conversation[1].assistant,/Nothing changed/)
  assert.doesNotMatch(JSON.stringify(human[2]),/user"|refused|obj1|tool\.|revision|journal|turns/)
  const verified=await session(ctx,config,goal,root)
  assert.deepEqual(verified.summary,result.summary)
})

test('safe early turns in an unfinished training objective replay separately and never enter transfer',async()=>{
  const {verify}=await import('./curate.mjs')
  const actor=specification(ctx,{seed:'independent',design:'observed',limit:3})
  const goal={...empty('diagram'),nodes:[{label:'Ion'},{label:'Zane'}]}
  const row=await session(ctx,actor,goal,scratch(),fake(['Ion','DONE'],[
    action('draw-node',{name:'literal.Ion'}),stop]))
  assert.deepEqual(row.summary.missing,['diagram'])
  assert.equal(tables(actor,[row]).turns.length,0)
  const data=tables(actor,[row],true)
  assert.equal(data.sessions[0].termination,'human-ended')
  assert.equal(data.turns.length,1)
  const csv=r=>Object.fromEntries(Object.entries(r).map(([k,v])=>[k,String(v??'')]))
  const turn={row:csv(data.turns[0]),attempts:data.steps.map((s,i)=>csv({...s,...data.contexts[i]}))}
  const batch={turns:[turn],objectives:data.objectives.map(csv),edition:actor,
    missing:JSON.parse(data.sessions[0].missing)}
  assert.equal((await verify(ctx,batch))[0].decisions.length,2)
  await assert.rejects(verify(ctx,{...batch,missing:[]}),/objective outcome/)
  for(const design of ['transfer','recheck'])assert.throws(()=>tables({...actor,design},[row],true))
  turn.attempts[0].public_after+=' altered'
  await assert.rejects(verify(ctx,batch))
})

test('long training runs preserve useful turns even when the customer stops early',async()=>{
  const cfg=specification(ctx,{seed:'extended-train',limit:20,design:'extended'})
  const goal={...empty('extended-mixed'),nodes:[{label:'Ion'},{label:'HiddenNode'}]}
  const dir=scratch()
  const plans=['@t1 tool.draw-node name=$literal.Ion',stop]
  const messages=['Add Ion.','DONE']
  const result=await session(ctx,cfg,goal,dir,fake(messages,plans,(role,input)=>{
    assert.equal(input.text.includes('HiddenNode'),role==='human')
    if(role==='human')assert.match(input.system,/no minimum message count/)
  }))
  assert.equal(result.summary.retained,false)
  assert.equal(result.summary.reason,'human-ended')
  assert.equal(tables(cfg,[result],true).turns.length,1)
  assert.equal(tables(cfg,[result]).turns.length,0)
  assert.deepEqual(await session(ctx,cfg,goal,dir),result)
})

test('recorded input has no final goal, no model playing the human and no future utterances',async()=>{
  const cfg=specification(ctx,{design:'soda',seed:'offline',limit:1})
  assert.equal(cfg.limit,null)
  const source={module:'scale-soda-0000',item:'fixture',split:'train',role:'speaker1'}
  const goal={family:'soda',source,messages:[{turn:0,text:'Add Ion.'},{turn:2,text:'Add Zane.'}]}
  const dir=scratch()
  const result=await session(ctx,cfg,goal,dir,fake([],[
    '@t1 tool.draw-node name=$literal.Ion',stop,
    '@t1 tool.draw-node name=$literal.Zane',stop
  ],(role,prompt)=>{
    assert.equal(role,'assistant')
    if(prompt.text.includes('Add Ion.'))assert(!prompt.text.includes('Zane'))
  }))
  assert.equal(result.summary.reason,'source-end')
  assert.equal(result.turns.length,2)
  assert.equal(result.turns[0].after,result.turns[1].before)
  assert.equal(result.summary.human.requests,0)
  assert.deepEqual(tables(cfg,[result]).objectives.map(w=>w.field),['0','2'])
  assert.deepEqual(await session(ctx,cfg,goal,dir),result)
})

test('open conversation continues from the actual board with no required outcome',async()=>{
  const cfg=specification(ctx,{design:'open',seed:'open-0',limit:4})
  const goal={...empty('open-mixed'),style:JSON.stringify({topic:'unseen brief',interests:'mixed'})}
  const dir=scratch(),seen=[]
  const row=await session(ctx,cfg,goal,dir,fake(['Add Ion.','Add Zane.','DONE'],[
    action('draw-node',{name:'literal.Ion'}),stop,action('draw-node',{name:'literal.Zane'}),stop
  ],(role,prompt)=>{
    if(role==='human')seen.push(JSON.parse(prompt.text))
    else assert(!prompt.text.includes('unseen brief'))
  }))
  assert.equal(row.summary.reason,'human-ended')
  assert.deepEqual(seen[1].board.objects.map(o=>o.label),['Ion'])
  assert.equal(seen[2].conversation[0].you,'Add Ion.')
  assert.equal(row.turns[1].before,row.turns[0].after)
  assert.deepEqual(tables(cfg,[row]).objectives.map(r=>r.kind),['brief'])
  assert.equal(tables(cfg,[row]).turns.length,2)
  assert.deepEqual(await session(ctx,cfg,goal,dir),row)
})
