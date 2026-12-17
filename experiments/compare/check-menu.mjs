import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import init from 'sql.js'
import {catalog} from '../editor/current-catalog.mjs'
import {combined} from '../schema_tools/combined.mjs'
import {library} from '../schema_tools/library.mjs'
import {decode,sentences} from '../schema_tools/load.mjs'
import {dump} from '../../browser/editor-state.mjs'
import {initial,start} from '../../browser/editor-scene.mjs'
import {parseProgram} from '../../browser/editor-vm.mjs'
import {restoreMenu} from './restore-menu.mjs'
import {request} from './inference.mjs'

const {host,lib}=combined(catalog,{library:await library()})
const runtime={host,lib,parse:decode}
const raw=readFileSync(process.argv[2],'utf8')
const sql=await init(),read=file=>readFileSync('runs/knowledge/'+file)
const rows=[]
for await(const line of createInterface({input:process.stdin}))rows.push(JSON.parse(line))
assert(rows.length)
for(const arm of ['typed','plain']){
  const loaded=await restoreMenu(raw,arm,decode,lib.lemmatiseWord,sql,read)
  if(arm==='plain')delete lib.observeTypes
  assert.deepEqual(JSON.parse(JSON.stringify(loaded.lib.config)),JSON.parse(JSON.stringify(lib.config)))
  assert.deepEqual(loaded.lib.effects,JSON.parse(JSON.stringify(lib.effects)))
  let a,b
  for(const row of rows){
    if(row.turn==='0')a=b=start(initial([]))
    const syntax=sentences(row.syntax)
    const one=request(runtime,a,syntax,row.text),two=request(loaded,b,syntax,row.text)
    assert.equal(one.board,two.board)
    for(const call of parseProgram(row.calls)){
      await one.step(call)
      await two.step(call)
    }
    for(const k of ['features','types','handles'])assert.deepEqual(one.enc[k],two.enc[k])
    a=one.finish().session
    const output=two.finish()
    assert.equal(output.response,row.expected)
    b=output.session
    assert.equal(dump(host,a),dump(loaded.host,b))
  }
  console.log(arm,rows.length,'matched')
  await loaded.lib.close()
}
await lib.close()
