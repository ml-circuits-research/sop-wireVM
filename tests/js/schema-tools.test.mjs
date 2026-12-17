import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {World} from '../../sopworld/src/index.mjs'
import {load,decode,sentences,wires,root} from '../../experiments/schema_tools/load.mjs'
import {open,modelInputs,menu} from '../../experiments/schema_tools/frames.mjs'
import {catalog as c} from '../../experiments/editor/current-catalog.mjs'
import {get,all,handle} from '../../browser/editor-wires.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {dump} from '../../browser/editor-state.mjs'
const lib=load(c)
const fresh=()=>start(initial([['Alpha','blue']]))
const syntax=(...terms)=>sentences(terms.map((v,i)=>'@x'+i+' syntax.nominal head='+JSON.stringify(v)).join(' '))
const request=(s,...terms)=>open(c,lib,decode,s,syntax(...terms))
const act=(t,name,args)=>t.step({type:'tool.frame-'+name,args})
const literal=v=>'literal.'+handle(v)
const write=(t,subject,value,mode='write')=>act(t,'set',{subject,field:'field.name',act:'act.'+mode,value:literal(value)})
test('native acts roll back atomically but admit ungrounded values',()=>{
  const w=new World({library:{'w.person':readFileSync(root+'/schemas/worlds/w.person/schema.sop','utf8')}})
  w.load('@acts core.use world=std.acts')
  w.use('w.person')
  const make={action:'make',args:{kind:'w.person.person',name:'Ana'}}
  const first=w.act(make).result.thing
  const where=value=>w.act({action:'ask',args:{kind:'w.person.person',attr:'name',value}}).result.count
  assert.equal(where('Ana'),1)
  const change=(attr,value)=>({action:'change',args:{thing:first,attr,value}})
  assert.equal(w.act([make,change('age',-2)]).ok,false)
  assert.equal(where('Ana'),1)
  w.act(change('name','Injected'))
  assert.equal(w.act({action:'ask',args:{thing:first,attr:'name'}}).result.value,'Injected')
  assert.equal(where('Injected'),1)
})
test('schema operations enforce evidence, types and rollback even after a valid mutation',()=>{
  const s=fresh(),before=dump(c,s),t=request(s,'Ana')
  write(t,'party.user','Ana')
  assert.throws(()=>write(t,'party.user','Injected','correct'))
  assert.throws(()=>t.finish())
  assert.equal(dump(c,s),before)
  assert.throws(()=>write(request(s,'Ana'),'field.name','Ana'),/Bad reference/)
  assert.throws(()=>act(request(s,'Ana'),'lookup',{subject:'party.user',field:'field.age',extra:'field.name'}))
  assert.throws(()=>act(request(s,'Ana'),'set',{subject:'party.user',field:'field.age',act:'act.write',value:'field.name'}))
})
test('one-hop queries expose backing facts, identities in both directions and counts after correction and denial',()=>{
  const t=request(fresh(),'Ana','sister')
  const [sibling]=act(t,'link',{parent:'party.user',kind:'kind.person',role:literal('sister'),relation:'relation.role'})
  write(t,sibling.id,'Ana')
  const s=t.finish().session,r=request(s,'Ana','Mira')
  const [child]=act(r,'find',{field:'field.name',value:literal('Ana')})
  const [parent]=act(r,'related',{subject:child.id,direction:'direction.in',relation:'relation.role'})
  const [children]=act(r,'related',{subject:'party.user',direction:'direction.out',relation:'relation.role'})
  assert.equal(get(parent,'count'),'1')
  assert.equal(get(children,'count'),'1')
  assert.notEqual(get(children,'item'),get(parent,'item'))
  const inverse=(q,x)=>act(q,'inverse',{field:'field.name',value:literal(x)})[0]
  const matches=inverse(r,'Ana')
  assert.deepEqual(all(matches,'item'),all(children,'item'))
  assert.equal(all(matches,'proof').length,1)
  write(r,child.id,'Mira','correct')
  assert.equal(get(inverse(r,'Ana'),'count'),'0')
  assert.equal(get(inverse(r,'Mira'),'count'),'1')
  const [result]=act(r,'confirm',{subject:child.id,field:'field.name',value:literal('Mira')})
  assert.equal(get(result,'status'),'yes')
  r.step({type:'tool.dialog-report',args:{finding:result.id}})
  const after=r.finish().session,q=request(after,'Mira')
  const [resolved]=act(q,'find',{field:'field.name',value:literal('Mira')})
  write(q,resolved.id,'Mira','deny')
  assert.equal(get(inverse(request(q.finish().session,'Mira'),'Mira'),'count'),'0')
})
test('same declared fields and sourced matches in both wire policies and text input, independent of intended call',()=>{
  const s=fresh(),t=request(s,'occupations','old')
  const {enc,board,catalog}=modelInputs(lib,s,'<end_of_turn>',t)
  assert.equal(catalog.length,lib.config.public.length)
  assert.equal(menu(c,lib).length,62)
  assert.ok(!board.includes('<end_of_turn><end_of_turn>'))
  assert.ok(t.markers.some(w=>get(w,'field')==='field.work'))
  for(const w of t.markers){
    assert.ok(enc.handles.includes(w.id))
    assert.ok(board.includes('@'+w.id+' frames.match'))
    assert.ok(board.includes('$'+get(w,'value')))
    assert.ok(t.inputs.some(x=>x.id===get(w,'value')))
  }
  assert.throws(()=>act(t,'find',{field:'field.age',value:literal('old')}))
})
test('new concept defined as schema data works without an extra code path and can restrict mutations',()=>{
  const extra=wires('@field.language dialog.predicate name="language" label="language" confirm="{whose} language is {value}." question="Which language?"')
  const config={...c,public:[...c.public,...extra]}
  const rows=[...lib.rows,...wires('@cue.language frames.field field=$field.language cue="language" import=w.person.person.language')]
  const data=load(config,{rows,synonyms:()=>new Map()})
  const t=open(config,data,decode,fresh(),syntax('speak','Italian'))
  assert.ok(t.markers.some(w=>get(w,'field')==='field.language'))
  const args={subject:'party.user',field:'field.language'}
  act(t,'set',{...args,act:'act.write',value:literal('Italian')})
  const s=t.finish().session
  const q=open(config,data,decode,s,syntax('language'))
  assert.equal(get(act(q,'lookup',args)[0],'content'),'Italian')
  data.kinds.get('person').delete('deny')
  assert.throws(()=>act(open(config,data,decode,s,syntax('Italian')),'set',
    {...args,act:'act.deny',value:literal('Italian')}),/Act not declared/)
})
