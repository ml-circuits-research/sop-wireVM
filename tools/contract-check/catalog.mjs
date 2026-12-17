import {catalog} from '../../experiments/editor/current-catalog.mjs'
import {load} from '../../experiments/schema_tools/load.mjs'
import {menu} from '../../experiments/schema_tools/frames.mjs'
import {compileMenu} from '../../browser/policy-contract.mjs'
import {createHash} from 'node:crypto'
const lib=load(catalog)
const config=compileMenu(lib.config,menu(catalog,lib),lib.profile)
config.dataset=createHash('sha256').update(JSON.stringify(config)).digest('hex')
process.stdout.write(JSON.stringify(config))
