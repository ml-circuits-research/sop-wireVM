// Align current, reader-backed nominal values with their surface order. Gaps
// may contain only punctuation, whitespace or a conjunction in the circuit.
// No raw span becomes a value, even if that would repair a reader failure.
import {all,get} from '../../browser/editor-wires.mjs'
import {requireThat as need} from '../../browser/editor-scene.mjs'

const word=/[\p{L}\p{N}_]/u
function spans(text,value){
  const result=[]
  for(let i=0;value&&i<text.length;){
    const start=text.indexOf(value,i)
    if(start===-1)break
    const end=start+value.length
    if(!(word.test(text[start-1]??'')&&word.test(value[0]))&&
       !(word.test(text[end]??'')&&word.test(value.at(-1))))result.push({start,end})
    i=end
  }
  return result
}

export function enumerate(inputs,mem,text,first,last){
  const values=[],connectors=[]
  for(const w of inputs){
    if(w.type==='syntax.coordination')connectors.push(...all(w,'conjunction'))
    if(w.type!=='vm.value')continue
    const origin=mem.get(get(w,'source'))
    const evidence=origin.type==='vm.evidence'?all(origin,'source').map(id=>mem.get(id)):[origin]
    if(!evidence.some(s=>s.type==='syntax.nominal'))continue
    const value=get(w,'text')
    if(value.includes(','))continue // one comma-joined reader span needs separate literal evidence
    for(const span of spans(text,value))values.push({...span,id:w.id})
  }
  const endpoint=id=>{
    const found=values.filter(v=>v.id===id)
    need(found.length===1,'List endpoints must be unique current nominal values')
    return found[0]
  }
  const a=endpoint(first),b=endpoint(last)
  need(a.end<=b.start,'Expected an ordered range with two distinct endpoints')
  const terms=[first]
  let at=a.end
  while(at<b.start){
    const c=text[at]
    if(/[\s,;:="'“”‘’()]/u.test(c)){at++;continue}
    const value=values.filter(v=>v.start===at&&v.end<=b.start).sort((x,y)=>y.end-x.end)[0]
    if(value){
      terms.push(value.id)
      at=value.end
      continue
    }
    const join=connectors.find(s=>s&&text.startsWith(s,at)&&!word.test(text[at+s.length]??''))
    need(join,'Unverified material between list endpoints')
    at+=join.length
  }
  need(at===b.start,'Overlapping list values')
  return [...terms,last]
}
