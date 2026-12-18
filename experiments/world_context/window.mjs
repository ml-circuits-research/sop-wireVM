// Timings for one complete visible prefix. Excludes parsing, execution and model load.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {cpus} from 'node:os'
import {initRuntime,home} from '../api-diagnostic/runtime.mjs'
import {represent,serialize} from '../../browser/editor-wires.mjs'
import {referenceNetwork} from '../references/network.mjs'
import {wires} from '../schema_tools/load.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
const {rows,models,bench}=JSON.parse(readFileSync(0,'utf8'))
const {runtime:{lib},files}=await initRuntime()
try{
  const wasm=await verified(new Uint8Array(readFileSync(join(home,'preview/build/kernels.wasm'))).buffer,files['kernels.wasm'])
  const extended={...lib.config,positions:512}
  const parse=s=>{
    const a=wires(s)
    assert.equal(a.map(serialize).join('\n'),s)
    return a
  }
  const cases=rows.map(({public:prefix,results,...key})=>{
    const first=parse(prefix)
    const split=first.findIndex(w=>w.id==='user'&&w.type==='channel.turn')
    assert.ok(split>0)
    const enc=represent(extended,first.slice(0,split),first.slice(split))
    for(const s of results)enc.add(parse(s))
    assert.equal(enc.features.length,key.n)
    return {key,enc}
  })
  const report={node:process.version,cpu:cpus()[0].model,wasm:files['kernels.wasm'],
    scope:'Single decision including prefix encoding in the network, cold KV. Timing only. Untrained additional wireVSS positions.',
    trials:25,comparisons:0,timings:[]}
  for(const [model,{path,archive}] of Object.entries(models)){
    const standard=await verified(new Uint8Array(readFileSync(path)).buffer,archive)
    const padded=model==='wireVSS'?new Uint8Array(readFileSync(bench)).buffer:standard
    const trace=[]
    const old=await referenceNetwork(standard,wasm,lib.config,{trace:t=>trace.push(t)})
    const check=await referenceNetwork(padded,wasm,extended,{trace:t=>trace.push(t)})
    const net=await referenceNetwork(padded,wasm,extended)
    const run=(policy,enc)=>{
      try{return policy.begin()(enc)}
      catch(e){if(!e.message.startsWith('Missing argument for '))throw e;return e.message}
    }
    const elapsed=cases.map(()=>[])
    for(const {key,enc} of cases){
      if(key.n<=lib.config.positions){
        trace.length=0
        assert.deepEqual(run(old,enc),run(check,enc))
        assert.equal(trace.length,2)
        assert.deepEqual(trace[0],trace[1])
        report.comparisons++
      }else assert.throws(()=>run(old,enc),/Context limit/)
      run(net,enc)
    }
    for(let j=0;j<report.trials;j++)for(let i=0;i<cases.length;i++){
      const k=(j+i)%cases.length
      const start=performance.now()
      run(net,cases[k].enc)
      elapsed[k].push(performance.now()-start)
    }
    cases.forEach(({key},i)=>{
      const v=elapsed[i].sort((a,b)=>a-b)
      const p=q=>Number(v[Math.ceil(v.length*q)-1].toFixed(2))
      report.timings.push({model,archive,...key,p50_ms:p(.5),p95_ms:p(.95)})
    })
  }
  console.log(JSON.stringify(report))
}finally{await lib.close()}
