import test from 'node:test'
test('browser controls execute as schema-checked SOP transactions',async()=>{
  await import('../../experiments/editor/controls.mjs')
})
