import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
const repo = resolve(import.meta.dirname,'../..')
const {World} = await import(pathToFileURL(resolve(process.env.SOPWORLD_ROOT || resolve(repo,'sopworld'),'src/index.mjs')))
const root = new World()
const syntax = resolve(process.env.SOPLANG_NLU_ROOT || resolve(repo,'../soplang-nlu'),'schemas/syntax/schema.sop')
for (const path of [syntax,'schemas/wirevm.sop',
  ...['channel','common','drawing','dialogue','session'].map(name=>'schemas/worlds/editor/'+name+'.sop'),
  'schemas/tools/drawing.sop','schemas/tools/editor.sop',
  ...(process.env.WIREVM_EDITOR_STATE==='1' ? ['schemas/tools/completion.sop'] : []),
  ...(process.env.WIREVM_EDITOR_DIALOGUE==='1' ? ['schemas/tools/conversation.sop'] : []),
  ...(process.env.WIREVM_EDITOR_REFERENCES==='1' ? ['schemas/tools/references.sop'] : []),
  ...(process.env.WIREVM_EDITOR_VERSION==='2' ? ['schemas/tools/gestures.sop'] : [])]) {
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
