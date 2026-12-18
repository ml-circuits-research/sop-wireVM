// Build vocabulary directly from the imported knowledge. No request, program or split.
import assert from 'node:assert/strict'
import {readdirSync,readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {wires} from '../schema_tools/load.mjs'
import {get,all} from '../../browser/editor-wires.mjs'

export const key=s=>s.toLowerCase().trim()
export function offer(classes,index,name,kind,id){
  const t=key(name)
  if(!t||kind&& !classes.has(kind))return
  if(!index.has(t))index.set(t,new Map())
  const codes=index.get(t)
  if(!codes.has(kind??'?'))codes.set(kind??'?',id)
}

export function readNouns(classes){
  const sourceDigest=createHash('sha256')
  function read(path){
    const raw=readFileSync(path)
    sourceDigest.update(path+'\0').update(raw)
    return raw.toString('utf8')
  }
  const labels=new Map(wires(read('worlds/k.words/roles/categories.sop')).map(w=>[get(w,'name'),get(w,'content')]))
  for(const category of labels.values())assert(classes.has(category))
  const sources={sop:new Map()}
  const records=new Map()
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
            offer(classes,sources.sop,word,labels.get(get(w,'supersense')),w.id)
        }else if(['k.people.role','k.people.kind','k.commonsense.thing','k.animals.animal','k.kinds.parent'].includes(w.type)){
          if(w.type==='k.kinds.parent'&&get(w,'dimension')!=='kind')continue
          const name=get(w,'name')
          const options=[w.type.split('.').at(-1),...all(w,'is_a'),...all(w,'kind_of')]
          for(const category of options)if(classes.has(category)){
            offer(classes,sources.sop,name,category,w.id)
            if(!records.has(w.id))records.set(w.id,new Set())
            records.get(w.id).add(category)
          }
        }
      }
    }
  }
  return {shards:sourceDigest.digest('hex'),labels,sop:sources.sop,records}
}
