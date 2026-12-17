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
