// A collision on opposite messages is diagnostic. Different replies alone do not establish correctness.
import {readFile,writeFile} from 'node:fs/promises'
import {execFileSync} from 'node:child_process'
import {resolve} from 'node:path'
import {createChat} from '../../browser/chat.mjs'
import {signature} from '../../browser/repetition.mjs'
const dir=import.meta.dirname
const [reader,archive,dest]=process.argv.slice(2)
const bytes=async path=>Uint8Array.from(await readFile(path)).buffer
globalThis.fetch=async url=>{
  if(new URL(url).protocol!=='file:')throw Error('Unexpected network dependency')
  return new Response(await readFile(url))
}
const nlu=await import(resolve(dir,'../../../nlu-demo/docs/build/nlu/soplang-nlu.mjs'))
const data=JSON.parse(execFileSync('python3',['-c','import csv,json,sys;print(json.dumps(list(csv.DictReader(open(sys.argv[1])))))',dir+'/contrast.csv']))
const file=dir+'/'+reader+'-contrast-inputs.json'
if(!archive) {
  const engine=await nlu.createReader({strategy:nlu[reader],readings:1})
  for(const row of data)for(const k of ['lead','left','right']){
    row[k+'Input']=[(await engine.propose(row[k])).candidates[0].sop]
  }
  await engine.close()
  await writeFile(file,JSON.stringify(data,null,2)+'\n')
}else{
  const inputs=JSON.parse(await readFile(file))
  if(inputs.length!==data.length||data.some((r,i)=>Object.keys(r).some(k=>r[k]!==inputs[i][k])))throw Error('Stale inputs')
  const bot=await createChat(await bytes(archive),await bytes(dir+'/../../browser/kernels.wasm'),nlu.parseCircuit,{guard:false})
  const rows=[]
  for(const row of inputs) {
    const pair={pair:row.pair}
    for(const side of ['left','right']){
      bot.reset()
      const start=await bot.respond(row.leadInput)
      if(pair.lead&&pair.lead!==start.text)throw Error('Inconsistent history')
      pair.lead=start.text
      try {pair[side]=(await bot.respond(row[side+'Input'])).text}
      catch(e){pair[side]=null;pair.error=e.message}
    }
    pair.same=!!pair.left&&!!pair.right&&signature(pair.left)===signature(pair.right)
    rows.push(pair)
  }
  await writeFile(dest,JSON.stringify(rows,null,2)+'\n')
  console.log(dest,rows.filter(r=>r.same).length,'collisions,',rows.filter(r=>r.error).length,'errors')
}
