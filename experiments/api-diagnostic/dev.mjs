// Only the executor sees reference programs. Registered, cached pworker API calls only.
import {isDeepStrictEqual as equal} from 'node:util'
import {existsSync,readFileSync,writeFileSync,mkdirSync,renameSync} from 'node:fs'
import assert from 'node:assert/strict'
import {root,hash,read,initRuntime} from './runtime.mjs'
import {apiRequest,pworkerClient} from '../api/engine.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {success,content,effect} from '../compare/scoring.mjs'
import {singleWireClient} from '../api/single.mjs'
import {receipts} from './receipt.mjs'
import {templates} from './templates.mjs'
import {exchange} from './store.mjs'
const [split,name,mode,...options]=process.argv.slice(2)
const offline=options.includes('--cached')
assert(!(offline&&options.includes('--paid')))
assert(['1','compact','cost'].includes(split)&&['state','history','wire','forms','receipt'].includes(mode))
const history=mode==='history',single=['wire','forms','receipt'].includes(mode)
const base=root+'/api/'+split
const all=read(base+'/groups.json')
const subset=options.includes('--short')?read(base+'/short.json'):null
if(subset)assert(single&&subset.parent===read(base+'/manifest.json').sha256)
const groups=subset?all.filter(g=>subset.ids.includes(g.uid)):all
const index=read(base+'/manifest.json')
assert(index.split==='dev'&&all.every((g,i)=>g.uid===index.ids[i]&&g.turns.every(r=>r.split==='dev')))
const {runtime,begin,gold,released,files}=await initRuntime()
const spec={
  terra:['openai','openai-terra','gpt-6.1-terra','api-openai'],
  sol:['openai','openai-sol','gpt-6.2-sol','api-openai'],
  luna:['openai','openai-luna','gpt-6-luna','api-job'],
  haiku:['anthropic','anthropic-haiku','claude-haiku-5-5','api-haiku'],
  opus:['anthropic','anthropic-opus','claude-opus-5-5','api-claude'],
  sonnet:['anthropic','anthropic-sonnet','claude-sonnet-5-5','api-claude']
}
const wire=['toolVSS','wireVSS'].includes(name)?await released(name):null
if(!wire)assert((offline||options.includes('--paid'))&&Object.hasOwn(spec,name))
const engine=hash((mode==='receipt'?readFileSync(new URL('./receipt.mjs',import.meta.url),'utf8')+'\n':'')+(mode==='forms'?readFileSync(new URL('./templates.mjs',import.meta.url),'utf8')+'\n':'')+(single?['engine','transport','single']:['engine','transport']).map(k=>readFileSync(new URL('../api/'+k+'.mjs',import.meta.url),'utf8')).join('\n'))
const original=base+'/'+name+'-'+mode
const dir=offline?original+'-replayed':original
mkdirSync(dir,{recursive:true,mode:0o700})
const parallel=Number(process.env.API_CPU??2)
async function run({uid,turns}){
  const path=dir+'/'+uid+'.json'
  const previous=original+'/'+uid+'.json'
  if(offline&&!existsSync(previous))return
  if(existsSync(path)){
    const saved=read(path)
    assert.equal(saved.uid,uid)
    assert.equal(saved.engine,engine)
    assert.equal(saved.rows.length,turns.length)
    assert.equal(saved.panel,index.sha256)
    return
  }
  let client
  if(!wire){
    const [provider,upstream,model,file]=spec[name]
    const {id:job,purpose}=read(root+'/'+(single&&!['api-openai','api-claude'].includes(file)?'api-single':file)+'.json')
    const cached=exchange(root+'/api/cache',upstream,model)
    const noNetwork=()=>{throw Error('Replaying saved sessions requires an exact cache hit')}
    client=pworkerClient({provider,upstream,model,job,purpose,exchange:offline?body=>cached(body,noNetwork):cached})
  }
  if(single)client=singleWireClient(client)
  if(mode==='forms')client=templates(client,runtime.lib.config)
  if(mode==='receipt')client=receipts(client)
  let state=begin(turns[0]),expected=state
  const transcript=[],rows=[]
  for(const r of turns){
    const syntax=sentences(r.syntax)
    const t=performance.now()
    // A first turn has no history. Share its exact request in both conditions.
    const answer=wire?await request(runtime,state,syntax,r.text).predict(wire):
      await apiRequest(runtime,state,syntax,r.text,{client,protocol:'single-sop-wire',history:history&&transcript.length?transcript:undefined})
    const elapsed=performance.now()-t
    const ref=await gold(expected,r)
    const ok=success(expected,ref,answer)
    const row={source:r.source,session:r.session,turn:r.turn,text:r.text,family:r.family,domain:r.domain,
      ok,content:content(expected,ref,answer),sameIn:expected===state||!!(state.world&&expected.world&&equal(effect(expected),effect(state))),
      sameOut:!!(answer.session.world&&equal(effect(ref.session),effect(answer.session))),response:answer.response,calls:answer.calls,
      expected:ref.response,target:ref.translated,error:answer.error??null,elapsed,
      trace:answer.trace??[],repaired:!!answer.repaired,usage:answer.usage??null}
    rows.push(row)
    if(!answer.error)transcript.push({user:r.text,text:answer.response??''})
    state=answer.session
    expected=ref.session
  }
  const data={uid,name,mode,engine,provider:client?.provider,model:client?.model??name,
    menu:runtime.lib.config.dataset,weights:wire?files['typed-'+name+'.zip']:undefined,panel:index.sha256,rows}
  if(offline){
    const normalise=({engine,rows,...meta})=>({...meta,rows:rows.map(({elapsed,...r})=>r)})
    assert.deepEqual(normalise(JSON.parse(JSON.stringify(data))),normalise(read(previous)))
  }
  const tmp=path+'.partial'
  writeFileSync(tmp,JSON.stringify(data),{mode:0o600,flush:true})
  renameSync(tmp,path)
  console.log(name,mode,uid.slice(0,8),rows.length,rows.filter(x=>x.ok).length,
    rows.reduce((a,r)=>a+(r.usage?.requests??0),0),rows.reduce((a,r)=>a+(r.usage?.usd??0),0).toFixed(6))
}
let cursor=0
await Promise.all(Array.from({length:parallel},async()=>{
  while(cursor<groups.length)await run(groups[cursor++])
}))
await runtime.lib.close?.()
