// Paid replies are immutable external research records. This module runs only on Node.
// No auth headers, job headers, proxy config or provider keys are ever serialized.
import {createHash,randomUUID} from 'node:crypto'
import {existsSync,mkdirSync,readFileSync,renameSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {gzipSync,gunzipSync} from 'node:zlib'
import {homedir} from 'node:os'

const pending=new Map()
function prices(upstream){
  const config=join(process.env.PWORKER_HOME??join(homedir(),'.pworker'),'config.json')
  if(!existsSync(config))return null
  return JSON.parse(readFileSync(config)).providers?.[upstream]?.price
}
function price(u,p){
  if(!p||!Number.isFinite(u?.input_tokens)||!Number.isFinite(u.output_tokens))return null
  return Number(((u.input_tokens*p.inputPerM+u.output_tokens*p.outputPerM+
    (u.cache_read_input_tokens??0)*(p.cachedPerM??p.inputPerM)+
    (u.cache_creation_input_tokens??0)*(p.cacheWritePerM??p.inputPerM*1.25))/1000000).toFixed(6))
}
export function exchange(dir,upstream,model){
  if(!dir||!upstream||!model)throw Error('Specify cache, pworker upstream and model')
  const key=body=>createHash('sha256').update(JSON.stringify([upstream,model,body])).digest('hex')
  return async(body,send)=>{
    if(body.model!==model||body.headers||body.apiKey||body.api_key||body.authorization)throw Error('Invalid model or payload')
    const id=key(body),file=join(dir,id+'.json.gz')
    if(existsSync(file)){
      const cached=JSON.parse(gunzipSync(readFileSync(file)))
      if(key(cached.request)!==id||cached.upstream!==upstream||cached.model!==model)throw Error('Unmatched pworker record')
      return cached.response
    }
    if(pending.has(file))return structuredClone(await pending.get(file))
    const promise=(async()=>{
      const response=await send()
      if(!response||response.error)throw Error('Invalid response from pworker')
      const usage=response.usage
      if(usage&&usage.cost==null){
        const cost=price(usage,prices(upstream))
        if(cost!=null)usage.cost=cost
      }
      mkdirSync(dir,{recursive:true,mode:0o700})
      const partial=file+'.'+randomUUID()+'.partial'
      const data={id,upstream,model,date:new Date().toISOString(),request:body,response}
      writeFileSync(partial,gzipSync(JSON.stringify(data)),{mode:0o600,flush:true})
      renameSync(partial,file)
      return response
    })()
    pending.set(file,promise)
    try{return await promise}finally{pending.delete(file)}
  }
}
