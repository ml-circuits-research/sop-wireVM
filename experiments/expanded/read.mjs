// The offline comparison uses the same installed soplang-nlu reader as the simulator.
import {resources} from '../simulated_conversation/world.mjs'
import {writeFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const {cases}=await import(pathToFileURL(resolve(process.argv[2])))
const ctx=await resources(),rows=[]
try{
  for(const text of new Set(cases.flatMap(item=>item.turns.map(turn=>turn.text)))){
    const reading=await ctx.read(text)
    rows.push({text,...reading})
    if(reading.readerError)console.error('Unreadable',text,reading.readerError)
  }
  writeFileSync(process.argv[3],JSON.stringify({stamps:ctx.stamps,rows},null,2)+'\n')
  console.log(rows.length,'readings')
}finally{await ctx.close()}
