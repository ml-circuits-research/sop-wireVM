// Static consequence of the current proof requirement, evaluated against
// the measured prefix counts. This calculation does not change any logits.
import {readFileSync} from 'node:fs'
import {catalog} from '../editor/current-catalog.mjs'
import {load,root} from './load.mjs'
import {menu} from './frames.mjs'
const read=file=>JSON.parse(readFileSync(root+'/'+file))
const lib=load(catalog)
const {currentLiteral}=read('worlds/frames/arguments.json')
const study=read('experiments/schema_tools/measurements.json')
const constants=lib.config.public.filter(w=>w.type==='vm.value').length
const widths={}
for(const [variant,ops] of Object.entries({baseline:catalog.ops.filter(Boolean),alternative:menu(catalog,lib)})){
  const widthsByOp=ops.map(t=>Object.keys(lib.profile.fields[t]).length)
  const stride=Math.max(...widthsByOp)
  widths[variant]={operations:ops.length,stride,slots:ops.length*stride}
  if(ops.length!==study.menu[variant])throw Error('Changed menu')
  for(const op of ops){
    if(op.startsWith('tool.draw-'))continue
    const fields=lib.profile.fields[op]
    for(const [key,slot] of Object.entries(fields)){
      if((slot.to[0]==='vm.value')!==(currentLiteral[op]===key))throw Error('Review evidence on '+op+'.'+key)
    }
  }
}
const report={translation:study.translation,widths,constants,splits:{}}
for(const [key,total] of Object.entries(study.counters)){
  if(!key.endsWith('|arguments'))continue
  const [split,menu,action]=key.split('|')
  const [prefix,op,k]=action.split('.')
  if(!k||currentLiteral[prefix+'.'+op]!==k)continue
  const choices=study.counters[key.replace(/arguments$/,'choices')]
  const live=choices-constants*total
  if(live<total)throw Error('Impossible literal count '+key)
  const section=report.splits[split]??={}
  const row=section[menu]??={total:0,typed:0,eligible:0,arguments:{}}
  row.total+=total
  row.typed+=choices
  row.eligible+=live
  row.arguments[action]={total,typed:choices,eligible:live}
}
for(const [split,menus] of Object.entries(report.splits)){
  for(const [variant,row] of Object.entries(menus)){
    const turns=study.counters[split+'|'+variant+'|tool.dialog-pending.source|arguments']??0
    if(row.total+turns!==study.counters[split+'|structured|'+variant+'|origin.current'])
      throw Error('Review the origin of actual literals')
  }
}
console.log(JSON.stringify(report,null,2))
