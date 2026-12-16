// Preserve rejected reader output as well as the default candidate. No model predictions or gold prompts.
import {createInterface} from 'node:readline'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const root = resolve(process.env.SOPLANG_NLU_ROOT)
process.env.SOP_NLU_ROOT=root
const load = path=>import(pathToFileURL(resolve(root,path)))
const {createReader}=await load('lib/reader.mjs')
const name=process.argv[2]
const strategy=(await load('strategies/'+name+'/index.mjs'))[name==='spacy-direct'?'spacyDirect':name]
const reader=await createReader({strategy})
try {
  for await(const line of createInterface({input:process.stdin})){
    const text=JSON.parse(line)
    const r=await reader.propose(text)
    const first=r.candidates?.[0]
    console.log(JSON.stringify({text,sop:first?.sop||'',error:r.error||'',rejected:(r.rejected??[]).slice(0,1)}))
  }
} finally { await reader.close() }
