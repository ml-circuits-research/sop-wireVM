// Replay completed sessions before an entire collection job is finished.
// No API client, raw provider payload, actor identity or goal is exported.
import assert from 'node:assert/strict'
import {join} from 'node:path'
import {resources} from './world.mjs'
import {folder,read,session} from './run.mjs'
import {tables,eligible} from './export.mjs'

const [root,begin,end,flag]=process.argv.slice(2)
assert(!flag||flag==='--unfinished')
const {config,goals}=read(join(root,'run.json'))
const first=Number(begin),last=Number(end)
assert(Number.isSafeInteger(first)&&Number.isSafeInteger(last)&&first>0&&first<=last&&last<=goals.length)
const ctx=await resources()
try{
  for(let i=first-1;i<last;i++){
    const dir=folder(root,i)
    const summary=read(join(dir,'result.json'))
    if(!eligible(config,summary,!!flag))continue
    const row=await session(ctx,config,goals[i],dir)
    const {turns,steps}=tables(config,[row],!!flag)
    console.log(JSON.stringify({turns,steps}))
  }
}finally{await ctx.close()}
