import {readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs'
import {gzipSync} from 'node:zlib'
import init from 'sql.js'
const SQL=await init()
import {createHash} from 'node:crypto'
import {parse,str} from '../sopworld/src/parser.mjs'
import {compileState} from '../browser/sop-world-instance.mjs'
import {components,normalizeTerm} from '../browser/knowledge-context.mjs'

const out=process.argv[2]||'runs/knowledge'
mkdirSync(out,{recursive:true})
const read=p=>readFileSync(p,'utf8')
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const config=JSON.parse(read('worlds/knowledge/domains.json'))
const files=read('schemas/worlds/MANIFEST.tsv').trim().split('\n').slice(1).map(s=>s.split('\t'))
function checked([,path,,sha]){
  const text=read(path)
  if(hash(text)!==sha)throw Error('Changed input '+path)
  return text
}
const schemas=files.filter(([p])=>p.startsWith('k.')&&p.endsWith('/schema.sop')).map(checked)
import {adapt,splitAssertions,joins,lookupValues} from './knowledge-profile.mjs'
const links=joins()
const {profile,evidence,privateTypes}=adapt(schemas)
const request=compileState(['schemas/wirevm.sop','schemas/worlds/editor/common.sop','schemas/worlds/knowledge/observations.sop','schemas/tools/knowledge/lookup.sop'].map(read),
  {call:['tool.knowledge-find','knowledge.source','vm.value']})
const access=read('worlds/knowledge/access.sop')
const primary=new Map(),labelKeys=new Set(),reverse=new Map()
const labels=[]
const signals=read('worlds/frames/signals.sop')
const index=[],rules=new Map()
for(const w of parse(signals)){
  const {kind:[kind],key:[key],group}=w.attrs
  if(kind==='vm.num')continue
  if(!profile.fields[kind]?.[key]||group&&!profile.fields[kind]?.group||rules.has(kind))throw Error('Bad type signal '+w.id)
  rules.set(kind,{key,group:group?.[0]})
}
for(const field of parse(access).filter(w=>w.type==='knowledge.field')){
  const {kind:[kind],key:[key],subject:[subject],act}=field.attrs
  if(!profile.fields[kind]?.[key]||!profile.fields[kind][subject])throw Error('Unknown library field '+field.id)
  primary.set(kind,subject)
  labelKeys.add(kind+'.'+subject)
  if(act.includes('in')){
    if(!reverse.has(kind))reverse.set(kind,new Set())
    reverse.get(kind).add(key)
  }
}
const catalog={version:3,access,labels,profile,evidence,request,maxFacts:config.maxFacts,maxBytes:config.maxBytes,domains:{},blocked:[]}
const sources=Object.values(config.domains).flat()
if(new Set(sources).size!==sources.length||sources.length!==schemas.length)throw Error('One domain per module')
let total=0
const coverage={direct:0,reference:0}
const ids=new Map()
function build(domain,part,shards){
  const name=domain+'-'+part+'.sqlite',path=out+'/'+name
  const db=new SQL.Database()
  db.exec(`PRAGMA page_size=4096;
   CREATE TABLE source(path TEXT,license TEXT,digest TEXT);
   CREATE TABLE fact(id TEXT,source INTEGER,sop TEXT,partial INTEGER, UNIQUE(id,source));
   CREATE TABLE term(key TEXT NOT NULL,hit INTEGER NOT NULL,priority INTEGER NOT NULL);
   BEGIN;`)
  const file=db.prepare('INSERT INTO source VALUES(?,?,?)')
  const insert=db.prepare('INSERT INTO fact VALUES(?,?,?,?)')
  const bind=db.prepare('INSERT INTO term VALUES(?,?,?)')
  let count=0,sources=0
  for(const info of shards){
    const text=checked(info)
    const license=text.match(/^# license:\s*(.+)$/m)?.[1]?.trim()
    if(!license)throw Error('Missing licence '+info[1])
    const parsed=parse(text,{ordered:true})
    for(const w of parsed)if(w.type==='core.word'&&labelKeys.has(w.attrs.of?.[0])&&w.attrs.means?.length===1){
      for(const token of w.attrs.text??[])labels.push([domain,normalizeTerm(str(token)),normalizeTerm(str(w.attrs.means[0])),w.id])
    }
    const native=parsed.filter(w=>w.type.startsWith('k.'))
    if(!native.length)continue
    const {rows,blocked}=components(evidence,native)
    if(blocked.length)catalog.blocked.push({source:info[1],records:native.length-rows.length,blocked})
    links.observe(rows)
    if(!rows.length)continue
    const local=new Map(rows.map(w=>[w.id,w]))
    const partial=new Set(splitAssertions(profile,evidence,rows).assertions)
    file.run([info[1],license,info[3]])
    const r=++sources
    for(const w of rows){
      const sop='@'+w.id+' '+w.type+' '+w.slots.map(([k,t,v])=>k+'='+(t==='ref'?'$'+v:t==='str'?JSON.stringify(v):v)).join(' ')
      const rule=rules.get(w.type)
      if(rule&&(!rule.group||w.slots.some(([k,,v])=>k==='group'&&v===rule.group)))
        for(const [k,t,v] of w.slots)if(k===rule.key&&t!=='ref')index.push([normalizeTerm(v),w.type,w.id])
      const identity=hash(sop)
      if(ids.has(w.id)&&ids.get(w.id)!==identity)throw Error('Conflicting definition '+w.id)
      ids.set(w.id,identity)
      insert.run([w.id,r,sop,+partial.has(w)])
      const key=count+1
      const terms=new Map()
      for(const [k,kind,v] of w.slots){
        const decl=profile.fields[w.type][k]
        const rank=k===primary.get(w.type)?-2:reverse.get(w.type)?.has(k)?-1:
          decl.id?.[0]==='true'?0:config.lookup.includes(k)?1:2
        if(rank===2||kind==='ref'||!normalizeTerm(v)||!/[\p{L}]/u.test(v))continue
        const word=normalizeTerm(v)
        terms.set(word,Math.min(terms.get(word)??rank,rank))
      }
      // Expand only the declared path inside this source component. Never
      // infer an edge from spelling or join assertions from another file.
      for(const spec of config.lookupByType[w.type]??[]){
        const rank=spec.includes('.')?2:1
        for(const v of lookupValues(w,spec,local)){
          const word=normalizeTerm(v)
          if(word)terms.set(word,Math.min(terms.get(word)??rank,rank))
        }
      }
      if(!terms.size)throw Error('No declared lookup key for '+w.id+' in '+info[1])
      coverage[Math.min(...terms.values())===2?'reference':'direct']++
      for(const [term,rank] of terms)bind.run([term,key,rank])
      count++
    }
  }
  db.exec('COMMIT; CREATE INDEX lookup ON term(key,priority,hit)')
  for(const s of [file,insert,bind])s.free()
  db.exec('VACUUM')
  if(db.exec('PRAGMA integrity_check')[0].values[0][0]!=='ok')throw Error(name)
  const data=db.export()
  db.close()
  const body=gzipSync(data,{level:9})
  if(body.length>=50_000_000||data.length>=50_000_000)throw Error('Reduce domain size '+name)
  const sha256=hash(data)
  const item={file:name+'.gz',sha256,unpacked:data.length,records:count}
  writeFileSync(path+'.gz',body)
  catalog.domains[domain].push(item)
  console.log(domain,part,count,body.length,data.length)
  total+=count
}
for(const [domain,modules] of Object.entries(config.domains)){
  catalog.domains[domain]=[]
  let batch=[],size=0
  for(const info of files){
    const [module,dir]=info[0].split('/')
    if(!modules.includes(module)||dir!=='shards'||!info[0].endsWith('.sop'))continue
    if(size+Number(info[2])>config.maxSourceBytes&&batch.length){
      build(domain,catalog.domains[domain].length,batch)
      size=0;batch=[]
    }
    batch.push(info)
    size+=Number(info[2])
  }
  if(batch.length)build(domain,catalog.domains[domain].length,batch)
}
links.verify()
if(catalog.blocked.length)throw Error('Blocked knowledge components in distribution')
const audit=JSON.parse(read('schemas/worlds/fact-audit.json'))
if(total!==audit.total.ready||total+catalog.blocked.reduce((s,x)=>s+x.records,0)!==audit.total.facts)throw Error('Incomplete knowledge coverage')
for(const type of rules.keys())if(!index.some(([,t])=>t===type))throw Error('No records for '+type)
const indexData=JSON.stringify(index)
catalog.signals={rules:signals,digest:hash(indexData),records:index.length}
writeFileSync(out+'/types.json',indexData)
const manifest=JSON.stringify(catalog)
writeFileSync(out+'/catalog.json',manifest)
const {domains,blocked}=catalog
const report={catalog:hash(manifest),domains,blocked,records:total,distinctIDs:ids.size,coverage}
for(const p of ['dist/sql-wasm-browser.js','dist/sql-wasm-browser.wasm','LICENSE'])
  copyFileSync('node_modules/sql.js/'+p,out+'/'+p.split('/').pop())
copyFileSync('schemas/worlds/LICENSES.md',out+'/LICENSES.md')
const summary=JSON.stringify(report,null,2)+'\n'
writeFileSync(out+'/build.json',summary)
if(process.argv.includes('--write'))writeFileSync('worlds/knowledge/build.json',summary)
if(read('worlds/knowledge/build.json')!==summary)throw Error('Review the changed package')
