// A stand-in strategy for testing the adapter without trained models. It "reads" a sentence as one nominal that
// holds every word: valid by the syntax schema (each word once), and without any structure. Not a reader.
export const flat = {
  name: 'flat',
  schema: 'syntax',
  async open() {
    return {
      async analyse(text) {
        const words = text.match(/\d+(?:[.,:-]\d+)*|[\p{L}\p{N}]+(?:'\p{L}+)?/gu) ?? []
        if (!words.length) return {analyses: [], error: 'no words'}
        const head = words.at(-1), deps = words.slice(0, -1).map(w => ` dependent=${JSON.stringify(w)}`).join('')
        return {analyses: [{sop: `@c1 syntax.clause form=fragment complement=$n1\n@n1 syntax.nominal${deps} head=${JSON.stringify(head)}`}]}
      },
    }
  },
}
