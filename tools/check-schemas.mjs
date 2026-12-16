#!/usr/bin/env node
// Load schema files into sopworld, then tell an example circuit under them.
//   node tools/check-schemas.mjs [sopworld root] <schema.sop> [more.sop ...] -- <example.sop>
// The engine is the in-repository sopworld/ unless a directory is given first or SOPWORLD_ROOT is set.
import {readFileSync, statSync} from 'node:fs'
import {pathToFileURL, fileURLToPath} from 'node:url'
import {resolve, dirname} from 'node:path'

const args = process.argv.slice(2)
const isDir = p => { try { return statSync(p).isDirectory() } catch { return false } }
const root = isDir(args[0]) ? args.shift() : process.env.SOPWORLD_ROOT || resolve(dirname(fileURLToPath(import.meta.url)), '../sopworld')
const cut = args.indexOf('--')
if (args.length < 2 || cut < 1 || cut === args.length - 1) {
  console.error('usage: node tools/check-schemas.mjs [sopworld root] <schema.sop> [more.sop ...] -- <example.sop>')
  process.exit(2)
}
const schemas = args.slice(0, cut)
const example = args[cut + 1]
const {World} = await import(pathToFileURL(resolve(root, 'src/index.mjs')).href)
const world = new World()
for (const file of schemas) world.load(readFileSync(file, 'utf8'))
const told = world.tell(readFileSync(example, 'utf8'))
console.log(`${example}: ${told.ok ? 'accepted' : 'refused'}, ${told.added.length} wires`, told.ok ? '' : JSON.stringify(told.violations).slice(0, 600))
process.exit(told.ok ? 0 : 1)
