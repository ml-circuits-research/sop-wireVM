import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {createHash} from 'node:crypto'
import init from 'sql.js'
import {restoreMenu} from '../compare/restore-menu.mjs'
import {parse} from '../../sopworld/src/parser.mjs'
import {verified} from '../../browser/knowledge-context.mjs'
import {network} from '../../browser/editor-network.mjs'
import {translator} from '../schema_tools/translate.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {restore} from '../../browser/editor-state.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {request} from '../compare/inference.mjs'

export const root=process.env.R
export const hash=x=>createHash('sha256').update(x).digest('hex')
export const read=path=>JSON.parse(readFileSync(path,'utf8'))
export const home=resolve(root,'../compare/continued/verification/compare')
export async function initRuntime(){
  const base=home+'/preview/'
  const {files,items}=read(base+'manifest.json')
  const load=path=>verified(new Uint8Array(readFileSync(base+'build/'+path)).buffer,files[path])
  const {lemmatiseWord}=await import(resolve(process.env.SOPLANG_NLU_ROOT,'strategies/z3/src/lattice/morph.mjs'))
  const runtime=await restoreMenu(readFileSync(home+'/packed.json','utf8'),'typed',
    s=>parse(s,{ordered:true}),lemmatiseWord,await init(),p=>load('knowledge/'+p))
  const cfg=runtime.lib.config
  cfg.dataset=items.find(i=>i.name==='typed-wireVSS').dataset
  const convert=translator(runtime.lib)
  const released=async name=>network(await load('typed-'+name+'.zip'),await load('kernels.wasm'),cfg)
  const begin=row=>row.module?start(initial([])):restore(runtime.host,row.initial_world)
  async function gold(state,row){
    const syntax=sentences(row.syntax)
    const control=row.module?runtime:{host:runtime.host,parse:runtime.parse}
    const session=request(control,state,syntax,row.text)
    const actions=parseProgram(row.calls)
    const blocks=[]
    for(const op of actions){
      const count=session.observations.length
      await session.step(op)
      blocks.push(session.observations.slice(count))
    }
    return {...session.finish(),actions,observations:session.observations,
      translated:row.module?actions:convert(actions,blocks)}
  }
  return {runtime,begin,gold,released,files}
}
