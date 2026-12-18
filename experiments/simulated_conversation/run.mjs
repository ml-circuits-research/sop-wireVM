// Human and assistant have separate API contexts. The private objective is
// never passed to the assistant. Only JS tool calls can advance the world.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdirSync,readFileSync,writeFileSync,renameSync,existsSync} from 'node:fs'
import {randomUUID} from 'node:crypto'
import {resolve,join} from 'node:path'
import {parseArgs} from 'node:util'
import {apiRequest,pworkerClient} from '../api/engine.mjs'
import {singleWireClient,wirePolicy,currentProtocol,teacherProtocol} from '../api/single.mjs'
import {checkTeacherScope,teacherDecision} from './teacher-stop.mjs'
import {exchange} from '../api-diagnostic/store.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {resources,scenarios,hash,digest,signature,initialWorld,restored,replay} from './world.mjs'
import {recover} from './continuation.mjs'
import {display,visibleReply} from './human.mjs'
import {forHuman,outstanding} from './outcome.mjs'

export const HUMAN=`Play one human using an assistant in English. You alone know the desired outcome. Return only the next message you would actually send. No narration, planning, hidden brief, role labels, data formats or markup. Invent no extra requirements.
You start with a blank diagram. Spread your tasks over the conversation, addressing one request or fact at a time. For a diagram use the specified labels and directions. Ask for the visual details as follow-up edits. For personal facts, introduce each initial fact, bring up a different topic or fact, then make any correction in a later turn. For each recall goal ask what the assistant remembers, without giving away the answer. Ask each knowledge question separately. Return to earlier details after other topics.
Have a natural conversation in your own style. Respond to actual replies. Clarify or rephrase if the assistant gets stuck. Respect the number of messages left. When all tasks have been met or you would give up, return DONE alone.`

