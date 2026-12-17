// Offline host. The lookup and evidence projection themselves are shared ES modules.
import {readFileSync} from 'node:fs'
import init from 'sql.js'
import {wires,root,returnsFor} from './load.mjs'
import {compileState} from '../../browser/sop-world-instance.mjs'
import {get,all} from '../../browser/editor-wires.mjs'
import {knowledgeTool,verified} from '../../browser/knowledge-context.mjs'
import {valueObserver} from '../../browser/value-observations.mjs'
import {attachLibrary} from '../../browser/library-acts.mjs'

export async function library(path=root+'/runs/knowledge'){
  const read=p=>readFileSync(root+'/'+p,'utf8')
  const trusted=JSON.parse(read('worlds/knowledge/build.json'))
  const catalog=JSON.parse(await verified(readFileSync(path+'/catalog.json','utf8'),trusted.catalog))
  if(catalog.access!==read('worlds/knowledge/access.sop'))throw Error('Rebuild library')
  const owner=wires(read('worlds/knowledge/modules.sop'))[0]
  const policy=JSON.parse(read('worlds/knowledge/families.json')).knowledge
  if(!policy.purpose||!policy.alternatives||!policy.owners.includes(get(owner,'name'))||
     all(owner,'exports').some(t=>!t.startsWith('knowledge.')&&!t.startsWith('tool.knowledge-')))
    throw Error('Unknown library type family')
  const extension=compileState(['schemas/wirevm.sop','schemas/worlds/knowledge/observations.sop',
    'schemas/tools/knowledge/lookup.sop'].map(read),{knowledge:all(owner,'exports')})
  const boundaries=new Map()
  for(const name of ['editor','frames'])for(const mod of wires(read('worlds/'+name+'/modules.sop')))
    for(const type of all(mod,'exports'))boundaries.set(type,get(mod,'name'))
  for(const slots of Object.values(extension.fields))for(const d of Object.values(slots))
    for(const target of d.to??[])if(!extension.fields[target]&&!all(owner,'imports').includes(boundaries.get(target)))
      throw Error('Unknown library boundary '+target)
  for(const op of Object.keys(catalog.request.fields).filter(k=>k.startsWith('tool.')))
    if(JSON.stringify(extension.fields[op])!==JSON.stringify(catalog.request.fields[op]))throw Error('Stale lookup schema')
  const signals=catalog.signals
  if(signals.rules!==read('worlds/frames/signals.sop'))throw Error('Stale observation contracts')
  const index=JSON.parse(await verified(readFileSync(path+'/types.json','utf8'),signals.digest))
  const numeric=compileState([read('schemas/wirevm.sop')],{numbers:['vm.num']})
  const SQL=await init()
  return lib=>{
    const provider=knowledgeTool(catalog,SQL,file=>readFileSync(path+'/'+file),{capacity:5,lemmatiseWord:lib.lemmatiseWord})
    attachLibrary(lib,provider,wires(catalog.access),extension)
    lib.observeTypes=valueObserver(lib,wires(signals.rules),index,numeric)
    Object.assign(lib.effects,returnsFor('knowledge',all(owner,'exports'),lib.profile))
    lib.close=provider.close
  }
}
