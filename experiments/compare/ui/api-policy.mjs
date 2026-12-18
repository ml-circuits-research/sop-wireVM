// Loaded only when an API mode was explicitly selected. No API key belongs
// to the world, the retained transcript, the model manifest or a diagnostic.
import {apiRequest,browserClient} from './experiments/api/engine.mjs'
import {label} from './api-settings.mjs'

export function apiPolicy(config,stage){
  if(!config?.key)throw Error('Open API settings and save a key and model first.')
  const client=browserClient({provider:config.provider,model:config.model,key:config.key})
  const identity='apiLLM · '+label(config)
  const history=config.history?[]:undefined
  const clean=text=>String(text).replaceAll(config.key,'[redacted]')
  return {mode:'apiLLM',reset(){if(history)history.length=0},
    async run(runtime,state,reading,text){
      const attempts=[]
      const onStep=step=>{
        attempts.push(step)
        stage('External · '+config.model+' · step '+attempts.length)
      }
      let result
      try{
        result=await apiRequest(runtime,state,reading,text,{client,history,onStep})
      }catch(error){
        // The transport suppresses provider error bodies and credentials.
        result={error:clean(error.message||'Provider request failed.'),session:state,calls:[],observations:[],trace:attempts}
      }
      const trace=result.trace??attempts
      const details=trace.map((step,i)=>{
        const {call,error,result:wires,attempted}=step
        return clean(['Step '+(i+1)+' · '+(call?JSON.stringify(call):attempted?JSON.stringify(attempted):'Stop'),
          ...(error?['Rejected · '+error]:[]),...(wires??[])].join('\n'))
      })
      const lines=[identity,...details]
      if(result.usage){
        const u=result.usage
        lines.push('Provider requests · '+u.requests+' · '+u.inputTokens+' input tokens · '+u.outputTokens+' output tokens')
      }
      if(result.error)lines.push('Rolled back · '+clean(result.error))
      else if(result.repaired)lines.push('Committed after a correction')
      if(!result.error)history?.push({user:text,text:result.response})
      return {...result,apiLines:lines}
    }}
}