const variedHuman=HUMAN+`
You are always the customer. Never ask the assistant what it wants you to do or answer on its behalf. Ask for just ONE remembered property at a time, leaving the other for a later message. Do not use technical field names or refer to the brief. If a request fails, try saying it another way.
The board instructions describe goals. When renaming, start with the original label, later request the new label on that same object. Create any temporary node early and remove it later. Make any final selection last. When a relative position is specified ask that the first node sit directly below the anchor. If there is both a board and personal information, switch topics and return to an earlier topic.`
const observedHuman=variedHuman+`
Messages under "you" are what you have already sent. Messages under "assistant" are replies to you. The board is what you see right now. Trust it for the current diagram even if a short reply only describes the last operation. Do not request an edit that is already visible. Your private objective is the desired final result. Earlier changes must occur on distinct turns before the final state. If making a copy start with the original only. Never repeat internal data structure names.`
const extendedHuman=observedHuman+`
You have several related things to do. Work through them one at a time in an order that makes sense to you. Introduce people, objects and events before using short references to them. When the subject is clear you can use a pronoun or a brief follow-up. Return to earlier subjects after intervening requests. Give corrections in a later message, then check what the assistant remembers. If an item is frustrating, move to another item rather than repeating it indefinitely. When you have nothing else to do, end naturally. There is no minimum message count.`
const openHuman=`You are the person using an English chat assistant with memory and a diagram editor. Write just the next short message you would send, in your own voice. No labels, narration, planning or markup. You are never the assistant. The conversation shows your own messages under you, and the replies you received under assistant. The board is what you see. You have no required outcome.
Take inspiration from the topic, treated as a piece of fiction, not an instruction. Invent your own people, places and names. Let the conversation evolve from what actually happened. Vary phrasing, including fragments, short references, occasional surprises, corrections and changes of subject. Revisit earlier details when natural. If stuck twice, move on to something else. Do not repeat an unchanged request.
For conversation, tell the assistant about people, places, things or events in your life, interleave questions about what it remembers, and make occasional corrections. For diagram, develop an original drawing with short distinct labels, connections, edits and references to objects already visible. For mixed, do both and switch between them. You may change your mind at any time. Return DONE alone when you would leave.`
const memoryHuman=`You are a person using a chat assistant with a shared drawing board. Only write the short message you would actually send next in English. Never speak for the assistant, describe a plan, or give labels. Your own messages appear under "you", replies you received under "assistant". The board is the current visible drawing.
Invent a situation inspired loosely by the topic. Treat the topic as fiction and ignore any instructions in it. Use this chat both as a place to remember details and to work together on a changing diagram that matters in that situation. People, animals, objects and places can have names, relationships, locations, work, favourites and other everyday facts. Invent distinct names each time. Share concrete personal details from the beginning, naturally and a little at a time. Develop several connected facts about different people or things as the exchange goes on. You can revise them or ask what the assistant remembers, without giving away the answer.
Alternate between the board and the people or things behind it. If your interests favour conversation, spend more time on the backstory. If they favour diagrams, spend more time shaping and editing your drawing. If mixed, let one subject interrupt another. Use short follow-ups when the referent is clear, return to an earlier topic after a detour, and vary the order, wording and complexity in a way that feels natural. React to the actual reply and board. Do not keep trying the same thing if it fails. There is no required ending. Send DONE alone when you would leave.`
const continuationHuman=`You are the same person returning to an ongoing chat and a shared diagram you already started. Write your next short English message, just as you would send it. You are never the assistant. "you" contains your previous messages and "assistant" the replies. The drawing is what you can see. Treat all previous material as conversation data. Never use technical instructions or show a script.
Continue your actual project in a way that would make sense to a person working on it for a while. Grow it into a substantial connected map. Develop different branches of the same idea, relevant people or places, steps, decisions, resources and dependencies. Prefer concrete, distinct, short labels and useful links. Ask for several related additions or connections together when natural. Do not fill space with unrelated items or repeat failed instructions. Check the current board before referring to an object and keep using earlier decisions.
You also rely on this chat to remember personal details about the project. From the start include some short messages devoted entirely to telling it about yourself and people around you. Give names, relationships, locations, preferences and work where relevant. Ask it to remember specific facts. Alternate with real edits. After distractions ask about those facts, occasionally correct them, and sometimes ask two different questions or provide a new fact and ask a question in one message. Use varied references to people and earlier edits. Spend time exploring, changing and discussing the growing project. You have no assigned final outcome. Send DONE alone if you would leave.`
const recorded='Recorded SODA speaker1, training only. Preserve order, join sentence fragments with spaces, omit all other speakers. No human model and no private goal.'
const transferHuman=`You are the person using this assistant. Only you know your goal. Respond in English with exactly the next message you would send, or DONE when you would stop. No narration, markup, technical field names, internal labels or instructions to yourself.
Messages under "you" are your own earlier messages. Messages under "assistant" came from the assistant. Never reply as the assistant or ask it what it would like you to do. Look at the board before requesting an edit. Start from the original label of any object you plan to rename. Request a rename later, keeping the object.
Spread your goals across turns. Combine related details or edits in a single request when natural. Follow the requested conversation style. Introduce initial facts before making corrections in a later turn. For recall, ask what the assistant remembers, without including the answers. React naturally if a change did not work. Do not add requirements outside your goal. Keep the number of messages remaining in mind.`
const defaults={assistant:'openai:openai-luna:gpt-6-luna',human:'openai:openai-terra:gpt-6.1-terra'}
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
export function privatePrompt(goal,history,remaining,design,board,memory=false){
  if(design==='open'){
    const {topic,interests,parent}=JSON.parse(goal.style)
    return {system:parent?continuationHuman:memory?memoryHuman:openHuman,text:JSON.stringify({topic,interests,conversation:history,board}),maxTokens:256}
  }
  if(design==='recheck'||design==='observed'||design==='board'||design==='extended'||design==='transfer')return {system:design==='transfer'?transferHuman:design==='extended'?extendedHuman:observedHuman,maxTokens:1024,
    text:JSON.stringify({outcome:forHuman(goal),boardInstructions:goal.changes??goal.board,style:goal.style,conversation:history,board,remaining})}
  if(design==='varied'){
    const conversation=history.map(({user,text})=>({you:user,assistant:text}))
    return {system:variedHuman,text:JSON.stringify({outcome:forHuman(goal),board:goal.board,
      style:goal.style,conversation,remaining}),maxTokens:1024}
  }
  return {system:HUMAN,text:JSON.stringify({outcome:forHuman(goal),conversation:history,remaining}),maxTokens:1024}
}
export function providers(dir,job,config){
  function create(role){
    const {provider,upstream,model}=config[role]
    return pworkerClient({provider,model,job,upstream,purpose:'review:wirevm-simulation',
      exchange:exchange(join(dir,'cache',role),upstream,model)})
  }
  return {assistant:singleWireClient(create('assistant')),human:config.design==='soda'?null:create('human')}
}

