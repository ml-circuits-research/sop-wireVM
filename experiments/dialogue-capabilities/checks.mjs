import assert from 'node:assert/strict'
import {get} from '../../browser/editor-wires.mjs'
import {assess} from './assess.mjs'
import {execute,fixtureClient,prepare} from './executor.mjs'

export async function controls(ctx,rows){
  assert.equal(new Set(rows.map(r=>r.probe.id)).size,24)
  // The negative probes must exercise today's actual contract. If the
  // menu gains a set consumer or an addressable colour, revisit the controls.
  const {profile,config}=ctx.runtime.lib
  const possible=profile.bases['frames.set']
  assert(possible.includes('frames.set'))
  assert(!config.types.flatMap(Object.values).some(t=>possible.includes(t)))
  assert(!config.public.some(w=>w.type==='vm.value'&&['grey','gray'].includes(get(w,'text'))))
  const tested=rows.map(row=>assess(row,row.witness))
  for(const [i,{probe,witness}] of rows.entries()){
    const check=tested[i]
    assert.equal(check.ok,!probe.barrier,probe.id+' '+JSON.stringify(check))
    if(probe.barrier==='incomplete response'){
      assert(check.evidence&&!check.visible)
      assert.equal(witness.observations.filter(w=>w.type==='vm.result').length,2)
    }
    if(probe.barrier==='contract'){
      assert(!check.committed)
      assert.equal(witness.turn.trace.find(t=>t.error).error,probe.id==='implicit-grey'?
        'Unreachable pointer tool.draw-set.value':'Use the query result before committing')
    }
  }
  const lookup=id=>rows.find(r=>r.probe.id===id)
  const change=(id,patch)=>assess(lookup(id),{...lookup(id).witness,...patch})
  // A visible answer alone must not pass with the source or evidence removed.
  const source=lookup('source').witness
  const removed=source.observations.filter(w=>w.type!=='knowledge.fact')
  assert(!change('source',{observations:removed}).evidence)
  assert(!change('source',{turn:{...source.turn,response:'Paris.'}}).visible)
  const second=lookup('another-person').witness
  const corrupted=structuredClone(second.state.world)
  corrupted.journal.at(-1).subject=corrupted.entities[0][0]
  assert(!change('another-person',{state:{...second.state,world:corrupted}}).effect)
  const inspect=lookup('inspect-node').witness
  const changed=structuredClone(inspect.state.scene)
  changed.objects.at(-1).label='Unrequested edit'
  assert(!change('inspect-node',{state:{...inspect.state,scene:changed}}).effect)
  // Failed writes to an unchanged board are not delivered acknowledgements.
  const same=lookup('already-grey')
  const retry='draw-set target=$obj1 property=$p.colour value=$literal.grey'
  const replay=steps=>execute(ctx,same.witness.turn.before,same.probe.query.text,fixtureClient(steps))
  const refused=await replay([retry])
  assert(refused.turn.error&&!assess(same,refused).ok)
  assert.equal(refused.turn.before,refused.turn.after)
  const repaired=await replay([retry,...same.probe.query.steps])
  assert(repaired.turn.repaired&&assess(same,repaired).ok)
  // Counterfactual. Two different prior cities are present in the two journals,
  // with the same current city. No one-turn policy can infer both old values if
  // even the complete first policy input (including its spelling table) matches.
  const history=lookup('previous-city')
  const [self,move]=history.probe.setup
  const twin=JSON.parse(JSON.stringify(self).replaceAll('Athens','Paris'))
  const [other]=await prepare(ctx,[{...history.probe,setup:[twin,move]}])
  assert.notEqual(history.witness.turn.before,other.witness.turn.before)
  assert.equal(history.witness.turn.tape[0].hash,other.witness.turn.tape[0].hash)
  return tested
}
