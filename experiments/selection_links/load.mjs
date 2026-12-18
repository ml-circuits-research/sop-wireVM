// Node assembly only. The portable provider consumes an ordinary compiled contract.
import {readFileSync} from 'node:fs'
import base from '../../browser/effect-profile.mjs'
import state from '../../browser/state-profile.mjs'
import {all,get} from '../../browser/editor-wires.mjs'
import {compileMenu} from '../../browser/policy-contract.mjs'
import {compileState,SOPWorldInstance} from '../../browser/sop-world-instance.mjs'
import {checkModules} from '../../tools/editor-modules.mjs'
import {root,wires} from '../schema_tools/load.mjs'

const source=path=>readFileSync(root+'/'+path,'utf8')
const local=path=>readFileSync(new URL(path,import.meta.url),'utf8')
const extend=(base,extra)=>Object.fromEntries(['fields','bases'].map(k=>[k,{...base[k],...extra[k]}]))

export function loadLinks({lib}){
  const [owner,...entries]=wires(local('extension.sop'))
  const [type]=all(owner,'exports')
  if(owner.type!=='core.module'||get(owner,'name')!=='drawing'||all(owner,'exports').length!==1||
      !type.startsWith('tool.draw-')||lib.profile.fields[type])throw Error('Invalid drawing extension')
  const text=local('links.sop')
  const extra=compileState([source('schemas/wirevm.sop'),text],{drawing:[type]})
  const profile=extend(lib.profile,extra)
  const config=compileMenu(lib.config,[...lib.config.ops.slice(1),type],profile)
  const params=wires(text).filter(w=>w.type==='tool.param'),keys=config.slots.at(-1)
  if(params.length!==keys.length||params.some((p,i)=>get(p,'twire')!==type||
      get(p,'key')!==keys[i]||+get(p,'position')!==i+1||get(p,'accepts')!=='wire'))
    throw Error('Argument contract mismatch')
  const grammar=compileState([source('schemas/worlds/editor/effects.sop')],{rules:['state.effect']})
  const rule=SOPWorldInstance.fromSOP(grammar,local('effects.sop')).one('state.effect')
  if(all(rule,'call').length!==1||get(rule,'call')!==type)throw Error('Missing drawing effect')
  const effects={[type]:Object.fromEntries(['must','may','many','writes'].map(k=>[k,all(rule,k)]))}
  const path='worlds/editor/modules.sop'
  const modules=source(path).split('\n').map(line=>line.startsWith('@'+owner.id+' ')?line+' exports='+type:line).join('\n')
  checkModules({profile:extend(base.profile,extra),effects:{...base.effects,...effects},state,
    source:p=>p===path?modules:source(p)})
  const messages=Object.fromEntries([...new SOPWorldInstance(profile,entries)].map(row=>[get(row,'name'),get(row,'content')]))
  if(!messages.changed||!messages.unchanged)throw Error('Missing drawing messages')
  return {type,profile,effects,config,messages}
}
