// A stand-in strategy, for testing the adapter without trained models and as the fallback for a sentence that has
// no valid circuit. It "reads" a sentence as one nominal that holds every word: valid by the syntax schema (each
// word once, in soplang-nlu's own tokenisation), and without any structure. It is not a reader.
//   node tools/read-problems.mjs --nlu <soplang-nlu> --strategy-module tools/flat-reader.mjs --strategy-export flat ...
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'

export const flat = {
  name: 'flat',
  schema: 'syntax',
  async open() {
    const {wordsOf} = await import(pathToFileURL(resolve(process.env.SOP_NLU_ROOT, 'lib/syntax.mjs')).href)
    return {
      async analyse(text) {
        const words = wordsOf(text).map(w => w.text)
        if (!words.length) return {analyses: [], error: 'no words'}
        const deps = words.slice(0, -1).map(w => ` dependent=${JSON.stringify(w)}`).join('')
        return {analyses: [{sop: `@c1 syntax.clause form=fragment complement=$n1\n@n1 syntax.nominal${deps} head=${JSON.stringify(words.at(-1))}`}]}
      },
    }
  },
}
