// Recompute coverage from all imported shards. Count lexical and old reader records separately.
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {parse} from '../sopworld/src/parser.mjs'
import {factProfile,fact,validateFacts} from '../browser/knowledge-context.mjs'
const read=p=>readFileSync(p,'utf8')
const files=read('schemas/worlds/MANIFEST.tsv').trim().split('\n').slice(1).map(s=>s.split('\t'))
const schemas=files.filter(([p])=>p.endsWith('/schema.sop'))
const ks=schemas.filter(([p])=>p.startsWith('k.')).map(([,p])=>read(p))
const types=ks.flatMap(s=>parse(s).filter(w=>w.type==='core.type').map(w=>w.attrs.of[0]))
const publicNames=new Set(ks.flatMap(s=>parse(s).filter(w=>w.type==='core.module').flatMap(w=>(w.attrs.exports||[]).map(v=>w.attrs.name[0]+'.'+v))))
const profile=factProfile(ks,types.filter(t=>publicNames.has(t)))
const report={},issues=new Map()
for(const [p] of schemas)report[p.split('/')[0]]={shards:0,bytes:0,lexical:0,legacy:0,facts:0,ready:0}
for(const [name,path,size,sha] of files){
  if(!name.includes('/shards/')||!path.endsWith('.sop'))continue
  const row=report[name.split('/')[0]]
  const text=read(path)
  if(createHash('sha256').update(text).digest('hex')!==sha)throw Error('Changed shard '+path)
  row.shards++
  row.bytes+=Number(size)
  const candidates=[]
  for(const w of parse(text,{ordered:true})){
    if(w.type==='core.word')row.lexical++
    else if(!w.type.startsWith('k.'))row.legacy++
    else {row.facts++;candidates.push(w)}
  }
  try{
    validateFacts(profile,candidates.map(fact))
    row.ready+=candidates.length
  }catch(e){
    // One failed check blocks the whole shard. Never discard a field to make the load pass.
    const key=name.split('/')[0]+' '+e.message.split(' ').slice(0,3).join(' ')
    if(!issues.has(key))issues.set(key,{first:path,error:e.message,shards:0})
    issues.get(key).shards++
  }
}
const total=Object.fromEntries(Object.keys(Object.values(report)[0]).map(k=>[k,Object.values(report).reduce((a,r)=>a+r[k],0)]))
const body=JSON.stringify({total,privateTypes:types.filter(t=>!publicNames.has(t)),modules:report,blocked:[...issues.values()]},null,2)+'\n'
const target='schemas/worlds/fact-audit.json'
if(process.argv.includes('--write'))writeFileSync(target,body)
if(read(target)!==body)throw Error('Review changes to the imported facts')
console.log(total,issues.size,'classes of blocked shards')
