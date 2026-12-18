import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {apiRequest,pworkerClient} from './engine.mjs'
import {singleWireClient,parseSingle} from './single.mjs'

const runtime={...combined(catalog,{library:await library()}),parse:decode}
test.after(()=>runtime.lib.close())
const syntax=sentences(JSON.parse(readFileSync(new URL('../../tests/js/capability-readings.json',import.meta.url))).Ion)
const create='@t1 tool.draw-node name=$literal.Ion'
const copy='@t2 tool.draw-copy target=$obj1'
const run=(state,lines,inputs,extra={})=>apiRequest(runtime,state,syntax,'Ion',{
  client:singleWireClient({model:'fixture',provider:'mock',async completeWire(input){
    inputs.push(input)
    assert(lines.length)
    return {raw:lines.shift(),usage:{requests:1}}
  }}),capture:true,...extra
})

test('one new SOP wire, never a paragraph, two commands or a reused label',()=>{
  assert.equal(parseSingle('STOP',[]),null)
  const first=parseSingle(create,[])
  assert.equal(first.args.name,'literal.Ion')
  assert.equal(parseSingle(copy,[first]).args.target,'obj1')
  for(const bad of ['',copy,'Sure! '+create,create+' '+copy,create+'\n'+copy,create+' name=$literal.Ion'])
    assert.throws(()=>parseSingle(bad,[]))
  assert.throws(()=>parseSingle(create,[first]))
})

test('available pointers are causal and failed steps do not change the SOP prefix',async()=>{
  const initialState=start(initial([])),inputs=[]
  const answer=await run(initialState,['@t1 tool.draw-copy target=$obj1',create,copy,'STOP'],inputs)
  assert.equal(answer.error,undefined)
  assert.equal(answer.repaired,true)
  assert.equal(answer.session.scene.objects.length,2)
  assert.equal(initialState.scene.objects.length,0)
  assert.equal(answer.trace[0].before,answer.trace[0].after)
  assert.equal(answer.trace[0].after,answer.trace[1].before)
  assert.equal(answer.trace[1].after,answer.trace[2].before)
  assert.match(inputs[0].text,/channel.turn \$user/)
  assert.match(inputs[0].text,/vm.value .*\$literal.Ion/)
  assert.doesNotMatch(inputs[0].text,/\$obj1/)
  assert.match(inputs[1].text,/Unreachable pointer/)
  assert.match(inputs[2].text,/draw.node .*\$obj1/)
  assert.ok(inputs.every(i=>!i.tools))
  assert.equal(inputs[0].system.split('\n').filter(x=>x.startsWith('tool.')).length,66)
  await assert.rejects(run(initialState,[],[],{history:[]}),/current request/)
  const failure=await run(initialState,[create,'I already did it.','STOP'],[])
  assert.equal(failure.session,initialState)
  assert.equal(failure.response,'')
  assert(failure.error)
})

test('plain requests use no native functions and reject a truncated but parseable wire',async t=>{
  for(const provider of ['openai','anthropic']){
    const c=pworkerClient({provider,model:'fixture',job:'job-offline',purpose:'test',upstream:'offline'})
    let truncated=true
    const fake=t.mock.method(globalThis,'fetch',async(url,{body})=>{
      assert.equal(new URL(url).origin,'http://127.0.0.1:18080')
      const payload=JSON.parse(body)
      for(const name of ['tools','tool_choice','parallel_tool_calls'])assert(!Object.hasOwn(payload,name))
      return Response.json(provider==='openai'?
        {choices:[{message:{content:create},finish_reason:truncated?'length':'stop'}]}:
        {content:[{type:'text',text:create}],stop_reason:truncated?'max_tokens':'end_turn'})
    })
    const query=()=>c.completeWire({text:'Ion',system:'SOP'})
    assert.equal((await query()).raw,'')
    truncated=false
    assert.equal((await query()).raw,create)
    fake.mock.restore()
  }
})

test('the live instruction is identical to the corrected experimental instruction and supports pilot replay',async()=>{
  const {wirePolicy}=await import('./single.mjs')
  const {receipts}=await import('../api-diagnostic/receipt.mjs')
  const before=wirePolicy(runtime,'single-sop-wire')
  const revised=await receipts({wire:input=>input.system}).wire({system:before})
  assert.equal(wirePolicy(runtime),revised)
  assert.notEqual(before,revised)
  assert.throws(()=>wirePolicy(runtime,'custom'))
})

test('Opus and Sol receive the same single wire task with their supported low effort options',async t=>{
  for(const [provider,model] of [['anthropic','claude-opus-5-5'],['openai','gpt-6.2-sol']]){
    const client=pworkerClient({provider,model,job:'job-offline',purpose:'test',upstream:'offline'})
    const fake=t.mock.method(globalThis,'fetch',async(url,{body})=>{
      const payload=JSON.parse(body)
      assert.equal(payload.model,model)
      assert.equal(payload.messages.at(-1).content,'Ion')
      assert(!payload.tools)
      if(provider==='anthropic'){
        assert.equal(payload.max_tokens,2048)
        assert.equal(payload.thinking.type,'adaptive')
        assert.equal(payload.output_config.effort,'low')
        return Response.json({content:[{type:'thinking',thinking:'hidden'},{type:'text',text:create}],stop_reason:'end_turn'})
      }
      assert.equal(payload.max_completion_tokens,2048)
      assert.equal(payload.reasoning_effort,'low')
      return Response.json({choices:[{message:{content:create},finish_reason:'stop'}]})
    })
    assert.equal((await client.completeWire({text:'Ion',system:'SOP'})).raw,create)
    fake.mock.restore()
  }
})
