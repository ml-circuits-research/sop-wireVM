import {inventory} from '../../tools/literal-inventory.mjs'
import {execFileSync} from 'node:child_process'
import test from 'node:test'
import assert from 'node:assert/strict'

test('literal lexicons need review in providers and generators',()=>{
  execFileSync('python3',['tools/check-collections.py'])
  for(const expr of ["['red','blue']","'red blue'.split(' ')","/red|blue/",
                     "new Set(['red','blue'])","{blue:'cold',red:'warm'}"])
    assert.ok(inventory('const x='+expr).length,expr)
  assert.equal(inventory('// example only \n const x=[1,2]').length,0)
})
