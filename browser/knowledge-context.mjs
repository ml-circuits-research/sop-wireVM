// Immutable evidence for a host that explicitly imports a knowledge domain.
// This provider can read published facts only. It cannot write to a user's session.
import {parse,readValue,str} from '../sopworld/src/parser.mjs'
import {SOPWorldInstance,compileState,validateWire} from './sop-world-instance.mjs'

function require(ok,reason){if(!ok)throw Error(reason)}
export async function verified(text,sha){
  const bytes=typeof text==='string'?new TextEncoder().encode(text):text
  const digest=await crypto.subtle.digest('SHA-256',bytes)
  const hash=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('')
  require(hash===sha,'Knowledge digest mismatch')
  return text
}

// Keep the library's names, repeated keys, inheritance and bounds. Rule programs and
// denials are checked at publication by the native library validator, never executed here.
export function factProfile(schemas,types){
  const declarations=[],owners=new Set(),parents=new Map()
  for(const text of schemas){
    const rows=parse(text)
    const modules=rows.filter(w=>w.type==='core.module')
    require(modules.length===1,'Expected exactly one imported module')
    const {name,exports:exported}=modules[0].attrs
    for(const item of exported||[])owners.add(str(name[0])+'.'+str(item))
    for(const w of rows){
      if(w.type!=='core.type'&&w.type!=='core.slot')continue
      if(w.type==='core.type')parents.set(w.attrs.of[0],w.attrs.extends||[])
      const attrs=[]
      for(const [k,values] of Object.entries(w.attrs)){
        if(k==='core.source')continue
        for(const v of values){
          if(k==='kind'&&v==='boolean'){
            attrs.push('enum=true','enum=false')
          }else attrs.push(k+'='+v)
        }
      }
      declarations.push('@'+w.id+' '+w.type+' '+attrs.join(' '))
    }
  }
  for(const t of types)require(owners.has(t),'Missing exported fact type '+t)
  const lineage=t=>{
    const order=new Set(),stack=new Set()
    function visit(name){
      require(!stack.has(name)&&parents.has(name),'Invalid inheritance for '+name)
      if(order.has(name))return
      stack.add(name)
      order.add(name)
      for(const base of parents.get(name))visit(base)
      stack.delete(name)
    }
    visit(t)
    return [...order]
  }
  const raw=compileState([declarations.join('\n')],{declared:[...parents.keys()]})
  const profile={scopes:{knowledge:types},fields:Object.create(null),bases:Object.create(null)}
  for(const t of types){
    const bases=profile.bases[t]=lineage(t)
    const f=profile.fields[t]=Object.assign({},...bases.slice().reverse().map(base=>structuredClone(raw.fields[base])))
    for(const desc of Object.values(f)){
      if(desc.enum){
        if(desc.enum.some(v=>v.startsWith('"')))desc.kind=['atom','string']
        desc.enum=desc.enum.map(str)
      }
      // In the source schema an atom alternative already accepts numeric atoms.
      if(desc.kind?.includes('atom')&&desc.kind.includes('integer')){
        require(!desc.min&&!desc.max,'Unsupported bounded union')
        desc.kind=desc.kind.filter(v=>v!=='integer')
      }
    }
    f['core.source']={required:['true'],kind:['string','atom'],many:['true']}
    f['core.license']={kind:['string','atom']}
  }
  return profile
}

export function fact(w){
  require(!w.pattern&&w.attrs['core.source']?.length,'Missing source or non-factual row '+w.id)
  return {id:w.id,type:w.type,slots:w.slots.map(([k,token])=>{
    const {kind,v}=readValue(token)
    require(kind!=='var','Variable in published data')
    return [k,kind==='string'?'str':kind,v]
  })}
}

export function validateFacts(profile,rows){
  const state=new SOPWorldInstance(profile,rows)
  for(const w of state){
    const seen=new Set(w.slots.map(([k])=>k))
    for(const k of seen)for(const other of profile.fields[w.type][k].excludes||[])
      require(!seen.has(other),'Conflicting fields on '+w.id)
  }
  return state
}

export const normalizeTerm=value=>value.normalize("NFKC").toLowerCase().trim().replace(/\s+/gu," ")

