// Only the executor sees reference programs. Registered, cached pworker API calls only.
import {isDeepStrictEqual as equal} from 'node:util'
import {existsSync,readFileSync,writeFileSync,mkdirSync,renameSync} from 'node:fs'
import assert from 'node:assert/strict'
import {root,hash,read,initRuntime} from './runtime.mjs'
import {apiRequest,pworkerClient} from '../api/engine.mjs'
import {request} from '../compare/inference.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {success,content,effect} from '../compare/scoring.mjs'
import {exchange} from './store.mjs'
const [split,name,mode,...options]=process.argv.slice(2)
assert(['1','compact','cost'].includes(split)&&['state','history'].includes(mode))
const history=mode==='history'
const base=root+'/api/'+split
const groups=read(base+'/groups.json')
const index=read(base+'/manifest.json')
assert(index.split==='dev'&&groups.every((g,i)=>g.uid===index.ids[i]&&g.turns.every(r=>r.split==='dev')))
const {runtime,begin,gold,released,files}=await initRuntime()
const spec={
  luna:['openai','openai-luna','gpt-6-luna','api-job'],
  haiku:['anthropic','anthropic-haiku','claude-haiku-5-5','api-haiku']
}
const wire=name==='wireVSS'?await released(name):null
if(!wire)assert(options.includes('--paid')&&Object.hasOwn(spec,name))
const engine=hash(['engine','transport'].map(k=>readFileSync(new URL('../api/'+k+'.mjs',import.meta.url),'utf8')).join('\n'))
const dir=base+'/'+name+'-'+mode
mkdirSync(dir,{recursive:true,mode:0o700})
const parallel=Number(process.env.API_CPU??2)
async function run({uid,turns}){
  const path=dir+'/'+uid+'.json'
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
    const {id:job,purpose}=read(root+'/'+file+'.json')
    client=pworkerClient({provider,upstream,model,job,purpose,exchange:exchange(root+'/api/cache',upstream,model)})
  }
  let state=begin(turns[0]),expected=state
  const transcript=[],rows=[]
  for(const r of turns){
    const syntax=sentences(r.syntax)
    const t=performance.now()
    // A first turn has no history. Share its exact request in both conditions.
    const answer=wire?await request(runtime,state,syntax,r.text).predict(wire):
      await apiRequest(runtime,state,syntax,r.text,{client,history:history&&transcript.length?transcript:undefined})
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
    menu:runtime.lib.config.dataset,weights:wire?files['typed-wireVSS.zip']:undefined,panel:index.sha256,rows}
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
