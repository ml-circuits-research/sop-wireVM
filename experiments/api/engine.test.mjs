import assert from 'node:assert/strict'
import test from 'node:test'
import {readFileSync} from 'node:fs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {evidence,request} from '../compare/inference.mjs'
import {apiRequest,functionsFor,browserClient,pworkerClient} from './engine.mjs'

const runtime={...combined(catalog,{library:await library()}),parse:decode}
test.after(()=>runtime.lib.close())
const c=runtime.lib.config
const readings=JSON.parse(readFileSync(new URL('../../tests/js/capability-readings.json',import.meta.url)))
const words=text=>sentences(readings[text])
const fresh=()=>start(initial([]))
const pick=(name,args={})=>({name,args})
const stop=pick('stop')
const fake=(list,inputs=[])=>({provider:'mock',model:'fixture',async step(input){
  inputs.push(input)
  assert.ok(list.length,'Unexpected API invocation')
  return {pick:list.shift(),usage:{inputTokens:10,outputTokens:1,requests:1,usd:null}}
}})
const run=(text,steps,options={},state=fresh())=>apiRequest(runtime,state,words(text),text,{client:fake(steps),...options})
const settings={provider:'openai',model:'gpt-6-luna',job:'job-test',purpose:'wirevm:offline',upstream:'openai-luna'}

test('every declared function, result and argument type is derived from the active menu',()=>{
  const {tools,names}=functionsFor(runtime)
  assert.equal(tools.length,67)
  assert.deepEqual([...names.values()],c.ops.slice(1))
  for(const [i,t] of tools.slice(0,-1).entries()){
    const p=t.parameters
    assert.deepEqual(p.required,c.slots[i+1])
    assert.equal(p.additionalProperties,false)
    for(const k of p.required){
      assert.equal(p.properties[k].type,'string')
      assert.equal(p.properties[k].description,c.types[i+1][k])
    }
  }
  assert.throws(()=>functionsFor({...runtime,lib:{...runtime.lib,observeTypes:null}}))
  assert.throws(()=>functionsFor({host:runtime.host}))
})

test('a rejected intermediate edit is rolled back, then the accepted prefix runs exactly once',async()=>{
  const state=fresh(),before=dump(runtime.host,state)
  const prompts=[],events=[]
  const first=pick('draw_node',{name:'literal.Ion'})
  const client=fake([first,pick('draw_arrow',{from:'obj1',to:'obj1'}),pick('draw_copy',{target:'obj1'}),stop],prompts)
  const out=await run('Ion',[],{client,onStep:e=>events.push(e)},state)
  assert.equal(out.error,undefined)
  assert.equal(out.repaired,true)
  assert.equal(out.calls.length,2)
  assert.equal(out.trace.length,4)
  assert.deepEqual(events,out.trace)
  assert.match(out.trace[1].error,/different nodes/)
  assert.deepEqual(out.trace[1].result,[])
  assert.equal(out.session.scene.objects.length,2)
  assert.equal(out.session.back.length,1)
  assert.equal(dump(runtime.host,state),before)
  assert.equal(out.usage.inputTokens,40)
  assert.equal(out.usage.usd,null)
  assert.ok(prompts[0].text.startsWith(request(runtime,state,words('Ion'),'Ion').board))
  assert.ok(!prompts[0].text.includes('obj1'))
  assert.ok(prompts[1].text.includes('@obj1 draw.node'))
  assert.ok(prompts[2].text.includes(out.trace[1].error))
})

test('unauthorized handles and unresolved failure cannot commit a partial edit',async()=>{
  const state=fresh()
  const result=await run('Ion',[pick('draw_node',{name:'literal.Ion'}),
    pick('draw_node',{name:'literal.Invented'}),stop],{},state)
  assert.match(result.trace[1].error,/Unreachable pointer/)
  assert.ok(result.error)
  assert.equal(result.session,state)
  assert.equal(result.response,'')
  assert.equal(result.repaired,false)
  assert.equal(state.scene.objects.length,0)
})

test('even a visible but inadmissible piece of evidence cannot create a new fact',async()=>{
  const state=fresh()
  const out=await run('Ion',[pick('frame_set',{subject:'party.user',field:'field.name',act:'act.write',value:'p.shape'}),stop],{},state)
  assert.match(out.trace[0].error,/evidence/i)
  assert.equal(out.session,state)
})

test('typed dialogue can refer to an actual four-argument result, with optional prior text',async()=>{
  const prompts=[]
  const link=pick('frame_link',{parent:'party.user',relation:'relation.role',role:'literal.friend',kind:'kind.person'})
  const save=pick('frame_set',{subject:'d1',field:'field.name',act:'act.write',value:'literal.Ion'})
  const history=[{user:'first',text:'previous',secret:'must stay private'}]
  const out=await run('friend Ion',[],{client:fake([link,save,stop],prompts),history})
  assert.equal(out.withHistory,true)
  assert.match(out.response,/Ion/)
  assert.equal(out.session.world.journal.length,1)
  assert.match(prompts[0].text,/previous/)
  assert.doesNotMatch(prompts[0].text,/must stay private/)
  assert.match(prompts[1].text,/@d1 dialog.subject/)
  assert.deepEqual(out.trace[0].call.args,link.args)
})

