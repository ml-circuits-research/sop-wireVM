import test from 'node:test'
import assert from 'node:assert/strict'
import {review,independent,vote} from './peer.mjs'

test('expectation is blind and a refusal cannot become a committed effect',async()=>{
  const turn={text:'Where is it?',publicContext:'public',before:'private',goal:'private',
    events:[{action:'private',error:'failure'},{action:'lookup',result:'finding'},{action:'report',result:'Oslo'}],
    program:'lookup then report',after:'saved',response:'Oslo'}
  const log=[]
  const r=await review(turn,{async message(input){
    log.push(JSON.parse(input.text))
    return {text:log.length===1?'answer the place':'{"verdict":"accept","reason":"correct city"}'}
  }})
  assert.deepEqual(log[0],{request:turn.text,public_input:'public'})
  assert.equal(log[1].expected,'answer the place')
  assert.equal(log[1].committed.length,2)
  assert(!JSON.stringify(log).includes('private'))
  assert.equal(r.verdict,'accept')
  await assert.rejects(review({...turn,error:'rolled back'},null))
})
test('invalid votes and self review never approve targets',()=>{
  const human={model:'one',upstream:'a'},assistant={model:'two',upstream:'b'}
  const config={human,assistant,design:'board',seed:'fresh'}
  for(const actor of [human,assistant,{model:'one',upstream:'new'}])assert.throws(()=>independent(config,actor))
  assert.throws(()=>vote('{"verdict":"accept","reason":""}'))
  assert.throws(()=>vote('looks good'))
  assert.equal(vote('```json\n{"verdict":"context","reason":"incomplete"}\n```').verdict,'context')
})
