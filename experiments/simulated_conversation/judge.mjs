// Offline only. One isolated inference per committed turn. No shared transcript.
import {createInterface} from 'node:readline'
import {parseArgs} from 'node:util'
import {join} from 'node:path'
import {pworkerClient} from '../api/engine.mjs'
import {exchange} from '../api-diagnostic/store.mjs'

if(import.meta.filename===process.argv[1]){
  const {values:a}=parseArgs({options:{paid:{type:'boolean'},job:{type:'string'},
    cache:{type:'string'},actor:{type:'string'}}})
  const [provider,upstream,model,...extra]=(a.actor??'').split(':')
  if(!a.paid||!a.job||!a.cache||!model||extra.length)throw Error('Specify --paid --job --cache --actor')
  const client=pworkerClient({provider,upstream,model,job:a.job,purpose:'review:wirevm-simulation',
    exchange:exchange(join(a.cache,upstream),upstream,model)})
  for await(const line of createInterface({input:process.stdin})){
    const {system,text}=JSON.parse(line)
    const reply=await client.message({system,text,maxTokens:2048})
    console.log(JSON.stringify(reply))
  }
}
