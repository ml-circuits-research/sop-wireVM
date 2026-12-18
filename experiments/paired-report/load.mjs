import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {compileState,SOPWorldInstance} from '../../browser/sop-world-instance.mjs'
import {compileMenu} from '../../browser/policy-contract.mjs'
import {get,all} from '../../browser/editor-wires.mjs'
import {wires} from '../schema_tools/load.mjs'
import {reportPair} from './provider.mjs'

const read=path=>readFileSync(path,'utf8')
const local=path=>read(import.meta.dirname+'/'+path)
const [owner]=wires(local('worlds/modules.sop'))
const [op,result]=all(owner,'exports')
const action=local('schemas/tools/paired-report.sop')
const receipt=local('schemas/worlds/paired-report.sop')
const described=compileState([read('schemas/wirevm.sop'),action,receipt],{dialogue:[op,result]})
const active=Object.fromEntries(wires(read('worlds/editor/modules.sop')).flatMap(w=>
  all(w,'exports').map(k=>[k,get(w,'name')])))
assert.equal(get(owner,'name'),'dialogue')
assert.equal(active['tool.call'],'vm')
assert.deepEqual(all(owner,'imports'),['vm'])
assert.deepEqual([op,result],['tool.dialog-report-pair','dialog.paired-report'])
for(const [name,fields] of Object.entries(described.fields)){
  assert(!active[name])
  for(const d of Object.values(fields))for(const ref of d.to??[])
    assert(active[ref]==='dialogue'||Object.hasOwn(described.fields,ref))
}
const params=compileState([read('schemas/wirevm.sop')],{params:['tool.param']})
const choices=wires(action).filter(w=>w.type==='tool.param')
const fields=Object.keys(described.fields[op])
assert.deepEqual(choices.map(w=>get(w,'key')),fields)
for(const [i,w] of choices.entries()){
  new SOPWorldInstance(params,[w])
  assert(get(w,'twire')===op&&Number(get(w,'position'))===i+1&&get(w,'accepts')==='wire')
}
const contract=compileState([read('schemas/worlds/editor/effects.sop')],{effect:['state.effect']})
const row=SOPWorldInstance.fromSOP(contract,local('worlds/effects.sop')).one('state.effect')
const effect=Object.fromEntries(['must','may','many','writes'].map(k=>[k,all(row,k)]))
assert.deepEqual(all(row,'call'),[op])
assert.deepEqual(effect,{must:[result],may:[],many:[],writes:[]})

export function withPair(runtime){
  const lib=runtime.lib
  assert(!lib.profile.fields[op]&&!lib.profile.fields[result])
  const profile={...lib.profile,fields:{...lib.profile.fields,...described.fields},
    bases:{...lib.profile.bases,...described.bases}}
  const config=compileMenu({...lib.config,classes:[...lib.config.classes,result]},
    [...lib.config.ops.slice(1),op],profile)
  assert.deepEqual(config.ops.slice(0,-1),lib.config.ops)
  return {...runtime,lib:{...lib,profile,config,extra:[...lib.extra,op],reportPair,
    effects:{...lib.effects,[op]:effect}}}
}
