#!/usr/bin/env node
// Load schema files into sopworld, then tell an example circuit under them.
//   node tools/check-schemas.mjs <soplang-words-lib> <schema.sop> [more.sop ...] -- <example.sop>
import {readFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'

const args = process.argv.slice(2)
const cut = args.indexOf('--')
if (args.length < 2 || cut < 2 || cut === args.length - 1) {
  console.error('usage: node tools/check-schemas.mjs <soplang-words-lib> <schema.sop> [more.sop ...] -- <example.sop>')
  process.exit(2)
}
const [root, ...schemas] = args.slice(0, cut)
const example = args[cut + 1]
const {World} = await import(pathToFileURL(resolve(root, 'src/index.mjs')).href)
const world = new World()
for (const file of schemas) world.load(readFileSync(file, 'utf8'))
const told = world.tell(readFileSync(example, 'utf8'))
console.log(`${example}: ${told.ok ? 'accepted' : 'refused'}, ${told.added.length} wires`, told.ok ? '' : JSON.stringify(told.violations).slice(0, 600))
process.exit(told.ok ? 0 : 1)