// Limit decompression to the authenticated catalog size before handing data to SQLite.
export async function verifyDatabase(bytes,sha256,unpacked){
  require(Number.isSafeInteger(unpacked)&&unpacked>0&&unpacked<50_000_000,'Invalid database size')
  const body=new Uint8Array(unpacked)
  const stream=new Response(bytes).body.pipeThrough(new DecompressionStream('gzip'))
  let offset=0
  for await(const chunk of stream){
    require(offset+chunk.length<=body.length,'Database exceeds its declared size')
    body.set(chunk,offset)
    offset+=chunk.length
  }
  require(offset===unpacked,'Malformed database')
  return verified(body,sha256)
}

// SQL.js runs the same prepared statements in Node and in a browser. The host
// supplies a trusted catalog and a fetch function restricted to the package.
function query(db,sql,params){
  const s=db.prepare(sql)
  const results=[]
  try{
    s.bind(params)
    while(s.step())results.push(s.getAsObject())
    return results
  }finally{s.free()}
}

export function knowledgeTool(catalog,SQL,fetchBytes,{capacity=2,lemmatiseWord}={}){
  require(typeof lemmatiseWord==='function','Missing soplang-nlu morphology')
  require(catalog.version===3&&Number.isSafeInteger(capacity)&&capacity>0,'Invalid catalog or cache size')
  const cache=new Map(),labels=new Map()
  for(const [domain,form,lemma,id] of catalog.labels){
    const key=JSON.stringify([domain,form])
    if(!labels.has(key))labels.set(key,new Map())
    labels.get(key).set(lemma,id)
  }
  const sources=Object.keys(catalog.domains).map(name=>({
    id:'knowledge.'+name,type:'knowledge.source',slots:[['domain','atom',name]]
  }))
  const sourceIDs=new Map(sources.map(w=>[w.id,w.slots[0][2]]))
  async function load(item){
    const {file,sha256,unpacked}=item
    if(cache.has(file)){
      const db=cache.get(file)
      cache.delete(file);cache.set(file,db)
      return db
    }
    const body=await verifyDatabase(await fetchBytes(file),sha256,unpacked)
    if(cache.size>=capacity){
      const oldest=cache.keys().next().value
      cache.get(oldest).close();cache.delete(oldest)
    }
    const db=new SQL.Database(body)
    db.run('PRAGMA query_only=ON')
    cache.set(file,db)
    return db
  }
  async function execute(call,values){
    const mem=new Map([...sources,...values].map(w=>[w.id,w]))
    require(mem.size===sources.length+values.length&&!mem.has(call.id),'Duplicate input')
    require(call.type==='tool.knowledge-find','Wrong call')
    validateWire(catalog.request,call,mem)
    const args=k=>call.slots.filter(s=>s[0]===k).map(s=>s[2])
    const selected=args('source')
    require(new Set(selected).size===selected.length&&selected.every(k=>sourceIDs.has(k)),'Unapproved source')
    const value=mem.get(args('query')[0])
    require(values.includes(value)&&value.type==='vm.value','Missing current evidence')
    const refs=value.slots.filter(([k,t])=>k==='source'&&t==='ref')
    const source=refs.length===1&&mem.get(refs[0][2])
    require(source&&(source.type.startsWith('syntax.')||source.type==='vm.evidence'),'Unbound query source')
    const texts=value.slots.filter(([k,t])=>k==='text'&&t==='str')
    const term=texts.length===1&&normalizeTerm(texts[0][2])
    require(term,'Invalid query')
    const forms=[...new Set([term,...lemmatiseWord(term).map(normalizeTerm)])]
    let matched='',basis='',alias=''
    const buckets=[]
    const base='SELECT f.id,f.sop,f.source,f.partial,s.path,s.digest,s.license FROM fact f JOIN source s ON f.source=s.rowid '
    for(const key of selected){
      const domain=sourceIDs.get(key),hits=[]
      const items=catalog.domains[domain]
      const variants=new Map(forms.map(form=>[form,'']))
      const declared=labels.get(JSON.stringify([domain,term]))
      if(declared?.size===1)for(const [form,id] of declared)if(!variants.has(form))variants.set(form,id)
      const databases=[]
      let best=Infinity
      for(const item of items){
        const db=await load(item)
        for(const [form,id] of variants){
          if(!form)continue
          const rows=query(db,base+'JOIN term t ON t.hit=f.rowid WHERE t.key=? ORDER BY t.priority,t.hit LIMIT ?',[form,catalog.maxFacts+1])
          if(!rows.length)continue
          const rank=query(db,'SELECT min(priority) AS p FROM term WHERE key=?',[form])[0].p
          databases.push({form,rows,item})
          if(rank<best||rank===best&&forms.indexOf(form)>=0&&
             (forms.indexOf(matched)<0||forms.indexOf(form)<forms.indexOf(matched))){
            best=rank;matched=form;alias=id;basis=id?'alias':form===term?'literal':'lemma'
          }
        }
      }
      for(const {form,rows,item} of databases){
        if(form!==matched)continue
        if(!matched)break
        const db=await load(item)
        for(const row of rows){
          const group=new Map([[row.id,row]])
          for(const r of group.values()){
            const [w]=parse(r.sop,{ordered:true})
            r.wire=fact(w)
            for(const [,kind,id] of r.wire.slots)if(kind==='ref'&&!group.has(id)){
              const [parent]=query(db,base+'WHERE f.id=? AND f.source=?',[id,r.source])
              require(parent,'Missing source dependency '+id)
              group.set(id,parent)
            }
          }
          hits.push([...group.values()])
        }
      }
      buckets.push(hits)
    }
    let bytes=0,more=false
    const results=new Map(),evidence=new Map(),bySource=Object.fromEntries(selected.map(id=>[id,0]))
    for(let i=0;i<Math.max(...buckets.map(b=>b.length));i++)for(const [n,rows] of buckets.entries()){
      const id=selected[n]
      bySource[id]??=0
      if(!rows[i])continue
      const fresh=rows[i].filter(row=>!results.has(row.id))
      const size=fresh.reduce((sum,row)=>sum+new TextEncoder().encode(row.sop+'\n').length,0)
      if(results.size+fresh.length>catalog.maxFacts||bytes+size>catalog.maxBytes){more=true;continue}
      bytes+=size
      for(const row of rows[i]){
        results.set(row.id,row)
        if(!evidence.has(row.id))evidence.set(row.id,[])
        const recorded=evidence.get(row.id)
        if(!recorded.some(r=>r.source===id&&r.path===row.path))
          recorded.push({source:id,path:row.path,sha256:row.digest,license:row.license})
      }
      bySource[id]++
    }
    const hits=[...results.values()]
    const context=validateFacts(catalog.profile,hits.filter(r=>!r.partial).map(r=>r.wire))
    const assertions=validateFacts(catalog.evidence,hits.filter(r=>r.partial).map(r=>r.wire))
    return {context,assertions,more,bySource,term,matched,basis,alias,citations:Object.fromEntries(evidence)}
  }
  let tail=Promise.resolve()
  const run=(call,values)=>{
    const job=tail.then(()=>execute(call,values))
    tail=job.catch(()=>{})
    return job
  }
  return {sources,run,async close(){await tail;for(const db of cache.values())db.close();cache.clear()}}
}

// On a failing shard, isolate undirected reference components so that losing a
// prerequisite also withholds its dependants. Named assertions are never merged.
export function components(profile,native){
  const pack=group=>{
    const rows=group.map(fact)
    validateFacts(profile,rows)
    return rows
  }
  try{return {rows:pack(native),blocked:[]}}catch{
    const edges=new Map(native.map(w=>[w.id,new Set()]))
    require(edges.size===native.length,'Duplicate assertion ID')
    const byID=new Map(native.map(w=>[w.id,w]))
    for(const w of native)for(const [,token] of w.slots)if(token.startsWith('$')&&edges.has(token.slice(1))){
      edges.get(w.id).add(token.slice(1))
      edges.get(token.slice(1)).add(w.id)
    }
    const rows=[],blocked=[]
    for(const w of native){
      if(!edges.has(w.id))continue
      const ids=new Set([w.id])
      for(const id of ids){
        for(const k of edges.get(id))ids.add(k)
        edges.delete(id)
      }
      try{rows.push(...pack([...ids].map(id=>byID.get(id))))}
      catch(e){blocked.push({ids:[...ids],reason:e.message})}
    }
    return {rows,blocked}
  }
}