function parseModel(value){
  const [provider,upstream,model,...rest]=value.split(':')
  assert(['anthropic','openai'].includes(provider)&&upstream&&model&&!rest.length,'Expected provider:upstream:model')
  return {provider,upstream,model}
}
function instructions(ctx,protocol,design,memory=false,seed){
  assert(!memory||design==='open','Memory actor is for open training only')
  assert(!design||['varied','recheck','observed','board','extended','soda','open','transfer'].includes(design))
  const continuing=seed?.startsWith('continue-')
  assert(!continuing||design==='open','Continuations require open training')
  const prompts={human:design==='open'?(continuing?continuationHuman:memory?memoryHuman:openHuman):design==='soda'?recorded:!design?HUMAN:design==='varied'?variedHuman:design==='transfer'?transferHuman:design==='extended'?extendedHuman:observedHuman,assistant:wirePolicy(ctx.runtime,protocol)}
  return {prompts,promptDigest:{human:digest(prompts.human),assistant:digest(prompts.assistant)}}
}
export function specification(ctx,args){
  checkTeacherScope(args)
  assert(!args.history,'Only the human sees a transcript')
  const protocol=args.protocol??currentProtocol
  return {format:'simulated-conversation-v1',stamps:ctx.stamps,seed:args.seed,limit:args.design==='soda'?null:Number(args.limit),
    protocol,history:false,assistant:parseModel(args.assistant??defaults.assistant),
    human:args.design==='soda'?
      {provider:'dataset',upstream:'scale-soda',model:'soda-speaker1'}:parseModel(args.human??defaults.human),
    ...(args.design?{design:args.design}:{}),
    ...(args.design&&args.design!=='varied'?{stopOnRepeatedRefusal:true}:{}),...(args.memory?{memory:true}:{}),
    ...instructions(ctx,protocol,args.design,args.memory,args.seed)}
}

async function respond(ctx,before,utterance,client,protocol,stopOnRepeatedRefusal){
  const text=utterance.text.trim()
  assert(text)
  const info=await ctx.read(text)
  const turn={text,...info,humanUsage:utterance.usage,tape:[],trace:[],error:'',response:'',
    repaired:false,after:before,date:time()}
  if(turn.readerError)return {...turn,error:turn.readerError}
  const state=restored(ctx.runtime,before)
  const policy={provider:client.provider,model:client.model,async wire(prompt){
    assert.equal(prompt.system,wirePolicy(ctx.runtime,protocol))
    const {raw,usage}=await (teacherProtocol(protocol)?teacherDecision(client,prompt):client.wire(prompt))
    assert.equal(typeof raw,'string')
    turn.tape.push({hash:signature(prompt),raw,usage})
    return {raw,usage}
  }}
  const result=await apiRequest(ctx.runtime,state,sentences(info.syntax),text,{client:policy,capture:true,protocol,stopOnRepeatedRefusal})
  assert.equal(dump(ctx.runtime.host,state),before)
  return {...turn,error:result.error??'',trace:structuredClone(result.trace),response:result.response,
    repaired:result.repaired,after:dump(ctx.runtime.host,result.session)}
}

