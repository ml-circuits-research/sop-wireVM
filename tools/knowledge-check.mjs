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
import {resolve} from 'node:path'
const {lemmatiseWord}=await import(resolve(process.env.SOPLANG_NLU_ROOT||'../soplang-nlu','strategies/z3/src/lattice/morph.mjs'))
const provider=knowledgeTool(catalog,SQL,p=>{files++;return readFileSync(path+'/'+p)},{lemmatiseWord})
const syntax=execFileSync('python3',['-c',`from experiments.editor.circuits.edition import groups
print(next(r['syntax'] for g in groups(('test',)) for r in g if '"cat"' in r['syntax']))`],{encoding:'utf8'}).trim()
const inputs=perception(app,syntax.split(' || ').map(s=>reading(x=>parse(x,{ordered:true}),s)),0)
const q=inputs.find(w=>w.type==='vm.value'&&get(w,'text')==='cat')
const call=(...keys)=>wire('t1','tool.knowledge-find',ref('query',q.id),...keys.map(k=>ref('source','knowledge.'+k)))
const ask=()=>provider.run(call('general'),inputs)
const language=await provider.run(call('language'),inputs)
const start=performance.now()
const result=await ask()
const cold=performance.now()-start
assert.equal(files,2)
assert.equal(result.context.select('k.animals.animal',{name:'cat',class:'mammal'}).length,1)
assert.ok(language.context.select('k.words.sense',{word:'cat'}).length)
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
await assert.rejects(()=>provider.run(call('general','general'),inputs),/Invalid field/)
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
const plural=execFileSync('python3',['-c',`from wirevm.reading import read
print(read(['How many legs do cats have?'])[0])`],{encoding:'utf8',env:{...process.env,WIREVM_READER:'rvss'}}).trim()
const pluralInputs=perception(app,[reading(x=>parse(x,{ordered:true}),plural)],0)
const found=await provider.run(wire('t1','tool.knowledge-find',ref('query','literal.cats'),ref('source','knowledge.general')),pluralInputs)
assert.equal(found.term,'cats')
assert.equal(found.matched,'cat')
assert.equal(found.context.toSOP(),result.context.toSOP())
await provider.close()

import {verifyRecovery} from './knowledge-recovery.mjs'
console.log(await verifyRecovery(SQL,path,build))

// Invoke the selectable operations through the same transaction as dialogue.
import {library} from '../experiments/schema_tools/library.mjs'
import {combined} from '../experiments/schema_tools/combined.mjs'
import {open,modelInputs} from '../experiments/schema_tools/frames.mjs'
import {decode,sentences} from '../experiments/schema_tools/load.mjs'
import {start as session,initial} from '../browser/editor-scene.mjs'
import {dump} from '../browser/editor-state.mjs'
const {host,lib}=combined(app,{library:await library(resolve(path))})
const untouched=session(initial([])),before=dump(host,untouched)
const request=()=>open(host,lib,decode,untouched,sentences(plural))
const current=request(),{enc,board}=modelInputs(lib,untouched,'How many legs do cats have?',current)
const search={type:'tool.knowledge-find',args:{query:'literal.cats',source:'knowledge.general'}}
const getLegs={type:'tool.knowledge-get',args:{batch:'batch.t1',field:'kb.legs',direction:'direction.value'}}
for(const key of ['kb.legs','knowledge.general']){
  assert.ok(enc.handles.includes(key)&&board.includes('@'+key))
}
assert.equal(current.snapshot('batch.t1'),undefined)
await assert.rejects(request().step(getLegs),/Bad reference/)
await assert.rejects(request().step({...search,args:{...search.args,query:'party.user'}}),/Bad reference/)
const [batch]=await current.step(search)
assert.equal(get(batch,'basis'),'lemma')
const [value]=await current.step(getLegs)
assert.match(get(value,'text'),/^4 \[hand-core 1\]/)
const answer=current.finish()
assert.equal(answer.session.world.journal.length,0)
const wrong=request()
await wrong.step(search)
await assert.rejects(wrong.step({...getLegs,args:{...getLegs.args,field:'kb.population'}}),/No evidence/)
assert.throws(()=>wrong.finish())
assert.equal(dump(host,untouched),before)
const two=request()
await two.step(search)
await two.step({...search,args:{...search.args,source:'knowledge.language'}})
assert.ok(two.snapshot('batch.t2').context.select('k.words.sense').length)
await two.step(getLegs)
assert.equal(two.finish().response,answer.response)
await lib.close()
