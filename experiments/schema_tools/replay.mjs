import {createInterface} from 'node:readline'
import {createHash} from 'node:crypto'
import {load} from './load.mjs'
import {catalog} from '../editor/current-catalog.mjs'
import {pair,translator} from './translate.mjs'

import {targets} from './targets.mjs'
import {metrics} from './measure.mjs'
import {library} from './library.mjs'
import {combined} from './combined.mjs'
import {markerAudit} from './markers.mjs'
const expanded=process.argv.includes('--expanded')
const types=expanded||process.argv.includes('--types')
const {host:c,lib}=types?combined(catalog,{library:await library(),compactDeclarations:!expanded}):{host:catalog,lib:load(catalog)}
const convert=translator(lib)
function batch(groups){
  const audit=types?markerAudit(c,lib):process.argv.includes('--targets')?targets(c,lib):process.argv.includes('--measure')?metrics(c,lib):null
  const counts={},examples=[],sha=createHash('sha256')
  for(const group of groups){
    const {split,source,session}=group[0]
    const result=pair(c,lib,convert,group,audit?.inspect)
    if(result.failed&&audit)throw Error(JSON.stringify(result.failed))
    const add=key=>{key=split+'|'+key;counts[key]=(counts[key]??0)+1}
    if(result.failed&&examples.length<5)examples.push(result.failed)
    add(result.failed?'failed_sessions':'sessions')
    for(const [i,row] of group.entries()){
      const context=row.example==='context'
      const category=context?'context':row.calls.includes('tool.draw-')?'drawing':
        row.calls.includes('tool.dialog-reply')?'social':'structured'
      add('supplied|'+category)
      if(result.kept){
        add('kept|'+category)
        sha.update(JSON.stringify([split,source,session,row.turn,result.kept[i]])+'\n')
      }
    }
  }
  return {counts,examples,...(audit?{audit:audit.report}:{}),digest:sha.digest('hex')}
}
for await(const line of createInterface({input:process.stdin})){
  console.log(JSON.stringify(batch(JSON.parse(line))))
}
