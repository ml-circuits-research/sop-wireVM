import test from 'node:test'
import {resolve} from 'node:path'
// experiments/editor/validate.mjs loads the engine from SOPWORLD_ROOT: the in-repository sopworld/ unless set.
process.env.SOPWORLD_ROOT ||= resolve(import.meta.dirname, '../../sopworld')
test('browser controls execute as schema-checked SOP transactions',async()=>{
  await import('../../experiments/editor/controls.mjs')
})
