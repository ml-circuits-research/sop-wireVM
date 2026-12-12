// Check circuits against the syntax schema of soplang-nlu: types, keys, references, and that every word of the
// text stands in the circuit exactly once (validateSyntax, soplang-nlu lib/syntax.mjs).
//   node tools/check-toy-circuits.mjs <soplang-nlu checkout> <json file: [{text, sop}]>
import {readFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const [root, file] = process.argv.slice(2)
if (!root || !file) { console.error('usage: node tools/check-toy-circuits.mjs <soplang-nlu checkout> <cases.json>'); process.exit(2) }
const {validateSyntax} = await import(pathToFileURL(resolve(root, 'lib/syntax.mjs')).href)
const cases = JSON.parse(readFileSync(file, 'utf8'))
let bad = 0
for (const {text, sop} of cases) {
  const check = validateSyntax(text, sop)
  if (!check.valid) { bad++; if (bad <= 8) console.log('INVALID', text, '\n' + sop, '\n', JSON.stringify(check.findings)) }
}
console.log(`${cases.length - bad} of ${cases.length} circuits valid`)
process.exit(bad ? 1 : 0)
