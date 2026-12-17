import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
const repo = resolve(import.meta.dirname,'../..')
const {World} = await import(pathToFileURL(resolve(process.env.SOPWORLD_ROOT || resolve(repo,'sopworld'),'src/index.mjs')))
const root = new World()
const app=JSON.parse(readFileSync(resolve(repo,'worlds/editor/application.json'),'utf8'))
const syntax = resolve(process.env.SOPLANG_NLU_ROOT || resolve(repo,'../soplang-nlu'),'schemas/syntax/schema.sop')
for (const path of [syntax,'schemas/wirevm.sop',
  ...app.schemas.map(name=>'schemas/worlds/editor/'+name+'.sop'),
  ...app.tools.map(name=>'schemas/tools/'+name+'.sop')]) {
  const loaded=root.load(readFileSync(resolve(repo,path),'utf8'))
  if(!loaded.ok)throw new Error(path+' '+JSON.stringify(loaded.violations).slice(0,600))
}
let n=0
for await (const line of createInterface({input:process.stdin})) {
  const base = n===0 ? root : root.fork()
  const result=base.tell(line)
  if(!result.ok) throw new Error('record '+n+' '+JSON.stringify(result.violations).slice(0,600))
  n++
}
console.log(n-1,'editor circuits accepted')
