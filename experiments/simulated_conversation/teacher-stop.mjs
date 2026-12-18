import {teacherStopProtocol} from '../api/single.mjs'

export function checkTeacherScope({protocol,design,seed}){
  if(protocol===teacherStopProtocol&&(design!=='open'||!seed||seed==='pilot'))
    throw Error('Conditional STOP is limited to open training sessions')
}

// The executor sets suppliedStop only after accepting the accompanying wire.
// Taping stays outside this adapter so an offline replay checks both decisions.
export function teacherDecision(client,prompt){
  if(!prompt.suppliedStop)return client.wire(prompt)
  return {raw:'STOP',usage:{requests:0,inputTokens:0,outputTokens:0,cachedInputTokens:0,cacheCreationTokens:0,usd:0}}
}
