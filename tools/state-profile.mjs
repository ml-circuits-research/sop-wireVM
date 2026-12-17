// Compile the same local SOP schema that the host uses. No model or corpus needed.
import {readFileSync,writeFileSync} from 'node:fs'
import {parse,str} from '../sopworld/src/parser.mjs'
import {constrain} from './editor-modules.mjs'
import {compileState} from '../browser/sop-world-instance.mjs'

const source=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8')
const schemas=['drawing','dialogue','session'].map(id=>source('schemas/worlds/editor/'+id+'.sop'))
const scopes=Object.fromEntries(parse(source('worlds/editor/state.sop')).map(({attrs})=>
  [str(attrs.name[0]),attrs.type.map(v=>str(v))]))
const compiled=constrain(compileState(schemas,scopes))
const path=new URL('../browser/state-profile.mjs',import.meta.url)
const data='// Generated from SOP by node tools/state-profile.mjs\nexport default '+JSON.stringify(compiled)+'\n'
if(process.argv.includes('--check')){
  if(readFileSync(path,'utf8')!==data)throw Error('Rebuild browser/state-profile.mjs')
}else writeFileSync(path,data)
