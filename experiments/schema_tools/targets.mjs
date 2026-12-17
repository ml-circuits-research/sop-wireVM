import {compileMenu,wireTarget} from '../../browser/policy-contract.mjs'
import {menu,modelInputs} from './frames.mjs'
import {represent} from '../../browser/editor-wires.mjs'
import {prompt} from '../../browser/editor.mjs'
import {program} from './translate.mjs'

export function targets(c,lib){
  const alt=compileMenu(lib.config,menu(c,lib),lib.profile)
  const counters={},peaks={},language=[]
  const count=(key,value=1)=>{counters[key]=(counters[key]??0)+value}
  function one(config,enc,calls,blocks,key){
    for(let i=0;i<calls.length;i++){
      const row=wireTarget(config,enc,calls[i])
      if(row.length!==2+Math.max(...config.slots.map(s=>s.length)))throw Error('Bad width')
      count(key+'|arguments',Object.keys(calls[i].args).length)
      if(Object.keys(calls[i].args).length===4)count(key+'|four')
      enc.add(blocks[i])
    }
    wireTarget(config,enc,null)
    if(enc.features.length>config.positions)throw Error('Overflow '+key)
    count(key+'|decisions',calls.length+1)
    count(key+'|programs')
    peaks[key+'|positions']=Math.max(peaks[key+'|positions']??0,enc.features.length)
  }
  function inspect({row,original,candidate,calls,outputs,translated,seen,current,text}){
    const part=(row.example==='context'?'context':row.split)+'|'
    const {enc,board}=modelInputs(lib,current,row.text,candidate)
    const baseline=represent(c,original.state,original.inputs)
    one(c,baseline,calls,outputs,part+'baseline')
    one(alt,enc,translated,seen.map((block,i)=>[candidate.published.find(w=>w.id==='t'+(i+1)),...block]),part+'alternative')
    language.push([part+'baseline',prompt(c,current,row.text,original.inputs),program(calls)])
    language.push([part+'alternative',board,text])
  }
  return {inspect,report:{counters,peaks,examples:{},language,sizes:{baseline:c.ops.length-1,alternative:alt.ops.length-1}}}
}
