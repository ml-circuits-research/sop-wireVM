import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {dump,restore} from '../../browser/editor-state.mjs'
import {request} from '../compare/inference.mjs'
import {delivered,scoreV2} from './score.mjs'

const runtime={...combined(catalog,{library:await library()}),parse:decode}
test.after(()=>runtime.lib.close())
const fixture=name=>JSON.parse(readFileSync(new URL('../../tests/js/'+name+'.json',import.meta.url)))
const readings=fixture('capability-readings')
const pronoun=fixture('observations.fixture').find(r=>r.text==='What is their name?')
const fresh=()=>start(initial([]))
const reload=s=>restore(runtime.host,dump(runtime.host,s))
const op=(name,args)=>({type:'tool.'+name,args})
const name=(subject,value)=>op('frame-set',{subject,field:'field.name',act:'act.write',value:'literal.'+value})
const read=subject=>op('frame-lookup',{subject,field:'field.name'})
const report=finding=>op('dialog-report',{finding})
const say=op('dialog-reply',{source:'user',choice:'speech.bye'})
const inventory=op('draw-inventory',{revision:'rev'})
const draw=label=>op('draw-node',{name:'literal.'+label})
const link=label=>op('frame-link',{parent:'party.user',relation:'relation.role',role:'literal.'+label,kind:'kind.person'})
async function run(state,text,...calls){
  const reading=text===pronoun.text?pronoun.sentences:sentences(readings[text])
  let i=0
  const out=await request(runtime,state,reading,text).predict({begin:()=>()=>calls[i++]})
  assert.ifError(out.error)
  return {...out,actions:calls}
}
async function names(){
  const s=(await run(fresh(),'Ion',name('party.user','Ion'))).session
  return (await run(s,'Mara',name('party.assistant','Mara'))).session
}
function verdict(before,expected,actual,old,current){
  const v=scoreV2(before,expected,actual)
  assert.deepEqual(v.original,{strict:old,content:old})
  assert.deepEqual([v.strict,v.content],[current,current])
  return v
}
test('different final report, inventory or social answer overwrites a correct report',async()=>{
  const s=await names()
  const prefix=[read('party.user'),read('party.assistant'),report('d2')]
  const gold=await run(s,'Ion',...prefix)
  assert.equal(gold.response,'Ion.')
  for(const [final,text] of [[report('d4'),'Mara.'],[inventory,'The board is empty.'],[say,(await run(s,'Ion',say)).response]]){
    const out=await run(s,'Ion',...prefix,final)
    assert.equal(out.response,text)
    const v=verdict(s,gold,out,true,false)
    assert.equal(v.producer,final.type)
    assert.equal(dump(runtime.host,gold.session),dump(runtime.host,out.session))
  }
  const repaired=await run(s,'Ion',...prefix.slice(0,-1),report('d4'),report('d2'))
  assert.equal(repaired.response,gold.response)
  verdict(s,gold,repaired,false,true)
  verdict(s,gold,await run(s,'Ion',...prefix,report('d2')),true,true)
})
test('a matching catalogue call followed by inventory does not deliver the farewell',async()=>{
  const s=fresh(),gold=await run(s,'Ion',say)
  verdict(s,gold,await run(s,'Ion',say,inventory),true,false)
  verdict(s,gold,await run(s,'Ion',inventory,say),true,true)
})
test('editing the right drawing then reporting a name changes the delivered act',async()=>{
  const s=await names()
  const prefix=[read('party.assistant'),draw('Ion')]
  const gold=await run(s,'Ion',...prefix),out=await run(s,'Ion',...prefix,report('d2'))
  assert.equal(out.response,'Mara.')
  const v=scoreV2(s,gold,out)
  assert.deepEqual(v.original,{strict:true,content:false})
  assert.deepEqual([v.strict,v.content],[false,false])
  verdict(s,gold,gold,true,true)
})
test('a broken visible proof cannot get credit from a matching claim',async()=>{
  const s=await names(),gold=await run(s,'Ion',read('party.user'),report('d2'))
  verdict(s,gold,{...gold,response:'Mara.'},true,false)
  const out={...gold,observations:gold.observations.slice(0,-1)}
  verdict(s,gold,out,true,false)
})
test('the final library answer retains its own citations',async()=>{
  const s=fresh()
  const gold=await run(s,'How many legs do cats have?',op('knowledge-find',{query:'literal.cats',source:'knowledge.general'}),
      op('knowledge-get',{batch:'batch.t1',field:'kb.legs',direction:'direction.value'}))
  assert.equal(delivered(gold).kind,'library')
  assert.match(gold.response,/hand-core/)
  verdict(s,gold,gold,true,true)
})
test('Save/Open preserves the source turn even when the same name is visible',async()=>{
  const a=(await run(fresh(),'Ion',name('party.user','Ion'))).session
  const b=(await run(fresh(),'Ion',say)).session
  const left=await run(a,'Ion',say)
  const right=await run(b,'Ion',name('party.user','Ion'))
  const u=await run(left.session,'Ion',say)
  const v=await run(right.session,'Ion',say)
  assert(verdict(left.session,u,v,true,true).difference.source)
  const lookup=s=>run(reload(s.session),'Ion',read('party.user'),report('d2'))
  const x=await lookup(u),y=await lookup(v)
  assert.equal(x.response,y.response)
  assert.deepEqual([delivered(x).proof.at(-1),delivered(y).proof.at(-1)],['0','2'])
  const scored=scoreV2(u.session,x,y)
  assert.deepEqual([scored.strict,scored.content],[false,true])
})
test('Save/Open preserves the mention tie that makes a pronoun ambiguous',async()=>{
  let s=(await run(fresh(),'friend Mara',link('friend'),name('d1','Mara'))).session
  s=(await run(s,'Ion coach',link('coach'),name('d1','Ion'))).session
  const find=op('frame-find',{field:'field.name',value:'literal.Ion'})
  const x=await run(s,'friend Ion',find,read('d1'),report('d3'))
  const y=await run(s,'friend Ion',link('friend'),read('d1'),find,read('d4'),report('d6'))
  assert(verdict(s,x,y,true,true).difference.mentions)
  const resolve=result=>run(reload(result.session),pronoun.text,op('dialog-resolve',{mention:'literal.their'}),read('d1'),report('d4'))
  const byTopic=await resolve(x),ambiguous=await resolve(y)
  assert.equal(byTopic.response,'Ion.')
  assert.equal(delivered(ambiguous).proof[3],'ambiguous')
  assert.equal(ambiguous.session.world.clarification[1].length,2)
})
test('Save/Open preserves different Undo targets behind identical empty boards',async()=>{
  const first=async label=>(await run(fresh(),label,draw(label))).session
  const remove=s=>run(s,'Ion',op('draw-delete',{target:'obj1'}))
  const a=await first('Ion'),b=await first('Mara')
  const x=await remove(a),y=await remove(b)
  assert(verdict(a,x,y,true,true).difference.undo)
  const undo=async out=>(await run(reload(out.session),'Ion',op('draw-undo',{revision:'rev'}))).session.scene.objects[0].label
  assert.equal(await undo(x),'Ion')
  assert.equal(await undo(y),'Mara')
})
