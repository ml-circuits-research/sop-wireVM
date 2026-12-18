// Optional observation provider. No model-specific feature, new callable action,
// session mutation, inferred person, syntax parser or access to a reference plan.
import {wire,ref,atom,str,get,all,handle} from '../../editor-wires.mjs'
import {compileState,validateWire} from '../../sop-world-instance.mjs'
import {compileMenu} from '../../policy-contract.mjs'
import {verified} from '../../knowledge-context.mjs'
import {QID} from '../../../sopworld/src/parser.mjs'

const sourceType='frames.role-source'
const matchType='frames.role-match'
const consensusRecord='worlds/k.words/roles/roles.tsv.gz'
const normalize=s=>s.toLowerCase().trim()
const require=(pass,why)=>{if(!pass)throw Error(why)}

function contracts(lib,{schema,exported,boundary,effect}){
  const {producer}=boundary
  require(boundary.owner==='frames'&&producer==='tool.observe-types'&&
    boundary.lifetime==='request'&&exported.length===2&&exported[0]===sourceType&&
    exported[1]===matchType,'Invalid observation contract')
  const extension=compileState([schema],{frames:exported})
  const existing=lib.effects[producer]
  require(existing&&existing.many.length===1&&existing.many[0]==='frames.value-kind'&&
    !effect.must.length&&!effect.may.length&&!effect.writes.length&&
    JSON.stringify(effect.many)===JSON.stringify([...existing.many,...exported]),'Invalid observer effect')
  const fields={...lib.profile.fields},bases={...lib.profile.bases}
  for(const name of exported){
    require(!Object.hasOwn(fields,name),'Duplicate observation type')
    fields[name]=extension.fields[name]
    bases[name]=extension.bases[name]
    for(const slot of Object.values(fields[name])){
      for(const t of slot.to??[])require(exported.includes(t)||
        boundary.allowedReferences.includes(t)&&Object.hasOwn(lib.profile.fields,t),'Undeclared observation target')
    }
  }
  const profile={...lib.profile,fields,bases}
  const effects={...lib.effects,[producer]:effect}
  const classes=[...lib.config.classes,...exported]
  const config=compileMenu({...lib.config,classes},lib.config.ops.slice(1),profile)
  require(config.domain.every(row=>row.every(mask=>mask.slice(-exported.length).every(v=>!v))),
    'An observation must not become an argument')
  return {profile,effects,config}
}

async function indexFor(host,lib,pack){
  const kinds=new Map()
  for(const w of lib.config.public){
    if(w.type!=='dialog.category'||get(w,'fresh')==='true')continue
    const name=get(w,'name')
    require(name&&!kinds.has(name)&&lib.mem.get(w.id)?.type===w.type,'Invalid category declaration')
    kinds.set(name,w.id)
  }
  const active=host.book['talk-role-types']
  const tsv=Object.keys(active).sort().map(k=>k+'\t'+active[k]+'\n').join('')
  await verified(tsv,pack.consensus)
  for(const name of Object.values(active))require(kinds.has(name),'Unregistered consensus category')
  const extra=new Map()
  for(const [term,pairs] of pack.additions){
    require(!!term&&normalize(term)===term&&!extra.has(term)&&pairs.length,'Invalid lexical key')
    const candidates=new Map()
    for(const [kind,record] of pairs){
      require(kinds.has(kind)&&!candidates.has(kind)&&
        (!Object.hasOwn(active,term)||active[term]!==kind),'Invalid lexical category')
      require(typeof record==='string'&&QID.test(record)&&record.startsWith('k.'),'Invalid lexical witness')
      candidates.set(kind,record)
    }
    extra.set(term,candidates)
  }
  // Copy the verified consensus so later edits to the host cannot change
  // what the loaded observer attests.
  const known=new Map(Object.entries(active))
  return function *candidates(value){
    const term=normalize(get(value,'text'))
    const direct=known.get(term),other=extra.get(term)
    if(direct)yield {category:kinds.get(direct),record:consensusRecord,partial:!!other}
    if(other)for(const [kind,record] of other)
      yield {category:kinds.get(kind),record,partial:true}
  }
}

// The digest comes from the trusted build manifest, never the downloaded JSON.
export async function attachRoleObservations(runtime,bytes,digest){
  const {host,lib}=runtime
  require(lib?.observeTypes&&lib.config.ops.length===67,'Expected the typed 66-operation runtime')
  const data=await verified(bytes,digest)
  const pack=JSON.parse(typeof data==='string'?data:new TextDecoder('utf-8',{fatal:true}).decode(data))
  const extension=contracts(lib,pack.contracts)
  const candidates=await indexFor(host,lib,pack)
  const {profile}=extension

  function *available(inputs,mem){
    const user=mem.get('user')
    require(user?.type==='channel.turn'&&get(user,'speaker')==='user'&&inputs.includes(user),'Missing current speaker')
    const members=new Set(all(user,'member'))
    const live=new Map(inputs.map(w=>[w.id,w]))
    require(inputs.length===live.size,'Duplicate observation input')
    for(const value of inputs){
      if(value.type!=='vm.value')continue
      validateWire(profile,value,mem)
      require(mem.get(value.id)===value&&value.id==='literal.'+handle(get(value,'text')),'Invalid observation literal')
      const ref=get(value,'source'),source=live.get(ref)
      require(source&&mem.get(ref)===source,'Stale literal source')
      const local=id=>members.has(id)&&live.get(id)?.type.startsWith('syntax.')&&live.get(id)===mem.get(id)
      if(source.type==='vm.evidence'){
        validateWire(profile,source,mem)
        require(get(source,'turn')===user.id&&all(source,'source').every(local),'Stale grouped evidence')
      }else require(local(ref),'Expected a reader source')
      for(const option of candidates(value))yield {value,...option}
    }
  }

  function validateRoleObservations(inputs,mem,rows){
    const live=new Map(mem)
    let i=0
    for(const {value,category,record,partial} of available(inputs,mem)){
      const a=rows[i++],b=rows[i++]
      require(a?.type===sourceType&&b?.type===matchType,'Incomplete category evidence')
      require(!live.has(a.id)&&!live.has(b.id)&&a.id!==b.id,'Repeated observation ID')
      validateWire(profile,a,live)
      live.set(a.id,a)
      validateWire(profile,b,live)
      live.set(b.id,b)
      require(get(a,'value')===value.id&&get(b,'value')===value.id&&
        get(a,'record')===record&&get(a,'partial')===String(partial)&&
        get(b,'source')===a.id&&get(b,'category')===category&&
        lib.mem.get(category)===mem.get(category),'Incorrect lexical evidence')
    }
    require(i===rows.length,'Unmatched observation')
  }
  function observeTypes(inputs,mem){
    const rows=[],original=lib.observeTypes(inputs,mem)
    for(const {value,category,record,partial} of available(inputs,mem)){
      const source=wire('lexical.'+rows.length,sourceType,ref('value',value.id),
        atom('basis','literal'),str('record',record),atom('partial',partial))
      rows.push(source,wire('candidate.'+rows.length,matchType,ref('value',value.id),
        ref('category',category),ref('source',source.id)))
    }
    validateRoleObservations(inputs,mem,rows)
    return original.concat(rows)
  }
  return {...runtime,lib:{...lib,...extension,observeTypes,validateRoleObservations,roleDigest:digest}}
}
