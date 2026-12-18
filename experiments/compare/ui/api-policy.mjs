// Loaded only when an API mode was explicitly selected. No API key belongs
// to the world, the retained transcript, the model manifest or a diagnostic.
import {apiRequest,browserClient} from './experiments/api/engine.mjs'
import {singleWireClient} from './experiments/api/single.mjs'
import {label} from './api-settings.mjs'
import {turn,serialize} from './browser/editor-wires.mjs'

// The executor always derives its available values from the same reading.
// Only the request field sent to the external policy changes between modes.
export function visibleRequest(reading,text,syntax){
  if(!syntax)return text
  const wires=reading.flatMap((sentence,i)=>turn(sentence,i,'user').slice(1))
  if(!wires.length||wires.some(w=>!w.type.startsWith('syntax.')))throw Error('Missing syntax wires')
  return 'SOP syntax for the current user request\n'+wires.map(serialize).join('\n')
}

export function apiPolicy(config,stage){
  if(!config?.key)throw Error('Open API settings and save a key and model first.')
  const client=singleWireClient(browserClient({provider:config.provider,model:config.model,key:config.key}))
  const identity='apiLLM · '+label(config)+(config.syntax?' · SOP syntax':' · NL Direct')
  const clean=text=>String(text).replaceAll(config.key,'[redacted]')
  return {mode:'apiLLM',
    async run(runtime,state,reading,text){
      const attempts=[]
      const onStep=step=>{
        attempts.push(step)
        stage('External · '+config.model+' · step '+attempts.length)
      }
      let result
      try{
        result=await apiRequest(runtime,state,reading,visibleRequest(reading,text,config.syntax),{client,onStep})
      }catch(error){
        // The transport suppresses provider error bodies and credentials.
        result={error:clean(error.message||'Provider request failed.'),session:state,calls:[],observations:[],trace:attempts}
      }
      const trace=result.trace??attempts
      const details=trace.map((step,i)=>{
        const {call,error,result:wires,raw}=step
        // Keep SOP text for parsed proposals. Arbitrary provider prose,
        // malformed responses and request headers stay out of transcripts.
        const proposal=call||raw?.trim()==='STOP'?raw.trim():'[invalid response omitted]'
        return clean(['Step '+(i+1)+' · '+proposal,
          ...(error?['Rejected · '+error]:[]),...(wires??[])].join('\n'))
      })
      const lines=[identity,...details]
      if(result.usage){
        const u=result.usage
        lines.push('Provider requests · '+u.requests+' · '+u.inputTokens+' input tokens · '+u.outputTokens+' output tokens')
      }
      if(result.error)lines.push('Rolled back · '+clean(result.error))
      else if(result.repaired)lines.push('Committed after a correction')
      return {...result,apiLines:lines}
    }}
}
