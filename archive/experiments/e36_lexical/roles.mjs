// Fresh E29 sessions. Change the question without changing either assignment.
import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {createSession} from '../../../nlu-demo/docs/session.mjs'
import manifest from '../../../nlu-demo/docs/build/manifest.mjs'

const sha256=manifest.files['wire/wireVSS.zip'].sha256
assert.equal(sha256,'5370c875cbc420b70a0c4aa4de13bfd4bafcca085c5662a71e32fe08340632ad')
globalThis.fetch=async u=>{
  assert.equal(new URL(u).protocol,'file:')
  return new Response(await readFile(u))
}
const bot=await createSession('rvss','browser')
const pairs=[['Nina','Oscar'],['Vera','Hugo'],['Ruby','Milo'],['Daisy','Simon'],
             ['Alice','Bob'],['Oscar','Nora'],['Leo','Marie'],['Iris','Quinn']]
const rows=[]
for(const pair of pairs)for(const swap of [false,true])for(const reverse of [false,true]){
  const [visitor,assistant]=swap?pair.slice().reverse():pair
  const facts=[`My name is ${visitor}.`,`Your name is ${assistant}.`]
  if(reverse)facts.reverse()
  const answers=[]
  for(const pronoun of ['my','your']){
    bot.reset()
    const r=await bot.respond(facts.join(' ')+` What is ${pronoun} name?`)
    assert.equal(r.historyTurns,0)
    const tokens=r.text.toLowerCase().match(/[a-z]+/g)??[]
    const hits=[visitor,assistant].filter(v=>tokens.includes(v.toLowerCase()))
    answers.push({answer:r.text,choice:hits.length===1?hits[0]:null,
                  both:hits.length===2,inputs:r.input.length})
  }
  rows.push({visitor,assistant,reverse,answers})
}
await bot.close()
const count=f=>rows.filter(f).length
const report={sha256,reader:manifest.versions.rvss,contexts:rows.length,
  three_readings:rows.flatMap(r=>r.answers).filter(a=>a.inputs===3).length,
  my_only:count(r=>r.answers[0].choice===r.visitor),
  your_only:count(r=>r.answers[1].choice===r.assistant),
  both_correct:count(r=>r.answers[0].choice===r.visitor&&r.answers[1].choice===r.assistant),
  same_name_twice:count(r=>r.answers[0].choice&&r.answers[0].choice===r.answers[1].choice),
  identical_text:count(r=>r.answers[0].answer===r.answers[1].answer),
  no_single_name:rows.flatMap(r=>r.answers).filter(a=>!a.choice).length}
console.log(report)
await writeFile(new URL('roles.json',import.meta.url),JSON.stringify({report,rows},null,2)+'\n')
