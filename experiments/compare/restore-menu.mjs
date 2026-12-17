import {knowledgeTool,verified} from '../../browser/knowledge-context.mjs'
import {valueObserver} from '../../browser/value-observations.mjs'
import {attachLibrary} from '../../browser/library-acts.mjs'
import {compileMenu} from '../../browser/policy-contract.mjs'
import {menu} from '../schema_tools/frames.mjs'

export async function restoreMenu(text,arm,parse,lemmatiseWord,SQL,read){
  const data=JSON.parse(text,(_,v)=>v?.__map?new Map(v.__map):v?.__set?new Set(v.__set):v)
  if(arm==='baseline')return {host:data.catalog,parse}
  if(!['typed','plain'].includes(arm))throw Error('Unknown variant')
  const {initial:lib,host,extension,numeric,access,signals,trusted}=data
  const json=async(file,h)=>JSON.parse(new TextDecoder().decode(await verified(await read(file),h)))
  const knowledge=await json('catalog.json',trusted.catalog)
  lib.lemmatiseWord=lemmatiseWord
  const provider=knowledgeTool(knowledge,SQL,read,{lemmatiseWord})
  attachLibrary(lib,provider,access,extension)
  lib.close=provider.close
  if(arm==='typed')lib.observeTypes=valueObserver(lib,signals,await json('types.json',knowledge.signals.digest),numeric)
  lib.config.compactDeclarations=true
  lib.config=compileMenu(lib.config,menu(host,lib),lib.profile)
  return {host,lib,parse}
}
