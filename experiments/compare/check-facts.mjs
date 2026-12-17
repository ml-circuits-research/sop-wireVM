import assert from 'node:assert/strict'
import {evidenceKey} from './scoring.mjs'
import {wire,str,ref} from '../../browser/editor-wires.mjs'
const fact=(subject='swan',field='kb.habitat',source='atlas',order=['lake','river'],direction='out')=>
  evidenceKey([{type:'tool.knowledge-get',args:{direction}}],[
    wire('f','knowledge.fact',str('subject',subject),ref('field',field),str('source',source),...order.map(v=>str('value',v))),
    wire('a','knowledge.answer',ref('proof','f'),str('text',order.join(' and ')))])
assert.deepEqual(fact(),fact('swan','kb.habitat','atlas',['river','lake']))
for(const args of [['hen'],['swan','kb.eats'],['swan','kb.habitat','other'],['swan','kb.habitat','atlas',['lake']],
    ['swan','kb.habitat','atlas',undefined,'in']])assert.notDeepEqual(fact(),fact(...args))
const session=(subject,status)=>evidenceKey([{type:'tool.dialog-report',args:{finding:'f'}}],
  [wire('f','dialog.finding',str('subject',subject),str('status',status),str('field','habitat'),str('content','lake'))])
assert.notDeepEqual(fact(),session('swan','known'))
assert.notDeepEqual(session('pet','yes'),session('pet','no'))
assert.notDeepEqual(session('pet','known'),session('friend','known'))

// A source permutation or an extra citation for the same value is harmless.
import {supported,samePeople} from './content.mjs'
const cited=(sources,values=['lake'])=>['library','out',[JSON.stringify(['swan','habitat',values,sources])]]
assert(supported(cited(['a','b']),cited(['b','a'])))
assert(supported(cited(['a']),cited(['a','b'])))
assert(!supported(cited(['a']),cited(['b'])))
assert(!supported(cited(['a']),cited(['a','b'],['lake','forest'])))
assert(!supported(cited(['a']),['session','out',[]]))
const named=(id,value)=>({subject:id,value,positive:true,field:'name',category:'person',speaker:'user'})
function people(first,second){
  const rows=[['e1','user','friend'],['e2','user','friend'],['e3',first,'sister']]
  return {names:[[first,'Zoe'],[second,'Kai']],current:[],world:{
    entities:rows,topic:second,waiting:[first,'person','city'],clarification:['age',[first,second]],
    journal:[named(first,'Zoe'),named(second,'Kai')]}}
}
const a=people('e1','e2'),b=people('e2','e1')
assert(samePeople(a,b,'e1','e2'))
assert(!samePeople(a,b,'e1','e1'))
b.world.entities[2][1]='e1'
assert(!samePeople(a,b))
b.world.entities[2][1]='e2'
b.world.journal[0].positive=false
assert(!samePeople(a,b))
