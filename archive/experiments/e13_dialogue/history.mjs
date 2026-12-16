// Exercise a long mixed-topic session with fixed public rVSS readings. No private transcript needed.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {createChat} from '../../browser/chat.mjs'
import {signature} from '../../browser/repetition.mjs'
import {parseCircuit} from '../../../soplang-nlu/lib/syntax.mjs'
const bytes=async p=>Uint8Array.from(await readFile(p)).buffer
const model=await bytes(process.argv[2]),wasm=await bytes(new URL('../../browser/kernels.wasm',import.meta.url))
const rows=JSON.parse(await readFile(new URL('./rvss-inputs.json',import.meta.url))).slice(0,12)
const bot=await createChat(model,wasm,parseCircuit)
const counts=[],replies=[]
let stops=0,drops=0
const wires=input=>input.reduce((n,c)=>n+c.split('\n').length,0)
for(const {input} of rows) {
  let trimmed=0
  const n=3+wires(input)+input.length
  while(counts.reduce((a,b)=>a+b,n)>88)trimmed+=counts.shift()
  const r=await bot.respond(input)
  assert.equal(r.historyTurns,counts.length)
  assert.equal(r.trimmed,trimmed)
  assert.equal(r.wires,wires(r.output))
  assert.equal(r.drift,0)
  assert.equal(r.output.length,r.sentences.length)
  assert.equal(r.sentences.length,new Set(r.sentences.map(signature)).size)
  stops+=Number(r.status==='repeat-stop')
  drops+=Number(trimmed>0)
  counts.push(n+r.wires+r.output.length+1)
  replies.push(r)
}
assert.ok(stops>0&&drops>0)
bot.reset()
for(const [i,{input}] of rows.entries()){
  if(i===4)await assert.rejects(bot.respond(Array(90).fill(input[0])),/too long/)
  assert.deepEqual(await bot.respond(input),replies[i])
}
console.log(JSON.stringify({turns:rows.length,stops,drops,replay:true,rollback:true}))
