// Freeze the compiled catalog before attaching the per-browser database handles.
import {readFileSync} from 'node:fs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {wires} from '../schema_tools/load.mjs'
import {compileState} from '../../browser/sop-world-instance.mjs'
import {all} from '../../browser/editor-wires.mjs'

const read=p=>readFileSync(p,'utf8')
const install=await library()
let initial
const {host,lib}=combined(catalog,{library:target=>{
  initial={...target,mem:new Map(target.mem),extra:[...target.extra]}
  install(target)
}})
const owner=wires(read('worlds/knowledge/modules.sop'))[0]
const extension=compileState(['schemas/wirevm.sop','schemas/worlds/knowledge/observations.sop',
  'schemas/tools/knowledge/lookup.sop'].map(read),{knowledge:all(owner,'exports')})
const numeric=compileState([read('schemas/wirevm.sop')],{numbers:['vm.num']})
const data={catalog,host,initial,extension,numeric,access:wires(read('worlds/knowledge/access.sop')),
  signals:wires(read('worlds/frames/signals.sop')),trusted:JSON.parse(read('worlds/knowledge/build.json'))}
console.log(JSON.stringify(data,(_,v)=>v instanceof Map?{__map:[...v]}:v instanceof Set?{__set:[...v]}:v))
await lib.close()
