// A number has a declared wire domain. Other kinds come from the immutable index.
// The input carries no planned operation, gold field or selected object.
import {wire,ref,atom,str,get,all} from './editor-wires.mjs'
import {validateWire} from './sop-world-instance.mjs'
import {normalizeTerm} from './knowledge-context.mjs'

export function valueObserver(lib,signals,rows,numberProfile){
  const rules=new Map(),terms=new Map()
  for(const w of signals){
    validateWire(lib.profile,w,lib.mem)
    const kind=get(w,'kind')
    if(rules.has(kind))throw Error('Duplicate signal kind')
    rules.set(kind,all(w,'field'))
  }
  for(const [word,kind,id] of rows){
    if(!rules.has(kind))throw Error('Undeclared signal')
    if(!terms.has(word))terms.set(word,new Map())
    const types=terms.get(word)
    if(!types.has(kind))types.set(kind,id)
  }
  function number(term){
    if(!term||!Number.isFinite(Number(term)))return false
    try{
      validateWire(numberProfile,wire('number','vm.num',atom('value',term)),new Map())
      return true
    }catch{return false}
  }
  return (inputs,mem)=>{
    validateWire(lib.profile,wire('observeTypes','tool.observe-types',ref('source','user')),mem)
    const results=[]
    for(const w of inputs){
      if(w.type!=='vm.value')continue
      const term=normalizeTerm(get(w,'text'))
      const found=new Map(terms.get(term))
      if(number(term))found.set('vm.num','vm.num.value')
      for(const [kind,id] of found){
        const row=wire('kind.'+results.length,'frames.value-kind',ref('value',w.id),atom('kind',kind),str('record',id),
          ...rules.get(kind).map(field=>ref('field',field)))
        validateWire(lib.profile,row,mem)
        results.push(row)
      }
    }
    return results
  }
}
