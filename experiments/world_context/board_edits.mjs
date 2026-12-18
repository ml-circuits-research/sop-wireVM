// Recover the literal names of both endpoints from the original training board.
// Only carry over a referenced node if its full label is present as a reader value.
import {createReadStream} from 'node:fs'
import {createInterface} from 'node:readline'
import {join} from 'node:path'
import {strict as assert} from 'node:assert'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {perception,get} from '../../browser/editor-wires.mjs'
const {begin,runtime}=await initRuntime(),k=Number(process.argv[2])
let idx=-1
try{
  outer:for await(const line of createInterface({input:createReadStream(join(process.env.WORKDIR,'boards-v1','edits.jsonl'))})){
    if(++idx%4!==k)continue
    const r=JSON.parse(line),[call]=parseProgram(r.calls)
    assert.ok(r.split==='train'&&r.example!=='context')
    const words=new Map(perception(runtime.host,sentences(r.syntax),0).filter(w=>w.type==='vm.value').map(w=>[w.id,get(w,'text')]))
    const labels={}
    if(call.type==='tool.draw-node'){
      labels.name=words.get(call.args.name)
      if(!labels.name)continue
    }else{
      const state=begin(r)
      for(const role of call.type==='tool.draw-arrow'?['from','to']:['target']){
        const o=state.scene.objects.find(o=>o.id===call.args[role])
        if(o?.kind!=='node'||![...words.values()].includes(o.label))continue outer
        labels[role]=o.label
      }
    }
    console.log(JSON.stringify({idx,labels,call}))
  }
}finally{await runtime.lib.close()}
