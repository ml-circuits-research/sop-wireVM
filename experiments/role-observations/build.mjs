// A reproducible, untrained extension of the existing noun projection.
// No examples, reader output, models, session data or labels are accessed here.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {gzipSync,gunzipSync} from 'node:zlib'
import {resolve} from 'node:path'
import {get,all} from '../../browser/editor-wires.mjs'
import {compileState,SOPWorldInstance} from '../../browser/sop-world-instance.mjs'
import {wires} from '../schema_tools/load.mjs'
import {readNouns} from './noun-index.mjs'

const hash=x=>createHash('sha256').update(x).digest('hex')
const text=f=>readFileSync(f,'utf8')
const dir='experiments/role-observations/worlds/frames/'
const start=performance.now()
if(!process.argv[2])throw Error('Specify a separate build directory')
const out=resolve(process.argv[2])
const schema=text('experiments/role-observations/schemas/frames/role-observations.sop')
const [owner,...extra]=wires(text(dir+'modules.sop'))
const base=JSON.parse(text('worlds/frames/boundary.json'))
const boundary=JSON.parse(text(dir+'boundary.json'))
const {producer}=boundary
const exported=all(owner,'exports')
const imports=all(owner,'imports')
const declarations=wires(schema)
const existing=new Map()
for(const name of ['editor','frames','knowledge']){
  for(const m of wires(text('worlds/'+name+'/modules.sop'))){
    for(const type of all(m,'exports')){
      assert(!existing.has(type))
      existing.set(type,get(m,'name'))
    }
  }
}
assert(!extra.length&&owner.type==='core.module'&&get(owner,'name')===boundary.owner)
assert(boundary.owner==='frames'&&boundary.reason&&boundary.lifetime==='request')
assert(producer==='tool.observe-types'&&existing.get(producer)===boundary.owner)
assert.deepEqual(declarations.filter(w=>w.type==='core.type').map(w=>get(w,'of')),exported)
assert(exported.every(t=>t.startsWith('frames.')&&!existing.has(t)))
assert(declarations.every(w=>exported.includes(get(w,'of'))))
const extension=compileState([schema],{frames:exported})
const used=new Set()
for(const field of Object.values(extension.fields).flatMap(f=>Object.values(f))){
  if(!field.kind.includes('ref'))continue
  assert.equal(field.to?.length,1)
  const [t]=field.to
  if(exported.includes(t))continue
  assert(base.allowedReferences.includes(t)&&imports.includes(existing.get(t)))
  used.add(t)
}
assert.deepEqual([...used].sort(),boundary.allowedReferences.sort())
assert.deepEqual([...new Set([...used].map(t=>existing.get(t)))].sort(),imports.sort())
const rules=compileState([text('schemas/worlds/editor/effects.sop')],{rules:['state.effect']})
const declaration=SOPWorldInstance.fromSOP(rules,text(dir+'effects.sop')).one('state.effect')
assert.deepEqual(all(declaration,'call'),[producer])
const effect=Object.fromEntries(['must','may','many','writes'].map(k=>[k,all(declaration,k)]))
assert.deepEqual(effect,{must:[],may:[],many:['frames.value-kind',...exported],writes:[]})
const classes=new Set(wires(text('worlds/editor/conversation.sop')).filter(w=>w.type==='dialog.category').map(w=>get(w,'name')))
const {shards,sop}=readNouns(classes)
const path='worlds/k.words/roles/'
const raw=gunzipSync(readFileSync(path+'roles.tsv.gz'))
const consensus=hash(raw)
assert.deepEqual(text(path+'source.sha256').trim().split('\n'),[hash(text(path+'categories.sop')),consensus])
const active=new Map(raw.toString().trimEnd().split('\n').map(l=>l.split('\t')))
const additions=[]
let pairs=0,ambiguous=0
// Reuse a consensus witness already in runtime. For other categories keep
// one original SOP witness per distinct pair. The word set is never pruned
// against the training/dev vocabularies.
for(const term of [...sop.keys()].sort()){
  const choices=sop.get(term)
  const encoded=[]
  for(const kind of [...choices.keys()].sort()){
    if(kind!=='?'&&active.get(term)!==kind)encoded.push([kind,choices.get(kind)])
  }
  if(encoded.length){
    pairs+=encoded.length
    if(encoded.length+Number(active.has(term))>1)ambiguous++
    additions.push([term,encoded])
  }
}
const contracts={schema,exported,boundary,effect}
const packet=Buffer.from(JSON.stringify({contracts,shards,consensus,additions}))
const compressed=gzipSync(packet,{level:9})
const manifest={digest:hash(packet),shards,consensus,contracts:hash(JSON.stringify(contracts)),
  bytes:packet.length,gzip:compressed.length,consensusTerms:active.size,
  addedPairs:pairs,terms:active.size+additions.filter(([t])=>!active.has(t)).length,ambiguous}
mkdirSync(out,{recursive:true})
writeFileSync(resolve(out,'role-observations.json'),packet)
writeFileSync(resolve(out,'role-observations.json.gz'),compressed)
writeFileSync(resolve(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n')
console.log(JSON.stringify({...manifest,buildMs:Math.round(performance.now()-start)}))
