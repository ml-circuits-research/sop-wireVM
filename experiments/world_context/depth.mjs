// Count only visible wires before a request. Saved undo states remain private.
import {createInterface} from 'node:readline'
import {context} from '../../browser/editor-vm.mjs'
import {restore,dump} from '../../browser/editor-state.mjs'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import assert from 'node:assert/strict'
const {host,lib}=combined(catalog,{library:await library()})
try{
  for await(const line of createInterface({input:process.stdin})){
    const saved=JSON.parse(line),s=restore(host,saved)
    assert.equal(dump(host,s),saved)
    console.log(JSON.stringify({prior:s.index/2,wires:context(host,s).length,
      mixed:s.scene.objects.length>0&&s.world.journal.length>0}))
  }
}finally{await lib.close?.()}
