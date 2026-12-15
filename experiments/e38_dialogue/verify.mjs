import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {createInterface} from 'node:readline'
const {World} = await import(resolve(process.env.SOPWORLD_ROOT || '../soplang-words-lib', 'src/index.mjs'))
const schema = ['wirevm', 'tools/dialogue', 'tools/options', 'tools/route', 'tools/inference', 'tools/proofs', 'tools/conversation'].map(s => readFileSync('schemas/' + s + '.sop','utf8')).join('\n')
let accepted = 0
for await (const line of createInterface({input: process.stdin})) {
  const w = new World()
  w.load(schema)
  const result = w.tell(JSON.parse(line))
  if (!result.ok) throw Error(JSON.stringify(result.violations).slice(0,400))
  accepted++
}
if (!accepted) throw Error('empty replay')
console.log(JSON.stringify({accepted}))
