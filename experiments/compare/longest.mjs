// Measure the full record and the state just after the search. These prompts
// are for timing only. Quality tests only use the board before execution.
import {createInterface} from 'node:readline'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {serialize} from '../../browser/editor-wires.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {request} from './inference.mjs'
const runtime={...combined(catalog,{library:await library()}),parse:decode}
if(process.argv[2]==='plain')delete runtime.lib.observeTypes
let state
for await(const line of createInterface({input:process.stdin})){
  const row=JSON.parse(line)
  if(row.turn==='0')state=start(initial([]))
  const tx=request(runtime,state,sentences(row.syntax),row.text)
  const model={generate:async()=>row.calls}
  const result=await tx.predict(model)
  if(result.error||result.response!==row.expected)throw Error('Timing fixture changed')
  state=result.session
  const found=result.observations.findIndex(w=>w.type==='tool.knowledge-get')
  if(found<0)continue
  const append=rows=>tx.board+'\n'+rows.map(serialize).join('\n')
  console.log(JSON.stringify({text:row.text,row:row.session,module:row.module,
    board:tx.board,search:append(result.observations.slice(0,found)),observed:append(result.observations)}))
}
await runtime.lib.close()
