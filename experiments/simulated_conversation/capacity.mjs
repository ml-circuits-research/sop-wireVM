// Reproducible input-capacity controls. No policy predictions, no API calls.
// Run at the repository root. CSV goes to stdout, JSON summary to stderr.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {activeMemory, dump} from '../../browser/editor-state.mjs'
import {context} from '../../browser/editor-vm.mjs'
import {get, perception} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {digest,initialWorld,resources,restored} from './world.mjs'

const count=100
// Controls draw from the training vocabularies, never real requests or held-out traces.
const source=JSON.parse(execFileSync('python3',['-B','-c',`
import json
from experiments.simulated_conversation.goals import rows
ids=rows('tools/capabilities/identity.csv')
train=next(r for r in ids if r['split']=='train')
exclude={w.casefold() for r in ids if r['split']!='train' for w in r['names'].split()}
names=train['names'].split()
names.extend(next(r['values'].split() for r in rows('experiments/editor/dialogue/values.csv') if r['field']=='name'))
names.extend(r['value'] for r in rows('experiments/editor/client-pools.csv') if r['pool']=='name')
print(json.dumps(dict(names=list(dict.fromkeys(w for w in names if w.isalpha() and w.casefold() not in exclude)),
                      cities=train['places'].split())))
`],{encoding:'utf8'}))
const names=source.names.slice(0,count)
assert.equal(new Set(names.map(v=>v.toLowerCase())).size,count)
const roles=['friend','cousin','colleague','mentor']
const op=(type,args)=>({type:'tool.'+type,args})
const link=(role,kind='kind.person')=>op('frame-link',{
  parent:'party.user',relation:'relation.role',role:'literal.'+role,kind})
const put=(key,value,act='write')=>op('frame-set',{
  subject:'d1',field:'field.'+key,value:'literal.'+value,act:'act.'+act})
const scenarios=['lookup','correction','contact','node']

function control(scenario,i){
  const name=names[i]
  if(scenario==='node')return {
    text:'Add a node named '+name+'.',steps:[op('draw-node',{name:'literal.'+name})],
    verify(s){
      assert.equal(s.scene.objects.length,i+1)
      assert.equal(s.scene.objects.at(-1).label,name)
      assert.equal(s.back.length,i+1)
    }}
  if(scenario==='contact')return {
    text:i?'I have another friend named '+name+'.':'My friend is named '+name+'.',
    steps:[link('friend','fresh.person'),put('name',name)],
    verify(s){
      assert.equal(s.world.entities.length,i+1)
      assert.equal(s.world.journal.length,i+1)
      assert.equal(s.world.journal.at(-1).value,name)
      assert.equal(new Set(s.world.journal.map(f=>f.subject)).size,i+1)
    }}
  const k=i%roles.length,role=roles[k],first=i<roles.length
  const lookup=!first&&scenario==='lookup'
  const n=scenario==='lookup'?0:Math.floor(i/roles.length)
  const city=source.cities[(k+n)%source.cities.length]
  const text=lookup?'Where does my '+role+' live?':
    (first?'My ':'Correction, my ')+role+' lives in '+city+'.'
  const steps=lookup?[link(role),op('frame-lookup',{subject:'d1',field:'field.city'}),
    tx=>op('dialog-report',{finding:tx.observations.findLast(w=>w.type==='dialog.finding').id})]:
    [link(role),put('city',city,first?'write':'correct')]
  return {text,steps,verify(s,answer){
    const subject=s.world.entities.find(([,parent,r])=>parent==='user'&&r===role)[0]
    const fact=s.world.journal.findLast(f=>f.subject===subject&&f.field==='city')
    assert.equal(fact.value,city)
    assert.equal(s.world.entities.length,Math.min(i+1,roles.length))
    assert.equal(s.world.journal.length,lookup?roles.length:i+1)
    if(lookup)assert.equal(answer,city+'.')
  }}
}

const wires=sop=>sop.split('\n').length
async function run(ctx,scenario){
  const {runtime}=ctx, {host,lib:{config}}=runtime
  const rows=[]
  let saved=initialWorld(runtime)
  let state=restored(runtime,saved)
  for(let i=0;i<count;i++){
    const {text,steps,verify}=control(scenario,i)
    const read=await ctx.read(text)
    assert(read.syntax,read.readerError||text)
    const reading=sentences(read.syntax)
    const tx=request(runtime,state,reading,text)
    const before=wires(saved)
    const publicState=context(host,state), inputs=perception(host,reading,state.index)
    const ids=[...publicState,...inputs,...tx.markers].map(w=>w.id)
    assert.deepEqual(tx.enc.handles.slice(config.public.length),[...ids,null])
    const positions=[tx.enc.features.length]
    const actions=[]
    assert.equal(positions[0],ids.length+1)
    for(const step of steps){
      const call=typeof step==='function'?step(tx):step
      // Only validate reference availability and type. Deliberately do not
      // call editor-network.choose or truncate oversized inputs.
      wireTarget(config,tx.enc,call)
      await tx.step(call)
      actions.push(call)
      positions.push(tx.enc.features.length)
      assert.equal(positions.at(-1),positions[0]+tx.observations.length+actions.length)
    }
    wireTarget(config,tx.enc,null)
    const result=tx.finish()
    assert(result.response)
    saved=dump(host,result.session)
    // Validate and byte-compare the serialized state on every turn. Use
    // only the restored state as the input of the next transaction.
    state=restored(runtime,saved)
    assert.equal(state.index,2*(i+1))
    verify(state,result.response)
    const current=[...state.current].length, after=wires(saved)
    const active=activeMemory(state).filter(w=>w.type==='dialog.claim')
    assert(active.every(w=>get(w,'polarity')==='positive'))
    rows.push({scenario,request:i+1,text,saved_before:before,saved_after:after,
      current_after:current,checkpoint_wires_after:after-current,saved_bytes_after:Buffer.byteLength(saved),
      claims_after:state.world.journal.length,active_claims_after:active.length,
      public_state_before:publicState.length,request_wires:inputs.length,markers:tx.markers.length,
      published:tx.observations.length,calls:actions.length,positions:positions.join(' '),
      first_positions:positions[0],stop_positions:positions.at(-1),
      overflow:positions.at(-1)>config.positions?1:0})
  }
  const over=rows.filter(r=>r.overflow)
  return {rows,summary:{
    requests:rows.length,reopened:rows.length,
    peak:Math.max(...rows.map(r=>r.stop_positions)),over_limit:over.length,
    first_over:over[0]?.request??null,
    first_initial_over:rows.find(r=>r.first_positions>config.positions)?.request??null,
    saved_sha256:digest(saved)
  }}
}

const quote=v=>typeof v==='string'?'"'+v.replaceAll('"','""')+'"':v
const ctx=await resources()
try{
  const {config}=ctx.runtime.lib
  const rows=[],controls={}
  for(const scenario of scenarios){
    const result=await run(ctx,scenario)
    rows.push(...result.rows)
    controls[scenario]=result.summary
  }
  const csv=Object.keys(rows[0]).join(',')+'\n'+rows.map(r=>Object.values(r).map(quote).join(',')).join('\n')+'\n'
  process.stdout.write(csv)
  console.error(JSON.stringify({stamps:ctx.stamps,operations:config.ops.length-1,
    positions:config.positions,workingWires:config.workingWires,catalogue:config.public.length,
    controls,csv_sha256:digest(csv)},null,2))
}finally{
  await ctx.close()
}
