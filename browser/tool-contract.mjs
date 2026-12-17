// Shared by browser and simulator. Only the current step and its causal prefix are visible.
import declarations from './effect-profile.mjs'
import {validateWire} from './sop-world-instance.mjs'

const {profile,effects}=declarations

function need(ok,why){if(!ok)throw Error(why)}
export function checkObservations(spec){
  const {nominal,relation,root,pathBudget,paths,classes}=spec
  function field(type,key,kind){
    need(type.startsWith('syntax.')&&profile.fields[type]?.[key]?.kind?.includes(kind),
      'Unknown or mistyped observation '+type+'.'+key)
  }
  field(nominal.type,nominal.head,'string')
  field(nominal.type,nominal.parts,'string')
  field(relation.type,relation.start,'ref')
  field(relation.type,relation.end,'ref')
  field(relation.type,relation.label,'string')
  field(root.type,root.field,'string')
  need(nominal.head!==nominal.parts&&relation.start!==relation.end,'Repeated observation role')
  need(Number.isSafeInteger(pathBudget)&&pathBudget>0&&typeof paths==='boolean'&&typeof classes==='boolean',
    'Invalid feature settings')
}
export function checkMenu(c){
  checkObservations(c.observations)
  for(const key of ['workingWires','limit','positions','languageTokens','programTokens'])
    need(Number.isSafeInteger(c[key])&&c[key]>0,'Invalid or missing model limit '+key)
  need(c.languageTokens>c.programTokens,'No room for the request')
  for(const [i,type] of c.ops.entries()){
    if(!i)continue
    need(Object.hasOwn(effects,type),'No output contract for '+type)
    const keys=Object.keys(profile.fields[type])
    need(keys.length===c.slots[i].length&&keys.every(k=>c.slots[i].includes(k)&&
      profile.fields[type][k].to?.[0]===c.types[i][k]),'Catalog conflicts with schema for '+type)
  }
}

// Inputs may include a control-only turn with no syntax. Inspect every link
// before any candidate is proposed, including sources provided by the UI.
export function checkLinks(wires,mem){
  for(const w of wires){
    need(Object.hasOwn(profile.fields,w.type),'Unknown input type '+w.type)
    validateWire(profile,w,mem)
  }
}

export function checkEffect(wires,mem,writes=[]){
  const [call,...outputs]=wires,rule=effects[call.type]
  try{
    need(Object.hasOwn(effects,call.type),'Unknown operation')
    for(const scope of writes)need(rule.writes.includes(scope),'Cannot write '+scope)
    const seen=new Set()
    let required=0
    for(const w of wires){
      need(mem.get(w.id)===w&&!seen.has(w.id),'Duplicate or unregistered wire '+w.id)
      seen.add(w.id)
      try{validateWire(profile,w,mem)}
      catch(error){throw Error('@'+w.id+' '+w.type+' '+error.message)}
    }
    const optional=new Set(rule.may)
    for(const w of outputs){
      if(w.type===rule.must[required])required++
      else need(optional.delete(w.type)||rule.many.includes(w.type),'Unexpected result '+w.type)
      if(w.type==='dialog.turn')need(w.slots.some(([k])=>k==='member'),'Empty utterance')
      for(const [k,t,v] of w.slots){
        if(k==='by'&&t==='ref')need(v===call.id,'Incorrect producer of '+w.id)
      }
    }
    need(required===rule.must.length,'Missing result '+rule.must[required])
    for(const w of wires){
      for(const slot of w.slots)Object.freeze(slot)
      Object.freeze(w.slots)
      Object.freeze(w)
    }
  }catch(error){throw Error(call.type+' @'+call.id+' — '+error.message)}
}
