// No providers, authentication, network or paid inference. Reads and execution are real.
import assert from 'node:assert/strict'
import test from 'node:test'
import {join} from 'node:path'
import {tmpdir} from 'node:os'
import {mkdtempSync,readFileSync,writeFileSync} from 'node:fs'
import {resources,scenarios} from './world.mjs'
import {session,specification,providers,save,folder} from './run.mjs'
import {forHuman} from './outcome.mjs'
import {tables,pack,collect} from "./export.mjs"
import {gunzipSync} from "node:zlib"

const ctx=await resources()
test.after(()=>ctx.close())
const config=specification(ctx,{history:false,seed:'offline',limit:12})
const usage={requests:1,inputTokens:5,outputTokens:2,usd:0.025}
const pick=(name,args={})=>({name,args})
const stop=pick('stop')
const empty=family=>({family,entities:[],nodes:[],arrows:[],questions:[]})
const scratch=()=>mkdtempSync(join(tmpdir(),'simulated-conversation-'))
function fake(messages,decisions,inspect=()=>{}){
  return {
    human:{async message(input){
      inspect('human',input)
      assert(messages.length,'Extra human turn')
      return {text:messages.shift(),usage}
    }},
    assistant:{async step(input){
      inspect('assistant',input)
      assert(decisions.length,'Extra tool call')
      const choice=decisions.shift()
      return {pick:choice,attempted:[choice],usage}
    }}
  }
}

test('two roles remain isolated and a failed call can be repaired without leaking the goal',async()=>{
  const root=scratch()
  const goal={...empty('diagram'),nodes:[{label:'Ion'},{label:'Zane'}],arrows:[['Ion','Zane']]}
  let n=0
  const clients=fake(['Ion','Zane','Link them please'],[
    pick('draw_node',{name:'literal.Ion'}),stop,
    pick('draw_node',{name:'literal.Zane'}),stop,
    pick('draw_arrow',{from:'obj1',to:'obj1'}),pick('draw_arrow',{from:'obj1',to:'obj2'}),stop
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
    pick('draw_node',{name:'literal.Ion'}),pick('draw_node',{name:'literal.NeverSeen'}),stop])
  const {summary,turns}=await session(ctx,config,goal,scratch(),clients)
  assert(!summary.retained)
  assert.equal(summary.rejected,1)
  assert.equal(summary.total.requests,5)
  assert.equal(turns[0].before,turns[0].after)
  assert.equal(turns[0].program,'')
})

test('correction and delayed recall have to be published in separate turns',async()=>{
  const goal={...empty('people'),entities:[
    {role:null,category:'person',initial:{city:'Paris',name:'Julia'},correction:{city:'Oslo'},recall:['city','name']}]}
  const set=(field,value,act='write')=>pick('frame_set',{subject:'party.user',field:'field.'+field,act:'act.'+act,value:'literal.'+value})
  const lookup=field=>pick('frame_lookup',{subject:'party.user',field:'field.'+field})
  const report=pick('dialog_report',{finding:'d2'})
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
    pick('knowledge_find',{query:'literal.'+fixture.term,source:'knowledge.'+fixture.source}),
    pick('knowledge_get',{batch:'batch.t1',field:'kb.'+fixture.field,direction:'direction.out'}),stop])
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
  const node=name=>pick('draw_node',{name:'literal.'+name})
  const edge=(from,to)=>pick('draw_arrow',{from,to})
  const colour=(target,value)=>pick('draw_set',{target,property:'p.colour',value:'literal.'+value})
  const set=(subject,field,value,action)=>pick('frame_set',{subject,field:'field.'+field,act:'act.'+action,value:'literal.'+value})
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
      if(v.shape)issue('Make '+v.label+' a '+v.shape+'.',pick('draw_set',{target:'obj'+(i+1),property:'p.shape',value:'literal.'+v.shape}))
    }
    for(const e of goal.entities){
      const link=e.role?[pick('frame_link',{parent:'party.user',relation:'relation.role',role:'literal.'+e.role,kind:'kind.'+e.category})]:[]
      const subject=e.role?'d1':'party.user'
      for(const [action,entries] of [['write',e.initial],['correct',e.correction]]){
        for(const [k,v] of Object.entries(entries))issue('My '+(e.role??'own')+' '+k+' is '+v+'.',...link,set(subject,k,v,action))
      }
      for(const field of e.recall)issue('What is my '+(e.role??'own')+' '+field+'?',...link,
        pick('frame_lookup',{subject,field:'field.'+field}),pick('dialog_report',{finding:e.role?'d3':'d2'}))
    }
    for(const q of goal.questions)issue('What is the capital of '+q.term+'?',
      pick('knowledge_find',{query:'literal.'+q.term,source:'knowledge.'+q.source}),
      pick('knowledge_get',{batch:'batch.t1',field:'kb.'+q.field,direction:'direction.out'}))
    const result=await session(ctx,plan,goal,folder(root,index),fake([...questions,'DONE'],selections))
    rows.push([result.summary.family,result.summary.missing,result.turns.map(t=>t.error||t.response)])
  }
  assert.deepEqual(rows.filter(r=>r[1].length),[])
  const {report,data}=await collect(ctx,root)
  assert.equal(report.retained.sessions,5)
  assert.equal(report.attempted.sessions,5)
  const saved=pack(out,report,data)
  assert.equal(saved.parts,5)
  const archive=gunzipSync(readFileSync(join(out,"turns/0000.csv.gz"))).toString()
  assert.equal(archive.trim().split("\n").length,report.retained.turns+1)
  assert.match(archive,/syntax.nominal/)
  assert.match(archive,/tool.frame-set/)
  assert.match(archive,/knowledge-get/)
  assert.doesNotMatch(archive,/private brief|api_key|x-pworker-job/)
  assert.deepEqual(tables(plan,[{summary:{retained:false}}]).turns,[])
})

test('a transport interruption reuses both roles’ replies and resumes at the missing decision',async t=>{
  const root=scratch()
  const goal={...empty('diagram'),nodes:[{label:'Ion'}]}
  const trace=[]
  const post=t.mock.method(globalThis,'fetch',async(url,options)=>{
    assert(new URL(url).origin==='http://127.0.0.1:18080')
    assert.equal(options.headers['x-pworker-purpose'],'review:wirevm-simulation')
    const {model}=JSON.parse(options.body)
    trace.push(model)
    const usage={cost:0.001}
    if(trace.length===1){
      assert.equal(model,config.human.model)
      return Response.json({usage,content:[{type:'text',text:'Ion'}]})
    }
    assert.equal(model,config.assistant.model)
    if(trace.length===3)return new Response('',{status:503})
    const action=trace.length===2?pick('draw_node',{name:'literal.Ion'}):stop
    const choice={type:'function',function:{name:action.name,arguments:JSON.stringify(action.args)}}
    return Response.json({usage,choices:[{message:{tool_calls:[choice]}}]})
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