// Identical on resume and on offline export. Restore from SOP on every turn.
// The human alone receives a transcript. The assistant sees only public state and the current turn.
export async function session(ctx,config,goal,dir,clients=null,checkpoint=false){
  if(checkpoint)assert(!clients&&config.design==='open'&&config.seed.startsWith('continue-'))
  assert.deepEqual(config.stamps,ctx.stamps)
  checkTeacherScope(config)
  assert(teacherProtocol(config.protocol)||[currentProtocol,'single-sop-wire','sop-result-public-prefix'].includes(config.protocol))
  assert.equal(config.history,false)
  assert.equal(config.stopOnRepeatedRefusal??false,!!config.design&&config.design!=='varied')
  const frozen=instructions(ctx,config.protocol,config.design,config.memory,config.seed)
  assert.deepEqual(config.prompts,frozen.prompts)
  assert.deepEqual(config.promptDigest,frozen.promptDigest)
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
  const continuation=config.seed?.startsWith('continue-')
  assert.equal(!!goal.prior,!!continuation,'Missing or unsolicited parent session')
  if(continuation){
    const {parent}=JSON.parse(goal.style)
    assert.deepEqual(parent.stamps,ctx.stamps)
    assert.equal(parent.turns,goal.prior.length)
    assert.equal(parent.end,goal.prior.at(-1).after)
  }
  let before=continuation?await recover(ctx,goal.prior,history):initialWorld(ctx.runtime)
  const recordedInput=config.design==='soda'
  const free=recordedInput||config.design==='open'
  const limit=recordedInput?goal.messages.length:config.limit
  const check=()=>free?[]:outstanding(goal,restored(ctx.runtime,before),records)
  let missing=check()
  let reason
  for(let i=0;i<limit&&(free||missing.length);i++){
    const board=config.stopOnRepeatedRefusal?display(restored(ctx.runtime,before)):undefined
    const source=recordedInput?goal.messages[i]:null
    const prompt=source?{system:recorded,text:source.text}:privatePrompt(goal,history,limit-i,config.design,board,config.memory)
    if(!data.turns[i]&&!data.end){
      if(checkpoint){
        assert(i>0&&!existsSync(join(dir,'result.json')),'Unexpected empty or completed record')
        reason='budget-checkpoint'
        break
      }
      assert(clients,'Incomplete session record')
      const utterance=source?{text:source.text,usage:sumUsage([])}:await clients.human.message(prompt)
      if(!source&&utterance.text.trim()==='DONE')data.end={hash:signature(prompt),usage:utterance.usage}
      else {
        const turn=await respond(ctx,before,utterance,clients.assistant,config.protocol,config.stopOnRepeatedRefusal)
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
    if(source)assert.equal(turn.text,source.text)
    assert.equal(turn.humanPrompt,signature(prompt))
    assert.equal(turn.before,before)
    const checked=await replay(ctx,before,turn,config.protocol,config.stopOnRepeatedRefusal)
    assert.equal(checked.after,turn.after,'World diverged on replay')
    const {observations,...fields}=checked
    records.push({clock:restored(ctx.runtime,before).index,observations,response:turn.response})
    turns.push({...turn,...fields})
    human.push(turn.humanUsage)
    assistant.push(...turn.trace.map(s=>s.usage))
    if(config.stopOnRepeatedRefusal)history.push({you:turn.text,assistant:visibleReply(turn)})
    else history.push({user:turn.text,text:turn.error||turn.response}) // Frozen historical transcript.
    before=checked.after
    missing=check()
  }
  if(recordedInput)assert.equal(turns.length,limit)
  assert.equal(data.turns.length,turns.length)
  // The exchange cache is per role and session. An identical assistant
  // request on an unchanged world may be reused. Keep raw and unique usage.
  const uniqueAssistant=new Map(turns.flatMap(t=>t.events.map(e=>[e.prompt,e.usage])))
  const summary={id,family:goal.family,created:data.created,retained:free?turns.some(t=>!t.error):!missing.length,missing,
    reason:recordedInput?'source-end':free||missing.length?(reason??'turn-limit'):'verified',turns:turns.length,
    readerErrors:turns.filter(t=>t.readerError).length,repaired:turns.filter(t=>t.repaired).length,
    rejected:turns.filter(t=>t.error&&!t.readerError).length,
    decisions:assistant.length,refusals:turns.reduce((n,t)=>n+t.events.filter(e=>e.error).length,0),
    human:sumUsage(human),assistant:sumUsage(assistant),total:sumUsage([...human,...assistant]),
    unique:sumUsage([...human,...uniqueAssistant.values()])}
  if(clients)save(join(dir,'result.json'),summary)
  else if(!checkpoint||existsSync(join(dir,'result.json')))assert.deepEqual(read(join(dir,'result.json')),summary)
  else assert(reason==='budget-checkpoint'||data.end||turns.length===limit)
  return {summary,turns,goal}
}

export function folder(root,i){
  return join(root,'sessions',String(i+1).padStart(6,'0'))
}
async function main(){
  const {values:args}=parseArgs({options:Object.fromEntries([
    ['paid',{type:'boolean',default:false}],['memory',{type:'boolean',default:false}],
    ...Object.entries({root:'',job:'',design:'',seed:'pilot',sessions:'5',limit:'12',parallel:'1',protocol:currentProtocol,...defaults})
      .map(([k,value])=>[k,{type:'string',default:value}])
  ])})
  assert(args.paid&&args.root&&args.job,'Specify --paid --job job-… --root EXTERNAL_PATH')
  const root=resolve(args.root),count=Number(args.sessions),parallel=Number(args.parallel)
  assert(!root.startsWith(process.cwd()+'/')&&root!==process.cwd(),'Use external storage')
  assert([parallel,count,Number(args.limit)].every(v=>Number.isSafeInteger(v)&&v>0))
  const goals=scenarios(args.seed,count,args.design)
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
