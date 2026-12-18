// Portable read-only terminal. Selection and ordering are visible arguments.
// A successful receipt must cite both committed facts from the input state.
import {activeMemory} from '../../browser/editor-state.mjs'
import {get,wire,atom,str,ref,serialize} from '../../browser/editor-wires.mjs'

function need(value,reason){if(!value)throw Error(reason)}
export function reportPair(graph,mem,call,published){
  const active=activeMemory({current:graph})
  const findings=new Map()
  let by
  for(const w of published){
    if(w.type.startsWith('tool.')){by=w;continue}
    if(w.type==='dialog.finding'){
      if(by.type==='tool.frame-lookup'||by.type==='tool.frame-get')findings.set(w.id,w)
    }else need(w.type==='dialog.subject'||w.type==='dialog.binding'||w.type==='dialog.address',
      'Paired report requires a read-only dialogue prefix')
  }
  function read(key){
    const found=findings.get(get(call,key))
    need(found&&mem.get(found.id)===found&&get(found,'status')==='known',
      'Expected an earlier known lookup')
    const content=get(found,'content'),field=get(found,'field'),subject=get(found,'subject')
    const at=get(found,'turn')
    need(content&&field&&subject&&at!=='','Missing finding evidence')
    const proofs=active.filter(w=>w.type==='dialog.claim'&&get(w,'polarity')==='positive'&&
      get(w,'field')===field&&get(w,'turn')===at&&get(w,'value')===content&&
      get(graph.get(get(w,'subject'),'dialog.entity'),'key')===subject)
    need(proofs.length===1&&mem.has(proofs[0].id)&&serialize(proofs[0])===serialize(mem.get(proofs[0].id)),
      'Expected one active claim from the public input')
    const predicates=[...mem.values()].filter(w=>w.type==='dialog.predicate'&&get(w,'name')===field)
    need(predicates.length===1&&get(predicates[0],'label'),'Undeclared field')
    const label=get(predicates[0],'label')
    return {proof:proofs[0].id,field,subject,line:label[0].toUpperCase()+label.slice(1)+' — '+content+'.'}
  }
  const first=read('first'),second=read('second')
  need(first.subject===second.subject&&first.field!==second.field,
    'A paired report needs two different fields of the same subject')
  return wire('pair.'+call.id,'dialog.paired-report',ref('by',call.id),atom('status','answer'),
    str('text',first.line+' '+second.line),ref('first',first.proof),ref('second',second.proof))
}
