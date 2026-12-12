#!/usr/bin/env node
// The adapter between soplang-nlu and the machine: texts in, circuits out.
//
//   node tools/read-problems.mjs --nlu <soplang-nlu checkout> --in problems.jsonl --out circuits.jsonl
//        [--strategy brainvss|rvss|combvss|spacy] [--field question] [--limit N]
//        [--strategy-module file.mjs --strategy-export name]      (a strategy outside soplang-nlu)
//
// Input: one JSON object per line with the text under --field (default "question", else "text").
// Output: the same object plus
//   sop      the first valid circuit of the reader, one wire per line (ids w1, w2, ... for a text of several
//            sentences), or null
//   reader   {engine, valid, error, ms, wires, words}
// The reader (soplang-nlu lib/reader.mjs, createReader) cuts the text into sentences, reads each, and returns a
// circuit only when validateSyntax accepts it: every key and reference follows schemas/syntax/schema.sop and
// every word of the text stands in the circuit exactly once. The trained readers need their models and a Python
// with PyTorch (soplang-nlu README, "Trained models").
import {createReadStream, createWriteStream} from 'node:fs'
import {createInterface} from 'node:readline'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'

const args = Object.fromEntries(process.argv.slice(2).reduce((acc, a, i, all) => a.startsWith('--') ? [...acc, [a.slice(2), all[i + 1]]] : acc, []))
if (!args.nlu || !args.in || !args.out) {
  console.error('usage: node tools/read-problems.mjs --nlu <soplang-nlu checkout> --in problems.jsonl --out circuits.jsonl [--strategy brainvss] [--field question] [--limit N]')
  process.exit(2)
}
process.env.SOP_NLU_ROOT = resolve(args.nlu)
const load = file => import(pathToFileURL(resolve(file)).href)
// lib/reader.mjs, not the package root: the root also loads the semantic-goal rules, which need the installed lexicon
const {createReader} = await load(resolve(args.nlu, 'lib/reader.mjs'))
const name = args['strategy-export'] ?? args.strategy ?? 'brainvss'
const module = await load(args['strategy-module'] ?? resolve(args.nlu, 'strategies', name, 'index.mjs'))
const strategy = module[name]
if (!strategy) { console.error(`no export "${name}" in the strategy module`); process.exit(2) }

const reader = await createReader({strategy})
const out = createWriteStream(args.out)
const limit = Number(args.limit ?? Infinity)
let rows = 0, valid = 0
try {
  for await (const line of createInterface({input: createReadStream(args.in)})) {
    if (!line.trim()) continue
    if (rows >= limit) break
    const row = JSON.parse(line)
    const text = row[args.field ?? 'question'] ?? row.text
    const start = performance.now()
    const result = await reader.propose(text)
    const first = result.candidates?.[0]
    rows++
    if (first) valid++
    out.write(JSON.stringify({...row, sop: first?.sop ?? null, reader: {
      engine: result.engine, valid: Boolean(first), error: result.error ?? null, ms: Math.round(performance.now() - start),
      wires: first ? first.sop.split('\n').length : 0, words: first?.check?.words ?? null}}) + '\n')
  }
} finally {
  await reader.close()
  await new Promise(done => out.end(done))
}
console.log(`${valid} of ${rows} texts have a valid circuit -> ${args.out}`)
