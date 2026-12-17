// A schema-bound interface over the editor transaction. No data writer or dialogue
// history of its own. The only extra state is the current, validated call prefix.
import {get,all,wire,ref,atom,serialize,represent} from '../../browser/editor-wires.mjs'
import {prompt} from '../../browser/editor.mjs'
import {identity,conclude} from '../../browser/identity.mjs'
import {begin} from '../../browser/editor-vm.mjs'
import {activeMemory} from '../../browser/editor-state.mjs'
import {checkDeclaredEffect} from '../../browser/tool-contract.mjs'
import {validateWire} from '../../browser/sop-world-instance.mjs'
import {constantFeatures} from '../../browser/editor-encoder.mjs'

const need=(ok,why)=>{if(!ok)throw Error(why)}
const callWire=({type,args},id)=>wire(id,type,...Object.entries(args).map(([k,v])=>ref(k,v)))
const retained=new Set(['tool.dialog-ask','tool.dialog-pick','tool.dialog-pending','tool.dialog-resolve',
  'tool.dialog-reply','tool.dialog-report','tool.dialog-owner'])
export function menu(c,lib){
  return [...c.ops.filter(t=>t&&(t.startsWith('tool.draw-')||retained.has(t))),
    ...Object.keys(lib.profile.fields).filter(t=>t.startsWith('tool.frame-')&&t!=='tool.frame-match'),...(lib.extra??[])]
}
function references(lib,vm){
  const live=new Map(lib.mem)
  for(const w of [...vm.state,...vm.inputs]){
    need(!live.has(w.id),'Duplicate input')
    live.set(w.id,w)
  }
  return live
}
function match(lib,vm,mem){
  const result=[]
  validateWire(lib.profile,wire('observe','tool.frame-match',ref('source','user')),mem)
  for(const row of vm.inputs){
    if(row.type!=='vm.value')continue
    const candidates=new Map()
    for(const term of lib.lemmatiseWord(get(row,'text'))){
      for(const [id,basis] of lib.index.get(term)??[]){
        if(!candidates.has(id)||basis==='declared')candidates.set(id,basis)
      }
    }
    for(const [id,basis] of candidates){
      const m=wire('match.'+result.length,'frames.match',ref('field',id),ref('value',row.id),atom('basis',basis))
      validateWire(lib.profile,m,mem)
      result.push(m)
    }
  }
  return result
}
// The language view gets the same pointers and marker provenance as the two wire views.
// A compact list omits response templates and seed lists. They stay in the tool.
// Compact a table without altering row membership, columns or pointers.
// A literal identical to its ID suffix has one shared column formula.
// Otherwise use one constant per column or emit the verbatim value in every row.
export function compressGroup(type,rows){
  const variable=[],header=[type]
  for(const [i,[key,kind,token]] of rows[0].values.entries()){
    if(rows.every(w=>w.values[i][2]===token))header.push(key+'='+token)
    else if(kind!=='ref'&&rows.every(w=>w.values[i][1]===kind&&
      w.values[i][2]===(kind==='str'?JSON.stringify(w.id.split('.').at(-1)):w.id.split('.').at(-1))))
      header.push(key+'='+(kind==='str'?'"{suffix}"':'{suffix}'))
    else{variable.push(i);header.push(key)}
  }
  const body=rows.map(w=>['@'+w.id,...variable.map(i=>w.values[i][2])].join(' '))
  return [header.join(' '),body.join(variable.length?'\n':' ')].join('\n')
}
const encoded=new WeakMap()
export function declarationTable(config){
  // A type and an ordered slot signature appear once per group. Every pointer
  // keeps its literal ID. Grouping is independent of this turn and its goal.
  const groups=new Map()
  for(const w of config.public){
    if(!['dialog.category','dialog.predicate','dialog.subject','frames.act',
      'frames.direction','frames.relation','knowledge.source','knowledge.field'].includes(w.type))continue
    const slots=w.slots.filter(([k])=>!['question','confirm'].includes(k))
    const header=[w.type,...slots.map(([key])=>key)].join(' ')
    if(!groups.has(header))groups.set(header,[])
    const values=slots.map(([key,kind,v])=>[key,kind,kind==='ref'?'$'+v:kind==='str'?JSON.stringify(v):v])
    groups.get(header).push({id:w.id,values})
  }
  const compact=config.compactDeclarations
  return Array.from(groups,([h,rows])=>compact?compressGroup(h.split(' ')[0],rows):
    [h,...rows.map(w=>['@'+w.id,...w.values.map(q=>q[2])].join(' '))].join('\n')).join('\n')
}
export function modelInputs(lib,s,text,transaction){
  const {config}=lib,{inputs,state,markers}=transaction
  if(!encoded.has(config))encoded.set(config,{catalog:constantFeatures(config),table:declarationTable(config)})
  const {catalog,table}=encoded.get(config)
  const facts=[table,...markers.map(serialize)].join('\n').replaceAll('<','‹').replaceAll('>','›')
  const board=prompt(config,s,text,inputs).replace('\nBoard\n',()=> '\nBoard\n'+facts+'\n')
  const enc=represent(config,state,[...inputs,...markers])
  return {catalog,enc,board}
}
const fold=text=>text.trim().toLowerCase()
export function open(c,lib,parse,s,sentences){
  const vm=begin(c,parse,s,sentences),mem=references(lib,vm),markers=match(lib,vm,mem)
  const observe=(type,rows)=>{
    const producer=wire('observation',type,ref('source','user'))
    const inputs=new Map(mem)
    for(const w of [producer,...rows])inputs.set(w.id,w)
    checkDeclaredEffect(lib,[producer,...rows],inputs)
    return rows
  }
  observe('tool.frame-match',markers)
  if(c.sessionProfile)markers.push(...vm.circuit.select('frames.role'))
  if(lib.observeTypes)markers.push(...observe('tool.observe-types',lib.observeTypes(vm.inputs,mem)))
  if(lib.library)markers.push(...lib.library.observe(vm.inputs))
  for(const m of markers){
    validateWire(lib.profile,m,mem)
    need(!mem.has(m.id),'Repeated observation')
    mem.set(m.id,m)
  }
  const published=[],allowed=new Set(menu(c,lib))
  const evidence=new Set(vm.inputs.filter(w=>w.type==='vm.value').map(w=>w.id))
  let aborted=false,n=0,terminal,busy=false
  const snapshots=new Map()
  const field=id=>{
    const p=lib.predicates.get(id)
    need(p,'Undeclared field')
    return p
  }
  const supports=(kind,act)=>need(lib.kinds.get(kind)?.has(act),'Act not declared for kind '+kind)
  const literal=id=>{
    need(evidence.has(id),'Current evidence required')
    const text=fold(get(mem.get(id),'text'))
    need(text,'Empty evidence')
    return text
  }
  // Typed, bounded snapshot read. The set counts known distinct matches only.
  function query(type,args){
    const active=activeMemory({current:vm.circuit})
    const objects=active.filter(w=>w.type==='dialog.entity')
    const items=new Set(),proof=[]
    if(type==='tool.frame-inverse'){
      const name=field(args.field).name,target=literal(args.value)
      for(const w of active)if(w.type==='dialog.claim'&&get(w,'field')===name&&get(w,'polarity')==='positive'&&
        fold(get(w,'value'))===target){
        supports(get(w,'category'),'inverse')
        supports(get(w,'category'),'count')
        items.add(get(w,'subject'))
        proof.push(ref('proof',w.id))
      }
    }else{
      const subject=mem.get(args.subject),direction=get(mem.get(args.direction),'name')
      need(all(mem.get(args.relation),'direction').includes(args.direction),'Unsupported direction')
      supports(get(subject,'category'),direction)
      supports(get(subject,'category'),'count')
      const from=objects.find(w=>get(w,'key')===get(subject,'key'))
      need(from,'Missing or ambiguous starting entity')
      for(const w of objects){
        const parent=get(w,'parent')
        if(direction==='out'&&parent===from.id)items.add(w.id)
        if(direction==='in'&&from.id===w.id&&parent)items.add(parent)
      }
      if(c.sessionProfile)for(const edge of vm.circuit.select('frames.role')){
        const parent=get(edge,'parent'),child=get(edge,'subject')
        if(direction==='out'&&parent===from.id)items.add(child)
        if(direction==='in'&&child===from.id)items.add(parent)
      }
    }
    const set=wire('result.'+n,'frames.set',atom('count',items.size),...[...items].map(k=>ref('item',k)),...proof)
    validateWire(lib.profile,set,new Map(active.map(w=>[w.id,w])))
    return set
  }
  async function libraryCall({type,args}){
    need(!aborted&&!busy&&!terminal&&allowed.has(type)&&n<c.limit,'Library unavailable')
    busy=true
    try{
      need(published.every(w=>!w.type.startsWith('tool.')||w.type==='tool.knowledge-find'),'Read-only library transaction')
      const call=callWire({type,args},'t'+(++n))
      validateWire(lib.profile,call,mem)
      let results
      if(type==='tool.knowledge-find'){
        literal(args.query)
        const found=await lib.library.find(call,vm.inputs)
        need(!aborted,'Transaction was cancelled')
        snapshots.set(found.results[0].id,found.snapshot)
        results=found.results
      }else{
        need(snapshots.has(args.batch),'Unpublished library handle')
        results=[lib.library.answer(call,mem)]
        terminal={graph:vm.circuit,results}
      }
      for(const w of [call,...results]){
        need(!mem.has(w.id)&&mem.size<c.workingWires,'Duplicate or excessive library result')
        validateWire(lib.profile,w,mem)
        mem.set(w.id,w)
        published.push(w)
      }
      checkDeclaredEffect(lib,[call,...results],mem)
      return results
    }catch(e){aborted=true;throw e}finally{busy=false}
  }
  function execute({type,args}){
    need(!busy,'Await the current operation')
    if(type.startsWith('tool.knowledge-'))return libraryCall({type,args})
    need(!snapshots.size,'Use a library result before committing')
    need(!aborted&&!terminal&&allowed.has(type)&&n<c.limit,'Closed transaction or unsupported operation')
    const call=callWire({type,args},'t'+(++n))
    validateWire(lib.profile,call,mem)
    const start=vm.events.length,previous=vm.circuit
    const step=(op,a)=>vm.step({type:'tool.dialog-'+op,args:a})
    const putAddress=()=>{
      field(args.field)
      step('field',{subject:args.subject,field:args.field})
      return vm.events.at(-1).id
    }
    const target=k=>get(mem.get(k),'category')
    let answer,hidden
    if(type.startsWith('tool.identity-')){
      need(c.sessionProfile&&published.every(w=>!w.type.startsWith('tool.')||w.type==='tool.frame-find'),'Identity requires an unmodified session')
      terminal=identity(c,s,vm,mem,call,args,literal)
    }else if(type==='tool.frame-link'){
      supports(get(mem.get(args.kind),'name'),'link')
      literal(args.role)
      step('relate',{parent:args.parent,role:args.role,kind:args.kind})
    }else if(type==='tool.frame-find'){
      need(field(args.field).identity,'Expected identity field')
      const expected=query('tool.frame-inverse',args)
      step('find',{mention:args.value})
      const actual=vm.events.at(-1),key=get(actual,'key')
      const ids=all(expected,'item').map(id=>get(vm.circuit.get(id),'key'))
      need(ids.length===0?key==='?':ids.length===1?key===ids[0]:key==='*'&&
        all(actual,'candidate').length===ids.length&&ids.every(k=>all(actual,'candidate').includes(k)),'Identity query mismatch')
    }else if(type==='tool.frame-related'||type==='tool.frame-inverse'){
      answer=query(type,args)
    }else if(type==='tool.frame-address'){
      putAddress()
    }else if(type.startsWith('tool.frame-')){
      const address=args.address??(hidden=putAddress())
      const binding=mem.get(address)??vm.events.at(-1)
      const subject=get(binding,'subject'),p=field(get(binding,'field'))
      const person=mem.get(subject),key=get(person,'key')
      const act=args.act?get(mem.get(args.act),'name'):args.value?'test':'value'
      if(args.act)need(['write','correct','deny'].includes(act),'Unsupported mutation')
      if(key!=='*'&&key!=='?')supports(target(subject),act)
      if(args.value)literal(args.value)
      const before=vm.circuit
      step(act==='value'?'read':act,{address,...(args.value?{value:args.value}:{})})
      if(act==='value'&&key!=='*'){
        // Independent graph check, including retractions. Never use the target answer.
        const active=activeMemory({current:before})
        const entity=active.find(w=>w.type==='dialog.entity'&&get(w,'key')===key)
        const fact=active.find(w=>w.type==='dialog.claim'&&get(w,'subject')===entity?.id&&
          get(w,'field')===p.name&&get(w,'polarity')==='positive')
        const value=vm.events.at(-1)
        need(get(value,'status')===(fact?'known':'unknown')&&get(value,'content')===(fact?get(fact,'value'):''),'Active value mismatch')
      }
    }else vm.step({type,args})
    // Private address construction cannot be referenced by a later model decision.
    const out=terminal?terminal.results:answer?[answer]:vm.events.slice(start).filter(w=>w.id!==hidden&&!w.type.startsWith('tool.'))
    mem.set(call.id,call)
    published.push(call)
    for(const w of out){
      const visible=wire(w.id,w.type,...w.slots.map(([k,t,v])=>k==='by'&&t==='ref'?ref(k,call.id):[k,t,v]))
      // New objects may first appear alongside their referring observations.
      mem.set(w.id,visible)
      published.push(visible)
    }
    if(lib.effects[type]){
      const writes=terminal?terminal.writes:previous!==vm.circuit?['memory']:[]
      const available=answer?new Map([...mem,...activeMemory({current:vm.circuit}).map(w=>[w.id,w])]):mem
      checkDeclaredEffect(lib,[call,...out.map(w=>mem.get(w.id))],available,writes)
    }else for(const w of out)validateWire(lib.profile,mem.get(w.id),mem)
    need(mem.size<=c.workingWires,'Working memory exceeded')
    return out.map(w=>mem.get(w.id))
  }
  return {inputs:vm.inputs,state:vm.state,markers,published,mem,
    snapshot:id=>snapshots.get(id),
    step(item){try{return execute(item)}catch(e){aborted=true;throw e}},
    finish(){
      need(!aborted&&!busy,'Transaction has ended')
      aborted=true
      need(published.at(-1)?.type!=='frames.set','Use the query result before committing')
      if(terminal)return conclude(c,s,terminal.graph,terminal.results.at(-1),published.filter(w=>w.type.startsWith('tool.')),published)
      return vm.finish()
    }}
}
