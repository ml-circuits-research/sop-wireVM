// Read both published contracts without loading a model or network transport.
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {expanded} from '../expanded/load.mjs'
import {hash} from '../simulated_conversation/world.mjs'
const runtime=combined(catalog,{library:await library()})
try{
  const rows=[runtime,expanded(runtime)].map(({host,lib},index)=>{
    const c=lib.config
    return {ops:c.ops.slice(1),menu:hash([c.ops,c.slots,c.types,c.public]),
      schema:hash(index?[lib.profile,lib.effects,host.sessionProfile]:lib.profile)}
  })
  console.log(JSON.stringify(rows))
}finally{await runtime.lib.close?.()}
