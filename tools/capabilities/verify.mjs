// This offline driver sees a fixture. The runtime gets only the current reading, graph and one call.
import {createInterface} from 'node:readline'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {catalog} from '../../experiments/editor/current-catalog.mjs'
import {combined} from '../../experiments/schema_tools/combined.mjs'
import {open,modelInputs} from '../../experiments/schema_tools/frames.mjs'
import {program} from '../../experiments/schema_tools/translate.mjs'
import {decode,sentences} from '../../experiments/schema_tools/load.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {handle,get} from '../../browser/editor-wires.mjs'
import {wireTarget} from '../../browser/policy-contract.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'

const {host:c,lib}=combined(catalog)
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex')
const menu=hash([lib.config.ops,lib.config.slots,lib.config.types,lib.config.public]),schema=hash(lib.profile)
const literal=s=>'literal.'+handle(s)
function identify(row,call){
  const {role,second,name,other,town,place}=row.args
  const link=(word,fresh=false)=>call('frame-link',{parent:'party.user',role:literal(word),
    kind:fresh?'fresh.person':'kind.person',relation:'relation.role'})[0].id
  const find=word=>call('frame-find',{field:'field.name',value:literal(word)})[0].id
  const write=(subject,field,value)=>call('frame-set',{subject,field,act:'act.write',value:literal(value)})
  const read=(subject,field)=>call('dialog-report',{finding:call('frame-lookup',{subject,field})[0].id})
  const another=row.op==='new'
  if(row.op==='introduce'||another)write(link(role,another),'field.name',another?other:name)
  else if(row.op==='also')call('identity-also',{subject:find(name),parent:'party.user',role:literal(second)})
  else if(row.op==='lookup')read(link(second),'field.name')
  else if(row.op==='city'){
    const first=row.pattern.includes('{name}')
    write(find(first?name:other),'field.city',first?town:place)
  }else if(row.op==='ambiguous')read(link(role),'field.city')
  else if(row.op==='exclude')call('identity-except',{choice:literal(row.pattern.includes('{name}')?name:other)})
  else if(row.op==='pick'){
    const result=call('dialog-pick',{choice:literal(other)})
    const address=result.find(w=>w.type==='dialog.address')
    call('dialog-report',{finding:call('frame-get',{address:address.id})[0].id})
  }else throw Error('No fixture')
  return result=>{
    const {session:{world:w,current},response}=result
    assert.equal(w.entities.length,row.turn<3?1:2)
    assert.equal(current.select('frames.role').length,row.turn===0?0:1)
    const given=(k,f,v)=>assert.ok(w.journal.some(x=>x.subject===k&&x.field===f&&x.positive&&x.value===v))
    const [one,two]=w.entities.map(t=>t[0])
    given(one,'name',name)
    if(row.turn>0){
      const edge=current.one('frames.role')
      assert.equal(get(current.get(get(edge,'subject')),'key'),one)
      assert.equal(get(edge,'role'),second)
    }
    if(row.turn>=3)given(two,'name',other)
    if(row.turn>=4)given(one,'city',town)
    if(row.turn>=5)given(two,'city',place)
    if(row.op==='lookup')assert.equal(response,name+'.')
    if(row.op==='exclude')assert.equal(response,(row.pattern.includes('{name}')?place:town)+'.')
    if(row.op==='pick')assert.equal(response,place+'.')
    if(row.op==='ambiguous'){
      assert.deepEqual(w.clarification,['city',[one,two]])
      assert.match(response,/\?$/)
    }else assert.equal(w.clarification.length,0)
  }
}
let last='',s
for await(const line of createInterface({input:process.stdin})){
  const row=JSON.parse(line)
  const {split,session,turn,text,syntax,op}=row
  const key=split+'|'+session
  if(key!==last){s=start(initial([]));last=key}
  assert.equal(s.index,turn*2)
  const tx=open(c,lib,decode,s,sentences(syntax)),{enc,board}=modelInputs(lib,s,text,tx)
  const calls=[]
  function call(name,args){
    const item={type:'tool.'+name,args}
    wireTarget(lib.config,enc,item)
    const from=tx.published.length
    const out=tx.step(item)
    calls.push(item)
    enc.add(tx.published.slice(from))
    return out
  }
  const check=identify(row,call)
  wireTarget(lib.config,enc,null)
  const code=program(calls)
  const again=open(c,lib,decode,s,sentences(syntax))
  for(const item of parseProgram(code))again.step(item)
  const result=again.finish()
  check(result)
  const stored=dump(c,result.session)
  assert.equal(stored,dump(c,tx.finish().session))
  s=restore(c,stored)
  assert.equal(dump(c,s),stored)
  console.log(JSON.stringify({split,session,turn,op,text,syntax:syntax.replaceAll('\n',' '),calls:code,
    expected:result.response,positions:enc.features.length,board,schema,menu}))
}
