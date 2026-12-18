// Negative and positive controls using public training inputs. These alternatives
// are never emitted as training recipes and do not change the original sessions.
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'
import {execute} from '../dialogue-capabilities/executor.mjs'
import {resources,restored} from './world.mjs'
import {view} from '../../browser/editor-dialogue.mjs'
import {dump} from '../../browser/editor-state.mjs'

function source(name,id,turn){
  const script=`
from pathlib import Path
import json,sys
sys.path.insert(0,'experiments/simulated_conversation')
from curate import Edition
module,identifier,turn=sys.argv[1:]
edition=Edition(Path('../sop-llm-dataset/dataset/assistant')/module)
[row]=[item['row'] for meta,batch in edition.sessions() if meta['session']==identifier
       for item in batch['turns'] if item['row']['turn']==turn]
print(json.dumps([row['text'],row['before']]))
`
  return JSON.parse(execFileSync('python3',['-B','-c',script,name,id,String(turn)]))
}

const ctx=await resources()
try{
  const [text,before]=source('simulated-conversation-human-partner-agy-observed-terra-unfinished-v1',
    'fdde1aea1f95a217e1b1d190',0)
  const link='tool.frame-link parent=$party.user relation=$relation.role role=$literal.trip kind=$fresh.event'
  const place='tool.frame-set subject=$d1 field=$field.place act=$act.write value=$literal.Oslo'
  const time='tool.frame-set subject=$d1 field=$field.time act=$act.write value=$literal.Saturday'
  async function run(text,before,actions){
    const tape=[...actions.map((op,i)=>'@t'+(i+1)+' '+op),'STOP']
    const result=await execute(ctx,before,text,{async wire(){assert(tape.length);return {raw:tape.shift(),usage:{}}}})
    assert.equal(result.turn.error,'')
    assert(!tape.length&&!result.turn.repaired)
    const {scene,world}=restored(ctx.runtime,result.turn.after)
    assert.equal(scene.objects.length,0)
    const claims=[...view(world).facts.values()].filter(c=>c.positive)
      .map(c=>[c.subject,c.field,c.value,c.speaker]).sort()
    assert.equal(new Set(claims.map(c=>c[0])).size,1)
    console.log(text,claims,result.turn.response)
    return {claims,scene,world,saved:dump(ctx.runtime.host,result.state)}
  }
  const partial=await run(text,before,[link,place])
  const forward=await run(text,before,[link,place,time])
  const reverse=await run(text,before,[link,time,place])
  assert.equal(partial.claims.length,1)
  assert.deepEqual(forward.claims,reverse.claims)
  assert.deepEqual(forward.claims.map(c=>c.slice(1)),[['place','Oslo','user'],['time','Saturday','user']])
  assert.notEqual(forward.saved,reverse.saved)
  const [question,snapshot]=source('simulated-conversation-human-partner-devin-observed-terra-v1',
    'd7c03a86d1d2890f308c66e2',1)
  const state=restored(ctx.runtime,snapshot)
  assert.equal(state.scene.objects.length,0)
  const book=await run(question,snapshot,['tool.dialog-resolve mention=$literal.It',
    'tool.frame-set subject=$d1 field=$field.colour act=$act.write value=$literal.pink'])
  assert.deepEqual(book.scene,state.scene)
  assert.deepEqual(book.claims.map(c=>c.slice(1)),[['colour','pink','user'],['name','Owen','user']])
}finally{await ctx.close()}
