// Post-release diagnostic. No owner messages, fitting, checkpoint selection or remote services.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {referenceNetwork} from './network.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {resources} from '../simulated_conversation/world.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {request} from '../compare/inference.mjs'
import {success} from '../compare/scoring.mjs'

const root=process.argv[2]??'../nlu-demo/docs/model-comparison'
const {files,items}=JSON.parse(readFileSync(join(root,'manifest.json')))
function load(file){
  const bytes=readFileSync(join(root,'build',file))
  return verified(new Uint8Array(bytes).buffer,files[file])
}
const ctx=await resources()
try{
  const {runtime}=ctx,config=runtime.lib.config
  // Use every distinct single-word label from the original training pool.
  const labels=[...new Set(readFileSync('experiments/editor/client-pools.csv','utf8')
    .split(/\r?\n/).map(line=>line.split(',')).filter(([k,v])=>k==='label'&&/^[a-z]+$/i.test(v)).map(row=>row[1]))]
  const models=[]
  for(const name of ['twice-wireVSS','linked-toolVSS']){
    const descriptor=items.find(i=>i.name===name)
    if(config.dataset)assert.equal(config.dataset,descriptor.dataset)
    config.dataset=descriptor.dataset
    const policy=await referenceNetwork(await load(name+'.zip'),await load('kernels.wasm'),config)
    models.push({name,policy})
  }
  const report={labels:labels.length,reader:ctx.stamps.readerModel,policies:{}}
  for(const model of models)report.policies[model.name]={archive:files[model.name+'.zip'],forms:{}}
  for(const [i,old] of labels.entries()){
    const name=labels[(i+1)%labels.length]
    const others=labels.filter(l=>l!==old&&l!==name).slice(0,2)
    const scene=initial([...others,old].map(label=>[label,'grey']))
    const base=start(scene)
    const subject=scene.objects.at(-1).id
    const pick='Select '+old+'.'
    const select=request(runtime,base,sentences((await ctx.read(pick)).syntax),pick)
    await select.step({type:'tool.draw-select',args:{target:subject}})
    const state=select.finish().session
    assert.equal(state.focus,subject)
    for(const [form,word] of Object.entries({explicit:old+' ',pronoun:'it ',omitted:''})){
      const text='Rename '+word+'to '+name+'.'
      const {syntax}=await ctx.read(text)
      const reading=sentences(syntax)
      const reference=request(runtime,state,reading,text)
      const action={type:'tool.draw-rename',args:{target:subject,name:'literal.'+name}}
      await reference.step(action)
      const gold={...reference.finish(),actions:[action],observations:reference.observations}
      assert.equal(gold.session.scene.objects.at(-1).label,name)
      for(const {name:key,policy} of models){
        const r=report.policies[key].forms[form]??={total:0,strict:0,renameFirst:0,lostObjects:0,refused:0}
        const result=await request(runtime,state,reading,text).predict(policy)
        r.total++
        r.strict+=Number(success(state,gold,result))
        r.renameFirst+=Number(result.calls[0]?.type===action.type)
        r.lostObjects+=Number(result.session.scene.objects.length<state.scene.objects.length)
        r.refused+=Number(!!result.error)
      }
    }
  }
  console.log(JSON.stringify(report,null,2))
}finally{await ctx.close()}
