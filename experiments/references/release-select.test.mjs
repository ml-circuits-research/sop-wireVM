import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {test} from 'node:test'
import {decide} from './release-select.mjs'

const json=path=>JSON.parse(readFileSync(new URL(path,import.meta.url)))
const plain=json('./release-plain-dev.json')
const tool=json('./results/round/linked-toolVSS-731-selection.json')
const wire=json('./results/round/linked-wireVSS-731-selection.json')

test('release selection preserves the primary experiment and rejects dialogue loss',()=>{
  const text=JSON.stringify(tool)
  const choice=decide(plain.scores,tool)
  assert.equal(choice.experimental,8)
  assert.equal(choice.promotion,7)
  assert.deepEqual(choice.candidates.filter(x=>!x.regressions.length).map(x=>x.epoch),[7])
  assert.deepEqual(choice.candidates[7].regressions,['dialog'])
  assert.equal(JSON.stringify(tool),text)
})

test('keep the installed wireVSS when all development gains cost drawing accuracy',()=>{
  const {outcomes}=json('../turn-audit/results/wireVSS-dev.json')
  const prior=Object.fromEntries(Object.entries(outcomes).map(([k,v])=>[k,[v.own,v.n]]))
  const choice=decide(prior,wire)
  assert.equal(choice.promotion,null)
  assert.deepEqual(choice.candidates[1].regressions,['draw'])
})

test('rank compatible epochs by all requests and keep the earliest tie',()=>{
  const fixture=structuredClone(tool)
  for(const epoch of [4,6]){
    const row=fixture.curve[epoch-1]
    Object.assign(row,{draw:[8500,11506],dialog:[4520,8197],all:[13720,20604]})
  }
  const choice=decide(plain.scores,fixture)
  assert.equal(choice.promotion,4)
  fixture.curve[5].dialog[1]--
  assert.throws(()=>decide(plain.scores,fixture))
})

test('retaining both domains without overall improvement does not trigger deployment',()=>{
  const prior={...plain.scores,draw:[8563,11506],dialog:[4514,8197],supplement:[634,901],all:[13711,20604]}
  assert.equal(decide(prior,tool).promotion,null)
})
