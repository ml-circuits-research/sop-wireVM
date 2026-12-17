// Build the portable validator from the actual editor and syntax contracts.
import {execFileSync} from 'node:child_process'
import {readFileSync,writeFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {resolve} from 'node:path'
import {parse} from '../sopworld/src/parser.mjs'
import {compileState,SOPWorldInstance} from '../browser/sop-world-instance.mjs'
import state from '../browser/state-profile.mjs'
import {checkModules,checkLocations,constrain} from './editor-modules.mjs'

const root=fileURLToPath(new URL('../',import.meta.url))
const source=path=>readFileSync(resolve(root,path),'utf8')
const nlu=resolve(process.env.SOPLANG_NLU_ROOT||resolve(root,'../soplang-nlu'))
checkLocations(source)
execFileSync('python3',['tools/check-world-boundaries.py'],{cwd:root})
const core=source('schemas/wirevm.sop')
const app=JSON.parse(source('worlds/editor/application.json'))
const schemas=[core,source(resolve(nlu,'schemas/syntax/schema.sop')),
  ...app.schemas.map(name=>source('schemas/worlds/editor/'+name+'.sop')),
  ...app.tools.map(name=>source('schemas/tools/'+name+'.sop'))]
const names=schemas.flatMap(s=>parse(s).filter(w=>w.type==='core.type').map(w=>w.attrs.of[0])
    .filter(k=>s===core?['tool.call','tool.halt'].includes(k):!k.startsWith('host.')&&k!=='state.scope'))
const profile=constrain(compileState(schemas,{execution:names}),source)
const effects=Object.create(null)
const rules=SOPWorldInstance.fromSOP(compileState([source('schemas/worlds/editor/effects.sop')],{rules:['state.effect']}),
                                     source('worlds/editor/effects.sop'))
for(const row of rules){
  const values=k=>row.slots.filter(([key])=>key===k).map(([,_,v])=>v)
  const writes=values('writes'),must=values('must'),may=values('may'),many=values('many')
  for(const scope of writes)if(!Object.hasOwn(state.scopes,scope))throw Error('Unknown scope '+scope)
  const outputs=[...must,...may,...many]
  if(new Set(outputs).size!==outputs.length)throw Error('Overlapping outputs in '+row.id)
  for(const type of outputs)if(!profile.fields[type]||profile.bases[type].includes('tool.call'))throw Error('Bad output '+type)
  for(const call of values('call')){
    if(effects[call]||!profile.bases[call]?.includes('tool.call'))throw Error('Duplicate or unknown tool '+call)
    effects[call]={must,may,many,writes}
  }
}
for(const name of names)if(name!=='tool.call'&&profile.bases[name].includes('tool.call')&&!effects[name])
  throw Error('Missing result contract '+name)
checkModules({profile,effects,state,source})
const path=resolve(root,'browser/effect-profile.mjs')
const data='// Generated from SOP by node tools/effect-profile.mjs\nexport default '+JSON.stringify({profile,effects,host:app.host})+'\n'
if(process.argv.includes('--check')){
  if(readFileSync(path,'utf8')!==data)throw Error('Rebuild browser/effect-profile.mjs')
}else writeFileSync(path,data)
