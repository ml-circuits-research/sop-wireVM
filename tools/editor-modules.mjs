// Compile an application of core.module with explicit type ownership and direct imports.
import {parse,str} from '../sopworld/src/parser.mjs'
import {SOPWorldInstance,compileState} from '../browser/sop-world-instance.mjs'
import {readdirSync} from 'node:fs'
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
export function constrain(profile,source){
  const domains={'host.checkpoint/member':profile.scopes.document}
  if(profile.scopes.execution){
    const grammar=compileState([source('schemas/worlds/editor/effects.sop')],{domains:['state.domain']})
    for(const row of SOPWorldInstance.fromSOP(grammar,source('worlds/editor/domains.sop'))){
      const values=k=>row.slots.filter(([name])=>name===k).map(([,,v])=>v)
      const t=values('of')[0],k=values('key')[0],slot=profile.fields[t]?.[k]
      need(slot?.kind?.includes('ref')&&!slot.to&&!slot.type&&!domains[t+'/'+k],'Invalid domain for '+t+'/'+k)
      domains[t+'/'+k]=values('target')
    }
  }
  for(const [t,fields] of Object.entries(profile.fields))for(const [k,d] of Object.entries(fields)){
    if(!d.kind?.includes('ref')||d.to||d.type)continue
    const targets=domains[t+'/'+k]
    need(targets?.length,'Unrestricted reference '+t+'/'+k)
    d.to=targets
  }
  return profile
}

export function checkModules({profile,effects,state,source}){
  const {owner,imports}=modules(source('worlds/editor/modules.sop'))
  const families=JSON.parse(source('worlds/editor/families.json'))
  for(const [type,domain] of owner){
    const prefix=type.split('.')[0],row=families[prefix]
    need(Object.hasOwn(families,prefix)&&row.purpose?.trim()&&row.alternatives?.trim()&&
      row.owners?.includes(domain),'Unreviewed family or owner '+type+' in '+domain)
  }
  for(const [type,domain] of owner){
    const prefix=type.split('.')[0]
    const expected=prefix==='tool'?(type==='tool.call'?'vm':type==='tool.halt'?'host':
       type.startsWith('tool.draw-')?'drawing':type.startsWith('tool.dialog-')?'dialogue':undefined):
       families[prefix].owners.length===1?families[prefix].owners[0]:undefined
    need(domain===expected,'Namespace does not identify a unique owner for '+type)
  }
  const declarations=new Set([...Object.keys(profile.fields),...Object.keys(state.fields)])
  for(const t of declarations)need(owner.has(t),'Unowned wire '+t)
  for(const t of owner.keys())need(declarations.has(t),'Undeclared export '+t)
  const errors=[]
  function check(from,slot,target){
    const a=owner.get(from),b=owner.get(target)
    need(a&&b,'Unknown type in '+from+'/'+slot+'/'+target)
    if(a===b||imports.get(a).has(b))return
    const edge=[from,slot,target].join('/')
    errors.push(a+' cannot depend on '+b+' via '+edge)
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
  return {types:declarations.size,modules:imports.size}
}

// The physical layout matters too. An unselected file cannot introduce a second
// definition behind the back of the application profile.
export function checkLocations(source){
  const seen=new Set()
  const app=JSON.parse(source('worlds/editor/application.json'))
  for(const dir of ['schemas/tools','schemas/worlds/editor']){
    const calls=dir==='schemas/tools'
    const files=readdirSync(new URL('../'+dir+'/',import.meta.url)).filter(f=>f.endsWith('.sop'))
    const wanted=calls?app.tools:[...app.schemas,'effects']
    need(files.length===wanted.length&&files.every(f=>wanted.includes(f.slice(0,-4))),'Unexpected schema in '+dir)
    for(const file of files){
      const local=new Set(),used=new Set(),path=dir+'/'+file
      for(const {type,attrs} of parse(source(path))){
        const param=type==='tool.param'
        need(['core.type','core.slot'].includes(type)||(calls&&param),'Unexpected declaration in '+path)
        const key=str((param?attrs.twire:attrs.of)?.[0]??'')
        need(key&&key.startsWith('tool.')===calls,'Misplaced declaration '+key+' in '+path)
        if(type==='core.type'){
          need(!seen.has(key),'Duplicate type '+key)
          need((attrs.extends?.[0]==='tool.call')===calls,'Invalid call base '+key)
          local.add(key)
          seen.add(key)
        }else used.add(key)
      }
      for(const name of used)need(local.has(name),'Foreign extension '+name+' in '+path)
    }
  }
}

if(process.argv[1]===import.meta.filename){
  const {execFileSync}=await import('node:child_process')
  execFileSync(process.execPath,['tools/effect-profile.mjs','--check'],{cwd:new URL('..',import.meta.url),stdio:'inherit'})
  console.log('Checked module ownership, imports, field domains and provider effects.')
}
