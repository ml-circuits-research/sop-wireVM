// The deployment choice is intentionally separate from training selection.
// Only compare full development outcomes for one architecture and one seed.
import assert from 'node:assert/strict'
export function decide(prior,record){
  const required=['draw','dialog']
  for(const key of [...required,'supplement','all']){
    const [n,total]=prior[key]
    assert(Number.isInteger(n)&&n>=0&&n<=total)
    assert(Number.isInteger(total)&&total>0)
  }
  for(const field of [0,1])
    assert.equal(prior.draw[field]+prior.dialog[field]+prior.supplement[field],prior.all[field])
  const original=record.curve.find(x=>x.epoch===record.selected)
  assert(original&&original.all[0]===Math.max(...record.curve.map(x=>x.all[0])))
  const candidates=record.curve.map((x,i)=>{
    assert.equal(x.epoch,i+1)
    for(const key of [...required,'all']){
      const [n,total]=x[key]
      assert.equal(total,prior[key][1])
      assert(Number.isInteger(n)&&n>=0&&n<=total)
    }
    const supplement=x.all[0]-x.draw[0]-x.dialog[0]
    assert(supplement>=0&&supplement<=prior.supplement[1])
    const regressions=required.filter(key=>x[key][0]<prior[key][0])
    return {epoch:x.epoch,draw:x.draw[0],dialog:x.dialog[0],supplement,all:x.all[0],regressions}
  })
  const eligible=candidates.filter(x=>!x.regressions.length)
    .sort((a,b)=>b.all-a.all||a.epoch-b.epoch)
  return {
    rule:'Keep both drawing and dialogue at or above the installed policy. Rank eligible epochs by all autonomous development successes, then by earliest epoch. Require an overall gain.',
    previous:prior,experimental:record.selected,candidates,
    promotion:eligible[0]?.all>prior.all[0]?eligible[0].epoch:null,
  }
}
