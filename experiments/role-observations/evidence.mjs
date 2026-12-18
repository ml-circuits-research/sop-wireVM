// Public noun hypotheses from every visible vm.value. This program receives
// the reader circuits only. No targets, split flags or prediction logs.
import assert from 'node:assert/strict'
import {readdirSync,readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {gunzipSync} from 'node:zlib'
import {createHash} from 'node:crypto'
import {root,home,hash} from '../api-diagnostic/runtime.mjs'
import {sentences,wires} from '../schema_tools/load.mjs'
import {perception,get,all,handle} from '../../browser/editor-wires.mjs'
import {hasher,seed} from '../../browser/editor-encoder.mjs'

const {lemmatiseWord}=await import(resolve(process.env.SOPLANG_NLU_ROOT,'strategies/z3/src/lattice/morph.mjs'))
const host=JSON.parse(readFileSync(home+'/packed.json','utf8')).host
const active=host.book['talk-role-types']
const classes=new Set(host.public.filter(w=>w.type==='dialog.category').map(w=>get(w,'name')))
assert(classes.size>0)
const sourceDigest=createHash('sha256')
function read(path){
  const raw=readFileSync(path)
  sourceDigest.update(path+'\0').update(raw)
  return raw.toString('utf8')
}
const labels=new Map(wires(read('worlds/k.words/roles/categories.sop')).map(w=>[get(w,'name'),get(w,'content')]))
for(const category of labels.values())assert(classes.has(category))
const key=s=>s.toLowerCase().trim()
const sources={sop:new Map(),all:new Map()}
const records=new Map()
function offer(index,name,kind,id){
  const t=key(name)
  if(!t||kind&& !classes.has(kind))return
  if(!index.has(t))index.set(t,new Map())
  const codes=index.get(t)
  if(!codes.has(kind??'?'))codes.set(kind??'?',id)
}
// Keep every supplied sense. A missing lexname mapping is explicitly unresolved.
// Other SOP worlds contribute only declared categories or literal parent links.
// No free-text gloss classification or traversal across ambiguous words.
for(const domain of ['k.words','k.animals','k.people','k.kinds','k.commonsense']){
  const dir='worlds/'+domain+'/shards/'
  for(const file of readdirSync(dir).filter(n=>n.endsWith('.sop')).sort()){
    const raw=read(dir+file)
    if(domain==='k.kinds'&&!raw.includes(' k.kinds.parent '))continue
    if(domain==='k.people'&&!raw.includes(' k.people.role ')&&!raw.includes(' k.people.kind '))continue
    for(const w of wires(raw)){
      if(w.type==='k.words.sense'&&get(w,'pos')==='noun'){
        for(const word of [get(w,'word'),...all(w,'synonym')])
          offer(sources.sop,word,labels.get(get(w,'supersense')),w.id)
      }else if(['k.people.role','k.people.kind','k.commonsense.thing','k.animals.animal','k.kinds.parent'].includes(w.type)){
        if(w.type==='k.kinds.parent'&&get(w,'dimension')!=='kind')continue
        const name=get(w,'name')
        const options=[w.type.split('.').at(-1),...all(w,'is_a'),...all(w,'kind_of')]
        for(const category of options)if(classes.has(category)){
          offer(sources.sop,name,category,w.id)
          if(!records.has(w.id))records.set(w.id,new Set())
          records.get(w.id).add(category)
        }
      }
    }
  }
}

const wordnet=resolve(root,'../raw-wordnet')
const lexnames=readFileSync(resolve(wordnet,'lexnames'))
const nouns=gunzipSync(readFileSync(resolve(wordnet,'data.noun.gz')))
assert.equal(hash(lexnames),'4767e2a1c6e68c1a93aa6b7c4ef7ebe9a815b50d7d5aac2788696f2cf3633bf1')
assert.equal(hash(nouns),'2cad22fe43461ee7ae61a564ae6a518c57445c8597e53542caddb5c26a6a5d94')
const supersenses=new Map(lexnames.toString().trim().split('\n').map(l=>l.split(/\s+/).slice(0,2)))
for(const line of nouns.toString().split('\n')){
  if(!/^\d/.test(line))continue
  const parts=line.split('|',1)[0].trim().split(/\s+/)
  const category=labels.get(supersenses.get(parts[1]))
  for(let i=0;i<parseInt(parts[3],16);i++)
    offer(sources.all,parts[4+2*i].replaceAll('_',' '),category,parts[0])
}
const features=hasher(host.bins)
const vocabulary=new Map(),rawNames=new Map()
function observe(text){
  const t=key(text)
  const tag=features(JSON.stringify(['vm.value','text','str',0]),text)
  if(vocabulary.has(tag[1])){
    assert.equal(vocabulary.get(tag[1]).text,text)
    return
  }
  const forms=lemmatiseWord(text)
  const consensus=Object.hasOwn(active,t)?[active[t]]:[]
  const known=new Set(consensus)
  const sourceList=index=>forms.flatMap(f=>[...(index.get(f)?.keys()??[])])
  const shipped=new Set([...known,...sourceList(sources.sop)])
  const full=new Set([...shipped,...sourceList(sources.all)])
  const shippedExact=new Set([...known,...(sources.sop.get(t)?.keys()??[])])
  const exact=new Set([...shippedExact,...(sources.all.get(t)?.keys()??[])])
  const clean=idx=>[...idx].filter(k=>k!=='?').sort()
  vocabulary.set(tag[1],{text,t,id:'literal.'+handle(text),tag:tag[2],consensus,shipped:clean(shipped),full:clean(full),
    exact:clean(exact),shippedExact:clean(shippedExact),
    unknown:{full:full.has('?'),shipped:shipped.has('?'),exact:exact.has('?'),shippedExact:shippedExact.has('?')}})
  rawNames.set(seed('v'+t),t)
}
const circuits=JSON.parse(readFileSync(0,'utf8'))
for(const sop of circuits){
  for(const w of perception(host,sentences(sop),0))if(w.type==='vm.value')observe(get(w,'text'))
}

const tracked={
 'vm.value':{text:'str',source:'ref'},'vm.evidence':{},
 'dialog.entity':{role:'str'},'dialog.claim':{subject:'ref',category:'str'},
 'frames.role':{role:'str',subject:'ref'},'dialog.subject':{category:'str'},
 'frames.value-kind':{value:'ref',record:'str'},'frames.match':{value:'ref'},'knowledge.match':{evidence:'ref'}
}
const tags=Object.entries(tracked).map(([type,fields])=>[seed('v'+type),[type,Object.fromEntries(
  Object.entries(fields).map(([k,kind])=>[seed('r'+JSON.stringify([type,k,kind,0])),k]))]])
const menu=JSON.parse(readFileSync(resolve(root,'../compare/typed/menu.json'))).catalog
const positions=Array.from({length:menu.public.length+menu.positions},(_,i)=>[seed('v'+i),i])
const kinds=[...classes,'unknown'].map(k=>[seed('v'+k),k])
const ids=[...records].map(([id,values])=>[seed('v'+id),[...values]])
console.log(JSON.stringify({vocabulary:[...vocabulary],names:[...rawNames],tags,positions,kinds,ids,
  meta:{shards:sourceDigest.digest('hex'),lexnames:hash(lexnames),nouns:hash(nouns),categories:[...classes].sort(),
    terms:vocabulary.size,forms:circuits.length,consensus:Object.keys(active).length,
    lemmatizer:hash(readFileSync(resolve(process.env.SOPLANG_NLU_ROOT,'strategies/z3/src/lattice/morph.mjs')))}}))
