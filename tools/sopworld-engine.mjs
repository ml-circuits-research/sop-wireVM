#!/usr/bin/env node
// A rule engine behind a TWire: sopworld (in-repository sopworld/, formerly soplang-words-lib) as a line server.
//   node tools/sopworld-engine.mjs [sopworld root] <rules.sop> [facts.sop ...]   (default root: SOPWORLD_ROOT, else sopworld/)
// One request per input line, one answer per output line, both JSON:
//   {"facts": "<wires as SOP text>"}  ->  {"ok": true, "derived": [{"sop": "@id type ...", "via": "<rule>", "from": [...]}]}
// Every request gets a fresh world: the rules, then the knowledge files, then the request's facts. Only what
// the request's facts made derivable is returned, each wire with its proof: the rule that made it (`via`) and
// the wires it read (`from`: an id for a told wire, a nested proof for a derived one).
import {readFileSync, statSync} from 'node:fs'
import {createInterface} from 'node:readline'
import {pathToFileURL, fileURLToPath} from 'node:url'
import {resolve, dirname} from 'node:path'

const argv = process.argv.slice(2)
const isDir = p => { try { return statSync(p).isDirectory() } catch { return false } }
const root = isDir(argv[0]) ? argv.shift() : process.env.SOPWORLD_ROOT || resolve(dirname(fileURLToPath(import.meta.url)), '../sopworld')
const [rulesFile, ...knowledgeFiles] = argv
if (!rulesFile) { console.error('usage: node tools/sopworld-engine.mjs [sopworld root] <rules.sop> [facts.sop ...]'); process.exit(2) }
const {World, format} = await import(pathToFileURL(resolve(root, 'src/index.mjs')).href)
const rules = readFileSync(rulesFile, 'utf8')
const knowledge = knowledgeFiles.map(f => readFileSync(f, 'utf8')).join('\n')

const proofOf = (node, depth = 0) => node.told || depth > 8 ? node.id
  : {sop: node.wire, via: node.via, from: (node.from ?? []).map(n => proofOf(n, depth + 1))}

for await (const line of createInterface({input: process.stdin})) {
  if (!line.trim()) continue
  let answer
  try {
    const {facts} = JSON.parse(line)
    const world = new World()
    world.load(rules)
    if (knowledge.trim()) world.tell(knowledge)
    const told = world.tell(facts)
    answer = {ok: told.ok, violations: told.violations,
      derived: told.derived.map(d => { const e = world.explain(d.id ?? d); return {sop: format(world.get(e.id)), via: e.via, from: (e.from ?? []).map(n => proofOf(n))} })}
  } catch (error) {
    answer = {ok: false, error: String(error.message ?? error), derived: []}
  }
  process.stdout.write(JSON.stringify(answer) + '\n')
}
