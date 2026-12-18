// Read only soplang-nlu circuits. No gold programs, split or prior answers.
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {initRuntime} from '../api-diagnostic/runtime.mjs'
import {sentences} from '../schema_tools/load.mjs'
import {get,perception,ref,wire} from '../../browser/editor-wires.mjs'
import {hasher,seed} from '../../browser/editor-encoder.mjs'
import {checkDeclaredEffect} from '../../browser/tool-contract.mjs'
import {attachRoleObservations} from '../../browser/experimental/role-observations/provider.mjs'

const {runtime}=await initRuntime()
const path=process.argv[2]
const read=name=>readFileSync(resolve(path,name))
const {digest}=JSON.parse(read('manifest.json'))
const started=performance.now()
const {host,lib}=await attachRoleObservations(runtime,read('role-observations.json'),digest)
const tag=hasher(host.bins)
console.log(JSON.stringify({type:seed('vvm.value'),digest,loadMs:Math.round(performance.now()-started)}))
const mem=new Map(lib.mem)
function inspect(sop){
  const inputs=perception(host,sentences(sop),0)
  const keys=[]
  for(const w of inputs){
    if(mem.has(w.id))throw Error('Duplicate reader ID')
    mem.set(w.id,w)
    if(w.type==='vm.value'){
      const [,v,b]=tag(JSON.stringify([w.type,'text','str',0]),get(w,'text'))
      keys.push(v,b)
    }
  }
  const rows=lib.observeTypes(inputs,mem)
  const result=[wire('observation','tool.observe-types',ref('source','user')),...rows]
  for(const w of result)mem.set(w.id,w)
  checkDeclaredEffect(lib,result,mem)
  for(const w of result)mem.delete(w.id)
  for(const w of inputs)mem.delete(w.id)
  return [rows.filter(w=>w.type==='frames.role-match').length,...keys]
}
for await(const line of createInterface({input:process.stdin}))
  console.log(JSON.stringify(JSON.parse(line).map(inspect)))
await lib.close()
