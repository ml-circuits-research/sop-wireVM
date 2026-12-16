#!/usr/bin/env node
// Load every imported world schema (schemas/worlds/<world>/schema.sop) in sopworld, the way the engine's
// documentation prescribes for modules (sopworld/docs/reference.md, core.use): all schemas in the World's
// `library`, then world.use(<world>) on a fresh World per world. A std.schema world (w.list, w.seating, ...)
// first takes `core.use world=std.acts`, as tools/knowledge-worlds/tools/lib/schemas.mjs does.
//   node tools/check-world-schemas.mjs [engine module or sopworld root]
// Default engine: SOPWORLD_ROOT, else the in-repository sopworld/ (src/index.mjs). A path to a single-file
// build (for example tools/knowledge-worlds/tools/sopworld/sopworld.mjs, the pinned 0.225.1) is also accepted.
import {readFileSync, readdirSync, existsSync, statSync} from 'node:fs'
import {pathToFileURL, fileURLToPath} from 'node:url'
import {resolve, dirname, join} from 'node:path'

const here = dirname(fileURLToPath(import.meta.url))
const arg = process.argv[2] ?? process.env.SOPWORLD_ROOT ?? resolve(here, '../sopworld')
const module = statSync(arg).isDirectory() ? resolve(arg, 'src/index.mjs') : resolve(arg)
const {World} = await import(pathToFileURL(module).href)
const dir = resolve(here, '../schemas/worlds')
const ids = readdirSync(dir).filter(d => existsSync(join(dir, d, 'schema.sop'))).sort()
const library = Object.fromEntries(ids.map(id => [id, readFileSync(join(dir, id, 'schema.sop'), 'utf8')]))
let clean = 0
const failed = []
for (const id of ids) {
  const world = new World({library})
  try {
    if (/\bstd\.schema\.world\b/.test(library[id])) {
      const acts = world.load('@acts core.use world=std.acts')
      if (!acts.ok) throw new Error('std.acts: ' + JSON.stringify(acts.violations))
    }
    const used = world.use(id)
    if (used.ok) clean++
    else failed.push([id, used.violations.map(v => `${v.kind} ${v.id ?? ''}: ${v.why ?? ''}`.trim()).join('; ')])
  } catch (error) {
    failed.push([id, 'threw: ' + (error.message ?? error)])
  }
}
console.log(`engine ${module}`)
for (const [id, why] of failed) console.log(`FAIL ${id}: ${why.slice(0, 400)}`)
console.log(`${clean} of ${ids.length} world schemas load cleanly, ${failed.length} fail`)
process.exit(failed.length ? 1 : 0)