test('lookup, failed finish, real SQLite and evidence-bearing query repair',async()=>{
  const query='How many legs do cats have?'
  const find=pick('knowledge_find',{query:'literal.cats',source:'knowledge.general'})
  const get=pick('knowledge_get',{batch:'batch.t1',field:'kb.legs',direction:'direction.value'})
  const out=await run(query,[find,stop,get,stop])
  assert.ok(out.trace[1].error)
  assert.equal(out.repaired,true)
  assert.match(out.response,/^4 \[hand-core 1\]/)
  assert.ok(out.trace[0].result.some(w=>w.includes('knowledge.fact')))
  assert.ok(evidence(out).some(x=>x.includes('hand-core')))
  assert.equal(out.session.world.journal.length,0)
})

test('API choices have at most twelve executor operations and a stop decision',async()=>{
  const item=pick('draw_inventory',{revision:'rev'})
  const state=fresh()
  const out=await run('Ion',[...Array(12).fill(item),stop],{},state)
  assert.equal(out.calls.length,12)
  assert.equal(out.trace.length,13)
  assert.ok(out.response)
  const excessive=await run('Ion',Array(13).fill(item),{},state)
  assert.equal(excessive.session,state)
  assert.match(excessive.error,/limit/)
  assert.equal(excessive.calls.length,12)
})

test('pworker native protocol for both API providers, cache hook and no API free-text answer',async t=>{
  assert.throws(()=>browserClient({provider:'anthropic',key:'hidden'}),/pworker/)
  const calls=[]
  const mock=t.mock.method(globalThis,'fetch',async(url,init)=>{
    calls.push([url,init])
    const native=url.endsWith('/messages')
    const name=calls.length%2?'dialog_reply':'stop'
    const args=name==='stop'?{}:{choice:'speech.greet',source:'user'}
    const raw=native?
      {content:[{type:'text',text:'ignored'},{type:'tool_use',name,input:args}],usage:{input_tokens:11,output_tokens:1,cache_read_input_tokens:2}}:
      {choices:[{message:{content:'ignored',tool_calls:[{type:'function',function:{name,arguments:JSON.stringify(args)}}]}}],
        usage:{prompt_tokens:13,completion_tokens:1,cost:0.03}}
    return Response.json(raw)
  })
  for(const provider of ['anthropic','openai']){
    const native=provider==='anthropic',seen=[]
    const options=native?{...settings,provider,upstream:'anthropic-sonnet',model:'claude-sonnet-5-5'}:settings
    const client=pworkerClient({...options,exchange(body,send){seen.push(body);return send()}})
    const out=await run('Ion',[],{client})
    assert.equal(out.withHistory,false)
    assert.equal(out.model,options.model)
    assert.equal(out.provider,provider)
    assert.ok(out.response&&!JSON.stringify(out).includes('ignored'))
    assert.equal(out.usage.inputTokens,26)
    assert.equal(out.usage.usd,native?null:0.06)
    assert.equal(seen.length,2)
    assert.equal(seen[0].tools.length,67)
    if(native)assert.equal(seen[0].tool_choice.disable_parallel_tool_use,true)
    else{
      assert.equal(seen[0].reasoning_effort,'none')
      assert.equal(seen[0].parallel_tool_calls,false)
    }
    const [url,init]=calls.at(-1)
    assert.equal(url,'http://127.0.0.1:18080/u/'+options.upstream+(native?'/v1/messages':'/v1/chat/completions'))
    assert.equal(init.headers['x-pworker-job'],'job-test')
    assert.equal(init.redirect,'error')
    assert.equal(init.credentials,'omit')
    assert.equal(init.headers.authorization,undefined)
  }
  assert.equal(mock.mock.callCount(),4)
})

test('provider failures, multiple calls and cancellation fail closed',async t=>{
  const client=pworkerClient(settings)
  const mock=t.mock.method(globalThis,'fetch',async()=>new Response('secret',{status:401,statusText:'private'}))
  await assert.rejects(run('Ion',[],{client}),{message:'API openai HTTP 401'})
  mock.mock.mockImplementation(async()=>Response.json({choices:[{message:{tool_calls:[{},{}]}}]}))
  const out=await run('Ion',[],{client})
  assert.ok(out.error)
  assert.equal(out.calls.length,0)
  assert.doesNotMatch(JSON.stringify(out),/secret|private/)
  await assert.rejects(run('Ion',[],{client,signal:AbortSignal.abort()}),{name:'AbortError'})
})

test('failed API proposals preserve inspectable function IDs but never raw prose or nested data',async()=>{
  const calls=[
    {type:'function',function:{name:'draw_node',arguments:'{'}},
    {type:'function',function:{name:'draw_shape',arguments:'{"shape":"$literal.Ion","nested":{"key":"private data"}}'}}
  ]
  const exchange=async()=>({choices:[{message:{content:'hidden prose',tool_calls:calls}}]})
  const client=pworkerClient({...settings,exchange})
  const out=await run('Ion',[],{client})
  assert.equal(out.calls.length,0)
  assert.deepEqual(out.trace[0].attempted,[{name:'draw_node',args:null},{name:'draw_shape',args:{shape:'$literal.Ion',nested:null}}])
  assert.doesNotMatch(JSON.stringify(out),/hidden prose|private data/)
})
