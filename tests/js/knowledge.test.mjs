import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {parse} from '../../sopworld/src/parser.mjs'
import {factProfile,fact,validateFacts} from '../../browser/knowledge-context.mjs'

test('the library adapter keeps both parents, source and boolean domains',()=>{
  const profile=factProfile(['k.shapes','k.kinds','k.named','k.food','k.values'].map(n=>
    readFileSync('schemas/worlds/'+n+'/schema.sop','utf8')),['k.food.food','k.shapes.shape'])
  assert.ok(profile.fields['k.food.food'].named&&profile.fields['k.food.food'].colour)
  const text=readFileSync('worlds/k.shapes/shards/shapes.sop','utf8')
  const rows=parse(text,{ordered:true}).filter(w=>w.type==='k.shapes.shape').map(fact)
  const context=validateFacts(profile,rows)
  assert.equal(context.select('k.shapes.shape',{name:'hexagon',sides:'6'}).length,1)
  const wrong=structuredClone(rows[0])
  wrong.slots.find(([k])=>k==='round')[2]='sometimes'
  assert.throws(()=>validateFacts(profile,[wrong]))
  assert.throws(()=>validateFacts(profile,[{...wrong,slots:rows[0].slots.filter(([k])=>k!=='core.source')}]))
})

test('an invalid component never discards an unrelated record or leaves dangling references',async()=>{
  const {components}=await import('../../browser/knowledge-context.mjs')
  const profile=factProfile(['k.shapes','k.kinds'].map(n=>
    readFileSync('schemas/worlds/'+n+'/schema.sop','utf8')),['k.shapes.shape'])
  const group=parse(readFileSync('worlds/k.shapes/shards/psys2.sop','utf8'),{ordered:true})
  const {rows,blocked}=components(profile,group)
  assert.equal(rows.length,2)
  assert.equal(blocked.length,8)
  const ref=parse('@a k.shapes.shape name=test kind=flat round=true thing=$b core.source="test"\n@b k.shapes.shape name=broken core.source="test"',{ordered:true})
  assert.equal(components(profile,ref).rows.length,0)
})

test('partial assertions have identity and evidence, without weakening complete objects',async()=>{
  const {adapt,splitAssertions,joins}=await import('../../tools/knowledge-profile.mjs')
  const {profile,evidence}=adapt(['k.shapes','k.kinds','k.charts','k.actions','k.attributes','k.named','k.animals','k.people','k.geo']
    .map(n=>readFileSync('schemas/worlds/'+n+'/schema.sop','utf8')))
  const rows=parse(readFileSync('worlds/k.shapes/shards/psys2.sop','utf8'),{ordered:true}).map(fact)
  const {objects,assertions}=splitAssertions(profile,evidence,rows)
  assert.equal(objects.length,2)
  assert.equal(assertions.length,8)
  assert.throws(()=>validateFacts(profile,assertions))
  const bad={...assertions[0],slots:assertions[0].slots.filter(([k])=>k!=='name')}
  assert.throws(()=>splitAssertions(profile,evidence,[bad]))
  const check=joins()
  check.observe([{type:'k.attributes.thing',slots:[['can','str','not a declared action']]}])
  assert.throws(()=>check.verify(),/Unresolved/)
})

test('index paths follow only declared references in the same source, including nested owners',async()=>{
  const {lookupValues}=await import('../../tools/knowledge-profile.mjs')
  const rows=parse('@a k.item name=first\n@b k.item owner=$a\n@c k.item owner=$b\n@d k.item owner=$d',
    {ordered:true}).map(w=>({...w,slots:w.slots.map(([k,v])=>[k,v.startsWith('$')?'ref':'atom',v.replace(/^\$/,'')])}))
  const local=new Map(rows.map(w=>[w.id,w]))
  assert.deepEqual(lookupValues(rows[2],'owner.name',local),[])
  assert.deepEqual(lookupValues(rows[2],'owner+.name',local),['first'])
  assert.throws(()=>lookupValues(rows[2],'owner.name',new Map()),/Missing/)
  assert.throws(()=>lookupValues(rows[3],'owner+.name',local),/Repeated/)
})

test('SQLite identity is independent of the transport compressor',async()=>{
  const {verifyDatabase}=await import('../../browser/knowledge-context.mjs')
  const {gzipSync}=await import('node:zlib')
  const {createHash}=await import('node:crypto')
  const init=(await import('sql.js')).default
  const db=new (await init()).Database()
  db.run('CREATE TABLE numbers(n INTEGER)')
  const bytes=db.export()
  db.close()
  const digest=createHash('sha256').update(bytes).digest('hex')
  const large=gzipSync(bytes,{level:1}),small=gzipSync(bytes,{level:9})
  assert.notDeepEqual(large,small)
  for(const b of [large,small])assert.deepEqual(await verifyDatabase(b,digest,bytes.length),bytes)
  await assert.rejects(verifyDatabase(large,digest,bytes.length-1),/exceeds/)
  bytes[bytes.length-1]^=1
  await assert.rejects(verifyDatabase(gzipSync(bytes),digest,bytes.length),/digest/)
})
