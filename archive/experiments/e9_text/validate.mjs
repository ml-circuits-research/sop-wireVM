// Revalidate restored CSV circuits through soplang-nlu, including coverage of source words.
import {resolve} from 'node:path'
import {createInterface} from 'node:readline'
const {validateSyntax} = await import(resolve(process.env.SOPLANG_NLU_ROOT, 'lib/syntax.mjs'))
const counts = {}
for await (const line of createInterface({input: process.stdin})) {
  const [name, text, circuit] = JSON.parse(line)
  const result = validateSyntax(text, circuit)
  counts[name] ??= {valid: 0, invalid: 0}
  counts[name][result.valid ? 'valid' : 'invalid']++
}
console.log(JSON.stringify(counts, null, 2))
if (Object.values(counts).some(x => x.invalid)) process.exitCode = 1
