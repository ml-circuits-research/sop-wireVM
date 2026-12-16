// A read-only tap on the official greedy reader. Persist inputs for E1 kind replay.
import {createInterface} from 'node:readline'
import {readFileSync} from 'node:fs'
import {brainvss, inputOf, installedModel} from '../../../soplang-nlu/strategies/brainvss/index.mjs'
import {normalForm} from '../../../soplang-nlu/tests/benchmark/syntax/lib.mjs'
import {treeOf} from '../../../soplang-nlu/strategies/brainvss/e7/tree.mjs'
import {stationPosteriors} from '../../../soplang-nlu/lib/stations.mjs'
if (!installedModel.endsWith('b384a893e7f3dabfb3e4eec84cf91d6bd341283b5fcb08584f7e2454da312507')) throw Error(installedModel)
const reader = await brainvss.open({beam:1, readings:1, modelPath:installedModel})
try {
  const batches = process.argv[2]==='stream' ? createInterface({input:process.stdin}) : [readFileSync(0,'utf8')]
  for await (const batch of batches) for (const text of JSON.parse(batch)) {
    const start = performance.now()
    const {analyses, analysisDiagnostics:diag} = await reader.analyse(text)
    const read = performance.now()-start
    const t = performance.now()
    const tree = analyses.length ? treeOf(text, normalForm(text, analyses[0].sop).sop) : null
    const convert = performance.now()-t
    const v = performance.now()
    const {words,gaps} = inputOf(text,{listBoundaries:!diag.usedOriginalListGaps})
    const cut = performance.now()-v
    const post = stationPosteriors(text).post
    process.stdout.write(JSON.stringify({text,tree,words,gaps,post,read,convert,cut})+'\n')
  }
} finally { await reader.close() }
