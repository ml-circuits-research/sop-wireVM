import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {network} from '../../browser/editor-network.mjs'
import {referenceNetwork} from './network.mjs'
import {space} from './space.mjs'
import {offset} from './positions.mjs'
import {represent,wire,ref,str} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {constantFeatures} from '../../browser/editor-encoder.mjs'
const bytes=p=>new Uint8Array(readFileSync(p)).buffer
const [fixture,weights,kernel]=process.argv.slice(2)
const {config:c,variant,requests}=JSON.parse(readFileSync(fixture))
const raw=bytes(weights),wasm=bytes(kernel)
const tx={state:[],inputs:[wire('v','vm.value',str('text','17')),wire('a','vm.value',str('text','5'))],
  markers:[wire('m','frames.match',ref('value','v'),ref('field','field.name'))]}
const action={type:'tool.frame-find',args:{field:'field.name',value:'v'}}
async function compare(){
  const results=[]
  for(const name of ['catalog','session',null]){
    const p=name?offset(c,name):{config:c,encode:t=>represent(c,t.state,t.inputs.concat(t.markers))}
    const e=p.encode(tx),target=wireTarget(c,e,action)
    const info=[]
    const model=await referenceNetwork(raw,wasm,p.config,{trace:r=>info.push(r)})
    const convert=space(p.config)
    const choose=model.begin()
    const invoke=()=>{
      try{return choose(e)}catch(err){if(err.message.startsWith('Missing argument'))return err.message;throw err}
    }
    const calls=[invoke()]
    e.add([wire('new','vm.value',str('text','arbitrary')),wire('later','frames.match',ref('value','new'),ref('field','field.name'))])
    calls.push(invoke())
    const mask=c.domain[target[1]].map(slot=>e.handles.filter((h,i)=>slot[e.types[i]]))
    const features=e.features.map(x=>convert(x)[variant==='twice'?'linked':variant])
    results.push({target:target.slice(2).map(i=>e.handles[i]),mask,features,calls,info})
  }
  assert.deepEqual(results[0],results[2])
  assert.deepEqual(results[1],results[2])
}
if(variant!=='control')await compare()
let answer
const model=await referenceNetwork(raw,wasm,c,{trace:q=>{answer=q}})
const old=variant==='control'?await network(raw,wasm,c):null
const output=[]
for(const input of requests){
  const choose=model.begin(),native=old?.begin()
  const steps=[]
  for(const k of input.steps){
    const e={features:input.f.slice(0,k+1),types:input.types.slice(0,c.public.length+k+1)}
    e.handles=e.types.map((_,i)=>String(i))
    answer=null
    let call
    try{call=choose(e)}catch(error){if(!error.message.startsWith('Missing argument'))throw error}
    if(native){
      let previous
      try{previous=native(e)}catch(error){if(!error.message.startsWith('Missing argument'))throw error}
      assert.deepEqual(call,previous)
    }
    // An invalid action still has operation logits for comparison.
    steps.push(answer)
  }
  output.push(steps)
}
console.log(JSON.stringify(output))
