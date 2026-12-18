import test from 'node:test'
import assert from 'node:assert/strict'
import {resources} from '../../simulated_conversation/world.mjs'
import {ordinary} from '../../compare/scoring.mjs'
import {restored} from './restored.mjs'

function fixture(miss){
  let turn=0
  return {begin(){
    const name=['Ion','Zane'][turn++]
    let done=miss&&turn===1
    return ()=>{
      if(done)return null
      done=true
      return {type:'tool.draw-node',args:{name:'literal.'+name}}
    }
  }}
}

test('strict score isolates prior state damage without supplying a current action',async()=>{
  const ctx=await resources()
  try{
    const group=[]
    for(const name of ['Ion','Zane']){
      const text='Add a node called '+name+'.'
      const {syntax,readerError}=await ctx.read(text)
      assert.equal(readerError,'')
      group.push({text,syntax,module:'simulated',split:'transfer',
        calls:'@t1 tool.draw-node name=$literal.'+name,expected:'node '+name+'.'})
    }
    const runtime=ctx.runtime
    assert.deepEqual(await ordinary(runtime,fixture(false),group),[true,true])
    assert.deepEqual(await ordinary(runtime,fixture(true),group),[false,false])
    const fixed=await restored(runtime,group,fixture(true))
    assert.deepEqual(fixed.map(r=>r.ok),[false,true])
    assert.deepEqual(fixed[0].calls,[])
    const clean=await restored(runtime,group,null)
    assert.deepEqual(clean.map(x=>x.key),fixed.map(x=>x.key))
    assert.notEqual(clean[1].key,(await restored(runtime,[group[1]],null))[0].key)
  }finally{await ctx.close()}
})
