// Human and assistant have separate API contexts. The private objective is
// never passed to the assistant. Only JS tool calls can advance the world.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdirSync,readFileSync,writeFileSync,renameSync,existsSync} from 'node:fs'
import {randomUUID} from 'node:crypto'
import {resolve,join} from 'node:path'
import {parseArgs} from 'node:util'
import {apiRequest,pworkerClient,POLICY} from '../api/engine.mjs'
import {exchange} from '../api-diagnostic/store.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {resources,scenarios,hash,digest,signature,initialWorld,restored,replay} from './world.mjs'
import {forHuman,outstanding} from './outcome.mjs'

export const HUMAN=`Play one human using an assistant in English. You alone know the desired outcome. Return only the next message you would actually send. No narration, planning, hidden brief, role labels, data formats or markup. Invent no extra requirements.
You start with a blank diagram. Spread your tasks over the conversation, addressing one request or fact at a time. For a diagram use the specified labels and directions. Ask for the visual details as follow-up edits. For personal facts, introduce each initial fact, bring up a different topic or fact, then make any correction in a later turn. For each recall goal ask what the assistant remembers, without giving away the answer. Ask each knowledge question separately. Return to earlier details after other topics.
Have a natural conversation in your own style. Respond to actual replies. Clarify or rephrase if the assistant gets stuck. Respect the number of messages left. When all tasks have been met or you would give up, return DONE alone.`

const defaults={assistant:'openai:openai-luna:gpt-6-luna',human:'anthropic:anthropic-sonnet:claude-sonnet-5-5'}
const time=()=>new Date().toISOString()
const usageKeys=['requests','inputTokens','outputTokens','cachedInputTokens','cacheCreationTokens','usd']
export function sumUsage(values){
  return Object.fromEntries(usageKeys.map(k=>[k,k==='usd'&&values.some(v=>v.usd==null)?null:
    values.reduce((n,v)=>n+(v[k]??0),0)]))
}
export function read(path){return JSON.parse(readFileSync(path,'utf8'))}
export function save(path,value){
  const pending=path+'.'+randomUUID()+'.partial'
  writeFileSync(pending,JSON.stringify(value,null,2)+'\n',{mode:0o600,flush:true})
  renameSync(pending,path)
}
export function privatePrompt(goal,history,remaining){
  return {system:HUMAN,text:JSON.stringify({outcome:forHuman(goal),conversation:history,remaining}),maxTokens:1024}
}
export function providers(dir,job,config){
  function create(role){
    const {provider,upstream,model}=config[role]
    return pworkerClient({provider,model,job,upstream,purpose:'review:wirevm-simulation',
      exchange:exchange(join(dir,'cache',role),upstream,model)})
  }
  return {assistant:create('assistant'),human:create('human')}
}

function parseModel(value){
  const [provider,upstream,model,...rest]=value.split(':')
  assert(['anthropic','openai'].includes(provider)&&upstream&&model&&!rest.length,'Expected provider:upstream:model')
  return {provider,upstream,model}
}
export function specification(ctx,args){
  return {format:'simulated-conversation-v1',stamps:ctx.stamps,seed:args.seed,limit:Number(args.limit),
    history:args.history??false,assistant:parseModel(args.assistant??defaults.assistant),
    human:parseModel(args.human??defaults.human),
    prompts:{human:HUMAN,assistant:POLICY},promptDigest:{human:digest(HUMAN),assistant:digest(POLICY)}}
}

async function respond(ctx,before,utterance,client,history){
  const text=utterance.text.trim()
  assert(text)
  const info=await ctx.read(text)
  const turn={text,...info,humanUsage:utterance.usage,tape:[],trace:[],error:'',response:'',
    repaired:false,after:before,date:time()}
  if(turn.readerError)return {...turn,error:turn.readerError}
  const state=restored(ctx.runtime,before)
  const policy={provider:client.provider,model:client.model,async step(prompt){
    const {pick,attempted,usage}=await client.step(prompt)
    turn.tape.push({hash:signature(prompt),pick,attempted,usage})
    return {pick,attempted,usage}
  }}
  const result=await apiRequest(ctx.runtime,state,sentences(info.syntax),text,{client:policy,history})
  return {...turn,error:result.error??'',trace:result.trace,response:result.response,
    repaired:result.repaired,after:dump(ctx.runtime.host,result.session)}
}

