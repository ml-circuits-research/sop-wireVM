import {catalog} from '../../experiments/editor/current-catalog.mjs'
import {combined} from '../../experiments/schema_tools/combined.mjs'
import {library} from '../../experiments/schema_tools/library.mjs'
import {createHash} from 'node:crypto'
const {lib}=combined(catalog,{library:await library()})
const config=lib.config
await lib.close()
config.dataset=createHash('sha256').update(JSON.stringify(config)).digest('hex')
process.stdout.write(JSON.stringify(config))
