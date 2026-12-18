// Reuse the real preflight and restored input worlds from sample-board.mjs.
// Neither local policy gets access to the intended program or target state.
import assert from 'node:assert/strict'
import {isDeepStrictEqual} from 'node:util'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {referenceNetwork} from '../references/network.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {resources,restored,hash} from '../simulated_conversation/world.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {verified} from '../../browser/knowledge-context.mjs'

const dir=process.argv[2],root=process.argv[3]??'../nlu-demo/docs/model-comparison'
const read=(folder,file)=>JSON.parse(readFileSync(join(folder,file),'utf8'))
const {files,items}=read(root,'manifest.json')
const load=file=>verified(new Uint8Array(readFileSync(join(root,'build',file))).buffer,files[file])
const frozen=read(dir,'holdout.json')
const ctx=await resources()
try{
  const {runtime}=ctx,config=runtime.lib.config
  assert.deepEqual(ctx.stamps,frozen.stamps)
  const report={preflight:hash(frozen),models:{}}
  assert.equal(report.preflight,'56a687de32639f74f341d5e9960cf13854b04417affc7326ecb085ed99db3c34')
  for(const name of ['twice-wireVSS','linked-toolVSS']){
    const descriptor=items.find(row=>row.name===name)
    if(config.dataset)assert.equal(config.dataset,descriptor.dataset)
    config.dataset=descriptor.dataset
    const policy=await referenceNetwork(await load(name+'.zip'),await load('kernels.wasm'),config)
    const cases=[]
    for(const [index,[text]] of frozen.probes.entries()){
      const {before,witness}=read(dir,(index+1)+'.json')
      assert.equal(witness.text,text)
      const {syntax}=await ctx.read(text)
      assert.deepEqual(syntax,witness.syntax)
      const input=restored(runtime,before)
      const result=await request(runtime,input,sentences(syntax),text).predict(policy)
      const after=dump(runtime.host,result.session)
      const sameWorld=after===witness.after
      const output=restored(runtime,after)
      const target=restored(runtime,witness.after)
      const sameDiagram=isDeepStrictEqual(output.scene,target.scene)&&output.focus===target.focus
      const edges=s=>s.scene.objects.filter(o=>o.kind==='edge').map(o=>[o.start,o.end])
      const matchingEdges=isDeepStrictEqual(edges(output),edges(target))
      const sameReply=result.response===witness.response
      cases.push({id:index+1,exact:!witness.error&&!result.error&&sameWorld&&sameReply,
        comparable:!witness.error,sameWorld,sameReply,sameDiagram,matchingEdges,operations:result.calls.map(c=>c.type),
        response:result.response?.slice(0,100),error:result.error??''})
    }
    report.models[name]={archive:files[name+'.zip'],exact:cases.filter(r=>r.exact).length,cases}
  }
  console.log(JSON.stringify(report,null,2))
}finally{await ctx.close()}
