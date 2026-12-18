// This module has no dependency on the local strategies. Keys are captured only by
// the direct browser transport. Node requests must go through a registered worker.
const routes={
  openai:{origin:'https://api.openai.com',path:'/v1/chat/completions'},
  anthropic:{origin:'https://api.anthropic.com',path:'/v1/messages'}
}
const node=()=>!!globalThis.process?.versions?.node
const record=v=>v!==null&&typeof v==='object'&&!Array.isArray(v)
const positive=v=>Number.isFinite(v)&&v>=0
const tokens=v=>Number.isSafeInteger(v)&&v>=0?v:0

function usage(value={}){
  const creation=tokens(value.cache_creation_input_tokens)
  const cached=tokens(value.cache_read_input_tokens??value.prompt_tokens_details?.cached_tokens)
  return {
    requests:1,
    inputTokens:value.prompt_tokens!=null?tokens(value.prompt_tokens):tokens(value.input_tokens)+creation+cached,
    outputTokens:tokens(value.output_tokens??value.completion_tokens),
    cachedInputTokens:cached,cacheCreationTokens:creation,
    usd:positive(value.cost)?value.cost:null
  }
}

function aborted(signal){
  if(signal?.aborted)throw new DOMException('API request cancelled','AbortError')
}
async function send(url,headers,body,provider,signal){
  aborted(signal)
  let response
  try{
    response=await fetch(url,{method:'POST',headers,body:JSON.stringify(body),signal,
      redirect:'error',credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer'})
  }catch{
    aborted(signal)
    throw Error('API '+provider+' network error')
  }
  if(!response.ok)throw Error('API '+provider+' HTTP '+Number(response.status))
  try{return await response.json()}
  catch{
    aborted(signal)
    throw Error('API '+provider+' returned invalid JSON')
  }
}

// Malformed or parallel responses are recorded separately and never executed.
// Do not preserve vendor prose, unparsed payloads or arbitrary nested data.
function attempts(data,native){
  const raw=native?(Array.isArray(data.content)?data.content.filter(x=>x?.type==='tool_use'):[]):
    (Array.isArray(data.choices)?data.choices.flatMap(c=>Array.isArray(c?.message?.tool_calls)?c.message.tool_calls:[]):[])
  return raw.map(item=>{
    const name=native?item.name:item?.function?.name
    let args=item?.input
    if(!native)try{args=JSON.parse(item?.function?.arguments)}catch{args=null}
    const fields=record(args)?Object.fromEntries(Object.entries(args).filter(([key])=>/^\w+$/.test(key)).map(([key,value])=>
      [key,typeof value==='string'&&/^[\$@]?[A-Za-z0-9_.-]+$/.test(value)?value:null])):null
    return {name:typeof name==='string'&&/^[A-Za-z0-9_.-]+$/.test(name)?name:null,args:fields}
  })
}

function proposal(data,native){
  // Discard all prose, private reasoning, IDs and other vendor metadata.
  // Only a single validated tool selection can reach the executor.
  let name,args
  if(native){
    if(!Array.isArray(data.content)||data.stop_reason==='max_tokens')return null
    const picks=data.content.filter(c=>c?.type==='tool_use')
    if(picks.length!==1)return null
    name=picks[0].name
    args=picks[0].input
  }else{
    const choices=data.choices
    if(!Array.isArray(choices)||choices.length!==1||choices[0]?.finish_reason==='length')return null
    const picks=choices[0]?.message?.tool_calls
    if(!Array.isArray(picks)||picks.length!==1||picks[0]?.type!=='function')return null
    name=picks[0].function?.name
    try{args=JSON.parse(picks[0].function?.arguments)}catch{return null}
  }
  return typeof name==='string'&&record(args)?{name,args}:null
}

function create({provider,model,maxTokens=1024},post,key){
  if(!Object.hasOwn(routes,provider)||typeof model!=='string'||!/^[A-Za-z0-9][A-Za-z0-9_.:/-]*$/.test(model)||
    (key&&model.includes(key)))throw Error('Invalid API provider or model ID')
  const native=provider==='anthropic'
  async function invoke({system,text,tools,signal,maxTokens:limit=maxTokens,wire=false}){
    if(!Number.isSafeInteger(limit)||limit<1)throw Error('Invalid API output limit')
    const messages=[{role:'user',content:text}]
    const body=native?{model,system,messages,max_tokens:limit}:
      {model,messages:[{role:'system',content:system},...messages],max_completion_tokens:limit}
    if(wire){
      if(native&&model==='claude-opus-5-5'){
        body.thinking={type:'adaptive'}
        body.output_config={effort:'low'}
      }else if(native)body.thinking={type:model==='claude-sonnet-5-5'?'between_tools':'disabled'}
      else if(model==='gpt-6-luna'||model==='gpt-6.1-terra')body.reasoning_effort='none'
      else if(model==='gpt-6.2-sol')body.reasoning_effort='low'
    }
    if(tools){
      if(native){
        body.tools=tools.map(({name,description,parameters})=>({name,description,input_schema:parameters}))
        body.tool_choice={type:'auto',disable_parallel_tool_use:true}
      }else{
        if(model==='gpt-6-luna')body.reasoning_effort='none'
        body.tools=tools.map(fn=>({type:'function',function:fn}))
        body.tool_choice='required'
        body.parallel_tool_calls=false
      }
    }
    const protect=value=>{
      if(key&&JSON.stringify(value)?.includes(key))throw Error('API credential cannot be used as data')
    }
    protect(body)
    const data=await post(body,signal)
    aborted(signal)
    if(!record(data)||data.error)throw Error('API '+provider+' response unavailable')
    const cost=usage(data.usage??{})
    if(tools){
      const pick=proposal(data,native)
      const attempted=attempts(data,native)
      protect(pick)
      protect(attempted)
      return {pick,attempted,usage:cost}
    }
    const value=native?data.content?.filter(c=>c.type==='text').map(c=>c.text).join('\n'):
      data.choices?.[0]?.message?.content
    if(wire){
      const complete=native?data.stop_reason==='end_turn':data.choices?.length===1&&data.choices[0].finish_reason==='stop'
      const raw=complete&&typeof value==='string'?value:''
      protect(raw)
      return {raw,usage:cost}
    }
    if(typeof value!=='string'||!value.trim())throw Error('Empty API response')
    protect(value)
    return {text:value,usage:cost}
  }
  const client={provider,model,step:invoke,completeWire:({system,text,signal})=>invoke({system,text,signal,wire:true,maxTokens:(model==='gpt-6.2-sol'||model==='claude-opus-5-5')?2048:256})}
  if(!key)client.message=({system,text,signal,maxTokens})=>invoke({system,text,signal,maxTokens})
  return Object.freeze(client)
}

export function browserClient({provider,model,key,maxTokens}){
  if(node())throw Error('Use a registered pworker job on the server')
  if(!Object.hasOwn(routes,provider)||typeof key!=='string'||!key.trim()||/\s/.test(key))
    throw Error('Missing or invalid API settings')
  const {origin,path}=routes[provider]
  const headers={'content-type':'application/json'}
  if(provider==='openai')headers.authorization='Bearer '+key
  else Object.assign(headers,{'x-api-key':key,'anthropic-version':'2023-06-01','anthropic-dangerous-direct-browser-access':'true'})
  return create({provider,model,maxTokens},(body,signal)=>send(origin+path,headers,body,provider,signal),key)
}

export function pworkerClient({provider,model,upstream,job,purpose,maxTokens,exchange}){
  if(!node())throw Error('The pworker adapter is server only')
  if(!Object.hasOwn(routes,provider)||![upstream,job,purpose].every(v=>typeof v==='string'&&/^[A-Za-z0-9_.:-]+$/.test(v))||
     !/^job-[a-zA-Z0-9-]+$/.test(job)||!/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(upstream))
    throw Error('Register an external pworker job with its provider and purpose')
  const url='http://127.0.0.1:18080/u/'+upstream+routes[provider].path
  const headers={'content-type':'application/json','x-pworker-job':job,'x-pworker-purpose':purpose,
    'x-pworker-cache':'use','x-pworker-priority':'normal'}
  return create({provider,model,maxTokens},(body,signal)=>{
    const once=()=>send(url,headers,body,provider,signal)
    return exchange?exchange(body,once):once()
  })
}
