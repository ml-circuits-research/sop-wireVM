// The parent is a sequence of observations and executed programs. Never
// trust a supplied initial snapshot or pass the previous transcript to policy.
import assert from 'node:assert/strict'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {initialWorld,restored,digest} from './world.mjs'

export async function recover(ctx,prior,history=[]){
  const {runtime}=ctx
  let before=initialWorld(runtime)
  for(const row of prior){
    const {syntax}=await ctx.read(row.text)
    assert.equal(syntax,row.syntax,'Inherited reading changed')
    const state=restored(runtime,before)
    const tx=request(runtime,state,sentences(syntax),row.text)
    for(const call of parseProgram(row.program))await tx.step(call)
    const result=tx.finish()
    assert.equal(result.response,row.response,'Inherited answer changed')
    before=dump(runtime.host,result.session)
    assert.equal(digest(before),row.after,'Inherited world changed')
    history.push({you:row.text,assistant:result.response})
  }
  return before
}
