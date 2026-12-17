// Compile an application of core.module with explicit type ownership and direct imports.
import {parse,str} from '../sopworld/src/parser.mjs'
import {compileState,SOPWorldInstance} from '../browser/sop-world-instance.mjs'

function need(value,why){if(!value)throw Error(why)}

export function modules(text){
  const imports=new Map(),owner=new Map()
  for(const {type,attrs} of parse(text)){
    need(type==='core.module'&&attrs.name?.length===1&&attrs.exports?.length,'Expected a module with exports')
    const name=str(attrs.name[0])
    need(!imports.has(name),'Repeated module '+name)
    imports.set(name,new Set((attrs.imports||[]).map(v=>str(v))))
    for(const value of attrs.exports){
      const t=str(value)
      need(!owner.has(t),'Multiple owners for '+t)
      owner.set(t,name)
    }
  }
  // Only the application host composes domain modules. All other consumers
  // may request direct access to the shared foundation, never to a peer.
  const shared=new Set(['vm','syntax','channel'])
  const done=new Set(),seen=new Set()
  function visit(name){
    if(done.has(name))return
    need(imports.has(name),'Missing import '+name)
    need(!seen.has(name),'Circular import '+name)
    seen.add(name)
    for(const dep of imports.get(name)){
      visit(dep)
      need(name==='host'||shared.has(dep),'Disallowed module import '+name+' -> '+dep)
    }
    seen.delete(name)
    done.add(name)
  }
  for(const name of imports.keys())visit(name)
  return {owner,imports}
}

// In this application the generic VM's open reference slots each have a closed domain.
// Feed the narrowed targets into the same validator that handles explicit core.slot to=.
export function constrain(profile){
  const syntax=['syntax.clause','syntax.nominal','syntax.coordination','syntax.relation']
  const domains={
    'dialog.turn/member':syntax,
    'dialog.passage/member':syntax,
    'draw.value/source':[...syntax,'draw.evidence','dialog.turn'],
    'draw.evidence/source':syntax,
    'draw.issue/source':['dialog.turn'],
    'draw.selection/source':['dialog.turn','tool.draw-all','tool.draw-pair','tool.draw-include'],
    'tool.halt/answer':['draw.result','draw.outcome'],
    'state.checkpoint/member':profile.scopes.document
  }
  for(const [t,fields] of Object.entries(profile.fields))for(const [k,d] of Object.entries(fields)){
    if(!d.kind?.includes('ref')||d.to||d.type)continue
    const targets=domains[t+'/'+k]
    need(targets?.length,'Unrestricted reference '+t+'/'+k)
    d.to=targets
  }
  return profile
}

export function checkModules({profile,effects,state,source,strict=false}){
  const {owner,imports}=modules(source('worlds/editor/modules.sop'))
  const declarations=new Set([...Object.keys(profile.fields),...Object.keys(state.fields)])
  for(const t of declarations)need(owner.has(t),'Unowned wire '+t)
  for(const t of owner.keys())need(declarations.has(t),'Undeclared export '+t)
  const allowed=new Set(),used=new Set(),errors=[]
  const legacy=compileState([source('schemas/tools/effects.sop')],{links:['state.exception']})
  for(const w of SOPWorldInstance.fromSOP(legacy,source('worlds/editor/legacy-links.sop'))){
    const get=k=>w.slots.find(([key])=>key===k)[2]
    const edge=[get('of'),get('slot'),get('target')].join('/')
    need(!allowed.has(edge),'Repeated exception '+edge)
    allowed.add(edge)
  }
  function check(from,slot,target){
    const a=owner.get(from),b=owner.get(target)
    need(a&&b,'Unknown type in '+from+'/'+slot+'/'+target)
    if(a===b||imports.get(a).has(b))return
    const edge=[from,slot,target].join('/')
    if(!strict&&allowed.has(edge))used.add(edge)
    else errors.push(a+' cannot depend on '+b+' via '+edge)
  }
  for(const {attrs} of parse(source('worlds/editor/state.sop'))){
    const name=str(attrs.name[0]),m=attrs.module?.[0],key='scope.'+name
    need(imports.has(m)&&!owner.has(key)&&state.scopes[name],'Bad scope owner '+key)
    owner.set(key,m)
    for(const t of state.scopes[name])check(key,'member',t)
  }
  for(const p of [profile,state]){
    for(const [t,fields] of Object.entries(p.fields)){
      for(const base of p.bases[t].slice(1))check(t,'extends',base)
      for(const [k,d] of Object.entries(fields)){
        if(!d.kind?.includes('ref'))continue
        const targets=[...(d.to||[]),...(d.type||[])]
        need(targets.length,'Unrestricted reference '+t+'/'+k)
        for(const name of targets)check(t,k,name)
      }
    }
  }
  for(const [call,rule] of Object.entries(effects)){
    for(const t of [...rule.must,...rule.may,...rule.many])check(call,'return',t)
    for(const scope of rule.writes)
      need(owner.get(call)===owner.get('scope.'+scope),'Foreign write '+call+' -> '+scope)
  }
  need(!errors.length,errors.join('\n'))
  for(const edge of allowed)need(used.has(edge),'Remove stale exception '+edge)
  return {types:declarations.size,modules:imports.size,exceptions:used.size}
}
