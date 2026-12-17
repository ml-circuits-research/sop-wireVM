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

test('measure argument availability on the visible prefix with targets and outcomes withheld',async()=>{
  const {metrics}=await import('../../experiments/schema_tools/measure.mjs')
  const audit=metrics(c,lib)
  const group=rows.map(w=>({...w,text:'same text',split:'test'}))
  const result=pair(c,lib,translate,group,audit.inspect)
  assert.ok(result.kept)
  const m=audit.report
  assert.equal(m.counters['test|structured|alternative|wide'],1)
  assert.equal(m.counters['test|structured|alternative|calls'],3)
  assert.equal(m.counters['test|structured|baseline|calls'],5)
  assert.equal(m.counters['test|structured|alternative|origin.intermediate'],1)
  assert.equal(m.counters['test|fields|query|hit'],1)
  assert.ok(m.language[0][1].includes('@field.city'))
  assert.ok(!m.language[0][1].includes('tool.frame-set'))
  assert.ok(!m.language[0][1].includes('dialog.claim'))
  assert.ok(m.language[1][1].includes('dialog.claim'))
})

test('published measurements preserve the paired stream, coverage and perspective of each prefix',async()=>{
  const {readFileSync}=await import('node:fs')
  const {execFileSync}=await import('node:child_process')
  const dir=new URL('../../experiments/schema_tools/',import.meta.url)
  const loadReport=k=>JSON.parse(readFileSync(new URL(k+'.json',dir)))
  const pairs=loadReport('pairs'),m=loadReport('measurements')
  assert.equal(m.translation,pairs.translation)
  assert.equal(loadReport('previous-text').translation,m.translation)
  assert.equal(pairs.failures.length,0)
  assert.ok(!Object.keys(m.counters).some(k=>k.endsWith('overflow')))
  for(const split of ['train','dev','test']){
    assert.ok(m.maxima[split+'|text_input']+c.programTokens<=c.languageTokens)
    for(const group of ['drawing','social','structured']){
      const base=split+'|'+group+'|'
      assert.equal(m.counters[base+'turns'],pairs.counts[split+'|kept|'+group])
      for(const v of ['baseline','alternative']){
        const k=base+v+'|'
        const byOrigin=Object.entries(m.counters).reduce((n,[key,value])=>n+(key.startsWith(k+'origin.')?value:0),0)
        assert.equal(byOrigin,m.counters[k+'arguments'])
      }
    }
  }
  assert.deepEqual(JSON.parse(execFileSync('node',['experiments/schema_tools/arguments.mjs'])),loadReport('arguments'))
})
