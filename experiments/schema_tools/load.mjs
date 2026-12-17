// Offline assembly only. The executor receives the compiled contracts and lexicon.
import {readFileSync,readdirSync} from 'node:fs'
import {resolve} from 'node:path'
import {parse,readValue} from '../../sopworld/src/parser.mjs'
import base from '../../browser/effect-profile.mjs'
import {compileState,validateWire,SOPWorldInstance} from '../../browser/sop-world-instance.mjs'
import {get,all,reading} from '../../browser/editor-wires.mjs'

export const root=resolve(import.meta.dirname,'../..')
const read=p=>readFileSync(resolve(root,p),'utf8')
const nlu=resolve(process.env.SOPLANG_NLU_ROOT||resolve(root,'../soplang-nlu'))
const {lemmatiseWord}=await import(resolve(nlu,'strategies/z3/src/lattice/morph.mjs'))
export const decode=sop=>parse(sop,{ordered:true}).map(({id,type,slots=[]})=>({id,type,slots}))
export const sentences=sop=>sop.split(' || ').map(x=>reading(decode,x))
export const wires=sop=>decode(sop).map(({id,type,slots})=>({id,type,slots:slots.map(([k,v])=>{
  const a=readValue(v)
  return [k,a.kind==='string'?'str':a.kind,a.v]
})}))
const owner=wires(read('worlds/frames/modules.sop'))[0]
const owned=all(owner,'exports')
const schemas=[read('schemas/wirevm.sop'),read('schemas/worlds/frames/profile.sop'),read('schemas/tools/frames/ops.sop'),
  read('schemas/worlds/frames/identity.sop'),read('schemas/tools/frames/identity.sop'),
  read('schemas/worlds/frames/values.sop'),read('schemas/tools/frames/values.sop')]
const extension=compileState(schemas,{frames:owned})
export const profile=Object.fromEntries(['fields','bases'].map(k=>[k,{...base.profile[k],...extension[k]}]))
const imports=new Set(all(owner,'imports'))
const boundary=JSON.parse(read('worlds/frames/boundary.json'))
const family=JSON.parse(read('worlds/frames/families.json')).frames
if(!family.purpose||!family.alternatives||!family.owners.includes(get(owner,'name'))||
   boundary.extensionOf!=='dialogue'||!boundary.reason||[...imports].some(k=>!['vm','channel',boundary.extensionOf].includes(k)))
  throw Error('Review extension boundary')
const owners=new Map(wires(read('worlds/editor/modules.sop')).flatMap(w=>all(w,'exports').map(k=>[k,get(w,'name')])))
for(const t of owned){
  if(owners.has(t))throw Error('Duplicate extension '+t)
  for(const field of Object.values(profile.fields[t]))for(const other of field.to??[]){
    if(!owned.includes(other)&&(!imports.has(owners.get(other))||!boundary.allowedReferences.includes(other)))throw Error('Undeclared reference '+other)
  }
}
const rules=compileState([read('schemas/worlds/editor/effects.sop')],{rules:['state.effect']})
export function returnsFor(name,types,profile){
  const result=Object.create(null)
  const expected=types.filter(t=>t.startsWith('tool.'))
  const graph=SOPWorldInstance.fromSOP(rules,read('worlds/'+name+'/effects.sop'))
  for(const w of graph){
    const rule={must:all(w,'must'),may:all(w,'may'),many:all(w,'many'),writes:all(w,'writes')}
    for(const t of [...rule.must,...rule.may,...rule.many])
      if(!profile.fields[t]||t.startsWith('tool.'))throw Error('Invalid return '+t)
    for(const type of all(w,'call')){
      if(!expected.includes(type)||result[type])throw Error('Unexpected effect '+type)
      result[type]=rule
    }
  }
  if(expected.some(type=>!result[type]))throw Error('Missing provider output declaration')
  return result
}
const declarations=wires(read('worlds/frames/profile.sop'))
const library=wires(read('worlds/w.person/shards/words.sop'))
// Only synonyms of declared seeds, one edge. Every match remains an observation.
function expand(terms){
  const map=new Map([...terms].map(word=>[word,new Set()]))
  const shards='worlds/k.words/shards'
  for(const file of readdirSync(resolve(root,shards)).sort()){
    if(!file.endsWith('.sop'))continue
    for(const w of parse(read(shards+'/'+file))){
      if(w.type!=='k.words.sense')continue
      const item=map.get(String(readValue(w.attrs.word[0]).v).toLowerCase())
      if(item)for(const t of w.attrs.synonym??[])item.add(readValue(t).v.toLowerCase())
    }
  }
  return map
}
export function load(c,{rows=declarations,synonyms=expand}={}){
  const publicRows=[...c.public,...rows]
  const mem=new Map(publicRows.map(w=>[w.id,w]))
  if(mem.size!==publicRows.length)throw Error('Duplicate declaration')
  const predicates=new Map(),kinds=new Map(),byName=new Map(),terms=new Set()
  for(const w of rows){
    validateWire(profile,w,mem)
    if(w.type==='frames.relation'&&get(w,'name')!=='role')throw Error('No binding for this edge')
    if(w.type==='frames.direction'&&!['in','out'].includes(get(w,'name')))throw Error('Unknown direction')
    if(w.type==='frames.kind'){
      const kind=get(mem.get(get(w,'kind')),'name')
      if(kinds.has(kind))throw Error('Repeated kind')
      kinds.set(kind,new Set(all(w,'act')))
    }
    if(w.type!=='frames.field')continue
    const id=get(w,'field'),meaning=get(w,'import'),name=get(mem.get(id),'name')
    if(predicates.has(id)||byName.has(name))throw Error('Repeated field')
    const imported=meaning?library.filter(x=>get(x,'means')===meaning).flatMap(x=>all(x,'text')):[]
    if(meaning&&!imported.length)throw Error('Missing vocabulary '+meaning)
    const seeds=new Set([...all(w,'cue'),...imported].map(x=>x.toLowerCase()))
    for(const word of seeds)terms.add(word)
    predicates.set(id,{name,seeds,identity:get(w,'identity')==='true'})
    byName.set(name,id)
  }
  for(const w of c.public){
    if(w.type==='dialog.category'&&!kinds.has(get(w,'name')))throw Error('Unregistered kind '+w.id)
    if(w.type==='dialog.predicate'&&!predicates.has(w.id))throw Error('Unregistered field '+w.id)
  }
  const syn=synonyms(terms),index=new Map()
  function add(word,id,basis){
    if(!index.has(word))index.set(word,new Map())
    const row=index.get(word)
    if(!row.has(id)||basis==='declared')row.set(id,basis)
  }
  for(const [id,{seeds}] of predicates)for(const seed of seeds){
    add(seed,id,'declared')
    for(const word of syn.get(seed)??[])add(word,id,'wordnet')
  }
  const classes=[...new Set([...c.classes,...owned.filter(t=>t.startsWith('frames.'))])]
  return {profile,effects:returnsFor('frames',owned,profile),rows,mem,byName,kinds,predicates,index,lemmatiseWord,config:{...c,classes,public:publicRows}}
}
