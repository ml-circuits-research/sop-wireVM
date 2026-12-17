import test from 'node:test'
import assert from 'node:assert/strict'
import {catalog as c} from '../../experiments/editor/current-catalog.mjs'
import {load} from '../../experiments/schema_tools/load.mjs'
import {pair,translator} from '../../experiments/schema_tools/translate.mjs'
import {start,initial} from '../../browser/editor-scene.mjs'
import {dump} from '../../browser/editor-state.mjs'
const lib=load(c),translate=translator(lib)
const rows=[
  {session:'test',turn:'0',initial_world:dump(c,start(initial([['First','blue']]))),
    syntax:'@v syntax.nominal head="Lyon" @w syntax.nominal head="Paris"',
    calls:'@t1 tool.dialog-field subject=$party.user field=$field.city @t2 tool.dialog-write address=$d1 value=$literal.Lyon'},
  {session:'test',turn:'1',syntax:'@v syntax.nominal head="city"',
    calls:'@t1 tool.dialog-field subject=$party.user field=$field.city @t2 tool.dialog-read address=$d1 @t3 tool.dialog-report finding=$d2'}]
test('paired translation compares the entire resulting state and refuses a wrong visible literal',()=>{
  const result=pair(c,lib,translate,rows)
  assert.equal(result.kept.length,2)
  assert.match(result.kept[0],/frame-set/)
  assert.match(result.kept[1],/frame-lookup/)
  const corrupt=(...args)=>{
    const calls=translate(...args)
    if(calls[0].args.value)calls[0].args.value='literal.Paris'
    return calls
  }
  const failure=pair(c,lib,corrupt,rows)
  assert.equal(failure.failed.turn,'0')
  assert.equal(failure.failed.why,'Unequal SOP snapshots')
  assert.ok(!failure.kept)
})
test('a later call cannot use a private or future event address',()=>{
  const corrupt=(...args)=>{
    const calls=translate(...args)
    if(calls[1])calls[1].args.finding='d1'
    return calls
  }
  const r=pair(c,lib,corrupt,rows)
  assert.equal(r.failed.turn,'1')
  assert.match(r.failed.why,/Bad reference/)
  assert.ok(!r.kept)
})
