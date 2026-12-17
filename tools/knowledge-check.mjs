import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import init from 'sql.js'
import {knowledgeTool,verified} from '../browser/knowledge-context.mjs'
import {parse} from '../sopworld/src/parser.mjs'
import {wire,ref,reading,perception,get} from '../browser/editor-wires.mjs'
import {catalog as app} from '../experiments/editor/current-catalog.mjs'
import {execFileSync} from 'node:child_process'

const path=process.argv[2]||'runs/knowledge'
const build=JSON.parse(readFileSync('worlds/knowledge/build.json'))
const catalog=JSON.parse(await verified(readFileSync(path+'/catalog.json','utf8'),build.catalog))
const SQL=await init()
let files=0
const provider=knowledgeTool(catalog,SQL,p=>{files++;return readFileSync(path+'/'+p)})
const syntax=execFileSync('python3',['-c',`from experiments.editor.circuits.edition import groups
print(next(r['syntax'] for g in groups(('test',)) for r in g if '"cat"' in r['syntax']))`],{encoding:'utf8'}).trim()
const inputs=perception(app,syntax.split(' || ').map(s=>reading(x=>parse(x,{ordered:true}),s)),0)
const q=inputs.find(w=>w.type==='vm.value'&&get(w,'text')==='cat')
const call=(...keys)=>wire('t1','tool.knowledge-find',ref('query',q.id),...keys.map(k=>ref('source','knowledge.'+k)))
const ask=()=>provider.run(call('general','language'),inputs)
const start=performance.now()
const result=await ask()
const cold=performance.now()-start
assert.equal(files,2)
assert.equal(result.context.select('k.animals.animal',{name:'cat',class:'mammal'}).length,1)
assert.ok(result.context.select('k.words.sense',{word:'cat'}).length)
assert.ok(result.assertions.select('k.animals.animal',{name:'cat',sound:'meow'}).length)
for(const w of [...result.context,...result.assertions]){
  assert.ok(get(w,'core.source')&&result.citations[w.id].every(x=>x.license&&x.sha256))
}
const samples=[]
for(let i=0;i<100;i++){
  const a=performance.now()
  assert.equal((await ask()).context.toSOP(),result.context.toSOP())
  samples.push(performance.now()-a)
}
assert.equal(files,2)
await assert.rejects(()=>provider.run(call('general','general'),inputs),/Unapproved/)
await assert.rejects(()=>provider.run(call('general'),[q]),/Unbound/)
await assert.rejects(()=>provider.run(call('general'),[]),/Bad reference/)
await assert.rejects(()=>provider.run(call('not-real'),inputs),/Bad reference/)
await assert.rejects(()=>verified('corrupt',build.catalog),/digest/)
samples.sort((a,b)=>a-b)
console.log(JSON.stringify({cold,median:samples[50],p95:samples[94],hits:result.bySource,more:result.more,bytes:result.context.toBuffer().length}))
const geometry=await provider.run(call('geometry'),inputs)
const points=geometry.context.select('k.objects.point')
assert.equal(points.length,3)
for(const p of points){
  const id=get(p,'part')
  assert.equal(get(geometry.context.get(id),'of'),'cat')
  assert.equal(geometry.citations[id].length,1)
}
await provider.close()

import {verifyRecovery} from './knowledge-recovery.mjs'
console.log(await verifyRecovery(SQL,path,build))