// Identical on resume and on offline export. Restore from SOP on every turn.
// No previous text is included in the assistant prompt unless explicitly enabled.
export async function session(ctx,config,goal,dir,clients=null){
  assert.deepEqual(config.stamps,ctx.stamps)
  assert.deepEqual(config.prompts,{human:HUMAN,assistant:POLICY})
  const id=hash([config,goal]).slice(0,24)
  const file=join(dir,'session.json')
  if(clients&&!existsSync(file)){
    mkdirSync(dir,{recursive:true,mode:0o700})
    save(file,{id,goal,created:time(),turns:[]})
  }
  const data=read(file)
  assert.equal(data.id,id,'Use a fresh external directory for different inputs')
  assert.deepEqual(data.goal,goal)
  const history=[],records=[],turns=[],human=[],assistant=[]
  let before=initialWorld(ctx.runtime)
  let missing=outstanding(goal,restored(ctx.runtime,before),records)
  let reason
  for(let i=0;i<config.limit&&missing.length;i++){
    const prompt=privatePrompt(goal,history,config.limit-i)
    const previous=config.history?history:undefined
    if(!data.turns[i]&&!data.end){
      assert(clients,'Incomplete session record')
      const utterance=await clients.human.message(prompt)
      if(utterance.text.trim()==='DONE')data.end={hash:signature(prompt),usage:utterance.usage}
      else {
        const turn=await respond(ctx,before,utterance,clients.assistant,previous)
        data.turns.push({...turn,humanPrompt:signature(prompt),before})
      }
      save(file,data)
    }
    if(!data.turns[i]){
      assert.equal(data.end.hash,signature(prompt))
      human.push(data.end.usage)
      reason='human-ended'
      break
    }
    const turn=data.turns[i]
    assert.equal(turn.humanPrompt,signature(prompt))
    assert.equal(turn.before,before)
    const checked=await replay(ctx,before,turn,previous)
    assert.equal(checked.after,turn.after,'World diverged on replay')
    const {observations,...fields}=checked
    records.push({clock:restored(ctx.runtime,before).index,observations,response:turn.response})
    turns.push({...turn,...fields})
    human.push(turn.humanUsage)
    assistant.push(...turn.trace.map(s=>s.usage))
    history.push({user:turn.text,text:turn.error||turn.response})
    before=checked.after
    missing=outstanding(goal,restored(ctx.runtime,before),records)
  }
  assert.equal(data.turns.length,turns.length)
  // The exchange cache is per role and session. An identical assistant
  // request on an unchanged world may be reused. Keep raw and unique usage.
  const uniqueAssistant=new Map(turns.flatMap(t=>t.events.map(e=>[e.prompt,e.usage])))
  const summary={id,family:goal.family,created:data.created,retained:!missing.length,missing,
    reason:missing.length?(reason??'turn-limit'):'verified',turns:turns.length,
    readerErrors:turns.filter(t=>t.readerError).length,repaired:turns.filter(t=>t.repaired).length,
    rejected:turns.filter(t=>t.error&&!t.readerError).length,
    human:sumUsage(human),assistant:sumUsage(assistant),total:sumUsage([...human,...assistant]),
    unique:sumUsage([...human,...uniqueAssistant.values()])}
  if(clients)save(join(dir,'result.json'),summary)
  else assert.deepEqual(read(join(dir,'result.json')),summary)
  return {summary,turns,goal}
}

export function folder(root,i){
  return join(root,'sessions',String(i+1).padStart(6,'0'))
}
async function main(){
  const {values:args}=parseArgs({options:Object.fromEntries([
    ...['paid','history'].map(k=>[k,{type:'boolean',default:false}]),
    ...Object.entries({root:'',job:'',seed:'pilot',sessions:'5',limit:'12',parallel:'1',...defaults})
      .map(([k,value])=>[k,{type:'string',default:value}])
  ])})
  assert(args.paid&&args.root&&args.job,'Specify --paid --job job-… --root EXTERNAL_PATH')
  const root=resolve(args.root),count=Number(args.sessions),parallel=Number(args.parallel)
  assert(!root.startsWith(process.cwd()+'/')&&root!==process.cwd(),'Use external storage')
  assert([parallel,count,Number(args.limit)].every(v=>Number.isSafeInteger(v)&&v>0))
  const goals=scenarios(args.seed,count)
  const ctx=await resources()
  try{
    const config=specification(ctx,args)
    const path=join(root,'run.json')
    mkdirSync(root,{recursive:true,mode:0o700})
    if(existsSync(path)){
      const saved=read(path)
      assert.deepEqual(saved.config,config)
      assert.deepEqual(saved.goals,goals.slice(0,saved.goals.length))
      if(saved.goals.length<count)save(path,{...saved,goals})
    }else save(path,{config,goals,date:time(),
      revision:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim()})
    let cursor=0,problem
    async function work(){
      while(!problem&&cursor<count){
        const index=cursor++,dir=folder(root,index)
        try{
          const result=await session(ctx,config,goals[index],dir,providers(dir,args.job,config))
          console.log(JSON.stringify(result.summary))
        }catch(e){problem=e}
      }
    }
    await Promise.all(Array.from({length:Math.min(parallel,count)},work))
    if(problem)throw problem
  }finally{await ctx.close()}
}

if(process.argv[1]===import.meta.filename)await main()
