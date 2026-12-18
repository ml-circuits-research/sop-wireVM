// Offline only. The two signed extension tables also load directly in the browser.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {all,get} from '../../browser/editor-wires.mjs'
import {compileState,validateWire,SOPWorldInstance} from '../../browser/sop-world-instance.mjs'
import {root,wires,returnsFor} from '../schema_tools/load.mjs'
import {applyProfile} from './profile.mjs'

const read=p=>readFileSync(root+'/'+p,'utf8')
const digest=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex')
const scopeTypes=wires(read('worlds/editor/state.sop'))
const grammar=compileState([read('schemas/worlds/editor/effects.sop'),read('schemas/worlds/editor/session.sop')],{rows:['state.domain','state.scope']})

export function compileExtension(runtime,name){
  assert.ok(['bulk','questions'].includes(name))
  const source=p=>read('worlds/editor/'+name+'/'+p)
  const tool=read('schemas/tools/extensions/'+name+'/ops.sop')
  const world=read('schemas/worlds/editor/'+name+'/profile.sop')
  const families=JSON.parse(source('families.json'))
  const [module,...others]=wires(source('modules.sop'))
  const owner=get(module,'name'),owned=all(module,'exports'),imports=all(module,'imports')
  assert.equal(module.type,'core.module')
  assert.equal(others.length,0)
  assert.equal(owner,name==='bulk'?'drawing':'questions')
  assert.deepEqual(imports.sort(),(name==='bulk'?['vm','syntax','channel']:['vm','drawing','dialogue']).sort())
  const authorized=new Map(wires(read('worlds/editor/modules.sop')).flatMap(row=>
    all(row,'exports').map(type=>[type,get(row,'name')])))
  const extra=compileState([read('schemas/wirevm.sop'),world,tool],{[name]:owned})
  const ops=owned.filter(t=>t.startsWith('tool.'))
  for(const [s,calls] of [[tool,true],[world,false]]){
    const rows=wires(s),local=[]
    for(const row of rows){
      const param=row.type==='tool.param',type=get(row,param?'twire':'of')
      assert.ok(owned.includes(type)&&type.startsWith('tool.')===calls)
      assert.ok(['core.type','core.slot'].includes(row.type)||calls&&param)
      if(row.type==='core.type'){
        assert.equal(get(row,'extends')==='tool.call',calls)
        local.push(type)
      }
    }
    assert.deepEqual(local.sort(),owned.filter(t=>t.startsWith('tool.')===calls).sort())
  }
  for(const t of owned){
    assert.ok(!authorized.has(t)&&!Object.hasOwn(runtime.lib.profile.fields,t),'Duplicate owner '+t)
    const family=t.startsWith('tool.')&&name==='questions'?'questions':t.split('.')[0]
    const decision=families[family]
    assert.ok(decision?.owners.includes(owner)&&decision.purpose.trim()&&decision.alternatives.trim(),'Unknown family '+t)
    if(t.startsWith('tool.'))assert.ok(name==='bulk'?t.startsWith('tool.draw-'):/^tool\.(question|session)-/.test(t))
    authorized.set(t,owner)
  }
  const check=t=>assert.ok(authorized.get(t)===owner||imports.includes(authorized.get(t)),'Undeclared import '+t)
  const params=wires(tool).filter(w=>w.type==='tool.param')
  for(const t of owned){
    for(const b of extra.bases[t])check(b)
    for(const slot of Object.values(extra.fields[t])){
      if(slot.kind?.includes('ref'))assert.ok(slot.to?.length)
      for(const target of slot.to??[])check(target)
    }
    if(ops.includes(t)){
      const fields=Object.keys(extra.fields[t])
      const rows=params.filter(w=>get(w,'twire')===t)
      assert.equal(fields.length,rows.length)
      rows.forEach((p,i)=>{
        assert.equal(get(p,'accepts'),'wire')
        assert.equal(get(p,'key'),fields[i])
        assert.equal(+get(p,'position'),i+1)
      })
    }
  }
  const constants=wires(source('constants.sop'))
  const state=name==='questions'?[...SOPWorldInstance.fromSOP(grammar,source('state.sop'))]:[]
  const scopes={}
  for(const w of state){
    assert.equal(w.type,'state.scope')
    assert.equal(get(w,'module'),owner)
    const scope=get(w,'name')
    assert.equal(scope,name)
    assert.ok(!scopes[scope])
    scopes[scope]=all(w,'type')
    for(const t of scopes[scope])assert.ok(owned.includes(t)&&!ops.includes(t))
  }
  const effects=returnsFor('editor/'+name,owned,{fields:{...runtime.lib.profile.fields,...extra.fields}})
  const writers=new Map([...scopeTypes,...state].map(w=>[get(w,'name'),get(w,'module')]))
  for(const rule of Object.values(effects)){
    for(const target of [...rule.must,...rule.may,...rule.many])check(target)
    for(const scope of rule.writes){
      // The session module can resume a checked host operation. Its provider
      // delegates the actual memory and document writes to the native VM.
      const writer=writers.get(scope)
      assert.ok(writer===owner||name==='questions'&&['document','memory'].includes(scope)&&imports.includes(writer))
    }
  }
  const domains=[...SOPWorldInstance.fromSOP(grammar,source('domains.sop'))]
  assert.equal(domains.length,1)
  assert.equal(get(domains[0],'of'),'draw.selection')
  assert.equal(get(domains[0],'key'),'source')
  const producers=all(domains[0],'target')
  const actual=ops.filter(t=>[...effects[t].must,...effects[t].many,...effects[t].may].includes('draw.selection'))
  assert.deepEqual([...producers].sort(),actual.sort())
  const result={name,owner,imports,fields:extra.fields,bases:extra.bases,ops,constants,effects,scopes,producers}
  const trial=applyProfile(runtime,[result])
  for(const w of constants)validateWire(trial.lib.profile,w,trial.lib.mem)
  return {...result,sha256:digest(result)}
}
export function expanded(runtime,modules=['bulk','questions']){
  return applyProfile(runtime,modules.map(name=>compileExtension(runtime,name)))
}
