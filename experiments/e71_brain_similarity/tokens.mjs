// One JSON string per archived sentence. No split can cross a sentence boundary.
import {wordsOf} from '../../../soplang-nlu/lib/syntax.mjs'
import {readFileSync} from 'node:fs'
const texts = JSON.parse(readFileSync(0, 'utf8'))
const output = texts.map(t => wordsOf(t).map(w => w.text.toLowerCase()).join(' '))
process.stdout.write(output.join('\n')+'\n')
