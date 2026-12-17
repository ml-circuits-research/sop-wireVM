import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {unpack,network} from '../../browser/editor-network.mjs'
import {reading,represent,serialize} from '../../browser/editor-wires.mjs'
import {begin,parseProgram} from '../../browser/editor-vm.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {prompt} from '../../browser/editor.mjs'
globalThis.fetch=async url=>new Response(await readFile(new URL(url)))
const {parseCircuit}=await import('../../demo/dist/build/nlu/soplang-nlu.mjs')
const bytes=async p=>Uint8Array.from(await readFile(p)).buffer
const v2=process.env.WIREVM_EDITOR_VERSION==='2',work=process.env.DR+(process.env.WIREVM_EDITOR_CIRCUITS==='1'?'/circuits':process.env.WIREVM_EDITOR_WORLD==='1'?'/world':process.env.WIREVM_EDITOR_BACKGROUNDS==='1'?'/backgrounds':process.env.WIREVM_EDITOR_REFERENCES==='1'?'/reference-dialogue':process.env.WIREVM_EDITOR_STATE==='1'?'/state':process.env.WIREVM_EDITOR_DIALOGUE==='1'?'/dialogue':v2?'/next':'/common')
const people=process.argv.includes('--people')
const dest=people?work+'/typed/':v2?work+'/dist/':'models/editor/'
const c=(await unpack(await bytes(dest+'catalog.zip'))).get('catalog.json')
if(process.env.WIREVM_EDITOR_REFERENCES==='1'&&!people&&process.env.WIREVM_EDITOR_CIRCUITS!=='1'){
  const typed=(await unpack(await bytes('models/editor/references/typed/catalog.zip'))).get('catalog.json')
  c.book['talk-role-types']=typed.book['talk-role-types']
}
const replayOnly=process.argv.includes('--replay')
const models={}
for(const mode of (replayOnly?[]:['toolVSS','wireVSS']))
  models[mode]=await network(await bytes(dest+mode+'.zip'),await bytes('browser/kernels.wasm'),c)
const fixtures=JSON.parse(await readFile(work+(people?'/people-parity.json':replayOnly?'/replay.json':'/parity.json')))
const totals={}
for(const mode of ['replay',...Object.keys(models)]){
  const start=performance.now()
  let ok=0,errors=0,refused=0
  for(const f of fixtures){
    const s=restore(c,f.beforeSOP)
    assert.equal(dump(c,s),f.beforeSOP)
    const vm=begin(c,parseCircuit,s,f.input.map(x=>reading(parseCircuit,x)))
    const seen=mode==='replay'?{program:f.gold,refused:false,response:f.response,after:f.expected}:f[mode]
    let crashed,actual
    try{
      if(mode==='replay'){
        assert.equal(prompt(c,s,f.text,vm.inputs),f.prompt)
        for(const call of parseProgram(f.gold))vm.step(call)
      }else{
        const rep=represent(c,vm.state,vm.inputs),choose=models[mode].begin()
        for(;;){
          const a=choose(rep)
          if(!a)break
          rep.add(vm.step(a))
        }
      }
      actual=vm.finish()
    }catch(err){crashed=err}
    try{
      if(crashed&&!seen.refused)throw crashed
      assert.equal(Boolean(crashed),seen.refused)
      if(crashed)refused++
      else{
        const {scene,focus,names,pending,last,back,forward}=actual.session
        const snapshot={scene,focus,names,pending,last,undo:back.length,redo:forward.length}
        if(c.dialogue)snapshot.world=actual.session.world
        assert.deepEqual(snapshot,seen.after)
        if(mode==='replay'){
          assert.equal(dump(c,actual.session),f.afterSOP)
          assert.equal(actual.events.map(serialize).join(' '),f.trace)
        }
        assert.equal(actual.response,seen.response)
        assert.equal(actual.requested.map(serialize).join(' '),seen.program)
      }
      ok++
    }catch(e){
      if(errors++<4)console.error(mode,f.text,e.message.slice(0,560),e.stack.split('\n').slice(-3),seen.program,vm.calls.map(serialize))
    }
  }
  totals[mode]={ok,errors,refused,seconds:(performance.now()-start)/1000}
  console.log(mode,totals[mode])
  if(errors)process.exitCode=1
}
if(replayOnly&&!process.exitCode){
  const {ok,errors,refused}=totals.replay
  if(!ok||refused)throw Error('Incomplete reference replay')
  await writeFile(work+'/runtime-parity.json',JSON.stringify({dataset:c.dataset,matched:ok,errors,refused},null,2)+'\n')
}
if(process.env.WIREVM_EDITOR_REFERENCES==='1'&&!process.exitCode&&!replayOnly){
  const folder=process.env.WIREVM_EDITOR_CIRCUITS==='1'?'circuits':process.env.WIREVM_EDITOR_WORLD==='1'?'world':process.env.WIREVM_EDITOR_BACKGROUNDS==='1'?'backgrounds':'references'
  const command='conversation_run.py '+folder+' '+(people?'typed':'parity')
  const checks=Object.fromEntries(Object.entries(totals).map(([mode,{ok,errors,refused}])=>
    [mode,{matched:ok,mismatch:errors,refused_in_both:refused}]))
  const target=new URL('./'+folder+'/'+(people?'people-checks':'checks')+'.json',import.meta.url)
  await writeFile(target,JSON.stringify({command,checks},null,2)+'\n')
}
